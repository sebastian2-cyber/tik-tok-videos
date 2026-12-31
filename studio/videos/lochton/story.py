"""So klingt ein Schwarzes Loch – Ton-Hook mit echter NASA-Sonifikation (Chandra, Perseus-Haufen), Twist: Sind wir selbst in einem?"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
import loch
from wide import W, H, fin, ease, lerp, clamp, asset, cv2

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
FADE_OUT = 0.6
LOWER = ("so ein eine einen das ist kein sind in dieses dieser diese nur er viel zu musste ihn damit du als gab es noch und was da wiegt wie "
         "kommst ihm nah läuft deine bei dir auf der die hinter diesem nie weil dort jeder weg nach aber wenn wir längst eigentlich müsste "
         "hälfte links rechts dieselbe mögliche unser ganzes steckt einem sich vielleicht täuscht auch dann klingt bewiesen sie")
SND = "perseus_chandra.wav"
A0, B0 = 0.6, 25.4      # Ausschnitt am Anfang / am Ende (s in der Aufnahme)
SKY = "8k_stars_milky_way"

K = dict(hook=dict(r=15.0, hoehe=0.13, fov=62, roll=0.10), nah=dict(r=9.5, hoehe=0.20, fov=68, roll=-0.06, ziel=(0, 3.6, 0)),
         oben=dict(r=21.0, hoehe=0.72, fov=54, roll=0.12), rand=dict(r=6.4, hoehe=0.17, fov=76, roll=0.10, ziel=(0, -0.9, 0)),
         kante=dict(r=17.0, hoehe=0.045, fov=60, roll=-0.22))
_env = None
_sch = {}


def karte(n):
    return loch.karte(n, **K[n])


def schwarz(n):
    """weiche Maske des Schattens (1 = Loch)"""
    if n not in _sch:
        m = cv2.morphologyEx(loch.schatten(karte(n)), cv2.MORPH_CLOSE, np.ones((7, 7)))
        _sch[n] = cv2.GaussianBlur(m, (0, 0), 1.5)
    return _sch[n]


def auf(im, z=1.0, x=960, y=540, rot=0.0):
    """Lochbild (1600x900) formatfüllend auf 1920x1080, z = Zoom um die Mitte, x/y = wohin die Mitte kommt"""
    h, w = im.shape[:2]
    a, s = math.radians(rot), z * W / w
    c, d = math.cos(a) * s, math.sin(a) * s
    M = np.array([[c, -d, x - c * w / 2 + d * h / 2], [d, c, y - d * w / 2 - c * h / 2]], np.float32)
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC if z < 2.5 else cv2.INTER_LINEAR)


def bh(c, n, t, z=1.0, x=960, y=540, gain=1.0, sterne=0.55, rot=0.0, innen=None, **k):
    """Schwarzes Loch über das Bisherige legen; innen = Bild (W,H), das im Schatten sichtbar ist"""
    im = auf(loch.bild(karte(n), t, sky=asset(SKY) if sterne else None, sterne=sterne, **k), z, x, y, rot)
    s = np.clip(auf(schwarz(n), z, x, y, rot), 0, 1)[..., None]
    L = np.clip(im.max(2, keepdims=True) * 1.3, 0, 1)
    c.img = c.img * (1 - s) * (1 - L) + np.maximum(im, 0) * gain
    if innen is not None:
        c.img += innen * s * (1 - L * min(1.0, gain)) ** 2


def laut(ts):
    """Lautstärke der Aufnahme an Stelle ts (0..1), damit das Bild mitbebt"""
    global _env
    if _env is None:
        a = np.abs(V.decode(os.path.join(V.ROOT, "assets", "sound", SND)))
        n = V.SR // 50
        e = np.convolve(a[:len(a) // n * n].reshape(-1, n).mean(1), np.ones(7) / 7, "same")
        _env = np.clip(e / np.percentile(e, 97), 0, 1.2)
    return float(np.interp(ts * 50, np.arange(len(_env)), _env))


_wr = {}


def welle(img, t, x=960, y=540, amp=9.0, lam=150.0, v=170.0, r0=60.0):
    """Schallwellen laufen als Verzerrung nach außen"""
    if (x, y) not in _wr:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot(xx - x, yy - y) + 1e-3
        _wr[x, y] = xx, yy, (xx - x) / r, (yy - y) / r, r
    xx, yy, nx, ny, r = _wr[x, y]
    f = np.sin((r - v * t) * (2 * math.pi / lam)).astype(np.float32) * np.clip((r - r0) / 120, 0, 1) * np.exp(-r / 900)
    out = cv2.remap(img, xx + nx * f * amp, yy + ny * f * amp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out * (1 + 0.40 * f)[..., None]


def figur(c, x, y, s, a=0.0, hell=0.0, dehn=1.0):
    """schwarze Silhouette, schwebt mit dem Rücken zu uns"""
    J = dict(h=(0.0, -0.42), n=(0, -0.30), c=(0, -0.17), p=(0, 0.07), ls=(-0.10, -0.24), rs=(0.10, -0.24), le=(-0.20, -0.06), re=(0.21, -0.08),
             lh=(-0.27, 0.10), rh=(0.30, 0.05), lp=(-0.055, 0.09), rp=(0.055, 0.09), lk=(-0.085, 0.30), rk=(0.10, 0.27), lf=(-0.10, 0.52), rf=(0.10, 0.48))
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
        for (xx, yy), w in ((q[a_], w0), (q[b_], w1)):
            cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(w * 16), 255, -1, cv2.LINE_AA, 4)
    glied("c", "p", 0.22, 0.17)
    glied("ls", "rs", 0.11, 0.11)
    glied("n", "c", 0.10, 0.22)
    for a_, b_, w0, w1 in (("ls", "le", 0.095, 0.075), ("le", "lh", 0.075, 0.05), ("rs", "re", 0.095, 0.075), ("re", "rh", 0.075, 0.05),
                           ("lp", "lk", 0.13, 0.10), ("lk", "lf", 0.10, 0.07), ("rp", "rk", 0.13, 0.10), ("rk", "rf", 0.10, 0.07)):
        glied(a_, b_, w0, w1)
    hx, hy = q["h"]
    cv2.circle(lay, (int(hx * 16), int(hy * 16)), int(0.088 * s * 16), 255, -1, cv2.LINE_AA, 4)
    m = cv2.GaussianBlur(lay.astype(np.float32) / 255, (0, 0), max(0.8, s * 0.012))
    d_ = max(1.0, s * 0.022)                      # Licht streift nur die rechte, untere Seite
    v_ = cv2.warpAffine(m, np.array([[1, 0, -d_], [0, 1, -d_ * 0.5]], np.float32), m.shape[::-1])
    rand = cv2.GaussianBlur(np.clip(m - v_, 0, 1), (0, 0), max(0.7, s * 0.006))
    M = np.array([[1, 0, x - R], [0, 1, y - R]], np.float32)
    m = cv2.warpAffine(np.clip((m - 0.35) * 3, 0, 1), M, (W, H))[..., None]
    rand = cv2.warpAffine(rand, M, (W, H))[..., None]
    c.img = c.img * (1 - m) + np.array([0.012, 0.011, 0.011], np.float32) * m + rand * hell * np.array([1.0, 0.80, 0.58], np.float32)


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Das Loch taucht auf, bebt im Takt der echten Aufnahme"""
    e = laut(A0 + max(0, t))
    b = fin(t, S.end("Loch"), 0.6)
    j = 3.2 * e * b
    bh(c, "hook", t + 3, 1.0 + 0.16 * u, 960 + j * math.sin(t * 43), 500 + j * math.sin(t * 37 + 1), gain=1.0 + 0.55 * (e - 0.4) * b)
    c.img = welle(c.img, t, 960, 500, amp=7 * b * e, lam=190, v=260, r0=250)
    V.scope(c, SND, A0 + t, 905, 100, 0.55 * b, 0.05)
    c.label("Ton an", 960, 1030, 34, 0.7 * b * (1 - fin(t, S.dur - 1.0, 0.5)), track=0.28)


def s1(c, u, t, S):
    """Röntgenbild von Chandra: die Wellen im heißen Gas"""
    c.photo("perseus_xray", 1.05 + 0.10 * u, 0.5, 0.5, 1.35, 0.5, gamma=0.85, blur=1)
    k = fin(t, S.w("Schallwellen") - 0.5, 0.8)
    c.img = welle(c.img, t, 960, 500, 5 + 16 * k, 170, 190)
    for i in range(7):
        r = (t * 190 + i * 170) % 1190
        c.circle(960, 520, 90 + r, 0.40 * k * (1 - r / 1190), 2)


def s2(c, u, t, S):
    """Hubble: die Galaxie, in deren Mitte es sitzt"""
    z = lerp(1.08, 1.75, ease(u))
    c.photo("ngc1275", z, 0.505, 0.505, 1.0, 0.55, gamma=1.15)
    k = fin(t, S.w("heiße") - 0.2, 0.7)
    c.img = welle(c.img, t, 960, 540, 15 * k, 210, 230)
    for i in range(6):
        r = (t * 230 + i * 210) % 1260
        c.circle(960, 540, 70 + r, 0.34 * k * (1 - r / 1260), 2)
    c.label("240 Millionen Lichtjahre entfernt", 960, 780, 40, 0.75 * fin(t, 0.7, 0.5) * (1 - fin(t, S.w("heiße") + 0.6, 0.5)), track=0.12)


OKT = 57


def s3(c, u, t, S):
    """Kamera rast eine endlose Klaviatur hinunter in die Tiefe"""
    a, b, a2, b2 = S.w("tief") - 0.75, S.end("tief") + 0.55, S.w("siebenundfünfzig") - 0.15, S.w("Oktaven") + 0.7
    f = lambda q: ease((q - a) / max(0.5, b - a)) - ease((q - a2) / max(0.5, b2 - a2))       # 0 = oben, 1 = ganz tief
    k = f(t)
    lay = np.zeros((H, W), np.float32)
    ow = 540.0                                     # Oktavbreite px
    off = 497 + k * OKT * ow * 0.5
    y0, y1 = 520, 860
    bw = ow / 7
    v = abs((f(t + 0.02) - k) / 0.02 * OKT * ow * 0.5)
    for i in range(int(-off // bw) - 1, int((-off + W) // bw) + 2):
        x = i * bw + off
        g = 0.52 + 0.10 * math.sin(i * 12.9898) ** 2
        cv2.rectangle(lay, (int((x + 2) * 8), y0 * 8), (int((x + bw - 2) * 8), y1 * 8), g, -1, cv2.LINE_AA, 3)
    for i in range(int(-off // bw) - 2, int((-off + W) // bw) + 2):
        if i % 7 in (0, 1, 3, 4, 5):
            x = (i + 1) * bw + off
            cv2.rectangle(lay, (int((x - bw * 0.29) * 8), y0 * 8), (int((x + bw * 0.29) * 8), int(y0 + 205) * 8), 0.02, -1, cv2.LINE_AA, 3)
    n = int(min(180, v / 30 * 0.55)) | 1
    if n > 2:
        lay = cv2.blur(lay, (n, 1))
    yy = np.linspace(0, 1, y1 - y0, dtype=np.float32)
    lay[y0:y1] *= (0.55 + 0.45 * yy)[:, None]
    sp = cv2.GaussianBlur(lay[y0:y1][::-1], (0, 0), 7)[:H - y1] * 0.22       # Spiegelung
    lay[y1:y1 + len(sp)] += sp * np.linspace(1, 0, len(sp), dtype=np.float32)[:, None] ** 1.5
    dunkel = 1.05 - 0.80 * k
    c.img += lay[..., None] * np.array([1.0, 0.96, 0.90], np.float32) * dunkel
    g = fin(t, b2 - 0.1, 0.5)                       # das B: der Ton des Lochs
    if g > 0:
        c.img[y0:y0 + 205, int(960 - bw * 0.29) + 1:int(960 + bw * 0.29)] += np.array([1.0, 0.72, 0.42], np.float32) * 0.85 * g
        c.glow(960, y0 + 110, 170, (1.0, 0.66, 0.36), 0.75 * g, 1)


def s4(c, u, t, S):
    """eine einzige Welle, 10 Millionen Jahre lang; ganz am Ende: wir"""
    c.fog(960, 560, 1000, (0.10, 0.10, 0.12))
    x0, x1, y = 170, 1750, 590
    g = ease((t - 0.1) / (S.end("Jahre") + 0.2))
    n = 500
    xs = np.linspace(x0, lerp(x0, x1, g), n)
    ys = y - 215 * np.sin((xs - x0) / (x1 - x0) * 2 * math.pi)
    c.line(x0, y, x1, y, 0.16, 2)
    c.poly(np.stack([xs, ys], 1), 0.95, 5, glow=0.8)
    if g < 0.995:
        c.dot(xs[-1], ys[-1], 9, 1.0, glow=0.8)
    c.label("vor 10 Millionen Jahren", x0, y + 60, 40, 0.75 * fin(t, 0.4, 0.5), "lm")
    c.label("heute", x1 + 22, y, 40, 0.75 * fin(t, S.end("Jahre"), 0.5), "lm")
    k = fin(t, S.w("Menschen") - 0.35, 0.4)
    w = (x1 - x0) * 0.03
    if k > 0:
        c.poly([(x1 - w, y), (x1, y)], 1.0, 16, rgb=(3.2, 0.8, 0.5), glow=1.4)
        c.line(x1 - w / 2, y - 16, x1 - w / 2, y - 16 - 70 * k, 1.0, 3, rgb=(3.0, 0.8, 0.5))
        c.label("Menschen", x1 - w / 2, y - 122, 48, k, "mm", rgb=(1, 0.60, 0.48))


def s5(c, u, t, S):
    """Millionen Sonnen stürzen auf Spiralbahnen hinein"""
    z = 0.92 + 0.10 * u
    bh(c, "oben", t + 5, z, 960, 520, gain=0.35 + 0.75 * fin(t, S.w("Hunderte") - 0.6, 1.2), sterne=0.35)
    rng = np.random.default_rng(8)
    n = 5200
    p = (rng.random(n) + t * rng.uniform(0.05, 0.11, n)) % 1.0
    r = 1300 * (1 - p) ** 1.25 + 262
    a = rng.random(n) * 6.283 + 1.9 * np.log(1300 / r) * 1.6 + t * 0.35 * (420 / r) ** 1.5
    q = 0.72
    x = 960 + r * np.cos(a) * math.cos(0.12) - r * np.sin(a) * q * math.sin(0.12)
    y = 520 + r * np.cos(a) * math.sin(0.12) + r * np.sin(a) * q * math.cos(0.12)
    k = fin(t, S.w("wiegt") - 0.3, 1.2)
    v = (0.35 + 0.65 * rng.random(n) ** 2) * np.sin(np.pi * np.clip(p, 0, 1)) ** 0.6 * k
    m = (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5)
    c.dots(x[m], y[m], (1.1 + 1.9 * rng.random(n) ** 5)[m], v[m], (1.0, 0.88, 0.70))


def uhr(c, x, y, r, w, v):
    c.circle(x, y, r, 0.85 * v, 3)
    for i in range(12):
        a = i * math.pi / 6
        c.line(x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86, x + math.sin(a) * r * 0.95, y - math.cos(a) * r * 0.95, 0.6 * v, 3)
    c.line(x, y, x + math.sin(w) * r * 0.76, y - math.cos(w) * r * 0.76, 1.0 * v, 5, glow=0.5)
    c.line(x, y, x + math.sin(w / 12) * r * 0.48, y - math.cos(w / 12) * r * 0.48, 1.0 * v, 7)
    c.dot(x, y, 8, v, glow=0.3)


def s6(c, u, t, S):
    """zwei Uhren: bei dir kriecht der Zeiger, auf der Erde rasen die Jahre"""
    bh(c, "nah", t + 6, 1.02 + 0.05 * u, gain=0.85, sterne=0.4)
    a, b = fin(t, S.w("Bei") - 0.2, 0.6), fin(t, S.w("Auf") - 0.2, 0.6)
    q = clamp((t - S.w("Bei")) / (S.dur - S.w("Bei")))
    uhr(c, 520, 380, 165, 6.283 * (0.05 + 0.62 * q), a)
    j = max(0.0, t - S.w("Auf"))
    ja = 7 * ease(j / max(0.8, S.dur - S.w("Auf") - 0.35))
    uhr(c, 1400, 380, 165, 6.283 * ja * 6.37, b)
    c.label("du", 520, 165, 54, 0.9 * a)
    c.label("Erde", 1400, 165, 54, 0.9 * b)
    c.label("1 Stunde", 520, 610, 60, a * fin(t, S.w("Stunde") - 0.1, 0.4), fname="Montserrat-300")
    n = int(ja + 0.02)
    c.label(f"{n} Jahr" + ("" if n == 1 else "e"), 1400, 610, 60, b * (n > 0), fname="Montserrat-300")


def s7(c, u, t, S):
    """am Rand: kleine Figur vor dem Schatten, alle Wege biegen nach innen"""
    z = 1.0 + 0.22 * ease(u)
    bh(c, "rand", t + 5, z, gain=0.95, sterne=0.5)
    k = fin(t, S.w("jeder") - 0.5, 1.4)
    if k > 0:
        for i in range(16):           # Wege
            a0 = i / 16 * 6.283 + 0.2
            s_ = np.linspace(0, 1, 50)
            r = 620 * (1 - s_) ** 0.8 + 6
            a = a0 + 1.7 * s_ ** 1.5
            P = np.stack([960 + r * np.cos(a), 385 + r * np.sin(a) * 0.92], 1)
            m = max(2, int(50 * k))
            c.poly(P[:m], 0.42, 2)
            o = (t * 0.45 + i * 0.37) % 1 * k
            j = min(49, int(o * 49))
            c.dot(P[j, 0], P[j, 1], 4, 0.9 * (1 - o), glow=0.4)
    d = ease(u)
    figur(c, lerp(1010, 975, d) + 10 * math.sin(t * 1.1), lerp(640, 470, d), lerp(330, 150, d), 0.10 * math.sin(t * 0.8) + 0.12, 1.1 - 0.4 * d, 1 + 0.25 * d)


def s8(c, u, t, S):
    """hinein ins Schwarze"""
    z = 1.22 * math.exp(0.62 * max(0.0, t + 0.3))
    if z < 9:
        bh(c, "rand", t + 11, z, 960, lerp(540, 540 + 155 * (z - 1.22), 1), gain=0.95 * (1 - ease((t - 0.9) / 1.7)), sterne=0.4)
    k = clamp(t / (S.end("niemand") + 0.3))        # die Figur wird vom Schwarz verschluckt
    g = 1 - ease(k * 1.05)
    y = lerp(470, 520, ease(k * 2))
    c.glow(975 - 15 * k, y, 240 * (1 - 0.8 * k), (0.9, 0.78, 0.62), 0.42 * g, 1)
    figur(c, 975 - 15 * k, y, 150 * math.exp(-2.6 * k) + 3, 0.14 + 0.5 * k, 0.75 * g, 1.25 + 0.3 * k)


def drin(c, z, gain=1.0):
    e = V.C()
    e.photo("webb_deep", z, 0.55, 0.50, gain, 0.6)
    return e.img


def s9(c, u, t, S):
    """Rückwärts hinaus: ein Universum, das im Schatten eines Lochs steckt"""
    k = ease(t / (S.end("drin") + 0.9))
    z = math.exp(lerp(math.log(5.2), math.log(1.12), k))
    bh(c, "hook", t + 4, z, 960, 520, gain=fin(t, 0.25, 1.2), sterne=0.5 * fin(t, 0.8, 1.0), innen=drin(c, lerp(1.75, 1.05, k), 1.15 * fin(t, -0.1, 0.5)))


_fl = {}


def fleck(x, y, rx, ry):
    if (x, y, rx, ry) not in _fl:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _fl[x, y, rx, ry] = np.exp(-(((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2) ** 2)
    return _fl[x, y, rx, ry]


_sp = None


def spirale():
    global _sp
    if _sp is None:
        n = 96
        yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5) / (n / 2)
        r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
        arm = 0.5 + 0.5 * np.cos(2 * (a - 2.6 * np.log(r + 0.08)))
        _sp = (np.exp(-(r / 0.16) ** 2) * 1.2 + arm ** 2.5 * np.exp(-r * 2.4) * np.clip((0.98 - r) * 4, 0, 1) * 1.5).astype(np.float32)
    return _sp


def s10(c, u, t, S):
    """263 Galaxien, so gezählt wie in der Studie: 158 in die eine Richtung, 105 in die andere"""
    te = S.w("Eigentlich") - 0.35
    g = fin(t, te, 0.8)
    c.photo("webb_deep", 1.02 + 0.20 * u, 0.5 + 0.03 * u, 0.48, 1.15 * (1 - 0.86 * g), 0.75)
    if g <= 0:
        return
    rng = np.random.default_rng(21)
    N, A = 263, 158
    cols, rows = 24, 11
    dreh = np.zeros(N)
    dreh[rng.permutation(N)[:A]] = 1
    k = fin(t, S.w("sechzig") - 0.35, 0.7)
    sp = spirale()
    lay = [np.zeros((H, W), np.float32) for _ in range(2)]
    for i in range(N):
        cx, cy = 172 + (i % cols) * 68.5 + rng.normal(0, 7), 250 + (i // cols) * 55 + rng.normal(0, 6)
        an = fin(t, te + 0.9 * (i % cols) / cols + 0.2 * rng.random(), 0.4)
        d = 1 if dreh[i] else -1
        w = d * (t * 95 + rng.random() * 360)
        s = rng.uniform(0.62, 0.92)
        M = cv2.getRotationMatrix2D((48, 48), -w, s)
        q = sp if d > 0 else sp[:, ::-1]
        q = cv2.warpAffine(q, M, (96, 96), flags=cv2.INTER_LINEAR)
        x0, y0 = int(cx) - 48, int(cy) - 48
        lay[0 if d > 0 else 1][y0:y0 + 96, x0:x0 + 96] += q * an
    if k > 0:                                       # Platz für die Zahl
        q = fleck(960, 500, 420, 190) * 0.72 * k
        lay = [x * (1 - q) for x in lay]
    c.img += lay[0][..., None] * lerp(0.95, 1.7, k) * np.array([lerp(1, 1.0, k), lerp(1, 0.74, k), lerp(1, 0.42, k)], np.float32)
    c.img += lay[1][..., None] * lerp(0.95, 0.20, k) * np.array([0.92, 0.96, 1.0], np.float32)


def s11(c, u, t, S):
    """das Universum steckt im Loch, alles dreht sich"""
    e = V.C()
    e.photo("webb_deep", 1.10, 0.5, 0.5, 1.2, 0.6, rot=t * 5.0, fit="cover", box=(2300, 2300))
    bh(c, "kante", t + 6, 1.28 - 0.10 * u, 960, 520, gain=0.95, sterne=0.45, innen=e.img, tempo=1.3)


def s12(c, u, t, S):
    """immer weiter hinaus: unser Universum wird ein Punkt im Dunkeln"""
    k = ease(t / S.dur)
    z = lerp(0.86, 0.30, k)
    c.stars(420, 31, 0.55 * fin(t, 0.6, 1.2), dx=-t * 5)
    x, y = 960, lerp(610, 650, k)
    im = loch.bild(karte("hook"), t + 8, sky=None)
    q = np.linspace(-1, 1, im.shape[1], dtype=np.float32)          # Scheibe weich auslaufen lassen (kleiner als das Bild)
    im = auf(im * np.clip((1 - np.abs(q)) / 0.22, 0, 1)[None, :, None] ** 1.5, z, x, y)
    s = np.clip(auf(schwarz("hook"), z, x, y), 0, 1)[..., None]
    L = np.clip(im.max(2, keepdims=True) * 1.3, 0, 1)
    c.img = c.img * (1 - s) * (1 - L) + im + drin(c, lerp(1.05, 0.95, k), 1.1) * s
    q = fin(t, S.end("draußen") + 0.1, 0.8)
    e = laut(B0 + max(0.0, t - S.end("draußen")))
    c.img = welle(c.img, t, 960, 640, 8 * q * e, 190, 260, 60)
    V.scope(c, SND, B0 + max(0.0, t - S.end("draußen")), 930, 95, 0.6 * q, 0.05)


zahl = lambda v: f"{int(round(v))}"
SHOTS = [
    dict(lines=["So klingt ein Schwarzes Loch."], hold=5.2, vis=s0, title_out=-3.6,
         title=[("So klingt", 130, 150, 180, "So", dict(fade=0.12)), ("Schwarzes", 215, 110, 330, "Schwarzes"), ("Loch", 215, 1370, 330, "Loch")]),
    dict(lines=["Das ist kein Filmsound. Das sind echte Schallwellen, entdeckt von der NASA."], vis=s1, title_out=0.5,
         title=[("echt", 270, 960, 480, "echte", dict(anchor="m"))]),
    dict(lines=["Im Perseus-Haufen bringt ein Schwarzes Loch das heiße Gas zum Beben."], vis=s2,
         title=[("Perseus", 210, 960, 220, "Perseus-Haufen", dict(anchor="m", out=2.6))]),
    dict(lines=["Nur ist der Ton viel zu tief für uns. Die NASA musste ihn siebenundfünfzig Oktaven höher machen."], vis=s3, title_out=0.2,
         title=[("zu tief", 210, 960, 280, "tief", dict(anchor="m", out=2.5)),
                ("57", 300, 760, 270, "siebenundfünfzig", dict(anchor="r", count=(0, 57, 1.2, zahl))), ("Oktaven", 170, 820, 295, "Oktaven")]),
    dict(lines=["Eine einzige Schwingung dauert zehn Millionen Jahre.", "Als sie begann, gab es noch keinen Menschen."], vis=s4, title_out=0.1,
         title=[("10 Millionen", 190, 960, 200, "zehn", dict(anchor="m", out=4.6)), ("Jahre", 120, 960, 325, "Jahre", dict(anchor="m", out=4.6))]),
    dict(lines=["Und was da brummt, wiegt wohl so viel wie Hunderte Millionen Sonnen."], vis=s5, title_out=0.35,
         title=[("Hunderte Millionen", 170, 960, 170, "Hunderte", dict(anchor="m")), ("Sonnen", 140, 948, 520, "Sonnen", dict(anchor="m"))]),
    dict(lines=["Kommst du ihm zu nah, läuft deine Zeit langsamer. Bei dir vergeht eine Stunde. Auf der Erde: Jahre."], vis=s6,
         title=[("Zeit", 280, 960, 330, "Zeit", dict(anchor="m", out=3.7))]),
    dict(lines=["Und hinter diesem Rand kommst du nie wieder raus. Dort führt jeder Weg nach innen."], vis=s7, title_out=0.2,
         title=[("nie", 260, 170, 240, "nie", dict(out=4.1)), ("wieder raus", 150, 610, 270, "wieder", dict(out=4.1))]),
    dict(lines=["Was da drin ist? Das weiß niemand."], vis=s8, hold=0.75, title_out=-0.12,
         title=[("niemand", 270, 960, 470, "niemand", dict(anchor="m"))]),
    dict(lines=["Aber was, wenn wir längst drin sind?"], vis=s9, hold=1.2, cut=True, title_out=0.3,
         title=[("längst", 200, 150, 230, "längst"), ("drin", 300, 1790, 735, "drin", dict(anchor="r"))]),
    dict(lines=["Das James-Webb-Teleskop hat ferne Galaxien fotografiert.",
                "Eigentlich müsste sich die Hälfte links herum drehen. Aber in einer Studie drehen sich sechzig Prozent in dieselbe Richtung."], vis=s10,
         title=[("James Webb", 200, 960, 440, "James-Webb-Teleskop", dict(anchor="m", out=2.6)), ("60 %", 330, 960, 500, "sechzig", dict(anchor="m", count=(0, 60, 1.0, lambda v: f"{int(round(v))} %")))]),
    dict(lines=["Eine mögliche Erklärung: Unser ganzes Universum steckt in einem Schwarzen Loch, das sich dreht.",
                "Bewiesen ist das nicht."], vis=s11,
         title=[("unser", 140, 150, 180, "Unser", dict(out=5.0)), ("Universum", 215, 190, 320, "Universum", dict(out=4.6)),
                ("nicht", 150, 150, 180, "Bewiesen"), ("bewiesen", 200, 190, 315, "Bewiesen", dict(fade=0.5))]),
    dict(lines=["Aber wenn es stimmt: Was ist dann da draußen?"], vis=s12, tail=4.2,
         title=[("was ist", 150, 960, 200, "Was", dict(anchor="m")), ("da draußen?", 230, 960, 360, "draußen", dict(anchor="m"))]),
]
STILL = {0: (0.12, 0.6), 4: (0.35, 0.95), 6: (0.3, 0.75, 0.97), 9: (0.12, 0.4, 0.95), 10: (0.2, 0.5, 0.95), 11: (0.35, 0.9), 12: (0.4, 0.95)}


def audio(fx, vo, S, total, add, SR):
    a = V.decode(os.path.join(V.ROOT, "assets", "sound", SND))
    a = a / np.abs(a).max()
    h = S[0].dur
    n = int((h + 1.2) * SR)
    x = a[int(A0 * SR):int(A0 * SR) + n].copy()
    t = np.arange(len(x)) / SR
    e = S[0].end("Loch")
    x *= np.interp(t, [0, 0.05, e, e + 0.5, h - 0.4, h + 1.1], [0, 0.14, 0.20, 0.80, 0.80, 0]).astype(np.float32)
    add(fx, x, 0.0)
    s = S[-1]
    t0 = s.t0 + s.end("draußen")
    n = int((total - t0) * SR)
    x = a[int(B0 * SR):int(B0 * SR) + n].copy()
    t = np.arange(len(x)) / SR
    x *= np.interp(t, [0, 0.8, 1.3, n / SR - 0.6, n / SR], [0, 0.15, 0.75, 0.7, 0]).astype(np.float32)
    add(fx, x, t0)
