"""Bloop – das Geräusch aus der Tiefsee (echte NOAA-Aufnahme), Auflösung Eis, Twist: was hat UNS schon gesehen?

Fakten: 1997, NOAA-Hydrophone > 3.219 km auseinander; Theorien laut NOAA: U-Boot, Riesenkalmar, unbekanntes Tier; Eisbeben, > 5.000 km weit hörbar (NOAA/PMEL);
Bigfin-Kalmar: 6,1 m Arme, weniger als zwei Dutzend Sichtungen bis 2021 (NOAA); „faceless cusk eel“ (NOAA 2026);
0,001 % des Tiefseebodens gesehen (Science Advances 2025); 91 % der Arten unbeschrieben (NOAA). Aufnahme: 16-fach beschleunigt (NOAA)."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
import extras as X
from wide import W, H, fin, ease, lerp, clamp, asset, cv2, proj, llh, cap_ring

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
MAX_PAUSE = 0.52
FADE_OUT = 0.6
LEAD = 1.35
LOWER = ("dieses kam aus der fangen es im auf über voneinander entfernt kein das wir kennen ist so laut war ein geheimes oder etwas noch nie jemand "
         "gesehen hat sie nannten erst später die zerbricht dass man weit hört also alles harmlos dann schau mal was da unten wirklich lebt dieser "
         "sechs lange weltweit wurde er rund zwei und dieser kein stell dir vor dein haben bisher nur diesen etwa neun von zehn im nicht einen "
         "ist also finden sondern uns schon längst")
SND = "bloop_noaa.wav"
B1, B2 = 3.02, 6.22              # die beiden Bloops in der Aufnahme
T0 = 0.22                        # der erste Knall, noch vor der Stimme
KALT = np.array([0.72, 1.0, 1.10], np.float32)


def dunst(c, x, y, r, gain, rgb=(0.10, 0.30, 0.36)):
    c.fog(x, y, r, rgb, gain, ry=r * 0.8)


def karte_licht():
    """wo ist im Wrackbild Licht? (für Schwebteilchen)"""
    def mk():
        e = V.C()
        e.photo("wrack", 1.0, 0.5, 0.5, 1.0, 0.5)
        return np.clip(cv2.GaussianBlur(e.img.mean(2), (0, 0), 60) * 5, 0, 1)
    return X.merk("wracklicht", mk)


def knalle(S):
    e = S.end("Tiefsee")
    return [T0, e + 0.50, e + 1.75]


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Tauchroboter über einem Wrack. Etwas Riesiges zieht zwischen ihm und uns vorbei."""
    z = 1.10 + 0.16 * u
    c.photo("wrack", z, 0.52, 0.42, 1.35, 0.8, gamma=1.12)
    X.schnee(c, t, 520, 3, (16, 26), 0.9, tiefe=karte_licht())
    k = t / S.dur
    x = lerp(-900, 2300, ease(clamp((t - 0.9) / 5.2)))
    L = [(x + d, 1250 + 40 * i, 1500 - 90 * i, 330 - 26 * i, -0.35 + 0.16 * i, i * 1.7) for i, d in enumerate((0, 210, 390, 560, 720))]
    X.arme(c, L, t, 0.985, 7.0, 0.16)
    for i, b in enumerate(knalle(S)):
        c.img = X.stoss(c.img, t - b, 1120, 330, 42 if i else 30, 1500, 170, 0.8)
    q = max([math.exp(-(t - b) * 2.4) for b in knalle(S) if t >= b] or [0])
    if q > 0.02:
        c.img *= 1 + 0.25 * q
    a = fin(t, S.end("Tiefsee") + 0.1, 0.4)
    j = [B2, B1, B2]
    ts = 0.0
    for i, b in enumerate(knalle(S)):
        if t >= b - 0.15:
            ts = j[i] + (t - b)
    V.scope(c, SND, ts, 850, 80, 0.75 * fin(t, 0, 0.1), 0.05)
    c.label("echte Aufnahme · NOAA · 16-fach schneller", 960, 1025, 32, 0.70 * a, track=0.10)


ORTE = [(8, -110), (8, -95), (0, -110), (0, -95), (-8, -110), (-8, -95)]
QUELLE = (-66, -115)


def erde(c, cam, t, licht=(0.5, 0.2, 0.8), gain=0.9, fov=34, cy=540, cx=960):
    c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, fov=fov, light=licht, atmo=0.8, ss=2, clouds=asset("8k_earth_clouds"), spec=0.3, cx=cx, cy=cy), gain, 0.35, tint=(0.75, 0.95, 1.05), gamma=1.15)


def ringe(c, cam, t, t0, v=0.16, n=7, ab=0.10, a=0.75, fov=34, cy=540, breit=3):
    q = llh(*QUELLE)
    for i in range(n):
        w = v * (t - t0) - i * ab
        if 0.01 < w < 2.2:
            P = cap_ring(q, w)
            x, y, z = proj(P, cam, fov=fov, cy=cy)
            s = P @ np.array(cam) > 1.0
            x, y = x[s], y[s]
            if len(x) > 3:
                j = np.argmax(np.hypot(np.diff(x, append=x[0]), np.diff(y, append=y[0])))
                x, y = np.roll(x, -j - 1), np.roll(y, -j - 1)
                c.poly(np.stack([x, y], 1), a * math.exp(-w * 0.9), breit, rgb=(0.75, 1.0, 1.08), glow=0.7)


def s1(c, u, t, S):
    """Pazifik von oben: der Schall läuft um den halben Planeten"""
    c.stars(300, 9, 0.35)
    cam = llh(lerp(-34, -24, ease(u)), lerp(-122, -104, ease(u))) * lerp(4.3, 3.6, ease(u))
    erde(c, cam, t, llh(-20, -60), 1.0)
    ringe(c, cam, t, 0.15, 0.17, 8, 0.11)
    a = S.w("Mikrofone") - 0.2
    P = np.array([llh(*o, r=1.004) for o in ORTE])
    x, y, z = proj(P, cam, fov=34)
    for i in range(len(ORTE)):
        v = fin(t, a + 0.09 * i, 0.3)
        c.dot(x[i], y[i], 9, v, (1.0, 0.72, 0.42), 0.8)
        c.circle(x[i], y[i], 16 + 26 * ((t * 0.9 + i * 0.3) % 1), 0.6 * v * (1 - (t * 0.9 + i * 0.3) % 1), 2, rgb=(1, 0.72, 0.42))


def s2(c, u, t, S):
    """lautestes Tier gegen Bloop: zwei Schallwellen"""
    b = S.w("so") - 0.15
    c.fog(960, 540, 1100, (0.035, 0.07, 0.085))
    X.schnee(c, t, 260, 8, (5, 10), 0.35)
    n = 900
    x = np.linspace(0, W, n)
    e = np.exp(-((x - 960) / 620) ** 2)
    a1 = fin(t, 0.1, 0.5) * (1 - 0.55 * fin(t, b, 0.4))
    y = np.sin(x / 13 - t * 10) * 26 * e * (0.7 + 0.3 * np.sin(x / 150 + t * 2))
    c.poly(np.stack([x, 420 + y], 1), 0.75 * a1, 3, rgb=(0.7, 0.95, 1.05), glow=0.6)
    c.label("lautes Tier: Blauwal", 960, 330, 52, 0.9 * a1)
    k = fin(t, b, 0.35)
    if k > 0:
        for j, (am, w, v) in enumerate(((430, 4, 1.0), (330, 2, 0.45), (500, 2, 0.30))):
            y = np.sin(x / (44 + 9 * j) - t * 17 + j) * am * e * k * (0.75 + 0.25 * np.sin(x / 210 + t * 5 + j))
            c.poly(np.stack([x, 540 + y], 1), v * k, w, rgb=(1.0, 0.62, 0.42) if j == 0 else (0.9, 0.5, 0.35), glow=0.8)
        c.img = X.stoss(c.img, t - b, 960, 540, 40, 1700, 200, 1.0)


def uboot(c, x, y, s, v=1.0):
    """Silhouette eines U-Boots im Gegenlicht"""
    lay = np.zeros((H, W), np.uint8)
    q = lambda P: (np.array([(x + a * s, y + b * s) for a, b in P]) * 8).astype(np.int32)
    th = np.linspace(0, 2 * np.pi, 80)
    P = np.stack([np.cos(th) * np.where(np.cos(th) > 0, 1.0, 1.25), np.sin(th) * 0.135 * (1 - 0.25 * np.clip(-np.cos(th), 0, 1))], 1)
    cv2.fillPoly(lay, [q(P)], 255, cv2.LINE_AA, 3)
    cv2.fillPoly(lay, [q([(0.10, -0.10), (0.16, -0.31), (0.46, -0.31), (0.50, -0.10)])], 255, cv2.LINE_AA, 3)
    cv2.fillPoly(lay, [q([(0.20, -0.25), (0.22, -0.28), (0.52, -0.28), (0.52, -0.25)])], 255, cv2.LINE_AA, 3)
    cv2.fillPoly(lay, [q([(0.33, -0.30), (0.34, -0.42), (0.36, -0.42), (0.37, -0.30)])], 255, cv2.LINE_AA, 3)
    cv2.fillPoly(lay, [q([(-1.12, 0), (-1.24, -0.25), (-1.06, -0.25), (-0.93, 0)])], 255, cv2.LINE_AA, 3)
    cv2.fillPoly(lay, [q([(-1.12, 0), (-1.24, 0.22), (-1.06, 0.22), (-0.93, 0)])], 255, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(lay.astype(np.float32) / 255, (0, 0), 2.2)
    r = cv2.warpAffine(m, np.array([[1, 0, 0], [0, 1, 9]], np.float32), (W, H))
    c.img = c.img * (1 - 0.96 * m * v)[..., None] + (np.clip(m - r, 0, 1) * 0.55 * v)[..., None] * np.array([0.5, 0.9, 1.0], np.float32)


def s3(c, u, t, S):
    """drei Theorien, jede ein Bild"""
    a, b = S.w("Riesenkalmar") - 0.30, S.w("Oder") - 0.12
    if t < a:
        dunst(c, 900, 330, 900, 1.5 * fin(t, -0.2, 0.6))
        c.glow(900, 60, 520, (0.22, 0.60, 0.70), 0.6, 1)
        X.schnee(c, t, 360, 5, (-22, 6), 0.7)
        uboot(c, lerp(1230, 960, t / a), 500 + 8 * math.sin(t), 560)
        q = (t * 0.7) % 1.0
        c.circle(lerp(1230, 960, t / a) + 560, 500, 40 + 700 * q, 0.35 * (1 - q), 2, rgb=(0.7, 1, 1))
    elif t < b:
        q = (t - a) / (b - a)
        c.photo("kalmar", 1.75 + 0.35 * q, 0.44 + 0.03 * q, 0.50, 0.95, 0.55, gamma=1.1, tint=(0.85, 1.0, 1.0), rot=-7, dst=(960, 500))
        X.schnee(c, t, 300, 6, (-60, 8), 0.7)
    else:
        q = t - b                                   # winziger Taucher-Lichtkegel, dahinter Arme so groß wie Hochhäuser
        k = ease(q / 2.6)
        dunst(c, 960, 560, 1050, 1.5 * fin(q, -0.3, 0.8), (0.09, 0.25, 0.30))
        c.glow(960, 520, 420, (0.35, 0.85, 0.95), 0.6 * fin(q, 0.1, 0.7), 1)
        L = [(960 + d, 1230, 1480 - abs(d) * 0.35, 250 - abs(d) * 0.08, d / 1500 + 0.05, i * 2.1 + 1) for i, d in enumerate((-820, -520, -260, 240, 560, 860))]
        L = [(x_, y_ + 420 * (1 - k), l, d, w, p) for x_, y_, l, d, w, p in L]
        X.arme(c, L, t * 1.3, 0.97, 3.0, 0.75)
        X.schnee(c, t, 420, 7, (6, -14), 0.75)
        x, y = 960 + 10 * math.sin(t), 520 + 14 * math.sin(t * 0.8)
        c.dot(x - 7, y, 4, 1.0, (0.85, 1, 1), 0.9)
        c.dot(x + 7, y, 4, 1.0, (0.85, 1, 1), 0.9)


def spek():
    """echtes Spektrogramm der Aufnahme"""
    def mk():
        a = V.decode(os.path.join(V.ROOT, "assets", "sound", SND))
        n, hop = 8192, 220
        a = a[int((B1 - 1.6) * V.SR):int((B1 + 2.0) * V.SR)]
        F = np.array([np.abs(np.fft.rfft(a[i:i + n] * np.hanning(n)))[4:96] for i in range(0, len(a) - n, hop)]).T
        F = 20 * np.log10(F + 1e-3)
        lo = np.median(F)
        F = np.clip((F - lo - 4) / (F.max() - lo - 4), 0, 1) ** 1.3
        return cv2.resize(F[::-1].astype(np.float32), (1500, 620), interpolation=cv2.INTER_CUBIC)
    return X.merk("spek", mk)


def s4(c, u, t, S):
    b = S.w("Bl")
    e = S.end("Bl") + 0.15
    F = spek()
    k = clamp((t - 0.1) / (e + 0.8))
    w = int(1500 * k)
    P = np.zeros((H, W), np.float32)
    P[170:790, 210:210 + w] = F[:, :w]
    c.img += P[..., None] * np.array([0.55, 1.0, 1.10], np.float32) * 1.25
    c.img += cv2.GaussianBlur(P, (0, 0), 14)[..., None] * np.array([0.15, 0.5, 0.6], np.float32) * 0.8
    c.line(210 + w, 170, 210 + w, 790, 0.8 * (1 - fin(k, 0.97, 0.03)), 2, rgb=(0.7, 1, 1), glow=0.6)
    for i in range(5):
        c.line(210, 170 + 155 * i, 1710, 170 + 155 * i, 0.07, 1)
    c.img = X.stoss(c.img, t - e, 960, 480, 46, 1500, 190, 1.4)


def s5(c, u, t, S):
    """Eis: Eisberg, dann reißt das Schelf auf, dann der Schall um die Erde"""
    a, z, k5 = S.w("Eis"), S.w("zerbricht"), S.w("dass") - 0.1
    if t < z - 0.35:
        q = t / (z - 0.35)
        dunst(c, 960, 480, 900, 0.9 * (1 - fin(t, a - 0.6, 0.6)), (0.05, 0.13, 0.15))
        X.schnee(c, t, 420, 21, (5, 14), 0.6 * (1 - fin(t, a - 0.6, 0.6)))
        c.photo("eisberg", 1.12 + 0.12 * q, 0.5, 0.42, 1.9 * fin(t, a - 0.45, 0.4), 0.35, gamma=1.7, tint=(0.75, 0.95, 1.08))
        c.fog(960, 1000, 1200, (0.03, 0.05, 0.06), 1.0, ry=260)
    elif t < k5:
        q = t - z
        e = V.C()
        zz = 1.25 + 0.05 * t
        e.photo("riss", zz, 0.5, 0.5, 1.5, 0.35, gamma=1.55, tint=(0.75, 0.95, 1.08))
        # entlang der Bruchkante auseinanderschieben
        o = 46 * (1 - math.exp(-max(0, q) * 3)) + 10 * max(0, q)
        j = 14 * math.exp(-max(0, q) * 3.5) * (q > 0)
        kante = 540 + (X.xx - 960) * 0.155 + 26 * (V.noise2(W, H, 150, 4) - 0.5) * 2
        d = X.yy - kante
        s = np.tanh(d / 6.0)
        im = cv2.remap(e.img, X.xx + s * o * 0.5 + j * math.sin(t * 71), X.yy - s * o + j * math.cos(t * 59), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        sp = np.clip(1 - np.abs(d) / (o + 1), 0, 1) if o > 1 else np.zeros_like(d)
        c.img = im * (1 - np.clip(sp * 6, 0, 1))[..., None]
        c.img = X.stoss(c.img, q, 960, 540, 30, 1700, 200, 0.7)
    else:
        q = t - k5
        c.stars(260, 9, 0.3)
        cam = llh(-48 + 5 * q / 3, -108) * (3.0 + 0.25 * q)
        erde(c, cam, t, llh(-30, -70), 1.0)
        ringe(c, cam, q, -0.3, 0.30, 9, 0.12, 0.95, breit=4)
        x, y, _ = proj(np.array([llh(*QUELLE, r=1.01)]), cam, fov=34)
        c.dot(x[0], y[0], 9, 1, (1, 0.7, 0.45), 1.2)


def s6(c, u, t, S):
    """Abstieg ins Schwarze"""
    m = 4000 * ease(clamp((t - 0.2) / (S.dur - 0.5)))
    v = 1 - ease(clamp(t / S.dur))
    c.fog(960, -60, 1500, (0.10, 0.30, 0.36), 1.6 * v ** 1.6, ry=1100)
    X.schnee(c, t, 620, 12, (4, -420 * (0.25 + math.sin(math.pi * clamp(t / S.dur)))), 0.95, 1.2)
    for i in range(-2, 12):                          # Tiefenskala
        y = 540 + (i * 500 - m) * 0.55
        if 60 < y < 860:
            c.line(150, y, 230, y, 0.5, 3)
            c.label(f"{i * 500} m", 250, y, 40, 0.65, "lm")
    c.line(150, 60, 150, 860, 0.25, 2)
    c.label(f"{int(m)} m", 960, 480, 200, 0.95 * fin(t, 0.15, 0.4) * (1 - fin(t, S.w("wirklich") - 0.35, 0.3)), "mm", "Montserrat-300")
    k = fin(t, S.w("da") - 0.1, 0.9)
    c.glow(960, 1000, 500, (0.10, 0.30, 0.34), 0.35 * k, 1)


def s7(c, u, t, S):
    """Bigfin-Kalmar: erst nur ein Fleck, dann das Licht an, Fahrt die Arme hinunter"""
    q = ease(clamp((t - 0.3) / (S.dur * 0.62)))
    z = lerp(1.55, 1.12, q)
    c.photo("bigfin", z, lerp(0.60, 0.70, q), lerp(0.30, 0.46, q), 1.15, 0.45, gamma=1.55)
    X.schnee(c, t, 260, 13, (8, 5), 0.5)
    b = S.w("sechs") - 0.15
    k = fin(t, b, 1.0) * (1 - fin(t, S.w("Weltweit") + 0.3, 0.4))
    if k > 0 and q > 0.2:
        s = z * 1.0
        fx, fy = lerp(0.60, 0.70, q) * 1920, lerp(0.30, 0.46, q) * 1080
        hw, hh = 960 / s, 540 / s
        fx, fy = clamp(fx, hw, 1920 - hw), clamp(fy, hh, 1080 - hh)
        f = lambda x, y: (960 + (x - fx) * s, 540 + (y - fy) * s)
        (x0, y0), (x1, y1) = f(1195, 370), f(1890, 905)
        dx, dy = -44, 58
        c.line(x0 + dx, y0 + dy, x1 + dx, y1 + dy, 0.95 * k, 4, k, glow=0.6)
        c.line(x0 + dx - 18, y0 + dy + 22, x0 + dx + 18, y0 + dy - 22, 0.95 * k, 4)
        c.label("6 m", 480, 560, 190, k, "mm", "Montserrat-300")


def s8(c, u, t, S):
    """faceless cusk eel – schwimmt aus dem Dunkel auf uns zu"""
    k = ease(u)
    c.photo("gesichtslos", lerp(1.7, 2.9, k), 0.578, lerp(0.52, 0.60, k), 2.9 * fin(t, 0.0, 0.7), 0.5, gamma=1.12, dst=(960, lerp(470, 480, k)))
    X.schnee(c, t, 320, 14, (4, -30), 0.6)


def boden():
    """erfundener Meeresboden als Relief"""
    def mk():
        h = V.noise2(W, H, 420, 31) * 1.0 + 0.35 * np.abs(V.noise2(W, H, 160, 32) - 0.5) + 0.10 * V.noise2(W, H, 40, 33)
        gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3)
        l = 0.42 + 11 * (gx * 0.8 + gy * 0.6)
        return (np.clip(l, 0, 1) * (0.45 + 0.55 * h)).astype(np.float32)
    return X.merk("boden", mk)


def s9(c, u, t, S):
    """1920 x 1080 = 2.073.600 Bildpunkte; 0,001 % davon ≈ 21 → ein Punkt von 5 x 4"""
    a, b = S.w("Boden") - 0.5, S.w("diesen") - 0.25
    k = fin(t, a, 0.9) * (1 - 0.90 * fin(t, b - 0.7, 0.7))
    c.img += boden()[..., None] * np.array([0.45, 0.82, 0.95], np.float32) * 0.85 * k
    c.poly([(26, 26), (W - 26, 26), (W - 26, H - 26), (26, H - 26)], 0.55 * fin(t, 0.2, 0.6), 3, closed=True, glow=0.4)
    q = fin(t, b, 0.25)
    if q > 0:
        X_, Y_ = 1236, 402
        c.img[Y_ - 2:Y_ + 2, X_ - 2:X_ + 3] = np.array([1.6, 1.5, 1.2], np.float32) * q
        r = 46 + 240 * (1 - ease((t - b) / 0.6))
        c.circle(X_, Y_, r, 0.9 * q, 3, rgb=(1, 0.80, 0.52), glow=0.5)
        c.label("0,001 %", X_ + 74, Y_ - 6, 84, fin(t, b + 0.45, 0.4), "lm", "Montserrat-300", rgb=(1, 0.88, 0.68))


GAL = [("viper", 1.45, 0.24, 0.62, 1.0, 1.35), ("geisterhai", 1.35, 0.66, 0.52, 1.0, 1.3), ("angler", 1.12, 0.58, 0.45, 0.95, 1.45), ("staatsqualle", 1.12, 0.35, 0.5, 0.95, 1.35),
       ("ferkel", 1.05, 0.5, 0.45, 0.95, 1.4), ("dumbo", 1.9, 0.64, 0.38, 1.05, 1.35)]


def s10(c, u, t, S):
    """sechs echte Wesen, Schlag auf Schlag"""
    n = len(GAL)
    a = S.w("neun") - 0.15
    st = np.concatenate([[-9], np.linspace(a, S.dur - 0.95, n)[1:] - 0.0])
    i = int(np.searchsorted(st, t, side="right") - 1)
    d0 = 0 if i == 0 else st[i]
    q = t - d0
    nm, z, fx, fy, g, gm = GAL[i]
    c.photo(nm, z * (1.0 + 0.07 * q), fx, fy, g * (1 + 0.9 * math.exp(-q * 9) * (i > 0)), 0.45, gamma=gm)
    X.schnee(c, t, 220, 15 + i, (6, 8), 0.45)


def s11(c, u, t, S):
    """nur noch das Licht des Tauchroboters im Schwarzen, dann geht es aus"""
    c.photo("wrack", 1.02 + 0.03 * u, 0.55, 0.40, 1.15, 0.7, gamma=1.0, dst=(960, 520))
    X.schnee(c, t, 420, 3, (10, 18), 0.8, tiefe=karte_licht())
    e = S.end("finden") + 0.05
    f = 1.0
    for a_, b_ in ((0.62, 0.70), (0.80, 0.84)):
        if a_ * e < t < b_ * e:
            f = 0.25
    c.img *= f * (1 - fin(t, e, 0.10))


def s12(c, u, t, S):
    """im Schwarz öffnet sich ein Auge"""
    g = S.w("gesehen")
    b = S.end("hat") + 0.55
    z = lerp(1.30, 1.75, ease(u)) + 0.02 * t
    fx, fy = 0.466, 0.462
    e = V.C()
    e.photo("auge", z, fx, fy, 2.6, 0.42, gamma=1.35, dst=(960, 500), tint=(0.88, 0.95, 1.0))
    # Lid: Spalt öffnet sich, blinzelt einmal, schließt am Ende
    auf = fin(t, 0.35, 1.5) * (1 - 0.96 * max(0.0, 1 - abs(t - g - 0.1) / 0.16)) * (1 - fin(t, S.dur - 0.75, 0.35))
    R = 330 * z / 1.3
    d = np.abs((X.yy - 500) / (R * max(0.02, auf) * 1.5)) + ((X.xx - 960) / (R * 2.4)) ** 2
    m = np.clip((1.0 - d) / 0.28, 0, 1)
    c.img = e.img * m[..., None]
    p = 1 + 0.18 * fin(t, b, 0.12) * math.exp(-max(0, t - b) * 2)              # Pupille weitet sich beim Bloop
    c.dot(960, 500, 58 * z / 1.3 * p, 0, glow=0)
    k = np.exp(-(((X.xx - 960) ** 2 + (X.yy - 500) ** 2) / (70 * z / 1.3 * p) ** 2) ** 3)
    c.img *= (1 - 0.45 * k)[..., None]
    c.dot(960 - 22 * z, 500 - 26 * z, 9, 0.9 * auf, (0.8, 1, 1), 0.5)           # Lichtreflex
    c.img = X.stoss(c.img, t - b, 960, 500, 40, 1500, 180, 1.2)


SHOTS = [
    dict(lines=["Dieses Geräusch kam aus der Tiefsee."], hold=2.55, vis=s0, title_out=-2.3, licht=dict(x=1060, y=440, r=1150, rand=0.32, e=0.80, kon=1.08, neb=0.10),
         title=[("dieses", 150, 130, 180, "Dieses", dict(fade=0.12)), ("Geräusch", 280, 960, 420, "Geräusch", dict(anchor="m", fade=0.16))]),
    dict(lines=[("1997 fangen es Mikrofone im Pazifik auf, über 3000 Kilometer voneinander entfernt.", "Neunzehnhundertsiebenundneunzig fangen es Mikrofone im Pazifik auf, über dreitausend Kilometer voneinander entfernt.")], vis=s1,
         licht=dict(x=960, y=520, r=950, rand=0.3), title_out=0.1,
         title=[("1997", 230, 120, 190, "Neunzehnhundertsiebenundneunzig", dict(out=3.4)), ("3000 km", 210, 1810, 740, "dreitausend", dict(anchor="r"))]),
    dict(lines=["Kein Tier, das wir kennen, ist so laut."], vis=s2, title_out=0.25, hold=0.35, licht=dict(x=960, y=520, r=1100, rand=0.3, kon=1.05),
         title=[("so laut", 230, 960, 760, "laut", dict(anchor="m"))]),
    dict(lines=["War es ein geheimes U-Boot? Ein Riesenkalmar? Oder etwas, das noch nie jemand gesehen hat?"], vis=s3, title_out=0.1, licht=dict(x=960, y=520, r=1000, rand=0.25, ziel=0.085),
         title=[("U-Boot?", 190, 130, 180, "geheimes", dict(out=3.15)), ("Riesenkalmar?", 190, 130, 180, "Riesenkalmar", dict(out=4.65)), ("nie gesehen", 220, 960, 200, "nie", dict(anchor="m"))]),
    dict(lines=[("Sie nannten es: Bloop.", "Sie nannten es: Bluup.")], hold=1.2, vis=s4, title_out=-0.1, licht=dict(x=960, y=480, r=1200, rand=0.4, kon=1.0),
         title=[("Bloop", 420, 960, 470, "Bl", dict(anchor="m", fade=0.15))]),
    dict(lines=["Erst Jahre später kam die Antwort: kein Monster. Eis.", ("Ein Eisberg, der zerbricht, so laut, dass man es 5000 Kilometer weit hört.", "Ein Eisberg, der zerbricht, so laut, dass man es fünftausend Kilometer weit hört.")], vis=s5, title_out=0.1,
         licht=dict(x=960, y=500, r=900, rand=0.12), title=[("1997", 330, 960, 470, "Jahre", dict(anchor="m", out=3.05, count=(1997, 2005, 1.5, lambda v: f"{int(round(v))}"))), ("kein Monster", 210, 960, 470, "kein", dict(anchor="m", out=4.65)), ("Eis", 420, 960, 480, "Eis", dict(anchor="m", out=6.4)), ("5000 km", 260, 960, 200, "fünftausend", dict(anchor="m"))]),
    dict(lines=["Also alles harmlos? Dann schau mal, was da unten wirklich lebt."], vis=s6, licht=dict(x=960, y=480, r=1200, rand=0.35, kon=1.0),
         title=[("wirklich", 250, 960, 480, "wirklich", dict(anchor="m"))]),
    dict(lines=["Dieser Kalmar hat sechs Meter lange Arme. Weltweit wurde er erst rund zwei Dutzend Mal gesehen."], vis=s7, title_out=0.1, licht=dict(x=1050, y=480, r=1000, rand=0.18, kon=1.35, ziel=0.090),
         title=[("zwei Dutzend", 210, 120, 760, "zwei")]),
    dict(lines=["Und dieser Fisch hat kein Gesicht."], vis=s8, title_out=0.12, licht=dict(x=960, y=480, r=700, rand=0.2, kon=1.1, ziel=0.085), hold=0.3,
         title=[("kein", 230, 150, 420, "kein"), ("Gesicht", 230, 1800, 620, "Gesicht", dict(anchor="r"))]),
    dict(lines=["Stell dir vor, dein Bildschirm ist der Boden der Tiefsee. Dann haben wir bisher nur diesen Punkt gesehen."], vis=s9, title_out=-0.3, hold=0.3, licht=dict(x=960, y=520, r=1500, rand=0.8, kon=1.0, neb=0.08, e=1.0),
         title=[("Tiefsee", 280, 960, 470, "Tiefsee", dict(anchor="m", out=5.0)), ("diesen Punkt", 180, 130, 780, "nur")]),
    dict(lines=["Und etwa neun von zehn Arten im Meer haben noch nicht mal einen Namen."], vis=s10, title_out=0.0, licht=dict(x=960, y=500, r=1000, rand=0.12, ziel=0.092),
         title=[("9 von 10", 260, 960, 190, "neun", dict(anchor="m"))]),
    dict(lines=["Die Frage ist also nicht, was wir da unten noch finden."], vis=s11, licht=dict(x=1040, y=430, r=1000, rand=0.25, ziel=0.075), hold=0.7,
         title=[("was wir finden", 170, 960, 760, "was", dict(anchor="m"))]),
    dict(lines=["Sondern was uns da unten schon längst gesehen hat."], vis=s12, cut=True, tail=3.1, title_out=-2.9, licht=dict(x=960, y=500, r=900, rand=0.15, kon=1.25, ziel=0.11),
         title=[("längst", 200, 130, 170, "längst"), ("gesehen", 230, 1810, 750, "gesehen", dict(anchor="r"))]),
]
STILL = {0: (0.02, 0.05, 0.3, 0.5, 0.65, 0.85), 1: (0.35, 0.9), 2: (0.3, 0.9), 3: (0.15, 0.42, 0.62, 0.95), 4: (0.45, 0.8), 5: (0.2, 0.38, 0.55, 0.64, 0.95), 6: (0.35, 0.85), 7: (0.12, 0.45, 0.9), 8: (0.4, 0.85),
         9: (0.45, 0.95), 10: (0.05, 0.25, 0.4, 0.55, 0.7, 0.9), 11: (0.5,), 12: (0.1, 0.35, 0.62, 0.75, 0.95)}


def nass(x, SR, d=2.6, seed=2):
    """große dunkle Tiefe: gefaltet mit abfallendem, dumpfem Rauschen"""
    from scipy.signal import fftconvolve, butter, sosfilt
    rng = np.random.default_rng(seed)
    n = int(d * SR)
    r = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 2.1)
    r = sosfilt(butter(2, 1400, "low", fs=SR, output="sos"), r)
    y = fftconvolve(x, r)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def audio(fx, vo, S, total, add, SR):
    """echte Aufnahme: Bloops am Anfang, beim Namen und am Schluss; Hall dazu, damit es aus der Tiefe kommt"""
    from scipy.signal import butter, sosfiltfilt
    a = V.decode(os.path.join(V.ROOT, "assets", "sound", SND))
    a = sosfiltfilt(butter(2, 45, "high", fs=SR, output="sos"), a).astype(np.float32)
    a /= np.abs(a).max()

    def stueck(b, vor=0.10, nach=0.62, satt=1.8):
        x = a[int((b - vor) * SR):int((b + nach) * SR)].copy()
        n = int(0.05 * SR)
        x[:n] *= np.linspace(0, 1, n)
        x[-6 * n:] *= np.linspace(1, 0, 6 * n)
        x = np.tanh(x / np.abs(x).max() * satt)              # Obertöne, damit es auch das Handy abspielt
        return x.astype(np.float32)
    x1, x2 = stueck(B1), stueck(B2, satt=4.5)       # der zweite ist in der Aufnahme leiser

    def bloop(x, t, g):
        add(fx, x, t - 0.10, 0.86 * g)
        add(fx, nass(x, SR), t - 0.10, 0.42 * g)
    k = knalle(S[0])
    bloop(x2, k[0], 1.15)
    bloop(x1, k[1], 1.0)
    bloop(x2, k[2], 0.95)
    bloop(x1, S[4].t0 + S[4].end("Bl") + 0.15, 1.0)
    bloop(x1, S[-1].t0 + S[-1].end("hat") + 0.55, 1.0)
    bloop(x2, S[-1].t0 + S[-1].end("hat") + 1.75, 0.7)
    # leises Rauschen der Aufnahme im Hook
    n = int((S[0].dur + 0.8) * SR)
    r = np.tile(a[:int(2.6 * SR)], 4)[:n] * 0.05
    r *= np.interp(np.arange(n) / SR, [0, 0.05, S[0].dur - 0.4, S[0].dur + 0.7], [0, 1, 1, 0])
    add(fx, r.astype(np.float32), 0.0)
    # Eis reißt
    rng = np.random.default_rng(9)
    t0 = S[5].t0 + S[5].w("zerbricht")
    for dt, g, f in ((0.0, 0.5, 900), (0.13, 0.32, 1700), (0.34, 0.24, 1200), (0.62, 0.15, 2200)):
        n = int(0.55 * SR)
        t = np.arange(n) / SR
        y = rng.normal(0, 1, n) * np.exp(-t * 11) * (0.4 + 0.6 * (rng.random(n) < 0.02))
        y = sosfiltfilt(butter(2, [90, f], "band", fs=SR, output="sos"), y)
        add(fx, (y / np.abs(y).max()).astype(np.float32), t0 + dt, g)
