"""Saturn – Ton-Hook mit echter Cassini-Aufnahme (NASA PIA07966)."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
from wide import W, H, fin, ease, lerp, clamp, asset, proj

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
FADE_OUT = 0.5
LOWER = ("das was es sie ein eine der die dieser wenn bis und aber von hier aus oben am an seit warum kann sein seine "
         "womöglich jede fast breiter größer er seitdem nach dass fällst aufgenommen wir")
SND = "saturn_cassini.wav"
A0, B0 = 22.6, 56.6     # Ausschnitt am Anfang / am Ende (s in der Aufnahme)


def sat(c, cam, target=(0, 0, 0), fov=30, light=(1, 0.35, 0.8), gain=1.35, tint=(1.0, 0.95, 0.88), ring=True, s=0.75, maxw=None, ss=2, spin=0.1, **k):
    c.over(rt.planet(W, H, asset("8k_saturn", maxw), cam, target, fov=fov, light=light, flat=0.098, spin=spin,
                     ring=V.saturn_ring() if ring else None, ss=ss, **k), gain=gain, sat=s, tint=tint)


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """unscharfer Blick durchs Teleskop, Bild 'zittert' wie echte Luftunruhe"""
    c.fog(960, 420, 1100, (0.17, 0.17, 0.20))
    j = lambda q: math.sin(t * 7.1 + q) * 1.6 + math.sin(t * 17.3 + q * 2.1) * 1.0
    d = lerp(14.6, 10.8, u ** 0.9)
    s = V.C()
    s.over(rt.planet(W, H, asset("8k_saturn", 1024), (1.2, d * 0.36, d * 0.93), fov=30, light=(0.5, 0.7, 1), flat=0.098,
                     ring=V.saturn_ring(), roll=-0.36, cx=1010 + j(0), cy=500 + j(2)), gain=1.05, sat=1.15, tint=(1.0, 0.86, 0.66))
    s.blur(7.5 + 1.2 * math.sin(t * 5))
    c.img += s.img
    a = fin(t, S.end("Saturn") + 0.1, 0.7)
    V.scope(c, SND, A0 + t, 850, 130, 0.55 * a, 0.045)
    c.label("Ton an", 960, 1000, 34, 0.55 * a * (1 - fin(t, S.dur - 1.0, 0.5)), track=0.28)


def s1(c, u, t, S):
    c.photo("PIA17172", 1.0 + 0.12 * u, 0.5, 0.47, 1.25, 0.6, gamma=0.8)
    c.fog(960, 540, 900, (0.08, 0.08, 0.10))
    for i in range(9):
        r = (t * 330 + i * 190) % 1710
        c.circle(960, 540, 130 + r, 0.42 * (1 - r / 1710) * fin(t, 0.1, 0.6), 2, ry=(130 + r) * 0.62)


def s2(c, u, t, S):
    c.photo("PIA22767", 1.05 + 0.10 * u, 0.36 + 0.03 * u, 0.5, 1.15, 0.45)
    a = fin(t, 0.2, 0.6)
    z = 1080 / 1097 * (1.05 + 0.10 * u)          # Antenne der Sonde im Bild verfolgen
    x, y = 960 + (941 - 2600 * (0.36 + 0.03 * u)) * z, 540 + (527 - 548.5) * z
    for i in range(5):
        r = (t * 190 + i * 120) % 600
        c.circle(x, y, 40 + r, 0.4 * a * (1 - r / 600), 2)


def s3(c, u, t, S):
    c.fog(960, 520, 900, (0.13, 0.13, 0.145))
    c.stars(260, 3, 0.55, dx=-t * 6)
    sat(c, (3.0, 3.2, 20 - 1.8 * t), fov=26, roll=0.08, light=(-1, 0.4, 0.75), s=0.35, maxw=2048)


def s4(c, u, t, S):
    c.fog(400, 300, 900, (0.12, 0.12, 0.14))
    a = lerp(-0.55, -0.2, u)
    sat(c, (2.35 * math.cos(a), 0.30 - 0.12 * u, 2.35 * math.sin(a) + 0.9), (0.0, 0.10, -0.15), fov=52, light=(0.4, 0.45, -0.7),
        gain=1.7, s=0.5)


def s5(c, u, t, S):
    """Sturz durch die Wolken"""
    q = t / S.dur
    v = lerp(1.15, 0.30, ease(q))
    n = V.noise2(1400, 2600, 420, 5)
    n2 = V.noise2(1400, 2600, 160, 9)
    for m, sp, g, zz in ((n, 330, 0.85, 1.0), (n2, 820, 0.45, 1.5)):
        o = int(t * sp) % 1500
        crop = m[o:o + 1080, :1400]
        big = V.cv2.resize(crop, (W, H), interpolation=V.cv2.INTER_LINEAR)
        big = np.clip((big - 0.35) * 1.9, 0, 1) ** 1.6
        c.img += big[..., None] * np.array([1.0, 0.80, 0.55], np.float32) * g * v
    rng = np.random.default_rng(2)
    for i in range(46):     # vorbeirauschende Streifen
        x = rng.random() * W
        y = 1300 - ((t * rng.uniform(1700, 3000) + rng.random() * 1700) % 1700)
        c.line(x, y, x, y + rng.uniform(80, 260), 0.10 + 0.16 * rng.random(), 2)
    # fallender Mensch vor dem letzten Licht
    x, y = 960 + 24 * math.sin(t * 2.2), 500 + 14 * math.sin(t * 3.1)
    c.glow(x, y - 60, 520, (1.0, 0.80, 0.56), lerp(0.85, 0.16, max(0.0, q) ** 0.8), 1.5)
    s = lerp(1.9, 0.95, q) * (1 - 0.35 * fin(t, S.w("Druck"), 1.0))
    person(c, x, y, 120 * s, t * 0.9)
    k = fin(t, S.w("Druck"), 1.1)
    for i in range(4):
        r = lerp(620 + i * 120, 95 + i * 26, k)
        c.circle(x, y, r, 0.5 * k * (1 - i * 0.18), 2)
    c.dim(0.0)
    p = 10 ** (6.0 * ease(q))
    txt = f"{int(round(p, -max(0, int(math.log10(max(1, p))) - 1))):,}".replace(",", ".") + " bar"
    c.label(txt, 1780, 540, 58, 0.9 * fin(t, 0.6, 0.5), "rm", "Montserrat-300")
    c.label("Druck", 1780, 480, 30, 0.6 * fin(t, 0.6, 0.5), "rm")
    c.line(1810, 200, 1810, 880, 0.35, 2)
    c.dot(1810, lerp(200, 880, q), 7, 1.0)


def person(c, x, y, s, a):
    """Silhouette im freien Fall: verjüngte Glieder, weich verrundet"""
    J = dict(h=(0.01, -0.40), n=(0, -0.27), c=(0, -0.16), p=(0.01, 0.07), ls=(-0.095, -0.22), rs=(0.095, -0.22), le=(-0.25, -0.24),
             re=(0.24, -0.15), lh=(-0.34, -0.40), rh=(0.40, -0.24), lp=(-0.05, 0.09), rp=(0.06, 0.09), lk=(-0.14, 0.27),
             rk=(0.17, 0.22), lf=(-0.27, 0.43), rf=(0.13, 0.45))
    ca, sa = math.cos(a), math.sin(a)
    R = int(s * 0.75) + 8
    lay = np.zeros((2 * R, 2 * R), np.uint8)
    q = {k: (R + (p[0] * ca - p[1] * sa) * s, R + (p[0] * sa + p[1] * ca) * s) for k, p in J.items()}

    def limb(a_, b_, w0, w1):
        (x0, y0), (x1, y1) = q[a_], q[b_]
        d = math.hypot(x1 - x0, y1 - y0) + 1e-6
        nx, ny = -(y1 - y0) / d, (x1 - x0) / d
        w0, w1 = w0 * s / 2, w1 * s / 2
        pts = np.array([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1), (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)])
        V.cv2.fillConvexPoly(lay, (pts * 16).astype(np.int32), 255, V.cv2.LINE_AA, 4)
        for (xx, yy), w in ((q[a_], w0), (q[b_], w1)):
            V.cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(w * 16), 255, -1, V.cv2.LINE_AA, 4)
    limb("c", "p", 0.20, 0.145)
    limb("ls", "rs", 0.085, 0.085)
    limb("n", "c", 0.07, 0.19)
    for a_, b_, w0, w1 in (("ls", "le", 0.075, 0.055), ("le", "lh", 0.055, 0.032), ("rs", "re", 0.075, 0.055), ("re", "rh", 0.055, 0.032),
                           ("lp", "lk", 0.11, 0.075), ("lk", "lf", 0.075, 0.042), ("rp", "rk", 0.11, 0.075), ("rk", "rf", 0.075, 0.042)):
        limb(a_, b_, w0, w1)
    hx, hy = q["h"]
    V.cv2.ellipse(lay, (int(hx * 16), int(hy * 16)), (int(0.062 * s * 16), int(0.08 * s * 16)), math.degrees(a), 0, 360, 255, -1, V.cv2.LINE_AA, 4)
    m = V.cv2.GaussianBlur(lay.astype(np.float32) / 255, (0, 0), max(0.8, s * 0.016))
    m = np.clip((m - 0.32) * 2.6, 0, 1)
    M = np.array([[1, 0, x - R], [0, 1, y - R]], np.float32)
    m = V.cv2.warpAffine(m, M, (W, H))[..., None] * 0.94
    c.img = c.img * (1 - m) + np.array([0.03, 0.026, 0.022], np.float32) * m


def s6(c, u, t, S):
    c.photo("PIA14944", 1.12 + 0.16 * u, 0.5, 0.5, 1.05, 0.55, rot=-t * 5.0, tint=(1.0, 0.9, 0.85))
    rng = np.random.default_rng(4)
    for i in range(60):      # Wind auf Bahnen
        r = 200 + rng.random() * 900
        a0 = rng.random() * 360 + t * (150 - r * 0.08)
        c.circle(960, 540, r, 0.20 + 0.2 * rng.random(), 2, u=0.03 + 0.04 * rng.random(), ry=r * 0.92, a0=a0)


def hexpts(x, y, r, rot=0.0):
    a = np.radians(np.arange(0, 361, 60) + rot)
    return np.stack([x + np.cos(a) * r, y + np.sin(a) * r], 1)


def s7(c, u, t, S):
    """Falschfarben-Blick auf den Nordpol, Sechseck wird nachgezeichnet, dann zwei Erden davor"""
    c.fog(960, 540, 900, (0.10, 0.10, 0.13))
    z = 1.0 + 0.05 * u
    R = 530 * z
    cx = 960
    c.photo("PIA17652", 1.0, 0.5, 0.5, 1.15, 0.6, fit="contain", box=(1060 * z, 1060 * z), soft=0, rot=t * 2.0, mode="add")
    tt = S.w("Sechseck")
    k = clamp((t - tt + 0.35) / 1.1)
    p = hexpts(cx, 540, R * 0.765, 4.8 + t * 2.0)
    n = 6 * ease(k)
    pts = [p[0]]
    for i in range(6):
        if n > i:
            f = min(1, n - i)
            pts.append(p[i] * (1 - f) + p[i + 1] * f)
    if k > 0:
        c.poly(np.array(pts), 1.0, 5, glow=1.2)
    b = fin(t, S.w("breiter") - 0.15, 0.7)
    if b > 0:
        c.dim(0.45 * b)
        c.poly(p, 0.8, 4, glow=0.9)
        re = R * 0.765 * 12742 / 30000
        for i, sg in enumerate((-1, 1)):
            x = cx + sg * re * 1.02 + sg * (1 - b) * 900
            e = rt.planet(W, H, asset("8k_earth_daymap", 4096), (0, 0.35, 8), fov=2 * math.degrees(math.atan(540 / (re * 8))) * 1.0,
                          light=(0.6, 0.4, 1), clouds=asset("8k_earth_clouds", 4096), spin=0.02 + 0.42 * i + t * 0.01, atmo=0.8,
                          cx=x, cy=540, ss=1)
            c.over(e, 1.25, 0.8, alpha=1)


def s8(c, u, t, S):
    c.photo("PIA14946", 1.02 + 0.22 * u, 0.5, 0.52, 1.05, 0.5, tint=(1.0, 0.94, 0.86))
    c.dim(0.12)


def s9(c, u, t, S):
    """Dipol-Feldlinien in 3D um den Planeten"""
    c.fog(960, 540, 950, (0.11, 0.11, 0.13))
    c.stars(160, 8, 0.4)
    cam = (0.0, 1.6 - 0.5 * u, 11.5 - 1.2 * u)
    g = fin(t, 0.15, 1.6)
    th = np.linspace(0.05, np.pi - 0.05, 90)
    front, back = [], []
    for L in (1.7, 2.5, 3.6, 5.2):
        for a in np.arange(0, 6.283, 6.283 / 10) + t * 0.12:
            r = L * np.sin(th) ** 2
            ok = r > 0.93
            P = np.stack([r * np.sin(th) * np.cos(a), r * np.cos(th), r * np.sin(th) * np.sin(a)], 1)[ok]
            x, y, _ = proj(P, cam, fov=34)
            n = max(2, int(len(x) * g))
            (front if math.sin(a) > 0 else back).append((np.stack([x, y], 1)[:n], L))
    for p, L in back:
        c.poly(p, 0.16, 2)
    sat(c, cam, fov=34, light=(-0.8, 0.5, 0.8), s=0.4, maxw=2048, gain=1.2)
    for p, L in front:
        c.poly(p, 0.42, 2)
    x, y, _ = proj([(0, -4.2 * g, 0), (0, 4.2 * g, 0)], cam, fov=34)
    c.line(x[0], y[0], x[1], y[1], 0.9, 3, glow=0.9)


def s10(c, u, t, S):
    """Mond wird in der Umlaufbahn zerrissen und verteilt sich zum Ring"""
    c.fog(960, 560, 950, (0.11, 0.11, 0.13))
    c.stars(220, 5, 0.45)
    cam = (0.4, 3.1, 7.4)
    tb = S.w("zerrissen") - 0.75
    rng = np.random.default_rng(3)
    n = 5200
    rr = 1.95 + rng.normal(0, 0.10, n) * 0.5
    ph = rng.normal(0, 0.035, n)
    a_m = -2.35 + 0.42 * t                     # Winkel des Mondes
    tau = max(0.0, t - tb)
    spread = 1 - math.exp(-tau * 1.3)
    r = 1.95 + (rr - 1.95) * (1 + 7.5 * spread)
    a = a_m + ph * (1 + 5 * spread) - (r - 1.95) * 2.6 * tau * 1.5 + rng.normal(0, 0.55, n) * spread * tau * 0.55
    yv = rng.normal(0, 0.035, n) * (1 - 0.85 * spread)
    P = np.stack([r * np.cos(a), yv, r * np.sin(a)], 1)
    ok = (r > 1.25) & (r < 2.6)
    x, y, z = proj(P, cam, fov=36)
    behind = P[:, 2] < 0
    d0 = np.hypot(x - 960, y - 540)
    sz = 1.0 + 1.3 * rng.random(n) ** 3
    vis = fin(t, tb - 0.05, 0.25)
    lit = 0.5 + 0.5 * rng.random(n)
    if vis > 0:
        m = ok & behind
        c.dots(x[m], y[m], sz[m], lit[m] * vis * 0.8, (1, 0.95, 0.88))
    sat(c, cam, fov=36, ring=False, light=(-0.7, 0.45, 0.75), s=0.45, maxw=2048, gain=1.25)
    if vis > 0:
        m = ok & ~behind
        c.dots(x[m], y[m], sz[m], lit[m] * vis, (1, 0.95, 0.88))
    if t < tb + 0.35:
        X, Y, _ = proj([(1.95 * math.cos(a_m), 0, 1.95 * math.sin(a_m))], cam, fov=36)
        k = 1 - fin(t, tb, 0.35)
        sh = 1 + 0.05 * math.sin(t * 60) * fin(t, tb - 0.8, 0.8)
        h = V.rockmap(3)
        c.over(rt.rock(W, H, h, (0.6 + t * 0.4, 0.4, 5.0), light=(-0.7, 0.5, 0.6), fov=60 / 1.0, cx=float(X[0]), cy=float(Y[0]),
                       shape=(0.36 * sh, 0.33, 0.33)), 1.3 * k, 0.5, alpha=k)
        if t > tb - 0.1:
            c.glow(float(X[0]), float(Y[0]), 120, (1, 0.9, 0.8), 0.9 * math.sin(math.pi * clamp((t - tb + 0.1) / 0.5)), 1)


def s11(c, u, t, S):
    """Ringregen: Teilchen fallen vom Ring auf den Planeten"""
    c.fog(500, 260, 900, (0.10, 0.10, 0.13))
    cam, tg = (1.0, 0.62, 2.55), (0.15, 0.12, 0)
    sat(c, (cam[0] - 0.12 * u, cam[1], cam[2]), tg, fov=50, light=(-0.6, 0.55, 0.7), gain=1.3, s=0.45)
    rng = np.random.default_rng(6)
    n = 420
    a = rng.uniform(0.2, 2.9, n)
    k = (t * rng.uniform(0.28, 0.6, n) + rng.random(n)) % 1
    for o, vv in ((0.0, 0.85), (0.018, 0.5), (0.036, 0.25)):
        kk = np.clip(k - o, 0, 1)
        r = 1.42 - 0.42 * kk
        yy = 0.42 * np.sin(kk * np.pi / 2) ** 2 * np.sign(rng.random(n) - 0.35)
        P = np.stack([r * np.cos(a) * np.sqrt(np.maximum(0.05, 1 - yy ** 2 * 0.8)), yy, r * np.sin(a) * np.sqrt(np.maximum(0.05, 1 - yy ** 2 * 0.8))], 1)
        x, y, _ = proj(P, (cam[0] - 0.12 * u, cam[1], cam[2]), tg, fov=50)
        c.dots(x, y, 1.7, vv * np.sin(np.pi * k) * fin(t, 0.2, 0.8), (0.8, 0.92, 1.0))


def s12(c, u, t, S):
    tb = S.w("stürzen") + 0.25
    if t < tb:
        q = t / tb
        c.photo("PIA21439", 1.02 + 0.10 * q, 0.55, 0.5, 1.15, 0.45)
        return
    q = (t - tb)
    c.fog(960, 1000, 1100, (0.13, 0.12, 0.11))
    c.stars(200, 9, 0.5)
    sat(c, (0.0, 0.95, 1.55), (0, 0.72, 0), fov=52, ring=False, light=(-1, 0.45, 0.15), gain=1.25, s=0.45)
    k = clamp(q / 3.0)
    x0, y0, x1, y1 = 260, 120, 1240, 560
    x, y = lerp(x0, x1, k), lerp(y0, y1, k ** 1.25)
    g = 1 - fin(q, 2.7, 0.5)
    rng = np.random.default_rng(int(q * 30))
    for i in range(70):          # glühende Spur
        o = i / 70 * min(k, 0.42)
        kk = k - o
        xx, yy = lerp(x0, x1, kk), lerp(y0, y1, max(0, kk) ** 1.25)
        w = (1 - i / 70)
        c.dot(xx + rng.normal(0, 1.5 + i * 0.05), yy + rng.normal(0, 1.5 + i * 0.05), 1.2 + 4.2 * w * k ** 0.5, 0.95 * w ** 1.6 * g, (1.0, 0.72, 0.42), glow=0)
    c.glow(x, y, 26 + 30 * k, (1.0, 0.82, 0.6), 1.5 * g, 2)
    c.glow(x, y, 160, (1.0, 0.6, 0.35), 0.55 * g * k, 1)
    for i in range(14):          # Bruchstücke
        r2 = np.random.default_rng(i)
        dt = max(0, q - 1.1 - i * 0.07)
        if dt > 0:
            c.dot(x - dt * r2.uniform(60, 240), y - dt * r2.uniform(20, 120) + r2.normal(0, 20) * dt, 2.6, 0.9 * g * math.exp(-dt * 0.8), (1, 0.75, 0.5), glow=0)


def s13(c, u, t, S):
    c.fog(960, 460, 1000, (0.11, 0.11, 0.13))
    c.stars(300, 12, 0.6, dx=t * 5)
    d = 7.6 + 0.75 * t
    a = 2.35
    c.title()
    sat(c, (d * math.sin(a), d * 0.22, d * math.cos(a)), (0, 0, 0), fov=34, roll=-0.25, light=(0.25, 0.32, 1.0), gain=1.7, s=0.5, cx=960, cy=610)
    q = fin(t, S.end("sendet") - 0.2, 0.8)
    V.scope(c, SND, B0 + (t - S.end("sendet")), 850, 130, 0.65 * q, 0.045)


kmh = lambda v: f"{int(round(v / 10) * 10):,}".replace(",", ".")

SHOTS = [
    dict(lines=["Das ist Saturn."], hold=5.3, vis=s0, title_out=-3.6,
         title=[("Das", 132, 150, 330, "Das", dict(fade=0.12)), ("ist", 104, 176, 446, "ist"), ("Saturn", 236, 330, 490, "Saturn")]),
    dict(lines=["Was du gerade gehört hast, ist echt."], vis=s1, title_out=0.9,
         title=[("echt", 270, 960, 470, "echt", dict(anchor="m"))]),
    dict(lines=["Das sind Radiowellen von Saturn. Aufgenommen von der Raumsonde Cassini, und für uns hörbar gemacht."], vis=s2,
         title=[("Cassini", 190, 1040, 300, "Cassini")]),
    dict(lines=["Von hier aus wirkt er ruhig. Fast friedlich."], vis=s3, title_out=0.8,
         title=[("ruhig", 190, 170, 260, "ruhig"), ("fast", 104, 330, 830, "Fast"), ("friedlich", 210, 540, 800, "friedlich")]),
    dict(lines=["Aber das täuscht."], vis=s4, cut=True),
    dict(lines=["Dieser Planet hat keinen Boden. Fällst du hinein, dann fällst du immer weiter. Bis dich der Druck zerquetscht."], vis=s5, licht=dict(r=820, rand=0.32, kon=1.3, ziel=0.135),
         title=[("kein", 130, 150, 250, "keinen", dict(out=4.2)), ("Boden", 230, 260, 400, "Boden", dict(out=4.2))]),
    dict(lines=["Oben rasen Winde mit bis zu 1.800 Kilometern pro Stunde."], vis=s6,
         title=[("1.800", 330, 960, 440, "1.800", dict(anchor="m", count=(0, 1800, 1.1, kmh))),
                ("km/h", 130, 960, 660, "Kilometern", dict(anchor="m"))]),
    dict(lines=["Und an seinem Nordpol ist etwas, das kein Mensch erwartet hat: ein riesiges Sechseck.", "Breiter als zwei Erden."], vis=s7,
         title=[("Sechseck", 210, 960, 540, "Sechseck", dict(anchor="m", out=7.05)),
                ("2 ×", 230, 1560, 430, "zwei"), ("Erde", 130, 1560, 610, "zwei")]),
    dict(lines=["Warum es seit Jahrzehnten nicht verschwindet, kann bis heute niemand sicher erklären."], vis=s8, licht=dict(x=820, y=600, r=640, rand=0.12, kon=1.35),
         title=[("Warum", 150, 170, 270, "Warum"), ("niemand", 230, 420, 560, "niemand"), ("weiß es", 130, 900, 720, "sicher")]),
    dict(lines=["Sein Magnetfeld ist so perfekt ausgerichtet, dass es nach unserer Theorie gar nicht existieren dürfte."], vis=s9,
         title=[("zu", 120, 1310, 170, "perfekt"), ("perfekt", 185, 1190, 300, "perfekt")]),
    dict(lines=["Und seine Ringe? Womöglich die Überreste eines Mondes, den Saturn zerrissen hat."], vis=s10, title_out=1.5,
         title=[("zerrissen", 240, 960, 210, "zerrissen", dict(anchor="m"))]),
    dict(lines=["Aber sie verschwinden. Jede halbe Stunde regnet ein ganzes Olympiabecken voll Wasser auf den Planeten."], vis=s11,
         title=[("Ringregen", 220, 960, 210, "regnet", dict(anchor="m"))]),
    dict(lines=["2017 ließ die NASA Cassini absichtlich in Saturn stürzen. Sie sendete, bis sie verglühte."], vis=s12, licht=dict(r=820, rand=0.28, kon=1.35, ziel=0.115),
         title=[("2017", 280, 150, 270, 0.1, dict(out=2.4)), ("bis zuletzt", 170, 1000, 250, "sendete")]),
    dict(lines=["Seitdem ist dort keine Sonde mehr. Aber Saturn sendet immer noch."], vis=s13, tail=4.2, lead=0.1,
         title=[("er sendet", 150, 960, 200, "Saturn", dict(anchor="m")), ("immer noch", 220, 960, 370, "immer", dict(anchor="m"))]),
]
STILL = {0: (0.12, 0.6), 5: (0.2, 0.55, 0.92), 7: (0.45, 0.62, 0.9), 10: (0.4, 0.8, 0.97), 12: (0.2, 0.6, 0.85), 13: (0.45, 0.85)}


def audio(fx, vo, S, total, add, SR):
    a = V.decode(os.path.join(V.ROOT, "assets", "sound", SND))
    h = S[0].dur
    n = int((h + 1.2) * SR)
    x = a[int(A0 * SR):int(A0 * SR) + n].copy()
    t = np.arange(len(x)) / SR
    e = S[0].end("Saturn")
    x *= np.interp(t, [0, 0.05, e, e + 0.5, h - 0.4, h + 1.1], [0, 0.10, 0.16, 0.62, 0.62, 0]).astype(np.float32)
    add(fx, x, 0.0)
    s = S[-1]
    t0 = s.t0 + s.end("sendet")
    n = int((total - t0) * SR)
    x = a[int(B0 * SR):int(B0 * SR) + n].copy()
    t = np.arange(len(x)) / SR
    x *= np.interp(t, [0, 0.9, 1.4, n / SR - 0.5, n / SR], [0, 0.12, 0.6, 0.55, 0]).astype(np.float32)
    add(fx, x, t0)
