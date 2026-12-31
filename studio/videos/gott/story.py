"""Gibt es Gott? Eine Zahl mit über 120 Nullen – Feinabstimmung, fair erzählt: Schöpfer, Multiversum, niemand weiß es.

Fakten: ≈26 dimensionslose Konstanten (J. Baez); kosmologische Konstante in Planck-Einheiten 2,9·10^-122 = 0, + 121 Nullen + 29;
schon einige Zehnerpotenzen mehr und es bilden sich keine Galaxien (Weinberg 1987); negativ → Rückfall in sich;
Atome im sichtbaren All ≈10^80; Hoyle 1981: "a superintellect has monkeyed with physics". Stiche: Gustave Doré, 1868."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
import extras as X
from wide import W, H, fin, ease, lerp, clamp, asset, cv2

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.11
MAX_PAUSE = 0.52
FADE_OUT = 0.6
LOWER = ("es dann schau dir diese eine an unser läuft mit rund festen wie stark die zieht schwer ein ist und niemand weiß warum sie genau so "
         "eingestellt sind einer davon steuert das ganze auseinandertreibt dreh ihn bisschen zu hoch alles reißt auseinander keine kein ins "
         "stürzt in sich zusammen muss passen dann über erst kommt andere zum der aller im sichtbaren hat nur paar weniger gäbe dich nicht "
         "war lange schrieb er sieht aus als hätte eine herumgespielt sagen gibt unzählige fast tot wir leben eben dem einen passt beweisen "
         "kann bis heute also entweder jemand am gedreht oder du bist größte aller was glaubst")

SEK = (90, 46, 0.60)
MITTE = (0.489, 0.436)
FEST = (0.672, 0.085, 0.497, 0.80)
WARM = np.array([1.06, 0.96, 0.82], np.float32)


def himmel(c, t, z, x=960, y=500, gain=1.0, fest=None, dreh=0.05, spin=None, licht=0.6):
    """Dorés Himmelsrose, jeder Ring aus Engeln dreht sich"""
    g = X.ringstich("empyreum", *MITTE, t, z=z, x=x, y=y, dreh=dreh, sektor=SEK, spin=spin, fest=fest)
    g = np.clip((g - 0.10) / 0.90, 0, 1) ** 1.5
    if fest is not None:                              # Gegenlicht hinter den beiden Menschen
        fy = y + (0.745 - MITTE[1]) * z * H
        g = g * (1 + 1.5 * np.exp(-((X.xx - 975) / (340 * z)) ** 2 - ((X.yy - fy) / (170 * z)) ** 2))
    c.img += (g * gain)[..., None] * WARM
    c.glow(x, y, 190 * z, (1.0, 0.86, 0.62), licht, 1)


# ---------------------------------------------------------------- Regler
NAMEN = ["Up-Quark", "Down-Quark", "Strange", "Charm", "Bottom",
         "Myon", "Elektron", "Tau", "Schwerkraft", "Top",
         "Neutrino 1", "Neutrino 2", "Dunkle Energie", "Neutrino 3", "W-Boson",
         "Z-Boson", "Higgs", "Licht", "Kernkraft", "Mischung 1",
         "Mischung 2", "Mischung 3", "Mischung 4", "Mischung 5", "Mischung 6"]
rng0 = np.random.default_rng(12)
WERT = rng0.uniform(-115, 115, 25)
WERT[12] = -18.0


def knopf(n):
    """gebürsteter Metallknopf ohne Zeiger, n x n"""
    def mk():
        q = (np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5) / (n / 2)
        y, x = q
        r, a = np.hypot(x, y), np.arctan2(y, x)
        rg = np.random.default_rng(4)
        rip = np.interp(a, np.linspace(-np.pi, np.pi, 900), cv2.GaussianBlur(rg.normal(0, 1, (1, 900)).astype(np.float32), (0, 0), 1.2)[0])
        aa = 2.5 / n
        s = lambda e, w=aa: np.clip((e - r) / (2 * w) + 0.5, 0, 1)
        teller = 0.10 + 0.075 * np.cos(2 * a + 1.1) ** 2 + 0.045 * np.cos(a + 2.2) + 0.020 * rip
        kappe = 0.12 + 0.13 * np.clip(-(x * 0.5 + y * 0.85), 0, 1) + 0.05 * np.cos(2 * a + 1.1) ** 2 + 0.012 * rip
        im = teller * s(0.60) * (1 - s(0.47)) + kappe * s(0.465)
        im += 0.42 * np.exp(-((r - 0.605) / 0.007) ** 2) * (0.25 + 0.75 * np.clip(-(x * 0.4 + y * 0.9) / (r + 1e-3), 0, 1))
        im += 0.30 * np.exp(-((r - 0.465) / 0.008) ** 2) * (0.2 + 0.8 * np.clip(-(x * 0.4 + y * 0.9) / (r + 1e-3), 0, 1))
        rif = (np.cos(a * 72) > 0.2) * s(0.60) * (1 - s(0.555))
        im *= 1 - 0.55 * rif
        im = im * s(0.61) + 0.02 * np.exp(-np.clip(r - 0.61, 0, 1) * 14) * (r > 0.6)
        g = np.degrees(np.arctan2(x, -y))                      # 0 = oben, im Uhrzeigersinn
        for i in range(61):
            w = -135 + 270 * i / 60
            d = np.abs(g - w) * np.pi / 180 * r * n / 2
            lang = i % 5 == 0
            im += (0.55 if lang else 0.26) * np.clip(1.5 * n / 700 + 0.5 - d, 0, 1) * np.clip((r - (0.70 if lang else 0.735)) / aa / 2, 0, 1) * s(0.79)
        return im.astype(np.float32)
    return X.merk(("knopf", n), mk)


def regler(n, w, an=1.0, rgb=(1.0, 0.78, 0.45), rot=0.0):
    """Knopf mit leuchtendem Zeiger auf w Grad; an = Leuchten; rot = Warnbereich"""
    im = knopf(n)[..., None] * np.array([0.95, 1.0, 1.05], np.float32) * (0.35 + 0.65 * an)
    c = n / 2
    a = math.radians(w)
    lay = np.zeros((n, n), np.uint8)
    p = lambda r: (int((c + math.sin(a) * r * c) * 16), int((c - math.cos(a) * r * c) * 16))
    cv2.line(lay, p(0.18), p(0.44), 255, max(2, int(n * 0.016)), cv2.LINE_AA, 4)
    cv2.line(lay, p(0.63), p(0.68), 255, max(2, int(n * 0.012)), cv2.LINE_AA, 4)
    bog = np.zeros((n, n), np.uint8)
    pts = [(c + math.sin(math.radians(q)) * 0.84 * c, c - math.cos(math.radians(q)) * 0.84 * c) for q in np.linspace(-135, w, max(2, int((w + 135) / 3) + 2))]
    cv2.polylines(bog, [np.round(np.array(pts) * 16).astype(np.int32).reshape(-1, 1, 2)], False, 255, max(1, int(n * 0.008)), cv2.LINE_AA, 4)
    l = lay.astype(np.float32) / 255 + 0.75 * bog.astype(np.float32) / 255
    sm = cv2.resize(l, (max(2, n // 6), max(2, n // 6)), interpolation=cv2.INTER_AREA)
    l = l + 1.5 * cv2.resize(cv2.GaussianBlur(sm, (0, 0), max(1.0, n / 6 * 0.03)), (n, n))
    col = np.array(rgb, np.float32) * (1 - rot) + np.array([1.0, 0.16, 0.08], np.float32) * rot
    return im + l[..., None] * col * an


KN = 320


def pult(hell):
    """Schaltpult mit 25 Knöpfen; hell = Leuchten je Knopf"""
    P = np.zeros((KN * 5, KN * 5, 3), np.float32)
    for i in range(25):
        y, x = divmod(i, 5)
        k = regler(KN - 20, WERT[i], float(hell[i]))
        P[y * KN + 2:y * KN + 2 + KN - 20, x * KN + 10:x * KN + KN - 10] += k
        a, _, _ = V.text_mask(NAMEN[i], 32, "RobotoCondensed-400", 0.04)
        X.stempel(P[..., 0], a, x * KN + KN / 2, y * KN + KN - 26, 0.85 * (0.12 + 0.88 * hell[i]))
        X.stempel(P[..., 1], a, x * KN + KN / 2, y * KN + KN - 26, 0.80 * (0.12 + 0.88 * hell[i]))
        X.stempel(P[..., 2], a, x * KN + KN / 2, y * KN + KN - 26, 0.70 * (0.12 + 0.88 * hell[i]))
    return P


def flaeche(c, P, cam, ziel, fov=38, roll=0.0, gain=1.0):
    """Textur P liegt als Tafel [-1,1]² in der Ebene z=0"""
    E = np.array([(-1, 1, 0), (1, 1, 0), (1, -1, 0), (-1, -1, 0)], float)
    x, y, z = V.proj(E, cam, ziel, fov, roll)
    h, w = P.shape[:2]
    M = cv2.getPerspectiveTransform(np.array([(0, 0), (w, 0), (w, h), (0, h)], np.float32), np.stack([x, y], 1).astype(np.float32))
    c.img += np.maximum(cv2.warpPerspective(P, M, (W, H), flags=cv2.INTER_LINEAR), 0) * gain


def kn(i):
    y, x = divmod(i, 5)
    return np.array([-1 + (x + 0.5) * 0.4, 1 - (y + 0.47) * 0.4, 0.0])


# ---------------------------------------------------------------- Galaxien
def galaxien(n=260, seed=6):
    def mk():
        r = np.random.default_rng(seed)
        p = r.normal(0, 1, (n, 3))
        p = p / np.linalg.norm(p, axis=1, keepdims=True) * (0.25 + 1.0 * r.random((n, 1)) ** 0.6) * 5.2
        S = []
        for i in range(8):
            m = 128
            y, x = (np.mgrid[0:m, 0:m].astype(np.float32) - m / 2 + 0.5) / (m / 2)
            q = (0.35, 0.6, 0.9, 1.0)[i % 4]
            x_, y_ = x, y / q
            ra, a = np.hypot(x_, y_), np.arctan2(y_, x_)
            arm = 0.5 + 0.5 * np.cos(2 * (a - (2.4 + 0.2 * i) * np.log(ra + 0.08)) * (1 if i % 2 else -1))
            g = np.exp(-(ra / 0.13) ** 2) * 1.3 + (0.25 + arm ** 2) * np.exp(-ra * 3.2) * np.clip((1 - ra) * 4, 0, 1)
            S.append(g.astype(np.float32))
        return p, S, r.random(n) * 360, r.integers(0, 8, n), r.random(n), r.random((n, 3))
    return X.merk(("gal", n, seed), mk)


def feld(c, skal, t, gain=1.0, groesse=1.0, aus=0.0, drall=0.03, spur=0.0, fov=55, weg=7.0):
    """Galaxien im Raum, skal = Skalenfaktor (Ausdehnung); aus = 0..1 erlöschen nacheinander; spur = Streifen nach außen (px)"""
    p, S, w, k, q, f = galaxien()
    a = drall * t
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    P = p @ R.T * skal
    x, y, z = V.proj(P, (0, 0.6, weg), (0, 0, 0), fov)
    lay = np.zeros((H, W, 3), np.float32)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    for i in np.argsort(-z):
        if z[i] < 0.25 or not (-300 < x[i] < W + 300 and -300 < y[i] < H + 300):
            continue
        an = 1 - clamp((aus * 1.25 - q[i]) / 0.12)
        if an <= 0:
            continue
        s = float(np.clip(foc * (0.10 + 0.14 * q[i]) / z[i] * groesse, 3, 260))
        v = gain * an * min(1.6, 5.5 / z[i]) * min(1, (z[i] - 0.25) / 0.8) * (0.4 + 0.6 * f[i, 0])
        col = np.array([1.0, 0.86, 0.70], np.float32) * f[i, 1] + np.array([0.75, 0.88, 1.0], np.float32) * (1 - f[i, 1])
        if spur > 4 and s < 70:
            dx, dy = x[i] - 960, y[i] - 540
            d = math.hypot(dx, dy) + 1
            L = spur * min(1.5, d / 420)
            c.poly([(x[i], y[i]), (x[i] + dx / d * L, y[i] + dy / d * L)], v * 0.35, max(1, int(s * 0.05)), rgb=tuple(col))
        M = cv2.getRotationMatrix2D((64, 64), float(w[i] + t * 5 * (1 if k[i] % 2 else -1)), s / 64)
        n = int(s) + 2
        M[0, 2] += n - 64 + x[i] - int(x[i])
        M[1, 2] += n - 64 + y[i] - int(y[i])
        g = cv2.warpAffine(S[k[i]], M, (2 * n, 2 * n), flags=cv2.INTER_AREA if s < 60 else cv2.INTER_LINEAR)
        X0, Y0 = int(x[i]) - n, int(y[i]) - n
        a0, b0, a1, b1 = max(0, X0), max(0, Y0), min(W, X0 + 2 * n), min(H, Y0 + 2 * n)
        if a1 > a0 and b1 > b0:
            lay[b0:b1, a0:a1] += g[b0 - Y0:b1 - Y0, a0 - X0:a1 - X0, None] * v * col
    c.img += lay


NULLEN = 121
KETTE = "0," + "0" * NULLEN + "29"


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Der Himmel dreht sich, die Zahl läuft durchs Bild"""
    himmel(c, t + 2, 1.30 + 0.30 * ease(u) + 0.05 * t, y=470)
    k = clamp((t - S.w("diese") + 0.1) / 1.0)
    if k > 0:
        c.img *= 1 - 0.55 * k * np.exp(-((X.yy - 800) / 90) ** 2)[..., None]
        n = int(k * 62)
        c.label("0," + "0" * n, 96, 800, 78, 0.95, "lm", "Montserrat-300", rgb=(1, 0.93, 0.80))


def s1(c, u, t, S):
    """Kamera gleitet über ein Pult mit 25 Reglern"""
    a, b = S.w("Schwerkraft"), S.w("Elektron")
    h = np.array([fin(t, 0.15 + 0.055 * ((i * 7) % 25), 0.45) for i in range(25)]) * (0.62 + 0.06 * np.sin(t * 9 + np.arange(25) * 2.1))
    d = fin(t, a - 0.3, 0.6)
    h *= 1 - 0.72 * d
    h[8] = max(h[8], fin(t, a - 0.1, 0.35) * (1.15 - 0.75 * fin(t, b - 0.1, 0.5)))
    h[6] = max(h[6], fin(t, b - 0.1, 0.35) * 1.15)
    P = pult(h)
    q0, q1 = ease(t / (a - 0.1)), ease((t - a + 0.5) / 1.0)
    q2 = ease((t - b + 0.55) / 1.0)
    z = kn(8) * (q1 - q2) + kn(6) * q2 + np.array([0, -0.15, 0]) * (1 - q1)
    cam0 = np.array([lerp(-0.55, 0.35, q0), -2.35 + 0.35 * q0, lerp(1.25, 1.55, q0)])
    cam1 = z + np.array([0.10, -0.62, 0.78 - 0.02 * t])
    flaeche(c, P, cam0 * (1 - q1) + cam1 * q1, z + np.array([0, lerp(0.05, -0.02, q1), 0]), 44, roll=lerp(-0.05, 0.03, u), gain=1.9)


def s2(c, u, t, S):
    """alles wird dunkel, ein Regler bleibt"""
    h = np.full(25, 0.40) * (1 - 0.9 * ease(t / 1.6))
    h[12] = 0.45 + 0.65 * fin(t, 0.5, 1.2) + 0.05 * math.sin(t * 8)
    k = ease(u * 0.98)
    ziel = kn(12) + np.array([0, -0.01, 0])
    cam = ziel + np.array([lerp(0.75, 0.10, k), lerp(-1.75, -0.62, k), lerp(1.9, 0.62, k)])
    flaeche(c, pult(h), cam, ziel, 42, roll=lerp(0.10, -0.03, k), gain=1.9)


def s3(c, u, t, S):
    """das All dehnt sich aus"""
    c.photo("webb_deep", 1.05 + 0.10 * u, 0.5, 0.5, 0.35, 0.5, gamma=1.2)
    feld(c, 0.62 + 0.25 * u + 0.95 * u ** 3, t, 1.25, 1.35)
    c.label("Dunkle Energie", 960, 800, 62, 0.85 * fin(t, S.w("Kraft") - 0.1, 0.5), track=0.18)


def s4(c, u, t, S):
    """Regler zu weit: Galaxien, Sonne, Du – alles zerreißt"""
    a, r, g, so, du = S.w("hoch"), S.w("reißt"), S.w("Galaxien"), S.w("Sonne"), S.w("Du")
    k0 = 1 - ease((t - r + 0.35) / 0.5)
    if k0 > 0:                                                         # Knopf groß
        w = -18 + 95 * ease((t - 0.25) / (r - 0.45)) + 1.5 * math.sin(t * 23) * fin(t, a, 0.3)
        K = regler(1000, w, 1.0, rot=clamp((w - 10) / 55))
        z = 1.0 + 0.35 * clamp(t / r)
        M = np.array([[z, 0, 960 - 500 * z], [0, z, 520 - 500 * z]], np.float32)
        c.img += cv2.warpAffine(K, M, (W, H), flags=cv2.INTER_LINEAR) * 1.5 * k0
    q = t - r + 0.3
    if q > 0:                                                          # Galaxien fliegen davon
        sk = 0.62 * math.exp(min(1.9, 0.62 * q))
        feld(c, sk, t, 1.7 * fin(q, 0, 0.4) * (1 - fin(t, so - 0.45, 0.4)), 1.5, aus=clamp((t - g + 0.05) / 1.1), spur=40 + 120 * clamp(q / 2))
    q = t - so + 0.35
    if q > 0 and t < du:                                               # Sonne wird zerfetzt
        e = V.C()
        e.over(rt.planet(W, H, asset("2k_sun"), (0, 0, 6.2), fov=30, light=(0, 0, 1), spin=t * 0.02, ambient=0.5, limb=0.75, ss=1, cx=960, cy=500), gain=1.15, sat=0.8)
        e.glow(960, 500, 300, (1.0, 0.62, 0.30), 0.5, 1)
        z = ease((q - 0.45) / 0.8)
        n1, n2 = V.noise2(W, H, 260, 5) - 0.5, V.noise2(W, H, 90, 9) - 0.5
        d = z * z * 1500
        f = 1 - 0.55 * z
        im = cv2.remap(e.img, (960 + (X.xx - 960) * f + n1 * d + n2 * d * 0.5).astype(np.float32), (500 + (X.yy - 500) * f + n2 * d * 0.6).astype(np.float32), cv2.INTER_LINEAR)
        c.img += im * fin(q, 0, 0.25) * (1 - z) ** 0.8 * np.clip(1.15 - 1.9 * z * (n2 + 0.5), 0, 1)[..., None]
    q = t - du + 0.40
    if q > 0:                                                          # du
        c.fog(960, 590, 600, (0.24, 0.23, 0.22), fin(q, 0, 0.3) * (1 - 0.8 * fin(q, 0.8, 0.9)), ry=560)
        k = clamp((q - 0.45) / 1.5)
        X.staub(c, 960, 590, 560, k, t, n=6500, v=1.0 * fin(q, 0, 0.25))


def s5(c, u, t, S):
    """alles stürzt zurück auf einen Punkt"""
    z = S.w("zusammen")
    k = clamp((t - 0.1) / (z + 0.30))
    sk = 1.25 * (1 - ease(k) ** 1.6) + 0.004
    an = 1 - fin(t, z + 0.15, 0.25)
    feld(c, sk, t * 1.5, 1.25 * an, 1.2 * (0.35 + 0.65 * min(1, sk)), spur=0, drall=0.03 + 0.5 * k ** 3)
    h = k ** 5
    c.glow(960, 545, 60 + 260 * h, (1.0, 0.86, 0.66), 1.3 * h * an, 1)
    c.glow(960, 545, 16, (1, 0.95, 0.85), 2.4 * h * an)
    q = t - z - 0.2
    if q > 0:
        c.line(960 - 900 * math.exp(-q * 7), 545, 960 + 900 * math.exp(-q * 7), 545, 1.2 * math.exp(-q * 6), 3, glow=1)
        c.dot(960, 545, 5, math.exp(-q * 2.2), (1, 0.9, 0.75), glow=0.8)


def zeichen(lay, ch, x, y, s, w, v):
    """Ziffer (Vorlage 400 px) mit Skalierung s, gedreht um w rad"""
    m, _, _ = X.glyph(ch, 400, "Montserrat-300")
    for lv in (2, 1):
        if s < 0.55 / lv / 1.0 and lv == 2 or s < 0.55 and lv == 1:
            f = 0.25 if lv == 2 else 0.5
            m = X.merk(("glk", ch, lv), lambda: cv2.resize(X.glyph(ch, 400, "Montserrat-300")[0], None, fx=f, fy=f, interpolation=cv2.INTER_AREA))
            s /= f
            break
    h, b = m.shape
    c_, s_ = math.cos(w) * s, math.sin(w) * s
    R = int(0.5 * math.hypot(h, b) * s) + 2
    x0, y0 = int(math.floor(x)) - R, int(math.floor(y)) - R
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + 2 * R), min(H, y0 + 2 * R)
    if a1 <= a0 or b1 <= b0:
        return
    M = np.array([[c_, -s_, x - a0 - c_ * b / 2 + s_ * h / 2], [s_, c_, y - b0 - s_ * b / 2 - c_ * h / 2]], np.float32)
    lay[b0:b1, a0:a1] += cv2.warpAffine(m, M, (a1 - a0, b1 - b0), flags=cv2.INTER_LINEAR) * v


def s6(c, u, t, S):
    """durch die Null hindurch, dann durch einen Tunnel aus 121 Nullen; ganz am Ende: 29"""
    a, dn, e = S.w("Null"), S.w("dann"), S.w("andere")
    T = e + 0.30 - dn
    dz, ro = 0.62, 1.55                               # Abstand der Ziffern in der Tiefe, Radius der Spirale
    ende = 2.6 + NULLEN * dz + 2.6                    # hier steht die 29
    q = clamp((t - dn + 0.10) / T)
    f = lambda q: 0.5 * q ** 2.2 + 0.5 * (1 - (1 - q) ** 2.6) * q ** 0.6
    ziel = ende - 2.55
    cz = lerp(-3.1, ziel, f(q)) + 0.10 * (t - a) * (q <= 0)
    v = (lerp(-3.1, ziel, f(min(1, q + 0.003))) - cz) / 0.003 / T if 0 < q < 1 else 0.0
    foc = 0.5 * H / math.tan(math.radians(62) / 2)
    an = fin(t, a - 0.45, 0.5)
    lay, gl = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    dreh = 0.10 * t + 1.1 * f(q)
    cy = 490
    for i in range(NULLEN - 1, -1, -1):
        z = 2.6 + i * dz - cz
        if z < 0.42 or z > 46:
            continue
        w = i * 2 * math.pi / 11 + dreh
        x, y = 960 + math.sin(w) * ro * foc / z, cy - math.cos(w) * ro * foc / z
        s = 0.92 * foc / z / 400 * 0.95
        if s * 400 < 3:
            continue
        vv = math.exp(-max(0, z - 3) / 11.0) * min(1.0, (z - 0.42) / 0.5) * an * fin(t, dn - 0.25, 0.5)
        zeichen(lay, "0", x, y, s, w, vv)
        if v > 9 and z < 7:                           # Zug nach außen
            z2 = z + v / 30 * 0.55
            c.poly([(x, y), (960 + math.sin(w) * ro * foc / z2, cy - math.cos(w) * ro * foc / z2)], 0.10 * vv, 3)
    z = 0.0 - cz                                       # die erste Null, wir fliegen durch ihr Loch
    if z > 0.12:
        s = 2.3 * foc / z / 400
        g = min(1.0, (z - 0.12) / 0.5) * an
        zeichen(lay, "0", 960, cy, s, 0, g)
        if z > 1.2:
            zeichen(lay, ",", 960 + 0.80 * foc / z * 1.35, cy, s, 0, g * fin(t, S.w("Komma") - 0.1, 0.3))
    z = ende - cz
    if z < 30:
        s = 1.25 * foc / z / 400
        for j, ch in enumerate("29"):
            zeichen(gl, ch, 960 + (j - 0.5) * 0.98 * foc / z, cy, s, 0, min(1, (30 - z) / 8))
    c.fog(960, cy, 700, (0.045, 0.05, 0.06), fin(t, 0, 0.8))
    frei = 1 - 0.94 * fin(t, dn, 0.4) * np.exp(-((X.xx - 960) / 330) ** 4 - ((X.yy - 880) / 95) ** 4)       # Platz für Zähler und Untertitel
    c.img += (lay * frei)[..., None] * np.array([0.92, 0.95, 1.0], np.float32)
    c.img += gl[..., None] * np.array([1.5, 1.05, 0.55], np.float32)
    if gl.max() > 0.05:
        c.img += cv2.resize(cv2.GaussianBlur(cv2.resize(gl, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H))[..., None] * np.array([1.0, 0.62, 0.25], np.float32) * 0.9
    n = int(clamp((cz - 2.6) / dz + 2.2, 0, NULLEN))
    if t > dn and n > 0:
        c.label(f"{n} Nullen", 960, 835, 66, 0.95, "mm", "Montserrat-300", rgb=(1, 0.86, 0.62))


def zeilen(c, text, y, n, an, pitch=41, size=62, rgb=(1, 1, 1), v=0.9, zeile=74):
    x0 = 960 - (min(len(text), n) - 1) * pitch / 2
    lay = np.zeros((H, W), np.float32)
    for i, ch in enumerate(text):
        a = clamp((an * len(text) - i) / 2.0)
        if a <= 0:
            break
        m, _, _ = X.glyph(ch, size, "RobotoCondensed-400")
        X.stempel(lay, m, x0 + (i % n) * pitch, y + (i // n) * zeile, v * a)
    c.img += lay[..., None] * np.array(rgb, np.float32)


def s7(c, u, t, S):
    """zum Vergleich: alle Atome im sichtbaren All"""
    a, b = S.w("Zahl") - 0.1, S.w("hat") - 0.2
    c.photo("webb_deep", 1.15 + 0.08 * u, 0.5, 0.45, 0.30, 0.4, gamma=1.3)
    c.dim(0.45)
    zeilen(c, "1" + "0" * 80, 250, 41, clamp((t - a) / 1.7), rgb=(0.85, 0.94, 1.0), v=1.1)
    c.label("alle Atome im sichtbaren Universum: 80 Nullen", 140, 165, 50, 0.95 * fin(t, a, 0.4), "lm", "RobotoCondensed-400", rgb=(0.85, 0.94, 1))
    zeilen(c, "0" * 122, 590, 41, clamp((t - b) / 1.3), rgb=(1.35, 0.98, 0.52), v=1.1)
    c.label("unsere Zahl: 121 Nullen", 140, 505, 50, 0.95 * fin(t, b, 0.4), "lm", "RobotoCondensed-400", rgb=(1, 0.80, 0.50))


def s8(c, u, t, S):
    """drei Nullen fallen heraus, dann geht das Licht aus"""
    w, d = S.w("weniger"), S.w("dich")
    weg = [w - 0.55, w - 0.25, w + 0.05]
    aus = fin(t, d - 0.05, 0.16)
    lay = np.zeros((H, W), np.float32)
    rot = np.zeros((H, W), np.float32)
    kette = "0" * 14 + "29"
    p = 178
    x = 960 + 4.4 * p - 20 * u
    raus = {11: 0, 12: 1, 13: 2}
    x_ = x
    for i in range(len(kette) - 1, -1, -1):
        m, _, _ = X.glyph(kette[i], 300, "Montserrat-300")
        if i in raus:
            q = clamp((t - weg[raus[i]]) / 0.45)
            X.stempel(rot, m, x_, 470 + 420 * q * q, (1 - q) * 1.2, 1 - 0.3 * q)
            x_ -= p * (1 - ease(q))
        else:
            X.stempel(rot if kette[i] in "29" and False else lay, m, x_, 470, 1.0)
            x_ -= p
    k = (1 - aus)
    f = 0.85 + 0.15 * math.sin(t * 41) * math.sin(t * 17) if t > d - 0.7 else 1.0
    c.fog(960, 470, 900, (0.10, 0.10, 0.11), k)
    c.img += lay[..., None] * np.array([0.95, 0.97, 1.0], np.float32) * k * f + rot[..., None] * np.array([1.5, 0.35, 0.22], np.float32) * k


def bild(c, name, z, fx, fy, gain, rgb=(1, 1, 1), schwarz=0.10, gam=1.5):
    e = V.C()
    e.photo(name, z, fx, fy, 1.0, 0.0)
    c.img += np.clip((e.img - schwarz) / (1 - schwarz), 0, 1) ** gam * gain * np.array(rgb, np.float32)


def s9(c, u, t, S):
    """Doré: zwei Menschen unter den Sternen, dann öffnet sich der Himmel"""
    b = S.w("Es") - 0.35
    k = ease((t - b) / 1.1)
    if k < 1:
        bild(c, "sterne", 1.06 + 0.05 * t, 0.62, 0.36, 2.6 * (1 - k), (0.80, 0.92, 1.05), 0.03, 1.15)
    if k > 0:
        bild(c, "himmel", 1.02 + 0.045 * (t - b), 0.60, lerp(0.24, 0.66, ease((t - b - 0.2) / 4.6)), 1.0 * k, WARM, 0.12, 1.5)
    c.label("Fred Hoyle, 1981", 1770, 800, 42, 0.8 * fin(t, b + 1.0, 0.5), "rm")


def blasen():
    def mk():
        r = np.random.default_rng(17)
        n = 190
        p = np.stack([r.uniform(-11, 11, n), r.uniform(-6.5, 6.5, n), r.uniform(-16, 4.5, n)], 1)
        p = p[(np.hypot(p[:, 0], p[:, 1]) > 1.7) | (p[:, 2] < -9)]
        m = 384
        y, x = (np.mgrid[0:m, 0:m].astype(np.float32) - m / 2 + 0.5) / (m / 2 * 0.94)
        ra = np.hypot(x, y)
        z = np.sqrt(np.clip(1 - ra * ra, 0, 1))
        rand = np.exp(-((1 - np.clip(ra, 0, 1)) / 0.085)) * np.clip((1.0 - ra) / 0.012 + 0.5, 0, 1)
        licht = 0.25 + 0.95 * np.clip(-(x * 0.45 + y * 0.75) + 0.1, 0, 1)
        glanz = np.exp(-(((x + 0.42) / 0.16) ** 2 + ((y + 0.55) / 0.08) ** 2)) * 0.8
        T = []
        for i in range(5):
            nz = V.noise2(m, m, 120, 60 + i)
            nz = cv2.remap(nz, ((x / (0.6 + 0.6 * z) * 0.5 + 0.5) * m).astype(np.float32), ((y / (0.6 + 0.6 * z) * 0.5 + 0.5) * m).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            T.append((np.clip(nz - 0.45, 0, 1) * 1.5 * (ra < 0.985) * (0.4 + 0.6 * z)).astype(np.float32))
        return p, r.random(len(p)), r.integers(0, 5, len(p)), (rand * licht + glanz * (ra < 1)).astype(np.float32), T, (ra < 0.98).astype(np.float32)
    return X.merk("blasen", mk)


def s10(c, u, t, S):
    """Multiversum: unzählige Blasen, fast alle erlöschen, in einer brennt Licht"""
    p, q, k, rand, T, voll = blasen()
    a, tot, ein = S.w("Universen"), S.w("tot"), S.w("einen")
    g0 = ease((t - 0.1) / (tot + 0.2))
    g1 = ease((t - tot - 0.1) / (S.dur - tot))
    cam = np.array([lerp(0.5, -0.2, g0), 0.15, lerp(1.2, 8.6, g0) - 5.9 * g1])
    fov = 50
    P = np.concatenate([p + np.stack([0.12 * np.sin(t * 0.5 + q * 9), 0.12 * np.cos(t * 0.4 + q * 7), 0 * q], 1), [(0, 0, 0)]])
    x, y, z = V.proj(P, cam, (0, 0, -3), fov)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    lay = np.zeros((H, W, 3), np.float32)
    for i in np.argsort(-z):
        if z[i] < 0.5:
            continue
        wir = i == len(P) - 1
        ra = foc * (0.80 if wir else 0.45 + 0.42 * q[i]) / z[i]
        if ra < 3 or not (-ra < x[i] < W + ra and -ra < y[i] < H + ra):
            continue
        ra = min(ra, 900)
        n = int(ra) + 2
        M = np.array([[ra / 180.5, 0, n - 192 * ra / 180.5 + x[i] % 1], [0, ra / 180.5, n - 192 * ra / 180.5 + y[i] % 1]], np.float32)
        fl = cv2.INTER_AREA if ra < 180 else cv2.INTER_LINEAR
        r_ = cv2.warpAffine(rand, M, (2 * n, 2 * n), flags=fl)
        if wir:
            e = V.C()
            bl = asset("webb_deep")
            s = 2.3 * ra / bl.shape[0]
            Mb = np.array([[s, 0, n - s * bl.shape[1] * 0.52], [0, s, n - s * bl.shape[0] * 0.5]], np.float32)
            inn = cv2.warpAffine(bl, Mb, (2 * n, 2 * n), flags=cv2.INTER_AREA).astype(np.float32) / 255
            v_ = cv2.warpAffine(voll, M, (2 * n, 2 * n), flags=fl)[..., None]
            B = inn * v_ * (0.6 + 1.0 * fin(t, tot - 0.1, 0.8)) + r_[..., None] * np.array([1.0, 0.86, 0.62], np.float32) * 1.2
            nebel = 1.0
        else:
            o = clamp((t - tot + 0.35 - 0.7 * q[i]) / 0.35)
            nebel = math.exp(-max(0, z[i] - 3) / 9)
            B = (cv2.warpAffine(T[k[i]], M, (2 * n, 2 * n), flags=fl) * (1 - o))[..., None] * np.array([0.9, 0.95, 1.05], np.float32) + r_[..., None] * np.array([0.75, 0.88, 1.0], np.float32) * (0.95 - 0.68 * o)
        X0, Y0 = int(math.floor(x[i])) - n, int(math.floor(y[i])) - n
        a0, b0, a1, b1 = max(0, X0), max(0, Y0), min(W, X0 + 2 * n), min(H, Y0 + 2 * n)
        if a1 > a0 and b1 > b0:
            lay[b0:b1, a0:a1] += B[b0 - Y0:b1 - Y0, a0 - X0:a1 - X0] * nebel
    c.img += lay * fin(t, -0.1, 0.4)
    c.glow(x[-1], y[-1], foc * 0.9 / z[-1], (1.0, 0.80, 0.55), 0.35 * fin(t, tot - 0.1, 0.8), 1)


def s11(c, u, t, S):
    """nur noch wir im Dunkeln"""
    _, _, _, rand, _, voll = blasen()
    ra = lerp(250, 60, ease(u))
    k = 1 - fin(t, S.end("niemand") - 0.35, 0.45)
    n = int(ra) + 2
    M = np.array([[ra / 180.5, 0, 960 - 192 * ra / 180.5], [0, ra / 180.5, 480 - 192 * ra / 180.5]], np.float32)
    bl = asset("webb_deep")
    s = 2.3 * ra / bl.shape[0]
    inn = cv2.warpAffine(bl, np.array([[s, 0, 960 - s * bl.shape[1] * 0.52], [0, s, 480 - s * bl.shape[0] * 0.5]], np.float32), (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    c.img += inn * cv2.warpAffine(voll, M, (W, H), flags=cv2.INTER_AREA)[..., None] * 1.3 * k
    c.img += cv2.warpAffine(rand, M, (W, H), flags=cv2.INTER_AREA)[..., None] * np.array([1.0, 0.86, 0.62], np.float32) * k


def raste(t, S):
    """die Ringe rasten wie ein Zahlenschloss"""
    a = S.w("Regler")
    w = np.zeros(14)
    for j, dt in enumerate((0.0, 0.42, 0.80, 1.12)):
        q = 1 - (1 - clamp((t - a - dt) / 0.30)) ** 3
        for i in range(14):
            w[i] += (0.20 if (i + j) % 2 else -0.26) * q
    return w


def skala(c, x, y, r, w, v):
    for i in range(72):
        a = i / 72 * 6.283 + w
        l = 26 if i % 6 == 0 else 13
        c.line(x + math.cos(a) * r, y + math.sin(a) * r, x + math.cos(a) * (r + l), y + math.sin(a) * (r + l), v * (1.6 if i % 6 == 0 else 1.0), 5 if i % 6 == 0 else 3, rgb=(1.0, 0.86, 0.6))


def s12(c, u, t, S):
    """der Himmel selbst ist der Regler; davor zwei winzige Menschen"""
    z = lerp(1.75, 1.0, ease(t / 3.6)) - 0.004 * t
    y = lerp(520, 425, ease(t / 3.6))
    w = raste(t, S)
    himmel(c, t, z, y=y, fest=FEST, spin=[q + 0.02 * t * (1 if i % 2 else -1) for i, q in enumerate(w)], licht=0.75)
    k = fin(t, S.w("jemand") - 0.2, 0.5) * (1 - fin(t, S.w("Oder"), 0.5))
    R = 0.40 * z * H
    skala(c, 960, y, R * 0.985, w[4], 0.9 * k)
    skala(c, 960, y, R * 0.60, w[3], 0.7 * k)


def s13(c, u, t, S):
    """weiter hinaus, die Frage bleibt stehen"""
    z = 0.986 - 0.012 * t
    p = 1 + 0.18 * math.sin(t * 2.1)
    himmel(c, t + 8, z, y=425, fest=FEST, dreh=0.045, licht=0.7 * p, gain=0.9)


zahl = lambda v: f"{int(round(v))}"
SHOTS = [
    dict(lines=["Gibt es Gott? Dann schau dir diese eine Zahl an."], vis=s0, title_out=0.1, licht=dict(x=960, y=470, r=640, rand=0.06, ziel=0.098),
         title=[("Gibt es", 140, 130, 170, "Gibt", dict(fade=0.12)), ("Gott?", 400, 960, 430, "Gott", dict(anchor="m", fade=0.16))]),
    dict(lines=[("Unser Universum läuft mit rund 25 festen Werten.", "Unser Universum läuft mit rund fünfundzwanzig festen Werten."), "Wie stark die Schwerkraft zieht. Wie schwer ein Elektron ist."],
         vis=s1, licht=dict(r=900, rand=0.25, kon=1.05),
         title=[("25", 300, 130, 260, "fünfundzwanzig", dict(count=(0, 25, 0.8, zahl), out=4.9)), ("Werte", 170, 560, 290, "Werten", dict(out=4.9))]),
    dict(lines=["Und niemand weiß, warum sie genau so eingestellt sind."], vis=s2, licht=dict(x=960, y=520, r=700, rand=0.1, kon=1.05),
         title=[("niemand", 210, 120, 190, "niemand"), ("weiß, warum", 105, 126, 335, "warum")]),
    dict(lines=["Einer davon steuert die Kraft, die das ganze Weltall auseinandertreibt."], vis=s3, title_out=0.1,
         title=[("auseinander", 240, 960, 430, "auseinandertreibt", dict(anchor="m", track=0.10))]),
    dict(lines=["Dreh ihn ein bisschen zu hoch, und alles reißt auseinander. Keine Galaxien. Keine Sonne. Kein Du."], vis=s4, title_out=0.25,
         licht=dict(x=960, y=510, r=900, rand=0.2, kon=1.05),
         title=[("zu hoch", 210, 130, 190, "zu", dict(out=2.45)), ("keine Galaxien", 180, 960, 470, "Galaxien", dict(anchor="m", out=5.05)),
                ("keine Sonne", 180, 960, 480, "Sonne", dict(anchor="m", out=6.4)), ("kein Du", 200, 960, 175, "Du", dict(anchor="m"))]),
    dict(lines=["Dreh ihn ins Minus, und alles stürzt in sich zusammen."], vis=s5, licht=dict(x=960, y=540, r=900, rand=0.2, kon=1.05, e=1.15),
         title=[("ins Minus", 190, 130, 190, "Minus", dict(out=2.4))]),
    dict(lines=["Und wie genau muss das passen?", ("0, dann über 120 Nullen. Und erst dann kommt eine andere Ziffer.", "Null Komma, dann über hundertzwanzig Nullen. Und erst dann kommt eine andere Ziffer.")],
         vis=s6, licht=dict(x=960, y=520, r=1100, rand=0.35, kon=1.0, e=1.05, neb=0.12),
         title=[("wie genau?", 230, 960, 460, "genau", dict(anchor="m", out=2.12))]),
    dict(lines=[("Zum Vergleich: Die Zahl aller Atome im sichtbaren Universum hat nur 80 Nullen.", "Zum Vergleich: Die Zahl aller Atome im sichtbaren Universum hat nur achtzig Nullen.")], vis=s7, licht=dict(x=960, y=470, r=1200, rand=0.6, kon=1.0, e=1.1, neb=0.1)),
    dict(lines=["Ein paar Nullen weniger, und es gäbe dich nicht."], vis=s8, hold=0.35, title_out=0.2, licht=dict(x=960, y=480, r=1000, rand=0.3, kon=1.0, e=1.0, neb=0.1),
         title=[("dich nicht", 260, 960, 470, "dich", dict(anchor="m", fade=0.2))]),
    dict(lines=["Der Astronom Fred Hoyle war lange Atheist. Dann schrieb er:", "Es sieht so aus, als hätte eine Superintelligenz an der Physik herumgespielt."], vis=s9, title_out=0.1,
         licht=dict(x=1010, y=470, r=950, rand=0.18),
         title=[("Atheist", 200, 130, 200, "Atheist", dict(out=3.9)), ("Superintelligenz", 190, 960, 260, "Superintelligenz", dict(anchor="m"))]),
    dict(lines=["Andere Physiker sagen: Es gibt unzählige Universen. Fast alle sind tot. Und wir leben eben in dem einen, das passt."], vis=s10,
         licht=dict(x=960, y=520, r=1000, rand=0.3, kon=1.05),
         title=[("unzählige", 170, 130, 170, "unzählige", dict(out=4.4)), ("Universen", 210, 170, 320, "Universen", dict(out=4.4)), ("tot", 280, 1790, 720, "tot", dict(anchor="r", out=6.6))]),
    dict(lines=["Beweisen kann das bis heute niemand."], vis=s11, hold=0.5, title_out=-0.1, licht=dict(x=960, y=480, r=800, rand=0.3, kon=1.0, e=1.0, neb=0.1),
         title=[("niemand", 250, 960, 480, "niemand", dict(anchor="m"))]),
    dict(lines=["Also hat entweder jemand am Regler gedreht. Oder du bist der größte Zufall aller Zeiten."], vis=s12, cut=True, title_out=0.1, licht=dict(x=960, y=560, r=800, rand=0.06, ziel=0.098),
         title=[("jemand", 230, 120, 200, "jemand", dict(out=3.35)), ("größter", 170, 120, 170, "größte"), ("Zufall", 250, 1800, 700, "Zufall", dict(anchor="r"))]),
    dict(lines=["Was glaubst du? Zufall? Oder Gott?"], vis=s13, tail=1.9, licht=dict(x=960, y=560, r=800, rand=0.06, ziel=0.098),
         title=[("Zufall?", 210, 110, 430, "Zufall"), ("Gott?", 270, 1810, 430, "Gott", dict(anchor="r"))]),
]
STILL = {0: (0.15, 0.6, 0.95), 1: (0.3, 0.7, 0.95), 2: (0.2, 0.9), 4: (0.22, 0.5, 0.62, 0.80, 0.96), 5: (0.35, 0.75), 6: (0.12, 0.32, 0.5, 0.75, 0.97), 7: (0.4, 0.95), 8: (0.4, 0.62, 0.9),
         9: (0.3, 0.8), 10: (0.15, 0.4, 0.6, 0.95), 11: (0.5,), 12: (0.15, 0.4, 0.9), 13: (0.4, 0.9)}


def audio(fx, vo, S, total, add, SR):
    """Regler-Klicks in Szene 12"""
    rng = np.random.default_rng(3)
    t0 = S[12].t0 + S[12].w("Regler")
    for dt in (0.0, 0.42, 0.80, 1.12):
        n = int(0.09 * SR)
        t = np.arange(n) / SR
        k = (np.sin(2 * np.pi * 190 * t) * np.exp(-t * 55) + 0.5 * rng.normal(0, 1, n) * np.exp(-t * 260)).astype(np.float32)
        k[:20] *= np.linspace(0, 1, 20)
        add(fx, k, t0 + dt + 0.02, 0.32)
