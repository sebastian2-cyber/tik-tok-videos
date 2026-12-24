"""Wiederverwendbare Bausteine für VOID WIDE: Figur, Schallwellen, Tentakel, Schatten, Meeresschnee, drehende Stiche, Ziffern."""
import math, os
import numpy as np
import cv2
import wide as V
from wide import W, H, clamp, ease, lerp, fin

_c = {}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def merk(k, f):
    if k not in _c:
        _c[k] = f()
    return _c[k]


def laut(snd, ts, n=50):
    """Lautstärke der Aufnahme an Stelle ts (0..1)"""
    def mk():
        a = np.abs(V.decode(os.path.join(V.ROOT, "assets", "sound", snd)))
        m = V.SR // n
        e = np.convolve(a[:len(a) // m * m].reshape(-1, m).mean(1), np.ones(5) / 5, "same")
        return np.clip((e - np.median(e)) / (np.percentile(e, 99.5) - np.median(e)), 0, 1.2)
    e = merk(("laut", snd), mk)
    return float(np.interp(ts * n, np.arange(len(e)), e, left=0, right=0))


def _pol(x, y):
    def mk():
        r = np.hypot(xx - x, yy - y) + 1e-3
        return (xx - x) / r, (yy - y) / r, r
    return merk(("pol", x, y), mk)


def welle(img, t, x=960, y=540, amp=9.0, lam=150.0, v=170.0, r0=60.0, hell=0.40):
    """Dauerton: Schallwellen laufen als Verzerrung nach außen"""
    nx, ny, r = _pol(x, y)
    f = np.sin((r - v * t) * (2 * math.pi / lam)).astype(np.float32) * np.clip((r - r0) / 120, 0, 1) * np.exp(-r / 900)
    out = cv2.remap(img, xx + nx * f * amp, yy + ny * f * amp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out * (1 + hell * f)[..., None]


def stoss(img, dt, x=960, y=540, amp=26.0, v=1500.0, breit=150.0, hell=0.9):
    """einzelner Knall: ein Ring läuft nach außen (dt = Zeit seit dem Knall)"""
    if dt < 0 or dt > 1.6:
        return img
    nx, ny, r = _pol(x, y)
    g = math.exp(-dt * 1.9)
    f = np.exp(-((r - v * dt) / breit) ** 2) * g
    out = cv2.remap(img, xx - nx * f * amp, yy - ny * f * amp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out * (1 + hell * f)[..., None]


def ring(c, dt, x, y, v=900.0, n=4, ab=120.0, a=0.5, ry=1.0):
    for i in range(n):
        r = v * dt - i * ab
        if r > 4:
            c.circle(x, y, r, a * math.exp(-r / 900) * (1 - i / (n + 1)), 3 if i == 0 else 2, ry=r * ry)


JOINTS = dict(h=(0.0, -0.42), n=(0, -0.30), c=(0, -0.17), p=(0, 0.07), ls=(-0.10, -0.24), rs=(0.10, -0.24), le=(-0.20, -0.06), re=(0.21, -0.08),
              lh=(-0.27, 0.10), rh=(0.30, 0.05), lp=(-0.055, 0.09), rp=(0.055, 0.09), lk=(-0.085, 0.30), rk=(0.10, 0.27), lf=(-0.10, 0.52), rf=(0.10, 0.48))
STEHT = dict(JOINTS, le=(-0.135, -0.08), re=(0.135, -0.08), lh=(-0.15, 0.09), rh=(0.15, 0.09), lk=(-0.062, 0.29), rk=(0.065, 0.29), lf=(-0.07, 0.52), rf=(0.08, 0.52))


def koerper(s, a=0.0, pose=None, dehn=1.0):
    """Maske der Silhouette (Mitte = Bildmitte), 0..1"""
    J = pose or JOINTS
    ca, sa = math.cos(a), math.sin(a)
    R = int(s * 0.75 * max(1, dehn)) + 8
    lay = np.zeros((2 * R, 2 * R), np.uint8)
    q = {k: (R + (p[0] * ca - p[1] * dehn * sa) * s, R + (p[0] * sa + p[1] * dehn * ca) * s) for k, p in J.items()}

    def glied(a_, b_, w0, w1):
        (x0, y0), (x1, y1) = q[a_], q[b_]
        d = math.hypot(x1 - x0, y1 - y0) + 1e-6
        nx, ny = -(y1 - y0) / d, (x1 - x0) / d
        w0, w1 = w0 * s / 2, w1 * s / 2
        pts = np.array([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)])
        cv2.fillConvexPoly(lay, (pts * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
        for (px, py), w in ((q[a_], w0), (q[b_], w1)):
            cv2.circle(lay, (int(px * 16), int(py * 16)), int(w * 16), 255, -1, cv2.LINE_AA, 4)
    glied("c", "p", 0.22, 0.17)
    glied("ls", "rs", 0.11, 0.11)
    glied("n", "c", 0.10, 0.22)
    for a_, b_, w0, w1 in (("ls", "le", 0.095, 0.075), ("le", "lh", 0.075, 0.05), ("rs", "re", 0.095, 0.075), ("re", "rh", 0.075, 0.05),
                           ("lp", "lk", 0.13, 0.10), ("lk", "lf", 0.10, 0.07), ("rp", "rk", 0.13, 0.10), ("rk", "rf", 0.10, 0.07)):
        glied(a_, b_, w0, w1)
    hx, hy = q["h"]
    cv2.circle(lay, (int(hx * 16), int(hy * 16)), int(0.088 * s * 16), 255, -1, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(lay.astype(np.float32) / 255, (0, 0), max(0.8, s * 0.012)), R


def figur(c, x, y, s, a=0.0, hell=0.0, pose=None, farbe=(1.0, 0.86, 0.70), von=(1, 0.5), dehn=1.0):
    """schwarze Silhouette von hinten, Lichtkante nur auf der Seite `von`"""
    m, R = koerper(s, a, pose, dehn)
    d = max(1.0, s * 0.022)
    v = cv2.warpAffine(m, np.array([[1, 0, -d * von[0]], [0, 1, -d * von[1]]], np.float32), m.shape[::-1])
    rand = cv2.GaussianBlur(np.clip(m - v, 0, 1), (0, 0), max(0.7, s * 0.006))
    M = np.array([[1, 0, x - R], [0, 1, y - R]], np.float32)
    m = cv2.warpAffine(np.clip((m - 0.35) * 3, 0, 1), M, (W, H))[..., None]
    rand = cv2.warpAffine(rand, M, (W, H))[..., None]
    c.img = c.img * (1 - m) + np.array([0.012, 0.012, 0.013], np.float32) * m + rand * hell * np.array(farbe, np.float32)


def staub(c, x, y, s, k, t, n=4200, seed=5, pose=None, rgb=(1.0, 0.88, 0.72), v=0.8):
    """Figur aus Punkten; k = 0 ganz, 1 = vom Wind zerrissen"""
    def mk():
        m, R = koerper(400, 0, pose or STEHT)
        rng = np.random.default_rng(seed)
        py, px = np.nonzero(m > 0.6)
        i = rng.integers(0, len(px), n)
        return (px[i] - R + rng.random(n)) / 400, (py[i] - R + rng.random(n)) / 400, rng.random(n), rng.random(n) * 6.283, rng.random(n)
    px, py, q, ph, g = merk(("staub", n, seed, id(pose)), mk)
    o = np.clip((k * 1.7 - (0.55 * (px + 0.3) / 0.6 + 0.45 * q) * 0.7), 0, 1)          # rechts/zufällig zuerst
    e = o ** 1.6
    X = x + px * s + e * (260 + 900 * q) * s / 500 + np.sin(ph + t * 2.2 + e * 5) * e * 70 * s / 500
    Y = y + py * s - e * (80 + 420 * g) * s / 500 + np.cos(ph + t * 1.7 + e * 4) * e * 60 * s / 500
    a = v * (0.35 + 0.65 * g) * (1 - e) ** 0.8
    m = (a > 0.01) & (X > -5) & (X < W + 5) & (Y > -5) & (Y < H + 5)
    c.dots(X[m], Y[m], (0.8 + 1.3 * g[m] ** 3) * max(0.7, s / 520), a[m], rgb)


def tentakel(x, y, laenge, dicke, winkel, t, ph=0.0, wind=1.0, n=60, krumm=1.6):
    """Umriss eines Fangarms als Polygon (Wurzel x,y; winkel in rad, 0 = nach oben)"""
    s = np.linspace(0, 1, n)
    a = winkel + krumm * s ** 1.6 * math.sin(ph + t * 0.37) + 0.55 * wind * np.sin(s * 5.2 - t * 0.9 + ph) * s
    dx, dy = np.sin(a), -np.cos(a)
    X, Y = x + np.cumsum(dx) * laenge / n, y + np.cumsum(dy) * laenge / n
    w = dicke * (1 - s) ** 0.85 * 0.5 + 1.2
    return np.concatenate([np.stack([X - dy * w, Y + dx * w], 1), np.stack([X + dy * w, Y - dx * w], 1)[::-1]]), X, Y, w


def arme(c, liste, t, dunkel=0.96, weich=3.0, kante=0.0, rgb=(0.35, 0.62, 0.70), von=(0, -1)):
    """Tentakel als schwarze Schatten mit feiner Lichtkante; liste = [(x,y,laenge,dicke,winkel,phase)]"""
    lay = np.zeros((H, W), np.uint8)
    for x, y, l, d, w, ph in liste:
        P, X, Y, br = tentakel(x, y, l, d, w, t, ph)
        cv2.fillPoly(lay, [np.round(np.clip(P, -3000, 5000) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(lay.astype(np.float32) / 255, (0, 0), weich)
    c.img *= (1 - dunkel * m)[..., None]
    if kante:
        d = 5 + weich
        q = cv2.warpAffine(m, np.array([[1, 0, -d * von[0]], [0, 1, -d * von[1]]], np.float32), (W, H))
        c.img += cv2.GaussianBlur(np.clip(m - q, 0, 1), (0, 0), 1.5)[..., None] * kante * np.array(rgb, np.float32)


def schnee(c, t, n=420, seed=3, v=(6, 22), gain=0.6, gr=1.0, rgb=(0.72, 0.92, 1.0), tiefe=None):
    """Meeresschnee: Schwebteilchen in mehreren Ebenen; v = Drift px/s; tiefe = Lichtkarte (nur wo Licht ist)"""
    rng = np.random.default_rng(seed)
    z = 0.25 + 0.75 * rng.random(n) ** 2.2
    x = (rng.random(n) * (W + 160) + v[0] * t * z * 2.2 + 14 * np.sin(t * 0.8 + rng.random(n) * 6.28)) % (W + 160) - 80
    y = (rng.random(n) * (H + 160) + v[1] * t * z * 2.2) % (H + 160) - 80
    a = gain * (0.15 + 0.85 * rng.random(n) ** 3) * z
    if tiefe is not None:
        a = a * tiefe[np.clip(y.astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1)]
    c.dots(x, y, (0.7 + 2.6 * z ** 4) * gr, a, rgb)


# ------------------------------------------------------------------ Stiche
def polartex(name, cx, cy, sektor=None, na=8192, nr=1500):
    """Stich um (cx,cy) abgerollt: Zeilen = Radius 0..R, Spalten = Winkel. sektor = (Mitte°, halbe Breite°, ab Radius 0..1):
    dieser Bereich (Figuren, Boden) wird durch die Gegenseite ersetzt, damit er sich nicht mitdreht."""
    def mk():
        im = V.asset(name)
        g = im.astype(np.float32).mean(2)
        ih, iw = g.shape
        X0, Y0 = cx * iw, cy * ih
        R = min(X0, iw - X0, Y0, ih - Y0) * 0.985
        a = np.arange(na, dtype=np.float32) / na * 2 * np.pi
        r = (np.arange(nr, dtype=np.float32) / (nr - 1) * R)[:, None]
        g = cv2.GaussianBlur(g, (0, 0), 0.7)
        p = cv2.remap(g, X0 + r * np.cos(a), Y0 + r * np.sin(a), cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) / 255
        if sektor:
            m, hb, r0 = sektor
            d = np.abs((np.degrees(a) - m + 180) % 360 - 180)
            w = np.clip((hb - d) / 10, 0, 1)[None] * np.clip((np.linspace(0, 1, nr)[:, None] - r0) / 0.05, 0, 1)
            w = (w * w * (3 - 2 * w)).astype(np.float32)
            p = p * (1 - w) + np.roll(p, na // 2, 1) * w
        return np.concatenate([p, p[:, :8]], 1), R, ih, iw
    return merk(("polar", name, cx, cy, sektor), mk)


def ringstich(name, cx, cy, t, z=1.0, x=960, y=540, dreh=0.05, ringe=(0.0, 0.15, 0.27, 0.40, 0.55, 0.74, 1.0), fest=None, sektor=None, spin=None, innen=0.52):
    """alter Stich mit Ringen um (cx,cy) (0..1): jeder Ring dreht sich eigen, außerhalb geht er gespiegelt weiter → füllt 16:9.
    z = 1: Bildhöhe des Stichs = H. fest = ab welchem y (0..1) das Original steht (Figuren, nur Mitte). spin = Winkel je Ring (rad)"""
    p, R, ih, iw = polartex(name, cx, cy, sektor)
    nr, na = p.shape[0], p.shape[1] - 8
    s = z * H / ih
    nx, ny = (xx - x) / s, (yy - y) / s
    r = np.sqrt(nx * nx + ny * ny) / R
    k = (1 - innen)                                    # außen pendelt der Radius zwischen innen..1, die helle Mitte kommt nie wieder
    q = np.mod(r - 1, 2 * k)
    rr = np.where(r <= 1, r, np.where(q < k, 1 - q, 1 - 2 * k + q))
    a = np.arctan2(ny, nx) / (2 * np.pi) * na
    lv = int(np.clip(math.floor(math.log2(max(1.0, 1 / s))), 0, 3))
    if lv:
        p = merk(("polm", name, sektor, lv), lambda: cv2.GaussianBlur(p, (0, 0), 0.45 * 2 ** lv))
    rand = list(ringe) + [1 + k * (i + 1) for i in range(6)]
    gr = np.interp(r, rand, np.arange(len(rand))).astype(np.float32)          # laufende Ringnummer
    n0 = np.floor(gr - 0.5).astype(np.int32)
    f = gr - 0.5 - n0
    f = np.clip((f - 0.5) / 0.16 + 0.5, 0, 1)                                  # weiche Naht zwischen zwei Ringen
    w = np.array([(spin[min(i, len(spin) - 1)] if spin is not None else dreh * t * (1 if i % 2 == 0 else -0.8) * max(0.45, 1.5 - i / 7)) for i in range(len(rand) + 2)], np.float32)
    o = 0
    R_ = (rr * (nr - 1)).astype(np.float32)
    for i, g in ((np.clip(n0, 0, len(rand)), 1 - f), (np.clip(n0 + 1, 0, len(rand)), f)):
        A = np.mod(a + w[i] / (2 * np.pi) * na, na).astype(np.float32)
        o = o + cv2.remap(p, A, R_, cv2.INTER_LINEAR) * g
    if fest is not None:
        m = V.asset(name)
        M = np.array([[s, 0, x - s * cx * iw], [0, s, y - s * cy * ih]], np.float32)
        e = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32).mean(2) / 255
        Y = cy * ih + ny
        g = np.clip((Y - fest[0] * ih) / (0.05 * ih), 0, 1) * np.clip((fest[1] * iw - np.abs(nx + cx * iw - fest[2] * iw)) / (0.05 * iw), 0, 1)
        g2 = np.clip((Y - fest[3] * ih) / (0.08 * ih), 0, 1) * np.clip((0.47 * iw - np.abs(nx)) / (0.16 * iw), 0, 1)
        g = np.maximum(g, g2)
        g = g * g * (3 - 2 * g)
        o = o * (1 - g) + e * g
    return o.astype(np.float32)


# ------------------------------------------------------------------ Ziffern / Buchstaben
def glyph(ch, size, fname="Montserrat-300"):
    return merk(("gl", ch, size, fname), lambda: V.text_mask(ch, size, fname, 0.0))


def stempel(lay, a, x, y, v=1.0, s=1.0):
    """Zeichenmaske a mittig bei x,y mit Skalierung s auf eine Ebene addieren"""
    h, w = a.shape
    if s != 1.0:
        M = np.array([[s, 0, x - s * w / 2], [0, s, y - s * h / 2]], np.float32)
        x0, y0 = max(0, int(x - s * w / 2) - 1), max(0, int(y - s * h / 2) - 1)
        x1, y1 = min(lay.shape[1], int(x + s * w / 2) + 2), min(lay.shape[0], int(y + s * h / 2) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        M[0, 2] -= x0
        M[1, 2] -= y0
        lay[y0:y1, x0:x1] += cv2.warpAffine(a, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if s < 0.6 else cv2.INTER_LINEAR) * v
        return
    x0, y0 = int(round(x - w / 2)), int(round(y - h / 2))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(lay.shape[1], x0 + w), min(lay.shape[0], y0 + h)
    if X1 > X0 and Y1 > Y0:
        lay[Y0:Y1, X0:X1] += a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * v


def text_breit(text, size, fname="Montserrat-300"):
    """Breite von text[:0], text[:1] … in Bildpunkten (zum Tippen mit Cursor)"""
    f = V.font(fname, size)
    return merk(("tb", text, size, fname), lambda: [f.getlength(text[:i]) for i in range(len(text) + 1)])
