"""Endlose Bibliothek nach Borges: sechseckiger Schacht, unzählige Galerien, Lampen, die im Dunst verschwinden. Raytracer (numba).

bild(cam, ziel, t, fov, roll, ...) → lineares RGB-Bild (H,W,3). Schachtachse = y, Innenradius (Apothem) A, Galerien A..A+D, Stockwerkshöhe HH.
buch = (Seite 0..5, Stockwerk, Regalbrett 0..5, Buchnummer): dieses eine Buch leuchtet. ort(buch) gibt seinen Punkt im Raum."""
import math
import numpy as np
import numba as nb

A, D, HH = 5.2, 1.5, 3.4
SLAB, BR, NB = 0.34, 0.062, 6        # Bodenplatte, Buchbreite, Bretter
BH = (HH - SLAB) / NB
TA = math.tan(math.pi / 6)
NX = np.array([math.sin(math.pi / 3 * i) for i in range(6)])
NZ = np.array([math.cos(math.pi / 3 * i) for i in range(6)])


@nb.njit(fastmath=True, inline="always")
def h(a, b, c, d):
    x = (a * 374761393 + b * 668265263 + c * 2147483647 + d * 1274126177) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1103515245) & 0xFFFFFFFF
    x = ((x ^ (x >> 15)) * 2654435761) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFFFF) / 16777215.0


@nb.njit(fastmath=True)
def strahl(ox, oy, oz, dx, dy, dz, pix, t, NX, NZ, bs, bk, bb, bi, bl, lampe, nebel, fm, fs, fk, fp0, fu, fh):
    """→ r, g, b"""
    # 1) Austritt aus dem Schacht
    best, side = 1e9, -1
    drin = True
    for i in range(6):
        pn = ox * NX[i] + oz * NZ[i]
        if pn > A:
            drin = False
        dn = dx * NX[i] + dz * NZ[i]
        if dn > 1e-7:
            q = (A - pn) / dn
            if 0 <= q < best:
                best, side = q, i
    r = g = b = 0.0
    if drin:
        T = best
        if T > 400:
            return 0.0, 0.0, 0.0
        px, py, pz = ox + dx * T, oy + dy * T, oz + dz * T
        k = int(math.floor(py / HH))
        yl = py - k * HH
        u = px * NZ[side] - pz * NX[side]
        hw = A * TA
        fp = T * pix
        # Vorderkante: Bodenplatte, Geländer, Eckpfeiler
        treffer = False
        if yl < SLAB:
            m = 0.55 + 0.45 * math.sin(min(1.0, yl / SLAB) * math.pi)
            treffer = True
            v = 0.15 * m
        elif abs(u) > hw - 0.20:
            q = (abs(u) - (hw - 0.20)) / 0.20
            v = 0.16 * (0.35 + 0.65 * math.sin(q * 1.57))
            treffer = True
        else:
            g_ = yl - SLAB
            if g_ < 1.02:
                if g_ > 0.94 or g_ < 0.05:
                    v = 0.26
                    treffer = True
                else:
                    s = u / 0.19
                    f = abs(s - math.floor(s) - 0.5)
                    w = 0.085
                    if f < w:
                        if fp < 0.05 or h(int(math.floor(s)), k, side, int(yl * 977)) < 0.6:
                            v = 0.20 * (1 - f / w * 0.5)
                            treffer = True
        if treffer:
            # Licht der Lampe in derselben Galerie von hinten/oben, etwas Schachtlicht
            L = 0.5 + 0.5 * h(side, k, 7, 3)
            an = 0.0 if h(side, k, 5, 1) < 0.16 else 1.0
            d2 = u * u + (yl - 2.75) ** 2 + 0.55
            l = 0.10 + 1.5 * L * an / d2 * lampe
            fog = math.exp(-T / nebel)
            return v * l * 1.05 * fog, v * l * 0.90 * fog, v * l * 0.66 * fog
        sx, sy, sz, T0 = px, py, pz, T
    else:
        sx, sy, sz, T0 = ox, oy, oz, 0.0
        k = int(math.floor(oy / HH))
    # 2) in der Galerie weiter bis Rückwand / Boden / Decke
    best2, s2 = 1e9, -1
    for i in range(6):
        dn = dx * NX[i] + dz * NZ[i]
        if dn > 1e-7:
            q = (A + D - (sx * NX[i] + sz * NZ[i])) / dn
            if -1e-6 <= q < best2:
                best2, s2 = q, i
    yb, yt = k * HH + SLAB, (k + 1) * HH
    mat = 0
    if dy < -1e-9:
        q = (yb - sy) / dy
        if q < best2:
            best2, mat = q, 1
    elif dy > 1e-9:
        q = (yt - sy) / dy
        if q < best2:
            best2, mat = q, 2
    if fk == k and fs >= 0:
        dn = dx * NX[fs] + dz * NZ[fs]
        if abs(dn) > 1e-7:
            q = (fp0 - (sx * NX[fs] + sz * NZ[fs])) / dn
            if 0 <= q < best2:
                X_, Y_, Z_ = sx + dx * q, sy + dy * q, sz + dz * q
                a = ((X_ * NZ[fs] - Z_ * NX[fs]) - fu) / fh * fm.shape[0] + fm.shape[1] / 2
                b_ = (1 - (Y_ - yb) / fh) * fm.shape[0]
                if 1 <= a < fm.shape[1] - 2 and 1 <= b_ < fm.shape[0] - 1:
                    if fm[int(b_), int(a)] > 0.5:
                        ra = 1.0 if (fm[int(b_), max(0, int(a) - 7)] < 0.5 or fm[max(0, int(b_) - 7), int(a)] < 0.5) else 0.0
                        return 0.004 + 0.10 * ra * lampe, 0.004 + 0.075 * ra * lampe, 0.004 + 0.045 * ra * lampe
    T = T0 + best2
    px, py, pz = sx + dx * best2, sy + dy * best2, sz + dz * best2
    yl = py - k * HH
    si = s2 if side < 0 or mat == 0 else side
    fp = T * pix
    u = px * NZ[si] - pz * NX[si]
    pn = px * NX[si] + pz * NZ[si]
    Ls = 0.5 + 0.5 * h(si, k, 7, 3)
    an = 0.0 if h(si, k, 5, 1) < 0.16 else 1.0
    fl = 1.0 + 0.06 * math.sin(t * (5 + 4 * h(si, k, 1, 1)) + 6.28 * h(si, k, 2, 2)) * math.sin(t * 2.3 + k)
    # Lampe hängt vorn unter der Decke
    ly, ln = 2.72, A + 0.30
    ddx, ddy, ddn = u, yl - ly, pn - ln
    d2 = ddx * ddx + ddy * ddy + ddn * ddn + 0.10
    cr = cg = cb = 0.0
    glut = 0.0
    if mat == 0:
        cosw = max(0.05, abs(ddn) / math.sqrt(d2))
        yy = yl - SLAB
        row = int(yy / BH)
        fy = yy - row * BH
        post = u / 1.15 - math.floor(u / 1.15)
        if fy < 0.035 or post < 0.035:
            cr, cg, cb = 0.13, 0.075, 0.040
        else:
            q = u / BR
            j = int(math.floor(q))
            f = q - j
            j0 = 0.42 * (h(j, row, k * 13 + si, 11) - 0.5)
            j1 = 0.42 * (h(j + 1, row, k * 13 + si, 11) - 0.5)
            if f < j0:
                j -= 1
                f = f + 1
                j1 = j0
                j0 = 0.42 * (h(j, row, k * 13 + si, 11) - 0.5)
            elif f > 1 + j1:
                j += 1
                f = f - 1
                j0 = j1
                j1 = 0.42 * (h(j + 1, row, k * 13 + si, 11) - 0.5)
            w = (f - j0) / (1 + j1 - j0)
            hh = (0.62 + 0.30 * h(j, row, k * 13 + si, 5)) * BH
            leer = h(j // 9, row, k * 13 + si, 23) < 0.05
            det = max(0.0, min(1.0, 1.35 - fp / 0.030))          # Einzelheiten nur, wo der Bildpunkt klein genug ist
            c0 = h(j, row, k * 13 + si, 1)
            c1 = 0.55 + 0.75 * h(j, row, k * 13 + si, 2)
            if c0 < 0.45:
                br, bg, bb_ = 0.30, 0.155, 0.080
            elif c0 < 0.65:
                br, bg, bb_ = 0.26, 0.055, 0.045
            elif c0 < 0.80:
                br, bg, bb_ = 0.075, 0.13, 0.085
            elif c0 < 0.92:
                br, bg, bb_ = 0.42, 0.33, 0.21
            else:
                br, bg, bb_ = 0.08, 0.10, 0.16
            sh = math.sqrt(max(0.0, 1 - (2 * w - 1) ** 2))
            sh = 0.25 + 0.75 * sh
            gold = 0.0
            hy = (fy - 0.035) / (hh - 0.035)
            if (0.14 < hy < 0.17 or 0.80 < hy < 0.83 or 0.86 < hy < 0.875) and h(j, row, k * 13 + si, 9) < 0.7:
                gold = 0.55
            if 0.36 < hy < 0.62 and 0.25 < w < 0.75 and h(j, row, k * 13 + si, 8) < 0.45:
                gold = 0.30 * (0.4 + 0.6 * h(int(hy * 60), int(w * 5), j, 4))
            if fy > hh or leer:
                br = bg = bb_ = 0.012
                sh = 1.0
                gold = 0.0
            m_r, m_g, m_b = 0.20, 0.115, 0.066                   # Mittelwert aus der Ferne
            if fy > 0.80 * BH:
                m_r, m_g, m_b = 0.055, 0.032, 0.020
            cr = (br * c1 * sh + gold * 0.55) * det + m_r * (1 - det)
            cg = (bg * c1 * sh + gold * 0.40) * det + m_g * (1 - det)
            cb = (bb_ * c1 * sh + gold * 0.17) * det + m_b * (1 - det)
            if si == bs and k == bk and row == bb and fy < BH:
                e = abs((u - (bi + 0.5) * BR) / BR)
                if e < 0.62 and fy < 0.86 * BH:
                    glut = bl * (1.15 - 0.55 * e)
                else:                                               # Schein auf die Nachbarn
                    glut = bl * 0.55 * math.exp(-e * 0.55)
            elif si == bs and k == bk:
                e = math.hypot(u - (bi + 0.5) * BR, yl - SLAB - (bb + 0.4) * BH)
                glut = bl * 0.10 * math.exp(-e * 2.2)
    elif mat == 1:
        cosw = max(0.05, abs(ddy) / math.sqrt(d2))
        q = 0.75 + 0.25 * h(int(math.floor(u / 0.22)), int(math.floor(pn / 1.1)), k, 3)
        cr, cg, cb = 0.17 * q, 0.105 * q, 0.062 * q
    else:
        cosw = max(0.10, abs(ddy) / math.sqrt(d2))
        cr, cg, cb = 0.07, 0.055, 0.042
    l = (0.035 + 1.75 * Ls * an * fl * cosw / d2) * lampe
    r, g, b = cr * l * 1.10 + glut * 1.0, cg * l * 0.86 + glut * 0.74, cb * l * 0.58 + glut * 0.40
    # Lampe selbst (Kugel)
    lx, lz = NX[si] * ln, NZ[si] * ln
    for kk in range(k - 0, k + 1):
        cx, cy, cz = lx - ox, kk * HH + ly - oy, lz - oz
        tb = cx * dx + cy * dy + cz * dz
        if 0 < tb < T + 0.2:
            e2 = cx * cx + cy * cy + cz * cz - tb * tb
            R = 0.085
            if an > 0:
                r += Ls * fl * lampe * (2.2 * math.exp(-e2 / (R * R) * 1.2) + 0.020 / (e2 + 0.035))
                g += Ls * fl * lampe * (1.7 * math.exp(-e2 / (R * R) * 1.2) + 0.0135 / (e2 + 0.035))
                b += Ls * fl * lampe * (1.0 * math.exp(-e2 / (R * R) * 1.2) + 0.0070 / (e2 + 0.035))
    fog = math.exp(-T / nebel)
    return r * fog, g * fog, b * fog


@nb.njit(fastmath=True, parallel=False)
def _bild(W, H, cam, R, U, F, foc, cx, cy, t, NX, NZ, bs, bk, bb, bi, bl, lampe, nebel, dr, dg, db, ss, fm, fs, fk, fp0, fu, fh):
    out = np.zeros((H, W, 3), np.float32)
    pix = 1.0 / foc
    n = ss * ss
    for y in range(H):
        for x in range(W):
            a = b = c = 0.0
            for j in range(ss):
                for i in range(ss):
                    sx = (x + (i + 0.5) / ss - cx) / foc
                    sy = (cy - y - (j + 0.5) / ss) / foc
                    dx = F[0] + sx * R[0] + sy * U[0]
                    dy = F[1] + sx * R[1] + sy * U[1]
                    dz = F[2] + sx * R[2] + sy * U[2]
                    q = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
                    p = strahl(cam[0], cam[1], cam[2], dx * q, dy * q, dz * q, pix, t, NX, NZ, bs, bk, bb, bi, bl, lampe, nebel, fm, fs, fk, fp0, fu, fh)
                    a += min(p[0], 3.0)
                    b += min(p[1], 3.0)
                    c += min(p[2], 3.0)
            # Dunst: in der Schachtachse am hellsten
            out[y, x, 0] = a / n + dr
            out[y, x, 1] = b / n + dg
            out[y, x, 2] = c / n + db
    return out


def bild(cam, ziel, t=0.0, fov=60, roll=0.0, W=1920, H=1080, buch=None, glut=0.0, lampe=1.0, nebel=26.0, dunst=(0.004, 0.005, 0.006), ss=2, cx=None, cy=None, figur=None):
    """figur = (Maske, Seite, Stockwerk, Abstand vor der Rückwand, u, Größe in m)"""
    import rt
    R, U, F = rt.basis(cam, ziel, roll)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    b = buch or (-1, 0, 0, 0)
    return _bild(W, H, np.array(cam, float), np.array(R, float), np.array(U, float), np.array(F, float), foc, W / 2 if cx is None else cx, H / 2 if cy is None else cy,
                 float(t), NX, NZ, b[0], b[1], b[2], b[3], float(glut), float(lampe), float(nebel), *dunst, ss,
                 *((figur[0], figur[1], figur[2], A + D - figur[3], float(figur[4]), float(figur[5])) if figur else (np.zeros((2, 2), np.float32), -1, -999, 0.0, 0.0, 1.0)))


def ort(buch, vor=0.0):
    """Mitte des Buchrückens im Raum; vor = Abstand davor (m, zur Achse hin)"""
    s, k, b, i = buch
    u = (i + 0.5) * BR
    r = A + D - vor
    return np.array([NX[s] * r + NZ[s] * u, k * HH + SLAB + (b + 0.42) * BH, NZ[s] * r - NX[s] * u])
