"""Schwarzes Loch mit echter Lichtkrümmung (Schwarzschild, r_s = 1): Lichtstrahlen werden pro Pixel durch die Raumzeit verfolgt.

Die teure Strahlverfolgung passiert einmal pro Kameraposition (karte → cache/loch/*.npy, von allen Prozessen geteilt gelesen);
pro Bild wird nur noch die rotierende Gasscheibe + der verzerrte Sternenhimmel eingefärbt.

    m = loch.karte("nah", r=9.0, hoehe=0.10, fov=60)
    img = loch.bild(m, t, sky=asset("8k_stars_milky_way"))      → float32 (h, w, 3), Schatten = 0
"""
import os, math
import numpy as np
import cv2
from numba import njit, prange

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R_IN, R_OUT = 2.6, 11.5


@njit(cache=True, fastmath=True, parallel=True)
def _trace(w, h, cam, R, U, F, foc, r_out, out, sky):
    for j in prange(h):
        for i in range(w):
            dx, dy = (i + 0.5 - w / 2) / foc, (h / 2 - j - 0.5) / foc
            v0 = F[0] + R[0] * dx + U[0] * dy
            v1 = F[1] + R[1] * dx + U[1] * dy
            v2 = F[2] + R[2] * dx + U[2] * dy
            n = math.sqrt(v0 * v0 + v1 * v1 + v2 * v2)
            v0, v1, v2 = v0 / n, v1 / n, v2 / n
            x, y, z = cam[0], cam[1], cam[2]
            c0, c1, c2 = y * v2 - z * v1, z * v0 - x * v2, x * v1 - y * v0
            h2 = c0 * c0 + c1 * c1 + c2 * c2
            k = 0
            sky[j, i, 0] = 9.0
            for _ in range(12000):
                r2 = x * x + y * y + z * z
                r = math.sqrt(r2)
                if r < 1.0:
                    break
                if r > 60.0 and x * v0 + y * v1 + z * v2 > 0:
                    s = math.sqrt(v0 * v0 + v1 * v1 + v2 * v2)
                    sky[j, i, 0] = math.atan2(v2, v0)
                    sky[j, i, 1] = math.asin(max(-1.0, min(1.0, v1 / s)))
                    break
                d = 0.010 * r if r < 6 else 0.018 * r           # feiner Schritt, sonst sieht man Rillen in der Scheibe
                if abs(y) < 0.6 and r < r_out * 1.1:
                    d = min(d, 0.03)
                a = -1.5 * h2 / (r2 * r2 * r)
                m0, m1, m2 = v0 + a * x * d / 2, v1 + a * y * d / 2, v2 + a * z * d / 2
                xm, ym, zm = x + v0 * d / 2, y + v1 * d / 2, z + v2 * d / 2
                rm = math.sqrt(xm * xm + ym * ym + zm * zm)
                b = -1.5 * h2 / (rm ** 5)
                xn, yn, zn = x + m0 * d, y + m1 * d, z + m2 * d
                v0, v1, v2 = v0 + b * xm * d, v1 + b * ym * d, v2 + b * zm * d
                if y * yn < 0 and k < 3:
                    f = y / (y - yn)
                    px, pz = x + (xn - x) * f, z + (zn - z) * f
                    rr = math.sqrt(px * px + pz * pz)
                    if 2.0 < rr < r_out * 1.05:
                        s = math.sqrt(v0 * v0 + v1 * v1 + v2 * v2)
                        out[j, i, k, 0] = rr
                        out[j, i, k, 1] = math.atan2(pz, px)
                        out[j, i, k, 2] = (-v0 * pz / rr + v2 * px / rr) / s     # Flugrichtung längs der Bahn (für den Doppler-Effekt)
                        out[j, i, k, 3] = abs(v1) / s
                        k += 1
                x, y, z = xn, yn, zn


STUFEN = 6


def _stufe(d):
    """wie viele Textur-Zeilen ein Pixel überdeckt (log2) → passende Weichzeichner-Stufe, sonst flimmert die Scheibe"""
    r = d[..., 0]
    l = np.where(r > 0, np.log(np.maximum(r, 1e-3)), np.nan)
    f = np.zeros_like(r)
    for ax in (0, 1):
        a = np.abs(np.diff(l, axis=ax))
        a = np.where(np.isfinite(a) & (a < 0.5), a, 0)
        pad = [(0, 0)] * 3
        pad[ax] = (0, 1)
        g = np.pad(a, pad)
        pad[ax] = (1, 0)
        f = np.maximum(f, np.maximum(g, np.pad(a, pad)))
    f *= 512 / math.log(R_OUT / R_IN)
    return np.clip(np.log2(np.maximum(f, 1e-3)) + 0.6, 0, STUFEN - 1.001).astype(np.float32)


def karte(name, r=14.0, hoehe=0.12, fov=50.0, roll=0.0, w=1600, h=900, ziel=(0, 0, 0)):
    """hoehe = Winkel über der Scheibe (rad)"""
    p = f"{ROOT}/cache/loch/f_{name}_{r}_{hoehe}_{fov}_{roll}_{w}_{ziel[0]}_{ziel[1]}"
    if not all(os.path.exists(f"{p}_{a}.npy") for a in "dsl"):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cam = np.array([0.0, r * math.sin(hoehe), r * math.cos(hoehe)])
        F = np.array(ziel, float) - cam
        F /= np.linalg.norm(F)
        R = np.cross(F, [0, 1, 0]); R /= np.linalg.norm(R)
        U = np.cross(R, F)
        R, U = R * math.cos(roll) + U * math.sin(roll), U * math.cos(roll) - R * math.sin(roll)
        out, sky = np.zeros((h, w, 3, 4), np.float32), np.zeros((h, w, 2), np.float32)
        _trace(w, h, cam, R, U, F, w / 2 / math.tan(math.radians(fov) / 2), R_OUT, out, sky)
        t = f"{p}.{os.getpid()}"
        np.save(t + "_d.npy", out); np.save(t + "_t.npy", sky)
        np.save(t + "_l.npy", _stufe(out))
        for a in "dl":
            os.replace(f"{t}_{a}.npy", f"{p}_{a}.npy")
        os.replace(t + "_t.npy", p + "_s.npy")
    return tuple(np.load(f"{p}_{a}.npy", mmap_mode="r") for a in "dsl")


_g = None


def _gas():
    """Gas-Textur (log r × Winkel), lange Schlieren längs der Bahn, nahtlos im Winkel"""
    global _g
    if _g is None:
        p = f"{ROOT}/cache/loch/gas6.npy"
        if os.path.exists(p):
            _g = np.load(p)
            return _g
        rng = np.random.default_rng(5)
        s = np.zeros((512, 2048), np.float32)
        for (a, b), g in (((9, 5), 1.0), ((22, 9), 0.9), ((60, 14), 0.8), ((150, 26), 0.55), ((320, 60), 0.35)):
            z = rng.normal(0, 1, (a, b)).astype(np.float32)
            z = np.concatenate([z[:, -3:], z, z[:, :3]], 1)
            q = cv2.resize(z, (int(2048 * (b + 6) / b), 512), interpolation=cv2.INTER_CUBIC)
            o = int(2048 * 3 / b)
            s += g * q[:, o:o + 2048]
        s = (s - s.mean()) / s.std()
        s = np.clip(0.5 + 0.24 * s, 0, 1.3).astype(np.float32)
        _g = np.stack([s] + [cv2.GaussianBlur(s, (0, 0), sigmaX=0.6 * 2 ** k, sigmaY=0.55 * 2 ** k) for k in range(1, STUFEN)])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        np.save(p, _g)
    return _g


@njit(cache=True, fastmath=True)
def _shade(d, s, lv, gas, sky, t, tempo, r_in, r_out, dop, heiss, sg, img):
    h, w = d.shape[0], d.shape[1]
    gh, gw = gas.shape[1], gas.shape[2]
    sh, sw = sky.shape[0], sky.shape[1]
    l0, l1 = math.log(r_in), math.log(r_out)
    for j in range(h):
        for i in range(w):
            T = 1.0
            a = b = c = 0.0
            for k in range(3):
                r = d[j, i, k, 0]
                if r == 0.0:
                    break
                if r <= r_in or r >= r_out:
                    continue
                om = tempo * (3.0 / r) ** 1.5
                ph = d[j, i, k, 1] - om * t
                u = (ph / 6.283185307) % 1.0 * gw
                v = (math.log(r) - l0) / (l1 - l0) * (gh - 1)
                u0, v0 = int(u) % gw, int(v)
                u1, v1 = (u0 + 1) % gw, min(gh - 1, v0 + 1)
                fu, fv = u - int(u), v - v0
                lz = lv[j, i, k]
                z0 = int(lz)
                fz = lz - z0
                n = 0.0
                for z, wz in ((z0, 1 - fz), (z0 + 1, fz)):
                    n += wz * ((gas[z, v0, u0] * (1 - fu) + gas[z, v0, u1] * fu) * (1 - fv) + (gas[z, v1, u0] * (1 - fu) + gas[z, v1, u1] * fu) * fv)
                q = (r - r_in) / (r_out - r_in)
                kante = min(1.0, q / 0.035) * max(0.0, 1 - q) ** 1.5
                dichte = kante * (0.10 + 1.25 * n * n)
                be = math.sqrt(0.5 / (r - 1.0))
                g = math.sqrt(max(0.05, 1 - 1.5 / r)) / (1 + be * d[j, i, k, 2] * 0.85)
                e = (r_in / r) ** 1.7 * g ** dop * heiss * dichte * 2.3
                o = min(1.0, dichte * 1.5 / max(0.25, d[j, i, k, 3] * 2 + 0.2))
                w1 = min(1.0, e * 0.55 + 0.25 * (r_in / r))     # heiß = weißer
                a += T * e * (1.0)
                b += T * e * (0.56 + 0.36 * w1)
                c += T * e * (0.26 + 0.62 * w1 * w1)
                T *= 1 - o * 0.92
            if s[j, i, 0] < 8.0 and T > 0.01 and sg > 0:
                x = int((s[j, i, 0] / 6.283185307 + 0.5) % 1.0 * sw) % sw
                y = min(sh - 1, max(0, int((0.5 - s[j, i, 1] / 3.14159265) * sh)))
                a += T * sg * (sky[y, x, 0] / 255.0) ** 1.6
                b += T * sg * (sky[y, x, 1] / 255.0) ** 1.6
                c += T * sg * (sky[y, x, 2] / 255.0) ** 1.6
            img[j, i, 0], img[j, i, 1], img[j, i, 2] = a, b, c


_leer = np.zeros((2, 2, 3), np.uint8)


def bild(m, t, sky=None, tempo=0.9, dop=2.6, heiss=1.0, sterne=0.8, r_in=R_IN, r_out=R_OUT):
    d, s, lv = m
    img = np.zeros(d.shape[:2] + (3,), np.float32)
    _shade(d, s, lv, _gas(), _leer if sky is None else sky, t, tempo, r_in, r_out, dop, heiss, 0.0 if sky is None else sterne, img)
    return img


def schatten(m):
    """1 = Strahl endet im Loch (auch wenn vorher Gas davor liegt)"""
    return (m[1][..., 0] > 8).astype(np.float32)
