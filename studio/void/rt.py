"""Kleiner Raytracer (numba) für Planeten mit Ringen, Atmosphäre und Asteroiden.

Einheiten: Planet = Kugel mit Radius 1 im Ursprung, Polachse = +y. Kamera frei im Raum.
Alle Funktionen liefern (rgb float32 HxWx3, alpha float32 HxW); alpha = was den Hintergrund verdeckt.
"""
import math
import numpy as np
from numba import njit

F = np.float32


def basis(cam, target, roll=0.0):
    """Kamera-Achsen (rechts, oben, vorne)."""
    f = np.array(target, float) - np.array(cam, float)
    f /= np.linalg.norm(f)
    up = np.array([0.0, 1.0, 0.0]) if abs(f[1]) < 0.995 else np.array([0.0, 0.0, 1.0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll)
    return r * c + u * s, u * c - r * s, f


def norm(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


@njit(cache=True, fastmath=True)
def _tex(t, u, v):
    """bilinear, u umlaufend, v 0=Nordpol."""
    h, w = t.shape[0], t.shape[1]
    x = (u - math.floor(u)) * w - 0.5
    y = min(max(v, 0.0), 1.0) * (h - 1)
    x0 = int(math.floor(x))
    y0 = min(int(y), h - 2)
    fx, fy = x - x0, y - y0
    a, b = x0 % w, (x0 + 1) % w
    r0 = (t[y0, a, 0] * (1 - fx) + t[y0, b, 0] * fx) * (1 - fy) + (t[y0 + 1, a, 0] * (1 - fx) + t[y0 + 1, b, 0] * fx) * fy
    r1 = (t[y0, a, 1] * (1 - fx) + t[y0, b, 1] * fx) * (1 - fy) + (t[y0 + 1, a, 1] * (1 - fx) + t[y0 + 1, b, 1] * fx) * fy
    r2 = (t[y0, a, 2] * (1 - fx) + t[y0, b, 2] * fx) * (1 - fy) + (t[y0 + 1, a, 2] * (1 - fx) + t[y0 + 1, b, 2] * fx) * fy
    return r0 / 255.0, r1 / 255.0, r2 / 255.0


@njit(cache=True, fastmath=True)
def _ring(rt, r, r_in, r_out):
    """Ringfarbe + Deckkraft bei Radius r."""
    n = rt.shape[0]
    q = (r - r_in) / (r_out - r_in) * (n - 1)
    if q < 0 or q >= n - 1:
        return 0.0, 0.0, 0.0, 0.0
    i = int(q)
    f = q - i
    return (rt[i, 0] * (1 - f) + rt[i + 1, 0] * f, rt[i, 1] * (1 - f) + rt[i + 1, 1] * f,
            rt[i, 2] * (1 - f) + rt[i + 1, 2] * f, rt[i, 3] * (1 - f) + rt[i + 1, 3] * f)


@njit(cache=True, fastmath=True)
def _planet(W, H, ss, cx, cy, foc, cam, R, U, Fw, L, tex, night, clouds, spin, cspin, flat, ring, r_in, r_out,
            ambient, wrap, atmo, atm_r, atm_g, atm_b, spec, limb, ringgain, has_night, has_cloud, has_ring):
    out = np.zeros((H, W, 3), np.float32)
    alp = np.zeros((H, W), np.float32)
    k2 = 1.0 / (1.0 - flat) ** 2
    lyn = math.sqrt(L[0] ** 2 + L[1] ** 2 * k2 + L[2] ** 2)
    C = cam[0] ** 2 + cam[1] ** 2 * k2 + cam[2] ** 2 - 1.0
    inv = 1.0 / (ss * ss)
    RA = 1.0 + 0.05 * (1 if atmo > 0 else 0)
    CA = cam[0] ** 2 + cam[1] ** 2 * k2 + cam[2] ** 2 - RA * RA
    for j in range(H):
        for i in range(W):
            sr = sg = sb = sa = 0.0
            for sj in range(ss):
                for si in range(ss):
                    px = (i + (si + 0.5) / ss - cx) / foc
                    py = -(j + (sj + 0.5) / ss - cy) / foc
                    dx = Fw[0] + px * R[0] + py * U[0]
                    dy = Fw[1] + px * R[1] + py * U[1]
                    dz = Fw[2] + px * R[2] + py * U[2]
                    dn = 1.0 / math.sqrt(dx * dx + dy * dy + dz * dz)
                    dx *= dn
                    dy *= dn
                    dz *= dn
                    A = dx * dx + dy * dy * k2 + dz * dz
                    B = cam[0] * dx + cam[1] * dy * k2 + cam[2] * dz
                    disc = B * B - A * C
                    tp = 1e9
                    pr = pg = pb = pa = 0.0
                    if disc > 0:
                        t = (-B - math.sqrt(disc)) / A
                        if t > 1e-4:
                            tp = t
                            x, y, z = cam[0] + t * dx, cam[1] + t * dy, cam[2] + t * dz
                            nx, ny, nz = x, y * k2, z
                            q = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
                            nx *= q
                            ny *= q
                            nz *= q
                            yy = min(1.0, max(-1.0, y / (1 - flat)))
                            u = math.atan2(z, x) / (2 * math.pi) + spin
                            v = math.acos(yy) / math.pi
                            pr, pg, pb = _tex(tex, -u, v)
                            nl = nx * L[0] + ny * L[1] + nz * L[2]
                            lit = max(0.0, (nl + wrap) / (1 + wrap))
                            lit = lit ** 0.85
                            nv = max(0.0, -(nx * dx + ny * dy + nz * dz))
                            if has_ring and lit > 0 and L[1] * y < 0:
                                # Ringschatten auf dem Planeten
                                tt = -y / L[1]
                                hx, hz = x + tt * L[0], z + tt * L[2]
                                _, _, _, al = _ring(ring, math.sqrt(hx * hx + hz * hz), r_in, r_out)
                                lit *= 1 - 0.88 * al
                            if has_cloud:
                                c0, _, _ = _tex(clouds, -(u + cspin), v)
                                c0 = min(1.0, c0 * 1.15)
                                pr = pr * (1 - c0) + 0.95 * c0
                                pg = pg * (1 - c0) + 0.96 * c0
                                pb = pb * (1 - c0) + 0.98 * c0
                            shade = (lit + ambient) * (1 - limb + limb * nv ** 0.55)
                            r_, g_, b_ = pr * shade, pg * shade, pb * shade
                            if spec > 0 and nl > 0:
                                hx, hy, hz = L[0] - dx, L[1] - dy, L[2] - dz
                                hn = 1 / math.sqrt(hx * hx + hy * hy + hz * hz)
                                sp = max(0.0, (nx * hx + ny * hy + nz * hz) * hn) ** 60
                                w = max(0.0, pb - pr) * 3.0
                                sp *= spec * min(1.0, w + 0.12)
                                r_ += sp
                                g_ += sp * 0.97
                                b_ += sp * 0.9
                            if has_night:
                                n0, n1, n2 = _tex(night, -u, v)
                                m = max(0.0, min(1.0, 0.25 - nl * 3.0))
                                lum = max(0.0, (n0 + n1 + n2) / 3 - 0.07) * 2.6 * m
                                r_ += lum
                                g_ += lum * 0.82
                                b_ += lum * 0.55
                            if atmo > 0:
                                fr = (1 - nv) ** 3.2 * atmo * max(0.0, min(1.0, nl * 1.6 + 0.35))
                                r_ += fr * atm_r
                                g_ += fr * atm_g
                                b_ += fr * atm_b
                            pr, pg, pb, pa = r_, g_, b_, 1.0
                    if pa == 0 and atmo > 0:
                        # Leuchtsaum knapp über dem Rand
                        tm = -B / A
                        if tm > 0:
                            mx, my, mz = cam[0] + tm * dx, cam[1] + tm * dy, cam[2] + tm * dz
                            d = math.sqrt(mx * mx + my * my * k2 + mz * mz)
                            if d < 1.06:
                                e = math.exp(-(d - 1.0) / 0.011)
                                nl = (mx * L[0] + my * L[1] + mz * L[2]) / d
                                e *= atmo * max(0.0, min(1.0, nl * 1.6 + 0.35)) * 0.95
                                pr, pg, pb = e * atm_r, e * atm_g, e * atm_b
                    if has_ring and abs(dy) > 1e-7:
                        t = -cam[1] / dy
                        if t > 1e-4:
                            hx, hz = cam[0] + t * dx, cam[2] + t * dz
                            rr = math.sqrt(hx * hx + hz * hz)
                            if r_in < rr < r_out:
                                c0, c1, c2, al = _ring(ring, rr, r_in, r_out)
                                # Planetenschatten auf dem Ring
                                b2 = hx * L[0] + hz * L[2]
                                c_ = hx * hx + hz * hz - 1.0
                                ds = b2 * b2 - lyn * lyn * c_
                                li = 1.0
                                if ds > 0 and b2 < 0:
                                    li = 0.0
                                elif ds > -0.05 and b2 < 0:
                                    li = min(1.0, -ds / 0.05)
                                li = (li * 0.97 + 0.03) * ringgain
                                same = (cam[1] * L[1]) > 0
                                if not same:   # Gegenlicht: dünne Stellen leuchten
                                    li *= 0.30 + 1.1 * al * (1 - al)
                                if t < tp:
                                    pr = pr * (1 - al) + c0 * li * al
                                    pg = pg * (1 - al) + c1 * li * al
                                    pb = pb * (1 - al) + c2 * li * al
                                    pa = pa * (1 - al) + al
                    sr += pr
                    sg += pg
                    sb += pb
                    sa += pa
            out[j, i, 0] = sr * inv
            out[j, i, 1] = sg * inv
            out[j, i, 2] = sb * inv
            alp[j, i] = sa * inv
    return out, alp


_Z = np.zeros((2, 2, 3), np.uint8)
_ZR = np.zeros((2, 4), np.float32)


def planet(W, H, tex, cam, target=(0, 0, 0), fov=30.0, roll=0.0, light=(1, 0.3, 0.6), spin=0.0, night=None, clouds=None,
           cspin=0.0, flat=0.0, ring=None, r_in=1.11, r_out=2.32, ambient=0.012, wrap=0.06, atmo=0.0,
           atm=(0.45, 0.65, 1.0), spec=0.0, limb=0.55, ringgain=1.0, ss=2, cx=None, cy=None):
    R, U, Fw = basis(cam, target, roll)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    L = norm(light)
    return _planet(W, H, ss, W / 2 if cx is None else cx, H / 2 if cy is None else cy, foc, np.array(cam, float), R, U, Fw,
                   L, tex, night if night is not None else _Z, clouds if clouds is not None else _Z, spin, cspin, flat,
                   ring if ring is not None else _ZR, r_in, r_out, ambient, wrap, atmo, atm[0], atm[1], atm[2], spec,
                   limb, ringgain, night is not None, clouds is not None, ring is not None)


# ------------------------------------------------------------------ Asteroid
@njit(cache=True, fastmath=True)
def _hsample(h, dx, dy, dz):
    H, W = h.shape
    u = (math.atan2(dz, dx) / (2 * math.pi) + 0.5) * W
    v = math.acos(min(1.0, max(-1.0, dy))) / math.pi * (H - 1)
    x0, y0 = int(u), min(int(v), H - 2)
    fx, fy = u - x0, v - y0
    a, b = x0 % W, (x0 + 1) % W
    return (h[y0, a] * (1 - fx) + h[y0, b] * fx) * (1 - fy) + (h[y0 + 1, a] * (1 - fx) + h[y0 + 1, b] * fx) * fy


@njit(cache=True, fastmath=True)
def _rock(W, H, cx, cy, foc, cam, R, U, Fw, L, h, rx, ry, rz, ambient, step):
    out = np.zeros((H, W, 3), np.float32)
    alp = np.zeros((H, W), np.float32)
    RM = 1.45
    C = cam[0] ** 2 + cam[1] ** 2 + cam[2] ** 2 - RM * RM
    e = 0.006
    for j in range(0, H, step):
        for i in range(0, W, step):
            px, py = (i + 0.5 * step - cx) / foc, -(j + 0.5 * step - cy) / foc
            d = np.empty(3)
            for q in range(3):
                d[q] = Fw[q] + px * R[q] + py * U[q]
            n = 1 / math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
            dx, dy, dz = d[0] * n, d[1] * n, d[2] * n
            B = cam[0] * dx + cam[1] * dy + cam[2] * dz
            disc = B * B - C
            if disc <= 0:
                continue
            sq = math.sqrt(disc)
            t, t1 = max(0.0, -B - sq), -B + sq
            hit = False
            for _ in range(90):
                x, y, z = cam[0] + t * dx, cam[1] + t * dy, cam[2] + t * dz
                r = math.sqrt((x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2) + 1e-9
                hh = _hsample(h, x / rx / r, y / ry / r, z / rz / r)
                dist = (r - hh) * min(rx, ry, rz) * 0.6
                if dist < 0.0012:
                    hit = True
                    break
                t += dist
                if t > t1:
                    break
            if not hit:
                continue
            ux, uy, uz = x / rx / r, y / ry / r, z / rz / r
            # Normale aus Höhengradient (tangential)
            ax, ay, az = (0.0, 1.0, 0.0) if abs(uy) < 0.95 else (1.0, 0.0, 0.0)
            tx, ty, tz = uy * az - uz * ay, uz * ax - ux * az, ux * ay - uy * ax
            q = 1 / math.sqrt(tx * tx + ty * ty + tz * tz)
            tx, ty, tz = tx * q, ty * q, tz * q
            bx, by, bz = uy * tz - uz * ty, uz * tx - ux * tz, ux * ty - uy * tx
            g1 = (_hs(h, ux + tx * e, uy + ty * e, uz + tz * e) - _hs(h, ux - tx * e, uy - ty * e, uz - tz * e)) / (2 * e)
            g2 = (_hs(h, ux + bx * e, uy + by * e, uz + bz * e) - _hs(h, ux - bx * e, uy - by * e, uz - bz * e)) / (2 * e)
            nx, ny, nz = ux / rx - g1 * tx - g2 * bx, uy / ry - g1 * ty - g2 * by, uz / rz - g1 * tz - g2 * bz
            q = 1 / math.sqrt(nx * nx + ny * ny + nz * nz)
            nl = (nx * L[0] + ny * L[1] + nz * L[2]) * q
            lit = max(0.0, nl)
            if lit > 0:   # weicher Schattenstrahl
                sh, tt = 1.0, 0.03
                for _ in range(26):
                    X, Y, Z = x + L[0] * tt, y + L[1] * tt, z + L[2] * tt
                    rr = math.sqrt((X / rx) ** 2 + (Y / ry) ** 2 + (Z / rz) ** 2)
                    if rr > 1.42:
                        break
                    dd = rr - _hsample(h, X / rx / rr, Y / ry / rr, Z / rz / rr)
                    sh = min(sh, 9 * dd / tt)
                    if sh < 0.01:
                        sh = 0.0
                        break
                    tt += max(0.02, dd * 0.7)
                lit *= max(0.0, sh)
            a = 0.62 + 0.9 * (hh - 0.95)
            c = a * (lit * 1.05 + ambient)
            for q1 in range(j, min(H, j + step)):
                for q2 in range(i, min(W, i + step)):
                    out[q1, q2, 0] = c
                    out[q1, q2, 1] = c * 0.955
                    out[q1, q2, 2] = c * 0.91
                    alp[q1, q2] = 1.0
    return out, alp


@njit(cache=True, fastmath=True)
def _hs(h, x, y, z):
    r = 1 / math.sqrt(x * x + y * y + z * z)
    return _hsample(h, x * r, y * r, z * r)


def rock_map(seed=3, w=2048):
    """Höhenkarte: Rauschen + Krater (auf der Kugel gerechnet, damit es an den Polen passt)."""
    rng = np.random.default_rng(seed)
    hgt = w // 2
    v, u = np.mgrid[0:hgt, 0:w]
    th, ph = (v + 0.5) / hgt * np.pi, (u + 0.5) / w * 2 * np.pi - np.pi
    P = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], -1).astype(np.float32)
    h = np.zeros((hgt, w), np.float32)
    for o in range(7):   # Summe zufälliger Wellen je Oktave = günstiges Kugelrauschen
        f, a = 1.7 * 1.9 ** o, 0.085 * 0.52 ** o
        s = np.zeros_like(h)
        for _ in range(14):
            k = rng.normal(size=3)
            k = (k / np.linalg.norm(k) * f * rng.uniform(0.7, 1.3)).astype(np.float32)
            s += np.sin(P @ k * 2.4 + rng.uniform(0, 6.28))
        h += a * s / 2.6
    for n, r0, r1 in [(7, 0.22, 0.42), (40, 0.08, 0.18), (240, 0.025, 0.07), (900, 0.010, 0.025)]:
        for _ in range(n):
            c = rng.normal(size=3)
            c = (c / np.linalg.norm(c)).astype(np.float32)
            r = rng.uniform(r0, r1)
            y0 = np.arccos(c[1]) / np.pi
            a0, a1 = int(max(0, (y0 - r * 0.6) * hgt)), int(min(hgt, (y0 + r * 0.6) * hgt)) + 1
            d = np.arccos(np.clip(P[a0:a1] @ c, -1, 1)) / r
            bowl = np.where(d < 1, (d ** 2 - 1) * 0.30, 0) + 0.09 * np.exp(-((d - 1.03) / 0.16) ** 2)
            h[a0:a1] += (bowl * r).astype(np.float32)
    return (1.0 + h).astype(np.float32)


def rock(W, H, hmap, cam, light=(1, 0.4, 0.3), fov=30.0, roll=0.0, shape=(1.18, 0.86, 0.95), ambient=0.012, step=1, cx=None,
         cy=None, target=(0, 0, 0)):
    R, U, Fw = basis(cam, target, roll)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    return _rock(W, H, W / 2 if cx is None else cx, H / 2 if cy is None else cy, foc, np.array(cam, float), R, U, Fw,
                 norm(light), hmap, *shape, ambient, step)


if __name__ == "__main__":  # Selbsttest: python3 void/rt.py <ausgabe.jpg>
    import sys, os, time
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    T = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "tex")
    ld = lambda n, w=None: np.asarray((lambda im: im if w is None else im.resize((w, w // 2), Image.LANCZOS))(
        Image.open(os.path.join(T, n)).convert("RGB")))
    ims = []
    rg = np.asarray(Image.open(os.path.join(T, "8k_saturn_ring_alpha.png")).convert("RGBA"), np.float32).mean(0) / 255
    for f, a in [
        (planet, dict(tex=ld("8k_saturn.jpg"), cam=(0, 1.6, 7), light=(1, 0.35, 0.8), ring=rg, flat=0.098, fov=38)),
        (planet, dict(tex=ld("8k_saturn.jpg"), cam=(1.3, 0.22, 2.1), target=(0.2, 0.1, 0), light=(-1, 0.5, 0.4), ring=rg,
                      flat=0.098, fov=50)),
        (planet, dict(tex=ld("8k_earth_daymap.jpg"), night=ld("8k_earth_nightmap.jpg"), clouds=ld("8k_earth_clouds.jpg"),
                      cam=(0.3, 0.8, 1.9), target=(0, 0.55, 0), light=(1, 0.4, -0.2), atmo=1.0, spec=0.7, fov=42)),
        (rock, dict(hmap=rock_map(), cam=(0.4, 0.5, 4.2), fov=36)),
    ]:
        f(192, 108, **a)
        t0 = time.time()
        c, al = f(1920, 1080, **a)
        print(f.__name__, round(time.time() - t0, 2), "s")
        ims.append(np.hstack([(np.clip(c, 0, 1) ** 0.8 * 255).astype(np.uint8)])[::2, ::2])
    Image.fromarray(np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])])).save(sys.argv[1], quality=90)
