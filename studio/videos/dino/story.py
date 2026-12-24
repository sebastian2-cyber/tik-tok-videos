"""Was, wenn der Dino-Asteroid die Erde verfehlt hätte?"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
from wide import W, H, fin, ease, lerp, clamp, asset, proj, llh

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.10
FADE_OUT = 0.6
LOWER = ("waren was das ist es er ein eine der die dieser wenn bis und aber mit von so fast drei vor laut auf uns unsere kaum erst "
         "ohne sie größer klüger genau zwanzigmal dort hier vielleicht wären ganze klein versteckt über ein")
CHX = (21.4, -89.5)
SMOKE = (0.12, 0.115, 0.125)


def earth(c, cam, target=(0, 0, 0), fov=30, light=(1, 0.4, 0.4), gain=1.25, s=0.55, spin=0.0, tint=(1, 1, 1.03), night=False, clouds=True, ss=2, **k):
    k.setdefault("atmo", 0.9)
    k.setdefault("spec", 0.45)
    c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, target, fov=fov, light=light, spin=spin, ss=ss,
                     clouds=asset("8k_earth_clouds") if clouds else None, night=asset("8k_earth_nightmap") if night else None, **k),
           gain=gain, sat=s, tint=tint)


def rock(c, x, y, size, t, light=(1, 0.4, 0.3), gain=1.45, seed=3, step=1, alpha=1.0):
    """Asteroid mit Durchmesser size (px) an x,y"""
    d = 5.0
    f = 2 * math.degrees(math.atan(540 / (size / 2 * d)))
    a = t * 0.35 + 0.8
    ca, sa = math.cos(a), math.sin(a)
    L = rt.norm(light)
    cam = (d * sa, d * 0.25 * math.cos(a * 0.7), d * ca)      # Kamera kreist = Stein dreht sich, Licht mitdrehen
    R, U, F = rt.basis(cam, (0, 0, 0))
    Lw = R * L[0] + U * L[1] - F * L[2]
    if f < 178:
        c.over(rt.rock(W, H, V.rockmap(seed), cam, light=Lw, fov=f, cx=x, cy=y, step=step, ambient=0.02), gain, 0.5, alpha=alpha)


def smoke(c, t, v=1.0, rgb=(0.16, 0.14, 0.13), seed=5, sp=60, lo=0.35, dark=0.0):
    n = V.noise2(2600, 1400, 520, seed)
    o = int(t * sp) % 680
    m = np.clip((n[100:1180, o:o + W] - lo) * 2.0, 0, 1)[..., None]
    if dark:
        c.img *= 1 - m * dark
    c.img += m * np.array(rgb, np.float32) * v


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Asteroid zieht nah an der Kamera vorbei auf die Erde zu – und daneben vorbei"""
    c.fog(1200, 400, 1000, (0.11, 0.11, 0.135))
    c.stars(420, 3, 0.6, dx=-t * 6)
    m = llh(15, -75)
    cam = m * 3.4 + np.array([0, 0.9, 0])
    earth(c, cam, (0, 0, 0), fov=36, light=np.cross([0, 1, 0], m) * 1.0 + m * 0.55 + np.array([0, 0.3, 0]), cx=1330, cy=600, spin=t * 0.003)
    k = clamp((t + 0.35) / (S.dur + 0.35))
    x = lerp(120, 1960, k ** 1.25)
    y = lerp(900, 60, k ** 0.9)
    size = lerp(760, 60, ease(k) ** 0.8)
    P = [(lerp(120, 1960, q ** 1.25), lerp(900, 60, q ** 0.9)) for q in np.linspace(k, 1.0, 40)]
    for i in range(0, 38, 2):
        c.line(*P[i], *P[i + 1], 0.5 * fin(t, 0.3, 0.6), 2)
    rock(c, x, y, size, t * 1.6, light=(0.9, 0.45, 0.35))


def s1(c, u, t, S):
    """Einschlag"""
    ti = S.w("trifft") + 0.05
    m = llh(CHX[0] + 3, CHX[1] + 14)
    c.fog(960, 540, 1000, SMOKE)
    c.stars(300, 5, 0.5)
    d = lerp(2.75, 2.55, u)
    cam = m * d
    sh = 0
    if t > ti:
        q = t - ti
        sh = 26 * math.exp(-q * 2.2)
    ox, oy = sh * math.sin(t * 61), sh * math.sin(t * 47 + 1)
    kw = dict(fov=38, cx=1220 + ox, cy=560 + oy)
    earth(c, cam, (0, 0, 0), light=m * 0.7 + np.array([0, 0.5, 0]) - np.cross([0, 1, 0], m) * 0.55, gain=1.1, **kw)
    P = llh(*CHX)
    x, y, _ = proj([P], cam, fov=38, cx=kw["cx"], cy=kw["cy"])
    x, y = float(x[0]), float(y[0])
    if t < ti:
        k = max(0.0, t / ti)
        xx, yy = lerp(-160, x, k ** 1.4), lerp(-120, y, k ** 1.4)
        for i in range(26):
            q = max(0, k - i * 0.012) ** 1.4
            c.dot(lerp(-160, x, q), lerp(-120, y, q), 7 * (1 - i / 28), 0.9 * (1 - i / 26) ** 1.5, (1, 0.75, 0.45), glow=0)
        c.glow(xx, yy, 40, (1, 0.85, 0.6), 1.4)
        return
    q = t - ti
    for w, g, v in ((0.0, 1.0, 0.24), (0.25, 0.6, 0.20), (0.6, 0.4, 0.15)):   # Druckwellen über die Kugel
        a = (q - w) * v
        if a > 0.01:
            R = V.cap_ring(P, a)
            X, Y, Z = proj(R, cam, fov=38, cx=kw["cx"], cy=kw["cy"])
            vis = (R @ (cam / np.linalg.norm(cam))) > 1 / np.linalg.norm(cam)
            seg = []
            for i in range(len(X)):
                if vis[i]:
                    seg.append((X[i], Y[i]))
                elif len(seg) > 1:
                    c.poly(seg, 0.9 * g * math.exp(-a * 1.2), 5, (1, 0.72, 0.42), glow=1.3)
                    seg = []
                else:
                    seg = []
            if len(seg) > 1:
                c.poly(seg, 0.9 * g * math.exp(-a * 1.2), 5, (1, 0.72, 0.42), glow=1.3)
    r = 40 + 150 * (1 - math.exp(-q * 1.4))
    c.glow(x, y, r, (1, 0.62, 0.30), 1.6 * math.exp(-q * 0.35), 1.6)
    c.glow(x, y, r * 0.45, (1, 0.93, 0.8), 2.4 * math.exp(-q * 0.5), 2)
    rng = np.random.default_rng(8)
    n = 260
    a, v = rng.uniform(0, 6.28, n), rng.uniform(60, 420, n)
    rr = v * (1 - np.exp(-q * 1.1))
    c.dots(x + np.cos(a) * rr, y + np.sin(a) * rr * 0.9 - 40 * q, 1.2 + 1.6 * rng.random(n), 0.95 * np.exp(-q * 0.55) * rng.random(n), (1, 0.72, 0.42))
    if q < 0.35:
        c.img += (1 - q / 0.35) ** 2 * 1.3


def s2(c, u, t, S):
    """Brocken über einer Stadt bei Nacht, dann Geschwindigkeit"""
    tb = S.w("Zwanzigmal") - 0.2
    if t < tb:
        c.photo("iss070e062746", 1.25 + 0.06 * u, 0.42, 0.72, 0.75, 0.35)
        rock(c, 960 - 30 * t, 380 + 8 * t, 1050, t * 0.5, light=(-0.5, 0.75, 0.35), gain=1.35)
        return
    q = t - tb
    c.fog(1200, 420, 900, SMOKE)
    c.warp(q, 2.0, 700, 5, 1.0, 1500, 250)
    j = math.sin(q * 50) * 4
    rock(c, 880 + j, 600 + math.sin(q * 41) * 4, 620, t * 0.9, light=(0.85, 0.7, 0.1), gain=1.5)
    c.glow(1120, 430, 260, (1, 0.62, 0.32), 0.55, 1)


def s3(c, u, t, S):
    """Himmel verdunkelt sich"""
    k = clamp((t - 0.3) / (S.dur * 0.8))
    c.photo("GSFC_20171208_Archive_e000888", 1.06 + 0.10 * u, 0.55, 0.5, lerp(1.0, 0.16, ease(k)), 0.45)
    c.flare(1330, 300, lerp(1.5, 0.6, k), lerp(1.0, 0.06, ease(k)), (1.0, 0.8, 0.6))
    smoke(c, t + 5, lerp(0.45, 0.22, k), (0.30, 0.26, 0.24), 5, 70, lerp(0.62, 0.25, k), dark=0.75)
    rng = np.random.default_rng(3)
    n = 150      # Ascheflocken
    x = (rng.random(n) * W + 40 * np.sin(t + rng.random(n) * 6)) % W
    y = (rng.random(n) * H + t * rng.uniform(40, 150, n)) % H
    c.dots(x, y, 1.2 + 2.2 * rng.random(n) ** 2, 0.55 * rng.random(n) * k, (0.85, 0.82, 0.8))


def s4(c, u, t, S):
    c.fog(960, 520, 900, (0.10, 0.10, 0.11))
    c.photo("frontis", 1.0 + 0.10 * u, 0.5, 0.5, 0.92, 0.0, gamma=1.7, box=(1500, 1000), soft=190, tint=(1.0, 0.95, 0.88), crop=(0.03, 0.03, 0.97, 0.97))
    smoke(c, t, 0.22, (0.3, 0.27, 0.25), 9, 50, 0.5)


def s5(c, u, t, S):
    """Karte der Yucatán-Halbinsel, Fadenkreuz auf den Krater"""
    z = lerp(1.02, 1.34, ease(u))
    fx, fy = 0.408, 0.218
    cw, ch = 2290, 1300
    s = max(W / cw, H / ch) * z
    dst = (lerp(820, 960, ease(u)), lerp(236, 308, ease(u)))
    c.photo("PIA03381", z, fx, fy, 0.80, 0.42, crop=(0.045, 0.505, 1, 1), dst=dst, gamma=1.15, tint=(1.0, 0.92, 0.85))
    c.fog(960, 540, 1000, (0.03, 0.03, 0.04))
    k = ease((t - S.w("traf") + 0.2) / 0.9)
    r = 0.355 * cw * s / 1.02 * 0.96
    x, y = dst
    if k > 0:
        rr = lerp(r * 2.2, r, k)
        c.circle(x, y, rr, 0.95 * k, 4, (1.0) * k, glow=0.8)
        for sg in (-1, 1):
            c.line(x + sg * rr * 1.03, y, x + sg * (rr + 900), y, 0.4 * k, 2)
            c.line(x, y + sg * rr * 1.03, x, y + sg * (rr + 900), 0.4 * k, 2)
        c.dot(x, y, 7, k)


def s6(c, u, t, S):
    """schwarzer Rauch schießt aus dem Boden"""
    n1, n2 = V.noise2(2600, 2600, 420, 21), V.noise2(2600, 2600, 180, 22)
    c.fog(960, 1080, 1000, (0.62, 0.30, 0.11), 1.0, 640)
    o1, o2 = int(t * 420) % 1400, int(t * 720) % 1400
    a = n1[o1:o1 + H, 300:300 + W] * 0.6 + n2[o2:o2 + H, 300:300 + W] * 0.4
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    w = 260 + (H - yy) * 0.62
    f = np.exp(-((xx - 960 + 60 * np.sin(yy / 170 + t * 2)) / w) ** 2 * 1.6)
    top = np.clip((yy - lerp(900, -500, ease(t / 1.6))) / 260, 0, 1)
    m = np.clip((a * 1.15 + f * 0.75 - 0.92) * 3.2, 0, 1) * top
    glow = np.clip((yy - 520) / 700, 0, 1)
    shade = np.clip((a - 0.33) * 0.85, 0, 1)
    col = shade[..., None] * np.array([0.62, 0.56, 0.52], np.float32) + (glow * np.clip(a - 0.45, 0, 1) * 2.4)[..., None] * np.array([1.0, 0.46, 0.16], np.float32)
    c.img = c.img * (1 - m[..., None]) + col * m[..., None]
    rng = np.random.default_rng(2)
    for i in range(90):
        q = (t * rng.uniform(0.4, 1.1) + rng.random()) % 1
        c.dot(960 + (rng.random() - 0.5) * 900 * (0.4 + q) + 30 * math.sin(t * 4 + i), 1080 - q * 1100, 1.4 + 1.8 * rng.random(), (1 - q) * 0.95, (1, 0.6, 0.28), glow=0)


def fib(n):
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - y * y)
    return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)


def s7(c, u, t, S):
    """Erdkugel mit Rasterpunkten: 13 % rot, 87 % hell"""
    c.fog(1250, 540, 900, (0.11, 0.11, 0.13))
    c.stars(200, 7, 0.45)
    P = fib(1500)
    n = np.sin(P[:, 0] * 3.1 + 1.0) + np.sin(P[:, 1] * 4.3 + 0.4) + np.sin(P[:, 2] * 3.7 + 2.2) + 0.5 * np.sin(P @ np.array([7, 5, 6.0]))
    bad = n > np.quantile(n, 0.87)
    a = t * 0.16 + 1.2
    cam = np.array([4.4 * math.cos(a), 1.1, 4.4 * math.sin(a)])
    L = cam * 0.6 + np.array([0, 2.4, 0]) + np.cross([0, 1, 0], cam) * 0.7
    earth(c, cam, fov=34, light=L, gain=0.62, s=0.2, cx=1310, cy=520, clouds=False, spec=0.1)
    vis = (P @ (cam / np.linalg.norm(cam))) > 0.27
    x, y, _ = proj(P * 1.01, cam, fov=34, cx=1310, cy=520)
    k = np.clip((t - 0.3) * 1.6 - (P[:, 1] * -0.5 + 0.5) * 1.2, 0, 1)
    b = fin(t, S.w("87") - 0.1, 0.5)
    m = vis & bad
    c.dots(x[m], y[m], 4.2, 0.95 * k[m], (1.0, 0.30, 0.20))
    m = vis & ~bad
    c.dots(x[m], y[m], 3.1, (0.35 + 0.55 * b) * k[m], (0.85, 0.95, 1.0))


def s8(c, u, t, S):
    """gleiche Flugbahn, aber die Erde hat sich weitergedreht"""
    c.fog(500, 300, 900, (0.11, 0.11, 0.13))
    c.stars(300, 13, 0.5)
    k = ease((t - 0.35) / 2.0)
    base = llh(18, -89.5)
    cam = base * 3.5
    sp = -0.17 * (1 - k) + 0.0
    sp = lerp(0.0, 0.16, k)                    # Drehung: Yucatán wandert nach Osten weg
    earth(c, cam, fov=36, spin=-sp, light=base * 0.8 + np.array([0, 0.5, 0]) - np.cross([0, 1, 0], base) * 0.6, cx=1230, cy=560, gain=1.2)
    x, y, _ = proj([llh(*CHX, spin=-sp), llh(*CHX)], cam, fov=36, cx=1230, cy=560)
    c.circle(x[0], y[0], 30, 0.9, 3, glow=0.6)
    c.label("Yucatán", x[0] + 46, y[0] + 2, 40, 0.9, "lm")
    g = ease((t - 0.2) / 1.2)
    X, Y = float(x[1]), float(y[1])
    for i in range(0, 40, 2):
        a, b = i / 40, (i + 1) / 40
        if a < g:
            c.line(lerp(-60, X, a), lerp(60, Y, a), lerp(-60, X, b), lerp(60, Y, b), 0.7, 3)
    h = fin(t, S.w("Meer") - 0.45, 0.25)
    if h > 0:
        q = t - S.w("Meer") + 0.45
        c.glow(X, Y, 34, (0.8, 0.93, 1.0), 1.5 * math.exp(-q * 0.8))
        for i in range(3):
            r = (q * 46 - i * 20)
            if r > 0:
                c.circle(X, Y, r, 0.75 * math.exp(-r / 60), 3, ry=r * 0.86)


def s9(c, u, t, S):
    tb = S.w("Uns") - 0.15
    if t < tb:
        q = t / tb
        if q < 0.5:
            c.photo("fig022", 1.12 + 0.10 * q, 0.5, 0.45, 0.95, 0.0, gamma=1.35, tint=(1.0, 0.94, 0.86), crop=(0.02, 0.03, 0.98, 0.97))
        w = ease((q - 0.40) / 0.12)
        if w > 0:
            e = V.C()
            e.photo("fig012", 1.22 + 0.10 * q, 0.55, 0.5, 0.95, 0.0, gamma=1.35, tint=(1.0, 0.94, 0.86), crop=(0.02, 0.04, 0.98, 0.95))
            c.img = c.img * (1 - w) + e.img * w
        smoke(c, t, 0.16, (0.3, 0.28, 0.26), 9, 50, 0.45)
        return
    q = t - tb
    c.fog(960, 540, 1000, (0.12, 0.12, 0.135))
    x0, x1, y = 160, 1760, 600
    g = ease(q / 0.7)
    c.line(x0, y, lerp(x0, x1, g), y, 0.9, 14)
    c.label("Dinosaurier", x0, y - 60, 46, 0.85 * fin(q, 0.1, 0.4), "lm")
    k = fin(q, 0.55, 0.35)
    w = (x1 - x0) * 0.3 / 165
    c.line(x1 + 26, y - 7 - 60 * k, x1 + 26, y + 7 + 60 * k, 1.0 * k, max(4, int(w)), rgb=(2.8, 0.7, 0.45), glow=2.0)
    c.label("wir", x1 + 26, y + 110, 54, k, "mm", rgb=(1, 0.6, 0.5))


def s10(c, u, t, S):
    """zwei Augen im Dunkeln, ein Fuß stampft vorbei"""
    c.fog(960, 420, 900, (0.13, 0.15, 0.18))
    n = V.noise2(W, H, 300, 30)
    c.img *= (0.55 + 0.9 * n)[..., None]
    lay = np.zeros((H, W), np.uint8)
    rng = np.random.default_rng(6)
    for i in range(520):      # Gras/Farn
        x = rng.random() * W
        h = rng.uniform(120, 420) * (0.55 + 0.8 * abs(x - 960) / 960)
        sw = 26 * math.sin(t * 1.2 + x / 200) + rng.normal(0, 90)
        p = np.array([(x - 7, H + 10), (x + sw * 0.4, H - h * 0.55), (x + sw, H - h), (x + sw * 0.4 + 8, H - h * 0.5), (x + 8, H + 10)])
        V.cv2.fillPoly(lay, [(p * 16).astype(np.int32)], 255, V.cv2.LINE_AA, 4)
    m = (lay.astype(np.float32) / 255)[..., None]
    c.title()
    bl = [0.9, 2.35, 3.6]
    op = 1.0
    for b in bl:
        op = min(op, clamp(abs(t - b) / 0.10))
    op *= fin(t, 0.15, 0.4)
    ex, ey = 960 + 10 * math.sin(t * 0.9), 720 + 5 * math.sin(t * 1.7)
    for sg in (-1, 1):
        x = ex + sg * 47
        c.glow(x, ey, 46, (0.95, 0.75, 0.4), 0.32 * op, 1)
        for i, (r, v, col) in enumerate(((17, 0.95, (1.0, 0.80, 0.42)), (0, 0, None))):
            if r:
                yy = np.linspace(0, 2 * np.pi, 40)
                p = np.stack([x + np.cos(yy) * r, ey + np.sin(yy) * r * op], 1)
                l2 = np.zeros((H, W), np.uint8)
                V.cv2.fillPoly(l2, [(p * 16).astype(np.int32)], 255, V.cv2.LINE_AA, 4)
                a = (l2.astype(np.float32) / 255)[..., None]
                c.img = c.img * (1 - a) + a * np.array(col, np.float32) * v
        if op > 0.4:
            V.cv2.ellipse(l2 := np.zeros((H, W), np.uint8), (int(x * 16), int(ey * 16)), (5 * 16, int(12 * op * 16)), 0, 0, 360, 255, -1, V.cv2.LINE_AA, 4)
            a = (l2.astype(np.float32) / 255)[..., None]
            c.img *= 1 - a
            c.dot(x - 5, ey - 6, 2.6, 0.9, glow=0)
    c.img = c.img * (1 - m) + m * np.array([0.012, 0.014, 0.016], np.float32)


def s11(c, u, t, S):
    """T. rex verblasst, übrig bleibt der Mensch (Tafel von 1915)"""
    c.fog(960, 540, 1000, (0.12, 0.12, 0.14))
    k = ease((t - S.w("weg") + 0.25) / 1.1)
    z = ease((t - S.w("größer") + 0.2) / max(1.0, S.dur - S.w("größer")))
    zoom = lerp(1.0, 3.3, z)
    # Bild: Mensch bei (0.121, 0.565)
    fx, fy = lerp(0.5, 0.119, z), lerp(0.5, 0.745, z)
    e = V.C()
    e.photo("fig016", zoom, fx, fy, 1.25, 0.0, inv=True, black=0.16, gamma=1.0, crop=(0.02, 0.10, 0.94, 0.915), dst=(960, 540.001), blur=0)
    s = max(W / 920, H / 565) * zoom
    xs = 960 + (0.235 - fx) * 920 * s
    right = np.clip((np.arange(W, dtype=np.float32) - xs) / 60, 0, 1)[None, :, None]
    ys, x2 = 540 + (0.56 - fy) * 565 * s, 960 + (0.045 - fx) * 920 * s      # Kiefer und Kralle über dem Menschen
    up = np.clip((ys - np.arange(H, dtype=np.float32)) / 40, 0, 1)[:, None, None] * np.clip((np.arange(W, dtype=np.float32) - x2) / 30, 0, 1)[None, :, None]
    right = np.maximum(right, up)
    n = V.noise2(W, H, 160, 33)[..., None]
    keep = 1 - right * np.clip(k * 2.2 - n * 1.2, 0, 1)
    c.img += e.img * keep * np.array([1.0, 0.97, 0.92], np.float32)


def s12(c, u, t, S):
    c.fog(960, 520, 900, (0.12, 0.12, 0.14))
    c.stars(320, 15, 0.55, dx=t * 8)
    c.title()
    rock(c, 960, 660, lerp(700, 600, u), t * 0.6, light=(-0.75, 0.5, 0.25), gain=1.5)


def s13(c, u, t, S):
    tb = S.w("Fenster") - 0.55
    if t < tb:
        q = t / tb
        c.photo("KSC-20170104-PH_GEB01_0010", 1.12 + 0.26 * q, 0.56, 0.315, 0.80, 0.25, gamma=1.4)
        c.fog(960, 540, 1000, (0.03, 0.03, 0.04))
        return
    q = t - tb
    c.photo("KSC-20210111-PH-JBS01_0021", 1.34 - 0.10 * ease(q / 5), 0.53, 0.46, 0.98, 0.72, gamma=1.1)
    rng = np.random.default_rng(12)       # Vogelschwarm
    for i in range(26):
        a = rng.random()
        x = -160 + (q * rng.uniform(150, 210) + a * 1500) - 500
        y = 180 + 260 * rng.random() + 26 * math.sin(q * 1.3 + i) - q * 14
        s = rng.uniform(9, 24)
        f = math.sin(q * rng.uniform(8, 12) + i * 1.7)
        p = [(x - s * 1.5, y - s * 0.55 * f), (x - s * 0.7, y - s * 0.42 * (0.4 + 0.6 * f)), (x, y), (x + s * 0.7, y - s * 0.42 * (0.4 + 0.6 * f)), (x + s * 1.5, y - s * 0.55 * f)]
        lay = np.zeros((H, W), np.uint8)
        V.cv2.polylines(lay, [(np.array(p) * 16).astype(np.int32)], False, 255, max(2, int(s / 5)), V.cv2.LINE_AA, 4)
        c.img *= 1 - (lay.astype(np.float32) / 255)[..., None] * 0.9


i0 = lambda v: f"{v:.0f} %"
SHOTS = [
    dict(lines=["Was, wenn der Dino-Asteroid uns verfehlt hätte?"], vis=s0, title_out=0.3,
         title=[("Dino", 190, 130, 230, "Dino"), ("Asteroid", 250, 190, 420, "Dino", dict(fade=0.5)), ]),
    dict(lines=["Vor 66 Millionen Jahren trifft ein riesiger Stein die Erde."], vis=s1, title_out=0.2,
         title=[("66", 330, 110, 270, "66"), ("Millionen", 150, 130, 500, "Millionen"), ("Jahre", 150, 190, 650, "Jahren")]),
    dict(lines=["So groß wie eine ganze Stadt. Zwanzigmal schneller als eine Gewehrkugel."], vis=s2,
         title=[("20 ×", 330, 150, 290, "Zwanzigmal"), ("schneller", 150, 190, 510, "schneller")]),
    dict(lines=["Ruß und Staub schlucken das Sonnenlicht. Fast zwei Jahre lang."], vis=s3, title_out=0.3,
         title=[("2 Jahre", 270, 960, 430, "zwei", dict(anchor="m")), ("dunkel", 150, 960, 620, "Jahre", dict(anchor="m"))]),
    dict(lines=["Drei von vier Arten sterben aus."], vis=s4, title_out=0.4,
         title=[("3 von 4", 330, 960, 500, "vier", dict(anchor="m"))]),
    dict(lines=["Aber jetzt kommt das Verrückte: Er traf eine der schlimmsten Stellen, die es überhaupt gab."], vis=s5, cut=True,
         title=[("die schlimmste", 130, 960, 800 - 60, "schlimmsten", dict(anchor="m")), ("Stelle", 0 + 210, 960, 200, "schlimmsten", dict(anchor="m", v=0.0))]),
    dict(lines=["Dort war der Boden voll mit Öl und Schwefel. Genau das hat den Himmel verdunkelt."], vis=s6,
         title=[("Öl", 300, 170, 300, "Öl"), ("Schwefel", 230, 830, 480, "Schwefel")]),
    dict(lines=["Laut einer Studie aus Japan hätte derselbe Einschlag auf 87 Prozent der Erde kein Massensterben ausgelöst."], vis=s7,
         title=[("87 %", 330, 130, 480, "87", dict(count=(0, 87, 0.9, i0)))]),
    dict(lines=["Ein paar Stunden früher, und er wäre vielleicht einfach ins Meer gefallen."], vis=s8,
         title=[("ein paar", 120, 90, 620, "paar"), ("Stunden", 190, 110, 770, "Stunden")]),
    dict(lines=["Über 160 Millionen Jahre lang gehörte die Erde den Dinosauriern. Uns gibt es seit dreihunderttausend."], vis=s9, licht=dict(r=980, rand=0.34, kon=1.15, ziel=0.112),
         title=[("160 Millionen", 220, 960, 420, "160", dict(anchor="m", out=4.2)), ("Jahre", 150, 960, 600, "Jahre", dict(anchor="m", out=4.2))]),
    dict(lines=["Und unsere Vorfahren? Waren damals kaum größer als eine Ratte. Und versteckten sich in der Nacht."], vis=s10,
         title=[("deine", 120, 420, 230, "unsere"), ("Vorfahren", 230, 470, 390, "Vorfahren")]),
    dict(lines=["Erst als die Riesen weg waren, wurden sie größer. Klüger. Und irgendwann zu dir."], vis=s11, title_out=0.3, hold=0.7,
         title=[("du", 420, 1430, 520, "dir", dict(anchor="m"))]),
    dict(lines=["Ohne diesen einen Stein gäbe es uns wahrscheinlich nicht."], vis=s12,
         title=[("ein", 140, 400, 130, "einen"), ("Stein", 320, 960, 265, "Stein", dict(anchor="m"))]),
    dict(lines=["Und das Krasseste? Die Dinosaurier sind nie ganz verschwunden. Sie sitzen jeden Morgen vor deinem Fenster. Und singen."], vis=s13,
         tail=2.6, title=[("nie", 230, 130, 300, "nie", dict(out=5.9)), ("verschwunden", 160, 130, 480, "ganz", dict(out=5.9))]),
]
SHOTS[5]["title"] = [("schlimmste Stelle", 180, 960, 760, "schlimmsten", dict(anchor="m"))]
STILL = {0: (0.05, 0.5, 0.92), 1: (0.3, 0.55, 0.95), 2: (0.3, 0.85), 9: (0.25, 0.55, 0.95), 11: (0.15, 0.5, 0.95), 13: (0.3, 0.7, 0.92)}


def chirp(f0, f1, d, SR, wob=0.0):
    t = np.arange(int(d * SR)) / SR
    f = f0 + (f1 - f0) * (t / d) + wob * np.sin(2 * np.pi * 38 * t)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 0.7).astype(np.float32)


def audio(fx, vo, S, total, add, SR):
    rng = np.random.default_rng(4)
    ti = S[1].t0 + S[1].w("trifft") + 0.05       # Einschlag
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    b = V.MD.lowpass(rng.normal(0, 1, n), 420)
    b = b / np.abs(b).max() * np.exp(-t * 1.5)
    add(fx, (b * 0.5 + 0.6 * np.sin(2 * np.pi * (30 + 40 * np.exp(-t * 5)) * t) * np.exp(-t * 1.6)).astype(np.float32), ti, 0.6)
    s = S[-1]
    t0 = s.t0 + s.w("Fenster") - 0.3              # Vogelgezwitscher am Morgen
    k = t0
    while k < total - 0.5:
        g = 0.10 * min(1, (k - t0) / 1.0 + 0.25)
        f = rng.uniform(2700, 4300)
        for q in range(rng.integers(2, 6)):
            d = rng.uniform(0.05, 0.11)
            add(fx, chirp(f * rng.uniform(0.9, 1.15), f * rng.uniform(1.0, 1.45), d, SR, 160), k, g)
            k += d + rng.uniform(0.02, 0.06)
        k += rng.uniform(0.15, 0.55)
