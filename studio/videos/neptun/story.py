"""Neptun – Ton-Hook mit echten Voyager-2-Messdaten (PWS-Wellenform vom 25.08.1989, NASA PDS)."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
from wide import W, H, fin, ease, lerp, clamp, asset, proj

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.10
FADE_OUT = 0.5
LOWER = ("das ist es er ein eine der die dieser wenn bis und aber mit von hier aus denn seit seine selbst jedes gefunden "
         "irgendetwas noch schneller über tief war deutsche nur in was sie kein was")
SND = "neptun_voyager.wav"
A0 = 17.6
SKY = (0.11, 0.12, 0.15)


def nep(c, cam, target=(0, 0, 0), fov=30, light=(1, 0.3, 0.7), gain=1.4, s=0.95, tint=(0.78, 0.92, 1.12), ss=2, spin=0.0, **k):
    k.setdefault("atmo", 0.55)
    k.setdefault("atm", (0.45, 0.68, 1.0))
    c.over(rt.planet(W, H, asset("2k_neptune"), cam, target, fov=fov, light=light, flat=0.017, spin=spin, ss=ss, **k), gain=gain, sat=s, tint=tint)


def s0(c, u, t, S):
    """Neptun taucht aus dem Dunkel auf, dazu die echte Aufnahme"""
    c.fog(1080, 480, 1000, (0.12, 0.13, 0.17))
    c.stars(240, 2, 0.5, dx=t * 3)
    j = lambda q: math.sin(t * 6.1 + q) * 1.1 + math.sin(t * 15.3 + q * 2.1) * 0.6
    a = lerp(0.5, 1.15, ease(u))
    s = V.C()
    nep(s, (0, 0.5, lerp(8.6, 7.0, u)), light=(math.cos(a) * 1.2, 0.35, math.sin(a) * 1.1 - 0.25), roll=0.45, spin=t * 0.004, gain=1.7,
        cx=1120 + j(0), cy=450 + j(2))
    s.blur(3.2)
    c.img = c.img * (1 - np.clip(s.img.max(2, keepdims=True) * 4, 0, 1)) + s.img
    v = fin(t, S.end("Neptun") + 0.1, 0.7)
    V.scope(c, SND, A0 + t, 850, 125, 0.55 * v, 0.05)
    c.label("Ton an", 960, 1000, 34, 0.55 * v * (1 - fin(t, S.dur - 1.0, 0.5)), track=0.28)


def s1(c, u, t, S):
    c.photo("PIA21839", 1.04 + 0.14 * u, 0.62, 0.45, 1.25, 0.5, gamma=0.92)
    c.flare(40, 640, 0.9, 0.55)


HITS = None


def hits():
    """Zeitpunkte lauter Knackser in der Aufnahme (damit Bild und Ton zusammenpassen)"""
    global HITS
    if HITS is None:
        V.scope(V.C(), SND, 1.0, 0, 1)
        a, sr = V._misc[("wav", SND)]
        n = sr // 50
        e = np.abs(a[:len(a) // n * n]).reshape(-1, n).max(1)
        HITS = [i / 50 for i in range(2, len(e) - 2) if e[i] == e[i - 2:i + 3].max() and e[i] > np.percentile(e, 80)]
    return HITS


def s2(c, u, t, S):
    """Staubkörner prasseln auf die Sonde"""
    c.fog(900, 500, 900, SKY)
    c.photo("PIA17049", 2.1 + 0.25 * u, 0.40, 0.42, 1.35, 0.4, mode="add", dst=(900, 560))
    c.warp(t, 1.5, 420, 7, 0.75, 1500, 260)
    T = A0 + S.t0 + t
    for h in hits():
        d = T - h
        if 0 <= d < 0.30:
            r = np.random.default_rng(int(h * 50))
            x, y = 900 + r.normal(0, 150), 520 + r.normal(0, 120)
            g = math.exp(-d * 11)
            c.glow(x, y, 9 + 34 * d, (1.0, 0.93, 0.82), 2.2 * g)
            for q in range(7):
                a = r.uniform(0, 6.28)
                l = r.uniform(120, 420) * d
                c.line(x + math.cos(a) * l * 0.5, y + math.sin(a) * l * 0.5, x + math.cos(a) * l, y + math.sin(a) * l, 0.9 * g, 2)


AU = [("", 0.39), ("", 0.72), ("Erde", 1.0), ("", 1.52), ("Jupiter", 5.2), ("Saturn", 9.58), ("Uranus", 19.2), ("Neptun", 30.07)]


def s3(c, u, t, S):
    """maßstäbliche Abstände, Lichtpuls läuft von der Sonne zum Neptun"""
    c.fog(200, 540, 800, (0.16, 0.14, 0.12))
    c.stars(320, 4, 0.5)
    x0, x1, y = 130, 1700, 560
    X = lambda au: x0 + au / 30.07 * (x1 - x0)
    c.flare(x0 - 60, y, 1.5, 0.95)
    g = ease((t - 0.15) / 1.0)
    c.line(x0, y, x0 + (x1 - x0) * g, y, 0.35, 2)
    for i, (n, au) in enumerate(AU):
        v = fin(t, 0.25 + 0.09 * i, 0.4)
        c.dot(X(au), y, (3, 4, 4.5, 3.5, 9, 8, 6, 6)[i], v, glow=0.3 * v)
        if n and n != "Neptun":
            c.label(n, X(au), y + 48, 32, 0.75 * v)
    nep(c, (0, 0.6, 9), light=(-1, 0.25, 0.55), cx=x1 + 40, cy=y, gain=1.5, ss=2, fov=70)
    k = clamp((t - S.w("Selbst") + 0.1) / 2.6)
    if k > 0:
        xx = X(30.07 * k)
        for i in range(24):
            c.dot(xx - i * 9 * min(1, k * 9), y, 5.5 * (1 - i / 26), 1 - i / 26, (1, 0.95, 0.8), glow=0)
        c.glow(xx, y, 30, (1, 0.9, 0.7), 1.0)
        m = 250 * k
        c.label(f"{int(m // 60)} h {int(m % 60):02d} min", min(xx, 1560), y - 80, 54, 0.95, "mm", "Montserrat-300")


def s4(c, u, t, S):
    """Uranus weicht von seiner berechneten Bahn ab"""
    c.fog(700, 560, 900, SKY)
    c.stars(260, 6, 0.45)
    cx, cy, r, ry = 760, 1300, 1150, 860
    c.circle(cx, cy, r, 0.32, 2, a0=180, u=0.5)
    c.flare(cx, 1090, 0.7, 0.3)
    a = lambda k: math.radians(-128 + 62 * k)
    k = clamp(t / S.dur) ** 0.9
    ks = np.linspace(0, k, 80)
    dev = lambda q: 62 * ease((q - 0.35) / 0.65) ** 1.2
    c.circle(cx, cy, r, 0.0)
    pts = [(cx + math.cos(a(q)) * (r + dev(q)), cy + math.sin(a(q)) * (r + dev(q))) for q in ks]
    c.poly(pts, 0.95, 4, glow=0.7)
    x, y = pts[-1]
    xi, yi = cx + math.cos(a(k)) * r, cy + math.sin(a(k)) * r
    c.circle(xi, yi, 22, 0.55, 2)
    c.over(rt.planet(W, H, asset("2k_uranus"), (0, 0, 9), fov=2 * math.degrees(math.atan(540 / (46 * 9))), light=(-0.3, -1.0, 0.8), cx=x, cy=y, ss=2), 1.4, 0.6)
    c.label("Uranus", x - 10, y + 88, 34, 0.85)
    b = fin(t, S.w("Unsichtbares") - 0.2, 0.7)
    X, Y = 1480, 190
    if b > 0:
        for i in range(4):
            q = (t * 0.55 + i / 4) % 1
            c.circle(X, Y, 250 * (1 - q) + 40, 0.5 * b * q, 2)
        for i in range(16):
            q = (t * 0.6 + i / 16) % 1
            c.dot(lerp(x, X, q), lerp(y, Y, q), 2.6, 0.8 * b * math.sin(math.pi * q), glow=0)


def llh(lat, lon, spin, r=1.0):
    u = (lon + 180) / 360          # Bildspalte; rt: u = -(atan2(z,x)/2pi + spin)
    a = 2 * math.pi * (-u - spin)
    la = math.radians(lat)
    return np.array([r * math.cos(la) * math.cos(a), r * math.sin(la), r * math.cos(la) * math.sin(a)])


def s5(c, u, t, S):
    """Brief von Paris nach Berlin über das nächtliche Europa, danach der Fund am Himmel"""
    tb = S.w("Noch") - 0.25
    if t < tb:
        q = t / tb
        c.stars(200, 3, 0.5)
        m = llh(49.5, 9.0, 0.0)
        up = np.array([0, 1, 0.0])
        cam = m * lerp(1.52, 1.40, q) - up * 0.20
        tg = m * 1.0 + up * 0.02
        c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, tg, fov=34, light=tuple(m * 0.8 + up * 0.5 - np.cross(up, m) * 0.6), atmo=0.4, ss=2), 0.62, 0.30, tint=(1.05, 1.0, 0.92), gamma=1.25)
        A, B = llh(48.85, 2.35, 0.0), llh(52.52, 13.4, 0.0)
        g = ease((t - 0.7) / max(0.8, tb - 1.6))
        P = []
        for k in np.linspace(0, g, 50):
            p = A * (1 - k) + B * k
            P.append(p / np.linalg.norm(p) * (1.0 + 0.035 * math.sin(math.pi * k)))
        x, y, _ = proj(P, cam, tg, 34)
        xa, ya, _ = proj([A, B], cam, tg, 34)
        c.poly(np.stack([x, y], 1), 1.0, 4, glow=1.0)
        c.dot(xa[0], ya[0], 8, fin(t, 0.4, 0.3))
        c.label("Paris", xa[0] - 26, ya[0] + 6, 46, fin(t, 0.4, 0.4), "rm")
        c.dot(x[-1], y[-1], 7, 1.0)
        c.label("Berlin", xa[1] + 28, ya[1] + 4, 46, fin(g, 0.85, 0.15), "lm")
        return
    q = t - tb
    c.fog(960, 540, 900, SKY)
    z = 0.35 * ease(q / 2.4)
    c.stars(700, 21, 0.95, z=z, size=1.25)
    k = ease((q - 0.3) / 1.3)
    x, y = 1180, 560
    r = lerp(620, 62, k)
    for sg in (-1, 1):
        c.line(x + sg * r, y, x + sg * (r + 900), y, 0.35 * k, 2)
        c.line(x, y + sg * r, x, y + sg * (r + 700), 0.35 * k, 2)
    c.circle(x, y, r, 0.85, 3)
    c.dot(x, y, 6.5 + 2.0 * ease(q / 2), fin(q, 0.2, 0.5), (0.55, 0.78, 1.0), glow=1.0)


def s6(c, u, t, S):
    """eine Umrundung mit Jahreszähler"""
    c.fog(960, 560, 1000, SKY)
    c.stars(260, 9, 0.5)
    cx, cy, rx, ry = 960, 560, 760, 250
    c.flare(cx, cy, 1.15, 0.75)
    for a_, b_ in ((60, 20), (160, 52), (290, 95), (470, 155)):
        c.circle(cx, cy, a_, 0.18, 2, ry=b_)
        w = t * 26 / (a_ / 60) ** 1.5 + a_
        c.dot(cx + math.cos(w) * a_, cy + math.sin(w) * b_, 4.5, 0.8, glow=0.2)
    c.circle(cx, cy, rx, 0.25, 2, ry=ry)
    k = ease((t - S.w("Seit") + 0.2) / 2.6)
    k0 = 0.14 * min(1, t / max(0.1, S.w("Seit")))
    a0 = 150
    c.circle(cx, cy, rx, 1.0, 5, u=max(0.004, k), ry=ry, a0=a0, glow=0.9)
    a = math.radians(a0 + 360 * k)
    x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
    r = 34 + 12 * math.sin(a)
    nep(c, (0, 0.4, 9), light=(cx - x, 60, 260), cx=x, cy=y, fov=2 * math.degrees(math.atan(540 / (r * 9))), gain=1.7)
    if t > S.w("Seit") - 0.2:
        c.label(str(int(1846 + 165 * k)), cx, 764, 70, 0.95 * fin(t, S.w("Seit") - 0.2, 0.4), "mm", "Montserrat-300")


kmh = lambda v: f"{int(round(v / 10) * 10):,}".replace(",", ".")


def s7(c, u, t, S):
    """echtes Voyager-Foto mit dem Großen Dunklen Fleck, Windbahnen darüber"""
    z = 1.10 + 0.14 * u
    c.photo("PIA01142", z, 0.56, 0.46, 0.92, 0.95, gamma=1.55, tint=(0.80, 0.92, 1.10), blur=1.2)
    c.fog(960, 540, 900, (0.02, 0.03, 0.05))
    rng = np.random.default_rng(3)
    sp = 0.6 + 1.6 * fin(t, S.w("2.000") - 0.3, 0.8)
    for i in range(110):
        y = rng.uniform(-60, H + 60)
        L = rng.uniform(90, 420)
        v = rng.uniform(700, 1700)
        x = W + 500 - ((t * v * 0.9 + (sp - 0.6) * v * 0.35 * t + rng.random() * 2900) % 2900)
        q = np.linspace(0, 1, 8)
        yy = y + 0.05 * (x + q * L - 960) + 14 * np.sin((x + q * L) / 260 + i)
        c.poly(np.stack([x + q * L, yy], 1), 0.10 + 0.34 * rng.random() ** 2, 2)


OCT = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1.0, 0), (0, -1.35, 0)], float)
FAC = [(4, 0, 2), (4, 2, 1), (4, 1, 3), (4, 3, 0), (5, 2, 0), (5, 1, 2), (5, 3, 1), (5, 0, 3)]


def gems(c, t, n=64, seed=1, gain=1.0, speed=1.0):
    rng = np.random.default_rng(seed)
    L = []
    for i in range(n):
        z = rng.uniform(0.25, 1.0) ** 1.4
        L.append((z, rng.random() * (W + 200) - 100, rng.random(), rng.uniform(0, 6.28, 3), rng.uniform(-1.6, 1.6, 3), i))
    L.sort(key=lambda q: q[0])
    lay = np.zeros((H, W, 3), np.uint8)
    lt = np.array([0.35, 0.75, 0.55])
    lt /= np.linalg.norm(lt)
    sp = []
    for z, x, y0, ph, w, i in L:
        y = ((y0 + t * speed * (0.10 + 0.32 * z)) % 1.25) * H * 1.12 - 130
        s = 5 + 54 * z ** 2.2
        a, b, g = ph + w * t
        ca, sa, cb, sb, cg, sg = math.cos(a), math.sin(a), math.cos(b * 0.35), math.sin(b * 0.35), math.cos(g * 0.3), math.sin(g * 0.3)
        Rm = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
        Rm = np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]]) @ Rm
        P = OCT @ Rm.T
        for f in FAC:
            v = P[list(f)]
            nn = np.cross(v[1] - v[0], v[2] - v[0])
            nn /= np.linalg.norm(nn) + 1e-9
            if nn @ v.mean(0) < 0:
                nn = -nn
            if nn[2] <= 0:
                continue
            d = max(0.0, nn @ lt)
            hh = max(0.0, nn @ ((lt + np.array([0, 0, 1])) / np.linalg.norm(lt + np.array([0, 0, 1])))) ** 40
            fl = abs(math.sin(nn @ np.array([7.0, 11.0, 5.0]) + i)) ** 3      # innere Reflexe
            q = (0.05 + 0.30 * d + 0.85 * fl + 1.8 * hh) * (0.30 + 0.70 * z)
            col = (min(255, int(255 * q * 0.86)), min(255, int(255 * q * 0.97)), min(255, int(255 * q * 1.12)))
            pts = np.stack([x + v[:, 0] * s, y - v[:, 1] * s], 1)
            V.cv2.fillConvexPoly(lay, (pts * 16).astype(np.int32), col, V.cv2.LINE_AA, 4)
            if (hh > 0.4 or fl > 0.94) and s > 10:
                sp.append((x + v[:, 0].mean() * s, y - v[:, 1].mean() * s, s, max(hh, (fl - 0.94) * 12)))
    c.img += lay.astype(np.float32) / 255 * gain
    for x, y, s, hh in sp:
        c.glow(x, y, s * 0.5, (0.85, 0.95, 1.0), 0.9 * hh * gain)
        l = s * 2.0 * hh
        c.line(x - l, y, x + l, y, 0.6 * gain, 2)
        c.line(x, y - l, x, y + l, 0.6 * gain, 2)


def s8(c, u, t, S):
    n = V.noise2(1400, 2600, 520, 15)
    o = int(t * 120) % 1400
    big = V.cv2.resize(n[o:o + 1080], (W, H), interpolation=V.cv2.INTER_LINEAR)
    c.img += (np.clip(big - 0.25, 0, 1) ** 1.5)[..., None] * np.array([0.10, 0.26, 0.50], np.float32) * 0.95
    c.glow(960, -60, 900, (0.25, 0.45, 0.75), 0.75, 1.6)
    c.title()
    gems(c, t + 3, n=80, gain=1.15 * fin(t, 0.0, 0.7))


def s9(c, u, t, S):
    """Labor: Laser trifft Plastik, ein Diamant bleibt"""
    c.fog(1100, 540, 900, (0.10, 0.11, 0.14))
    tl = S.w("Laser") - 0.05
    k = clamp((t - tl) / 0.10)
    b = math.exp(-max(0, t - tl) * 2.4) if t > tl else 0
    x, y = 1130, 500
    pre = 1 - fin(t, tl, 0.12)
    c.poly([(x - 9, y - 210), (x + 9, y - 210), (x + 9, y + 210), (x - 9, y + 210)], 0.9 * pre, 3, closed=True, glow=0.5)
    c.label("Plastik", x + 40, y - 170, 38, 0.8 * pre * fin(t, 0.2, 0.4), "lm")
    if t > tl:
        c.poly([(-50, y), (lerp(-50, x, k), y)], 1.0 * b, 9, (0.75, 0.95, 1.0), glow=3.0)
        c.glow(x, y, 90 + 420 * (t - tl), (0.8, 0.93, 1.0), 2.4 * b)
        rng = np.random.default_rng(4)
        d = t - tl
        for i in range(60):
            a, v = rng.uniform(0, 6.28), rng.uniform(80, 900)
            rr = v * (1 - math.exp(-d * 2.2)) / 1.4
            c.dot(x + math.cos(a) * rr, y + math.sin(a) * rr, 1.3 + 2 * rng.random(), 0.9 * math.exp(-d * 0.8), glow=0)
        s = V.C()
        q = ease((d - 0.35) / 0.8)
        if q > 0.01:
            one_gem(c, x, y, 150 * q, d * 0.9, q)


def one_gem(c, x, y, s, a, g):
    lay = np.zeros((H, W, 3), np.uint8)
    P = OCT @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]).T
    e = 0.3
    P = P @ np.array([[1, 0, 0], [0, math.cos(e), -math.sin(e)], [0, math.sin(e), math.cos(e)]]).T
    lt = np.array([0.4, 0.75, 0.52])
    for f in sorted(FAC, key=lambda f: P[list(f), 2].mean()):
        v = P[list(f)]
        nn = np.cross(v[1] - v[0], v[2] - v[0])
        nn /= np.linalg.norm(nn)
        if nn @ v.mean(0) < 0:
            nn = -nn
        front = nn[2] > 0
        q = 0.14 + 0.55 * max(0, nn @ lt) + 0.9 * max(0, nn @ np.array([0.2, 0.42, 0.88])) ** 24
        q *= 1.0 if front else 0.35
        pts = np.stack([x + v[:, 0] * s, y - v[:, 1] * s], 1)
        cc = np.zeros((H, W), np.uint8)
        V.cv2.fillConvexPoly(cc, (pts * 16).astype(np.int32), 255, V.cv2.LINE_AA, 4)
        c.img += (cc.astype(np.float32) / 255)[..., None] * np.array([0.82, 0.93, 1.08], np.float32) * q * 0.75 * g
        c.poly(pts, 0.35 * g if front else 0.12 * g, 2, closed=True)


def s10(c, u, t, S):
    """berühmtes Blau → echte Farbe (gleiches Voyager-Foto, Kontrast zurückgenommen)"""
    tw = S.w("Wirklichkeit") - 0.25
    k = ease((t - tw) / 1.15)
    kw = dict(fit="contain", box=(1080, 1080), dst=(1090, 520))
    z = 1.0 + 0.04 * u
    c.photo("PIA01492", z, 0.5, 0.5, 1.15, 1.25, mode="add", **kw)
    if k > 0:
        e = V.C()
        e.photo("PIA01492", z, 0.5, 0.5, 1.0, 0.0, gamma=0.55, mode="add", **kw)
        l = e.img[..., :1]
        m = np.clip((l - 0.12) / 0.10, 0, 1)
        l = l * 0.45 + V.cv2.GaussianBlur(l, (0, 0), 40)[..., None] * 0.55
        e.img = l * m * np.array([0.86, 1.10, 1.16], np.float32) * 1.05
        xw = lerp(480, 1720, k)
        w = np.clip((xw - np.arange(W, dtype=np.float32)) / 14, 0, 1)[None, :, None]
        c.img = c.img * (1 - w) + e.img * w
        c.line(xw, 0, xw, H, 0.8 * math.sin(math.pi * clamp(k * 1.0)), 3, glow=1.0)
    c.fog(960, 540, 1100, (0.06, 0.06, 0.08))


def s11(c, u, t, S):
    c.photo("PIA02215", 1.06 + 0.22 * u, 0.42, 0.42, 1.45, 0.3, gamma=0.95, black=0.07)
    c.stars(140, 31, 0.4)


def s12(c, u, t, S):
    """etwas Großes verdeckt die Sterne – und wird sichtbar"""
    c.fog(960, 500, 1100, (0.09, 0.095, 0.12))
    c.stars(900, 41, 0.9, size=1.15, dx=-t * 4)
    k = ease((t - S.w("übersehen") + 0.2) / 2.2)
    c.title()
    x = lerp(1720, 1585, u)
    d = 5.4
    L = (math.cos(lerp(-1.9, -0.95, k)) * -1.0, 0.35, math.sin(lerp(-1.75, -0.75, k)))
    r = rt.planet(W, H, asset("2k_jupiter"), (0, 0.6, d), fov=30, light=L, cx=x, cy=640, atmo=1.0 * k, atm=(0.7, 0.8, 1.0), ambient=0.0, ss=2, spin=t * 0.004)
    c.over(r, 2.1 * k, 0.12)


SHOTS = [
    dict(lines=["Das ist Neptun."], hold=5.2, vis=s0, title_out=-3.5,
         title=[("Das", 132, 150, 330, "Das", dict(fade=0.12)), ("ist", 104, 176, 446, "ist"), ("Neptun", 236, 330, 490, "Neptun")]),
    dict(lines=["Das ist kein Filmsound. Das hat die Sonde Voyager 2 aufgenommen, neunzehnhundertneunundachtzig, direkt am Neptun."], vis=s1,
         title=[("Voyager 2", 180, 130, 260, "Voyager"), ("1989", 260, 190, 470, "neunzehn")]),
    dict(lines=["Jedes Knistern ist ein Staubkorn, das auf die Sonde kracht."], vis=s2, cut=True,
         title=[("Staub", 230, 1130, 780, "Staubkorn")]),
    dict(lines=["Er ist der fernste Planet unseres Sonnensystems. Viereinhalb Milliarden Kilometer von uns entfernt. Selbst das Licht braucht dafür vier Stunden."],
         vis=s3, title=[("4,5 Milliarden", 210, 960, 220, "Viereinhalb", dict(anchor="m")), ("Kilometer", 120, 960, 370, "Kilometer", dict(anchor="m"))]),
    dict(lines=["Mit bloßem Auge siehst du ihn nie. Gefunden hat ihn zuerst die Mathematik. Denn Uranus flog nicht so, wie er sollte. Irgendetwas Unsichtbares zog an ihm."],
         vis=s4, title=[("nur mit", 100, 130, 600, "Mathematik", dict(out=7.2)), ("Mathematik", 190, 130, 735, "Mathematik", dict(out=7.2)), ("?", 330, 1480, 190, "Unsichtbares", dict(anchor="m"))]),
    dict(lines=["In Paris rechnet einer aus, wo es sein muss, und schickt einen Brief nach Berlin. Noch in derselben Nacht haben sie ihn gefunden."], vis=s5, licht=dict(e=1.7, kon=1.15, rand=0.4),
         title=[("1846", 280, 140, 260, 0.35, dict(out=4.6)), ("gefunden", 220, 120, 250, "gefunden")]),
    dict(lines=["Ein Jahr dauert dort 165 Erdenjahre. Seit seiner Entdeckung hat er die Sonne erst ein einziges Mal umrundet."], vis=s6,
         title=[("1 Jahr = 165 Jahre", 150, 960, 190, "165", dict(anchor="m"))]),
    dict(lines=["Seine Winde sind die schnellsten von allen Planeten. Über 2.000 Kilometer pro Stunde. Schneller als der Schall."], vis=s7,
         title=[("2.000", 330, 960, 400, "2.000", dict(anchor="m", count=(0, 2000, 1.0, kmh))), ("km/h", 130, 960, 620, "Kilometer", dict(anchor="m"))]),
    dict(lines=["Und tief in seinem Inneren regnet es vermutlich Diamanten."], vis=s8, title_out=0.5,
         title=[("Diamanten", 290, 960, 470, "vermutlich", dict(anchor="m"))]),
    dict(lines=["Deutsche Forscher haben das nachgestellt. Mit einem Laser und Plastik. Es hat funktioniert."], vis=s9, title=[("im", 110, 150, 250, "nachgestellt"), ("Labor", 210, 170, 400, "nachgestellt")]),
    dict(lines=["Und dieses tiefe Blau? Ist nicht echt. Die berühmten Fotos wurden verstärkt. In Wirklichkeit sieht er so aus."], vis=s10, hold=0.9,
         title=[("nicht", 130, 130, 300, "nicht", dict(out=3.6)), ("echt", 230, 150, 460, "echt", dict(out=3.6)), ("die echte", 110, 120, 330, "sieht"), ("Farbe", 210, 120, 480, "sieht")]),
    dict(lines=["Nur eine einzige Sonde war jemals dort. Ein einziges Mal."], vis=s11, title_out=0.3,
         title=[("ein einziges", 150, 760, 640, "Ein", dict(n=2)), ("Mal", 250, 1330, 790, "Mal")]),
    dict(lines=["Wenn sich ein ganzer Planet so lange verstecken konnte, was übersehen wir dann noch?"], vis=s12, tail=2.4,
         title=[("was", 130, 150, 230, "was"), ("übersehen", 200, 150, 380, "übersehen"), ("wir noch?", 140, 360, 540, "dann")]),
]
STILL = {0: (0.12, 0.6, 0.9), 3: (0.4, 0.85), 4: (0.35, 0.6, 0.92), 5: (0.35, 0.55, 0.9), 9: (0.4, 0.75, 0.95), 10: (0.3, 0.75, 0.97), 12: (0.4, 0.65, 0.95)}


def audio(fx, vo, S, total, add, SR):
    a = V.decode(os.path.join(V.ROOT, "assets", "sound", SND))
    h = S[0].dur
    e2 = S[2].t0 + S[2].dur
    n = int((e2 + 0.6) * SR)
    x = a[int(A0 * SR):int(A0 * SR) + n].copy()
    t = np.arange(len(x)) / SR
    e = S[0].end("Neptun")
    k = S[2].t0
    kp = [0, 0.05, e, e + 0.5, h - 0.4, h + 0.9, k - 0.1, k + 0.05, k + 0.8, e2, e2 + 0.5]
    x *= np.interp(t, kp, [0, 0.10, 0.16, 0.55, 0.55, 0.05, 0.05, 0.34, 0.16, 0.12, 0]).astype(np.float32)
    add(fx, x, 0.0)
