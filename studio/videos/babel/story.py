"""Das Buch, in dem dein Tod steht – die Bibliothek von Babel (Borges 1941, seit 2015 im Internet).

Fakten: 25 Zeichen, 410 Seiten x 40 Zeilen x 80 Zeichen = 1.312.000 Stellen je Buch → 25^1.312.000 Bücher, eine Zahl mit 1.834.098 Stellen;
Atome im sichtbaren Universum ≈ 10^80. Borges leitete ab 1955 die argentinische Nationalbibliothek und war da fast blind.
libraryofbabel.info (Jonathan Basile, 2015): jede mögliche Seite mit 3200 Zeichen (a–z, Komma, Punkt, Leerzeichen).
Die Seite in Szene 7 ist echt: dort gesucht und gefunden, Wand 2, Regal 4, Band 30, Seite 238 (assets/babel/seite238.txt)."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import extras as X
import bibliothek as B
from wide import W, H, fin, ease, lerp, clamp, asset, cv2, proj

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
MAX_PAUSE = 0.52
FADE_OUT = 0.6
LOWER = ("es gibt ein in dem steht wie du stirbst und das ist kein erfindet eine mit jeder möglichen aus darin jedes je gab nie geschrieben wurde eins "
         "über dein ganzes sind so viele dass ganze zu klein dafür wäre später leitete er wirklich da konnte schon nicht mehr lesen jetzt wird krank diese im "
         "jede mögliche seite ich hab ausprobiert der den gerade sage hier deine letzte an nur daneben auch jeder falsche niemand kann dir sagen welche stimmt "
         "alles was jemals wirst dort also hast dann etwas neues gesagt oder liest vor")
WARM = np.array([1.0, 0.80, 0.52], np.float32)
BUCH = (0, 0, 3, 4)
ABC = "abcdefghijklmnopqrstuvwxyz,. "


# ---------------------------------------------------------------- Bausteine
def mensch():
    def mk():
        m, R = X.koerper(420, 0, X.STEHT)
        y, x = np.nonzero(m > 0.5)
        h = max(R - x.min(), x.max() - R) + 6
        return m[y.min() - 3:y.max() + 3, R - h:R + h].astype(np.float32).copy()
    return X.merk("mensch", mk)


def bib(c, cam, ziel, t, fov=60, roll=0.0, glut=0.0, lampe=1.0, nebel=26.0, figur=None, gain=1.0, buch=BUCH, hof=1.0):
    """Bibliothek zeichnen, dazu Lichthof um alles Helle; gibt die Bildposition des leuchtenden Buchs zurück"""
    im = B.bild(cam, ziel, t, fov, roll, buch=buch if glut > 0 else None, glut=glut, lampe=lampe, nebel=nebel, figur=figur)
    im = (1 - np.exp(-np.clip(im, 0, None) * 4.2 * gain)) ** 0.92 * 0.80      # Lampen bändigen, Regale aus dem Schwarz holen
    k = cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    k = np.clip(k - 0.42, 0, 2)
    k = cv2.GaussianBlur(k, (0, 0), 3) * 0.7 + cv2.GaussianBlur(k, (0, 0), 14) * 1.5
    c.img += im + cv2.resize(k, (W, H), interpolation=cv2.INTER_LINEAR)
    x, y, z = proj(np.array([B.ort(buch)]), cam, ziel, fov, roll)
    if glut > 0 and z[0] > 0:
        c.glow(x[0], y[0], 90 + 340 / z[0], WARM, 0.35 * min(1.5, glut) * hof, 1)
    return x[0], y[0], z[0]


def gleit(P, u):
    """weicher Weg durch Stützpunkte (Catmull-Rom)"""
    P = [np.array(p, float) for p in P]
    n = len(P) - 1
    s = clamp(u) * n
    i = min(int(s), n - 1)
    f = s - i
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(n, i + 2)]
    return 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)


def blatt(zeilen, cw, ch, size, fname="RobotoCondensed-400"):
    """Zeichenraster als Maske (0..1); jedes Zeichen sitzt mittig in seiner Zelle"""
    lay = np.zeros((len(zeilen) * ch, len(zeilen[0]) * cw), np.float32)
    f = V.font(fname, size)
    asc, desc = f.getmetrics()
    for j, z in enumerate(zeilen):
        for i, k in enumerate(z):
            if k == " ":
                continue
            a = X.glyph(k, size, fname)
            a = a[0] if isinstance(a, tuple) else a
            X.stempel(lay, a, (i + 0.5) * cw, (j + 0.5) * ch)
    return np.clip(lay, 0, 1)


def wirr(n, m, seed):
    rng = np.random.default_rng(seed)
    return ["".join(ABC[q] for q in r) for r in rng.integers(0, len(ABC), (n, m))]


def setze(Z, liste):
    Z = list(Z)
    for j, i, s in liste:
        Z[j] = Z[j][:i] + s + Z[j][i + len(s):]
    return Z


def feld(c, tex, hell, z=1.0, fx=0.5, fy=0.5, gain=1.0, rgb=(0.80, 0.95, 1.0), gold=None, dst=(960, 540)):
    """Zeichenfläche mit Helligkeit je Zelle (hell) und goldenem Anteil (gold), Zoom z um fx, fy"""
    h, w = tex.shape
    M = np.array([[z, 0, dst[0] - z * fx * w], [0, z, dst[1] - z * fy * h]], np.float32)
    a = cv2.warpAffine(tex, M, (W, H), flags=cv2.INTER_LINEAR if z > 0.75 else cv2.INTER_AREA)
    R, Cc = hell.shape
    M2 = np.array([[z * w / Cc, 0, M[0, 2] + 0.5 * z * w / Cc], [0, z * h / R, M[1, 2] + 0.5 * z * h / R]], np.float32)
    b = cv2.warpAffine(hell.astype(np.float32), M2, (W, H), flags=cv2.INTER_NEAREST)
    c.img += (a * b)[..., None] * np.array(rgb, np.float32) * gain
    if gold is not None:
        g = a * cv2.warpAffine(gold.astype(np.float32), M2, (W, H), flags=cv2.INTER_NEAREST)
        s = cv2.GaussianBlur(cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5)
        s = cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)
        c.img = c.img * (1 - np.clip(g, 0, 1))[..., None] + (g * 1.35 + s * 1.5)[..., None] * np.array([1.0, 0.80, 0.50], np.float32)


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Sturz in den Schacht, auf das eine leuchtende Buch zu"""
    k = clamp(t / (S.dur + 0.1)) ** 1.25
    o = B.ort(BUCH)
    cam = gleit([(-1.9, 8.6, -4.4), (-1.2, 5.4, 0.2), (0.0, 2.55, 3.6), (o[0] - 0.10, o[1] + 0.12, o[2] - 0.95)], k)
    z = o + (1 - ease(k)) * np.array([0.3, -1.6, -1.2])
    bib(c, cam, z, t, lerp(66, 50, k), 0.45 * (1 - ease(k * 1.1)), glut=lerp(1.5, 0.62, k ** 3) + 0.08 * math.sin(t * 5), nebel=34, hof=lerp(2.4, 0.5, k), gain=lerp(1.0, 0.42, k ** 4))
    X.schnee(c, t, 160, 4, (6, 12), 0.35, rgb=(1, 0.85, 0.6))


def s1(c, u, t, S):
    """Buchstabensturm → ordnet sich bei „Mathematik“ zum Raster"""
    b = S.w("Mathematik") - 0.30
    def mk():
        rng = np.random.default_rng(12)
        n = 760
        return dict(n=n, q=rng.integers(0, 26, n), a=rng.random(n) * 6.283, r=0.25 + rng.random(n) ** 0.6 * 1.9, y=rng.random(n) * 2.6 - 1.3, z=rng.random(n), v=0.4 + 0.9 * rng.random(n), d=rng.random(n))
    P = X.merk("sturm", mk)
    n = P["n"]
    c.fog(960, 520, 900, (0.10, 0.072, 0.040), 0.9 * (1 - 0.7 * fin(t, b, 0.5)))
    zz = (P["z"] - t * 0.10 * P["v"]) % 1.0 * 3.2 + 0.35
    a = P["a"] + t * 0.7 * P["v"]
    x0 = 960 + np.cos(a) * P["r"] / zz * 620
    y0 = 520 + (np.sin(a) * P["r"] * 0.75) / zz * 620
    s0_ = 0.62 / zz
    v0 = np.clip(1.25 - zz / 3.4, 0, 1) * np.clip((zz - 0.35) * 5, 0, 1) * 0.95
    i = np.arange(n)
    x1, y1 = 960 + (i % 38 - 18.5) * 50, 540 + (i // 38 - 9.5) * 55
    lay = np.zeros((H, W), np.float32)
    for j in range(n):
        k = ease(clamp((t - b - 0.30 * P["d"][j]) / 0.55))
        x, y, s = lerp(x0[j], x1[j], k), lerp(y0[j], y1[j], k), lerp(s0_[j], 0.36, k)
        v = lerp(v0[j], 0.42 + 0.18 * math.sin(t * 3 + P["a"][j]), k)
        if v > 0.02 and -80 < x < W + 80 and -80 < y < H + 80:
            q = X.glyph(ABC[P["q"][j]], 96, "Montserrat-300")
            X.stempel(lay, q[0] if isinstance(q, tuple) else q, x, y, v, s)
    k = fin(t, b, 0.8)
    c.img += np.clip(lay, 0, 1)[..., None] * (WARM * (1 - k) + np.array([0.72, 0.92, 1.0], np.float32) * k)
    c.img = X.stoss(c.img, t - b - 0.35, 960, 540, 24, 1700, 200, 0.7)


def s2(c, u, t, S):
    """1941 → Zahlenschloss aus Buchstaben → die Bibliothek erscheint"""
    a, b = S.w("Bibliothek") - 0.25, S.w("möglichen") - 0.35
    if t < a:
        Z = X.merk("maschine", lambda: wirr(9, 64, 41))
        tex = X.merk("masch", lambda: blatt(Z, 44, 74, 52))
        n = int(t / a * 64 * 5.2)
        hell = np.zeros(9 * 64, np.float32)
        hell[:n + 64 * 2] = 0.34
        hell[max(0, n + 64 * 2 - 10):n + 64 * 2] = np.linspace(0.34, 1.4, 10)
        feld(c, tex, hell.reshape(9, 64), 0.92 + 0.03 * t, 0.42 + 0.02 * t, 0.5, 0.9, (1.0, 0.86, 0.64))
        c.fog(960, 540, 1000, (0.05, 0.036, 0.022), 0.8)
        return
    q = t - a
    d = S.dur - a
    k = ease(q / d)
    bib(c, gleit([(0.0, 5.4, -4.4), (0.7, 3.2, -3.9), (1.2, 0.6, -3.1)], k), (lerp(-0.4, 0.4, k), lerp(2.6, -2.2, k), 5), t, lerp(74, 62, k), 0.05 * math.sin(q), nebel=30, lampe=1.0 * fin(q, -0.1, 0.8))
    w = fin(t, b, 0.4)
    if w > 0:                                            # Buchstabenrollen wie ein Zahlenschloss
        lay = np.zeros((H, W), np.float32)
        for i in range(11):
            p = (t - b) * (5.5 + 1.7 * ((i * 7) % 5)) + i * 3.7
            for j in range(-3, 4):
                y = 460 + (j + (p % 1.0) - 0.5) * 118
                f = max(0.0, 1 - abs(y - 460) / 330) ** 1.4
                g = X.glyph(ABC[int(math.floor(p) - j + i * 5) % 26], 104, "Montserrat-300")
                X.stempel(lay, g[0] if isinstance(g, tuple) else g, 960 + (i - 5) * 138, y, f * w, 1.0)
        c.img = c.img * (1 - 0.62 * w) + np.clip(lay, 0, 1)[..., None] * np.array([1.0, 0.88, 0.66], np.float32) * 1.0


def s3(c, u, t, S):
    """an den Regalen entlang, dann in die Tiefe, dann das eine Buch"""
    a, b = S.w("Jedes", 1) - 0.20, S.w("eins") - 0.35
    X_ = (1, 0.85, 0.6)
    if t < a:
        k = t / a
        x = lerp(-2.0, 1.7, k)
        cam = (x, 1.86 + 0.05 * k, B.A + 0.22)
        bib(c, cam, (x + 1.55, 1.92, B.A + B.D), t, 62, 0.0, nebel=30, gain=lerp(1.0, 3.0, max(0.0, k) ** 1.5))
        X.schnee(c, t, 150, 6, (-30, 8), 0.35, rgb=X_)
    elif t < b:
        q = (t - a) / (b - a)
        y = 40 - 34 * q ** 1.5
        w = 0.35 + 0.9 * q
        bib(c, (0.9 * math.cos(w * 2), y, 0.9 * math.sin(w * 2)), (0.25, y - 10, 0.35), t, 82, w * 1.1, nebel=34, gain=1.8)
    else:
        q = ease((t - b) / (S.dur - b))
        o = B.ort(BUCH)
        cam = gleit([(o[0] + 0.05, o[1] + 0.02, o[2] - 0.62), (o[0] - 0.3, o[1] + 0.1, o[2] - 2.6), (-0.9, 2.3, -3.4)], q)
        bib(c, cam, o + np.array([0, -0.35 * q, 0]), t, lerp(46, 58, q), -0.06 * q, glut=lerp(0.55, 1.1, q) + 0.06 * math.sin(t * 5), lampe=lerp(1, 0.7, q), nebel=30, hof=lerp(0.35, 1.2, q), gain=lerp(0.40, 1.1, q))
        X.schnee(c, t, 150, 7, (5, 10), 0.35, rgb=X_)


def ziffern():
    """Kachel mit Zufallsziffern in mehreren Größen"""
    def mk():
        rng = np.random.default_rng(77)
        Z = ["".join(str(q) for q in r) for r in rng.integers(0, 10, (72, 160))]
        a = blatt(Z, 24, 30, 28)
        L = [a]
        for _ in range(5):
            a = cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)
            L.append(a)
        return L
    return X.merk("ziffern", mk)


def s4(c, u, t, S):
    """80 Stellen (Atome) gegen 1,8 Millionen Stellen (Bücher): am Ende ist jede Ziffer nur noch ein Bildpunkt"""
    a = S.w("Universum") - 0.55
    # Größe einer Ziffer: 23 px → 1,02 px
    k = ease(clamp((t - 0.55) / (S.dur - 1.2)))
    s = 23.0 * (1.02 / 23.0) ** k
    L = ziffern()
    lv = int(clamp(math.ceil(math.log2(24 / s) - 0.35), 0, 5))
    T = L[lv]
    f = 24 / 2 ** lv / s                                  # Texturpixel je Bildpixel
    h, w = T.shape
    mx = np.mod((X.xx - 960) * f + 40 * T.shape[1] / 160 + w / 2, w).astype(np.float32)
    my = np.mod((X.yy - 540) * f + h / 2, h).astype(np.float32)
    im = cv2.remap(T, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    if s < 3.2:
        r1 = X.merk('rausch', lambda: np.random.default_rng(5).random((H, W)).astype(np.float32) ** 1.6 * 0.75)
        q = ease((3.2 - s) / 1.9)
        im = im * (1 - q) + r1 * q
    # Block mit 1.834.098 Ziffern: 1920 breit bei 1,02 px → passt fast genau ins Bild
    n = 1834098
    br = 1880
    ho = n / br * 1.25 * s * 0.80
    m = (np.abs(X.xx - 960) < br / 2 * s + 1) & (np.abs(X.yy - 540) < max(ho / 2, 40 * s))
    v = 0.50 * fin(t, 0.5, 0.8)
    c.img += (im * m * v)[..., None] * np.array([0.80, 0.93, 1.0], np.float32) * lerp(1.0, 1.35, k)
    # die Atome: 80 Ziffern in der Mitte
    z = (np.abs(X.xx - 960) < 40 * s) & (np.abs(X.yy - 540 - 0.0 * s) < 0.625 * s)
    r = np.abs(X.yy - 540) < 1.4 * s
    if s > 6:
        c.img *= (1 - 0.92 * (r & (np.abs(X.xx - 960) < 41 * s)))[..., None]
        my2 = np.clip((X.yy - 540) * f + 15 / 2 ** lv + 30 / 2 ** lv * 36, 0, h - 1).astype(np.float32)
        c.img += (cv2.remap(T, mx, my2, cv2.INTER_LINEAR) * z)[..., None] * WARM * 1.5
    else:
        c.line(960 - 40 * s, 540, 960 + 40 * s, 540, 1.4, max(2, int(s * 0.9)), rgb=tuple(WARM), glow=1.0)
    c.label("Atome im Universum: Zahl mit rund 80 Stellen", 960, 540 - max(64, 2.2 * s + 20), 46, 0.95 * fin(t, 0.15, 0.4) * (1 - fin(t, S.dur - 1.15, 0.3)), rgb=(1, 0.86, 0.64))


def s5(c, u, t, S):
    """ein Mann vor den Büchern; dann gehen die Lampen aus und alles verschwimmt"""
    b = S.w("konnte") - 0.15
    st = [b, b + 0.42, b + 0.84, b + 1.26]
    l = 1.0
    for i, q in enumerate(st):
        l = lerp(l, (0.55, 0.28, 0.12, 0.03)[i], fin(t, q, 0.10))
    k = ease(u)
    bib(c, (lerp(-1.3, -0.5, k), 1.9, lerp(-3.8, 0.2, k)), (lerp(-0.4, -0.25, k), 1.75, 6), t, lerp(58, 50, k), 0, nebel=30, gain=1.35, lampe=l, figur=(mensch(), 0, 0, 0.62, -0.25, 1.78))
    c.blur(26 * ease(clamp((t - b) / 1.7)))
    c.fog(960, 540, 900, (0.10, 0.075, 0.020), 0.55 * fin(t, b + 0.3, 1.2) * (1 - 0.6 * fin(t, S.dur - 0.5, 0.5)))   # Borges: „ein gelblicher Nebel“
    X.schnee(c, t, 150, 9, (5, 10), 0.35 * l, rgb=(1, 0.85, 0.6))


def seiten():
    """vier Zufallsseiten 80 x 40 wie auf der Website"""
    return X.merk("seiten", lambda: [blatt(wirr(40, 80, 200 + i), 12, 21, 17) for i in range(4)])


def s6(c, u, t, S):
    """Bibliothek kippt ins Digitale: endlose Wände aus leuchtenden Seiten"""
    a, b = S.w("Diese") - 0.25, S.w("Internet") - 0.30
    e = S.w("Jede") - 0.25
    if t < a:                                              # Adresse wird ins Schwarze getippt
        c.fog(960, 500, 900, (0.020, 0.045, 0.054), 1.0)
        X.schnee(c, t, 260, 10, (4, 6), 0.4)
        n = int(clamp((t - 0.25) / (a - 0.75)) * len(SEITE))
        g = X.text_breit(SEITE, 92)
        x0 = 960 - g[-1] / 2
        c.label(SEITE[:n], x0, 480, 92, 0.95, "lm", "Montserrat-300", rgb=(0.80, 0.97, 1.0), shadow=0)
        if n < len(SEITE) or (t * 2.6) % 1 < 0.55:
            x1 = x0 + g[n] + 42
            c.poly([(x1, 435), (x1, 528)], 1.0, 4, rgb=(0.6, 0.95, 1.0), glow=0.8)
        return
    P = seiten()
    q = t - a
    v = lerp(0.55, 2.3, ease(clamp((t - e) / 3.5)))
    z0 = 0.55 * q + 0.9 * max(0, t - e) * 0.9 + 0.35 * max(0, t - e) ** 2 * 0.35
    foc = 900
    L = []
    for i in range(int(z0 / 1.25) - 1, int(z0 / 1.25) + 14):
        for sd in (-1, 1):
            for lv in (-1, 0, 1):
                L.append((i * 1.25 - z0 + 1.3, sd, lv, i))
    L.sort(key=lambda p: -p[0])
    ro = 0.05 * math.sin(q * 0.4)
    ca, sa = math.cos(ro), math.sin(ro)
    for z, sd, lv, i in L:
        if z < -0.4:
            continue
        x, y = sd * 1.15, lv * 1.42 + 0.05 * math.sin(i * 1.7 + q)
        pt = []
        for dz, dy in ((0, -0.62), (1.05, -0.62), (1.05, 0.62), (0, 0.62)):
            zz = max(0.12, z + dz)
            X1, Y1 = x / zz * foc, (y + dy) / zz * foc
            pt.append((960 + X1 * ca - Y1 * sa, 500 + X1 * sa + Y1 * ca))
        if min(p[0] for p in pt) > W or max(p[0] for p in pt) < 0 or min(p[1] for p in pt) > H or max(p[1] for p in pt) < 0:
            continue
        T = P[(i * 7 + lv * 3 + sd) % 4]
        h, w = T.shape
        src = np.array([(0, 0), (w, 0), (w, h), (0, h)] if sd < 0 else [(w, 0), (0, 0), (0, h), (w, h)], np.float32)
        dn = max(0.12, z + 0.5)
        lvl = 0 if dn < 1.6 else (1 if dn < 3.5 else 2)
        if lvl:
            T = X.merk(("sm", (i * 7 + lv * 3 + sd) % 4, lvl), lambda: cv2.resize(T, (w >> lvl, h >> lvl), interpolation=cv2.INTER_AREA))
            src = src / 2 ** lvl
        M = cv2.getPerspectiveTransform(src, np.array(pt, np.float32))
        x0, y0 = max(0, int(min(p[0] for p in pt))), max(0, int(min(p[1] for p in pt)))
        x1, y1 = min(W, int(max(p[0] for p in pt)) + 1), min(H, int(max(p[1] for p in pt)) + 1)
        if x1 - x0 < 3 or y1 - y0 < 3:
            continue
        M = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], float) @ M
        g = 1.25 * math.exp(-dn / 4.6) * clamp(dn / 0.5) * fin(q, 0.10 * (dn - 0.5), 0.35)
        w_ = cv2.warpPerspective(T, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)
        r = cv2.warpPerspective(np.full(T.shape, 0.045, np.float32), M, (x1 - x0, y1 - y0))
        c.img[y0:y1, x0:x1] = c.img[y0:y1, x0:x1] * (1 - r / 0.045 * 0.8)[..., None] + ((w_ + r) * g)[..., None] * np.array([0.62, 0.95, 1.05], np.float32)
    c.glow(960, 500, 160, (0.35, 0.75, 0.85), 0.5 * fin(q, 0.4, 1.0), 1)


def echte_seite():
    Z = [z.ljust(80)[:80] for z in open(os.path.join(V.ROOT, "assets", "babel", "seite238.txt")).read().split("\n")][:40]
    return Z


SEITE = "libraryofbabel.info"
SATZ = "der satz, den ich gerade sage, steht hier schon"


def s7(c, u, t, S):
    """die echte Seite: Suche, dann leuchtet der Satz mit der Stimme auf"""
    tex = X.merk("echt", lambda: blatt(echte_seite(), 40, 64, 50))
    i0 = X.merk("fund", lambda: "".join(echte_seite()).find(SATZ))
    a = S.w("Der") - 0.10
    e = S.end("schon") + 0.10
    # Zeitpunkt je Zeichen: Wörter der Stimme
    ws = SATZ.split(" ")
    st = []
    n1 = 0
    for w in ws:
        r = w.strip(",")
        try:
            tw = S.w(r, 1) if r in ("ich",) else S.w(r)
        except KeyError:
            tw = a
        st.append((n1, len(w), tw))
        n1 += len(w) + 1
    gold = np.zeros(3200, np.float32)
    for n0, l, tw in st:
        for q in range(l):
            gold[i0 + n0 + q] = fin(t, tw - 0.06 + 0.012 * q, 0.10)
    gold = gold.reshape(40, 80)
    rng = np.random.default_rng(3)
    hell = 0.24 + 0.14 * rng.random((40, 80))
    # Suchlauf: heller Streifen läuft die Zeilen ab
    if t < a:
        z = t / a * 19.5
        hell += 0.75 * np.exp(-((np.arange(40)[:, None] - z) / 0.55) ** 2)
    hell *= fin(t, -0.2, 0.5)
    hell = hell * (1 - 0.35 * fin(t, a, 0.6))
    # Kamera: ganze Seite → rechtes Zeilenende → neue Zeile links → wieder ganz
    m = S.w("sage") - 0.28
    k1 = ease(clamp((t - a + 0.75) / 0.75))
    k2 = ease(clamp((t - m) / 0.42))
    k3 = ease(clamp((t - e) / 1.3))
    z = lerp(lerp(0.60, 1.16, k1), 0.50, k3)
    fx = lerp(lerp(lerp(0.5, 0.845, k1), 0.175, k2), 0.5, k3)
    fy = lerp(lerp(lerp(0.30 + 0.12 * clamp(t / a), 19.5 / 40, k1), 20.5 / 40, k2), 0.50, k3)
    c.fog(960, 520, 1000, (0.02, 0.036, 0.042), 0.9)
    feld(c, tex, hell, z, fx, fy, 1.0, (0.72, 0.95, 1.0), gold, (960, 500))


CH, CW = 27, 80                       # Zeichenmeer 80 x 27 auf 1920 x 1080


def meer(name, liste, seed):
    return X.merk(("meer", name), lambda: blatt(setze(wirr(CH, CW, seed), liste), 56, 94, 72))


def welle_hell(t, seed=5, a=0.19, b=0.11):
    p = X.merk(("ph", seed), lambda: np.random.default_rng(seed).random((CH, CW)) * 6.283)
    return a + b * np.sin(p + t * 1.6)


NACHRICHT = "bin gleich zu hause, warte auf mich"


def s8(c, u, t, S):
    """im Buchstabenmeer leuchten dein Name, deine letzte Nachricht und dein Tag auf"""
    L = [(6, 13, "dein name"), (12, 24, NACHRICHT), (19, 12, "du stirbst an einem dienstag im november")]
    tex = meer("s8", L, 301)
    hell = welle_hell(t) * fin(t, -0.1, 0.4)
    g = np.zeros((CH, CW), np.float32)
    for (j, i, s), w0, dt in zip(L, (S.w("Name") - 0.12, S.w("letzte") - 0.1, S.w("Tag") - 0.15), (0.02, 0.030, 0.034)):
        for q in range(len(s)):
            g[j, i + q] = fin(t, w0 + dt * q, 0.12)
    b, m = S.w("Tag") - 0.15, S.w("letzte") - 0.1
    g[:18] *= 1 - 0.72 * fin(t, b, 0.5)
    g[:9] *= 1 - 0.6 * fin(t, m, 0.5)
    k0, k1, k2 = ease(clamp((t + 0.2) / 1.1)), ease(clamp((t - m + 0.35) / 0.8)), ease(clamp((t - b + 0.35) / 0.8))      # Kamera fährt von Satz zu Satz
    P = np.array([0.62, 0.42, 0.42])
    for k, q in ((k0, (1.45, 17.5 / 80, 6.5 / 27)), (k1, (0.86, 41.5 / 80, 12.5 / 27)), (k2, (0.76, 32.0 / 80, 19.5 / 27))):
        P = P * (1 - k) + np.array(q) * k
    z = P[0] * (1 + 0.012 * t)
    feld(c, tex, hell, z, P[1], P[2], 1.0, (0.72, 0.95, 1.0), g, (960, 480))


TAGE = ("montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag")
MONATE = ("januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember")


def s9(c, u, t, S):
    """alle falschen Tage daneben: das ganze Bild voll, und keiner ist markiert"""
    def mk():
        rng = np.random.default_rng(55)
        L = []
        for j in range(CH):
            for i in (0, 41):
                s = "x" * 50
                while len(s) > 39:
                    s = f"du stirbst an einem {TAGE[rng.integers(7)]} im {MONATE[rng.integers(12)]}".replace("ä", "ae")
                L.append((j, i, s.ljust(39 if i else 41)[:41 if not i else 39]))
        L[2 * 19] = (19, 0, "du stirbst an einem dienstag im november ")
        return L
    L = X.merk("tage", mk)
    tex = X.merk("tagetex", lambda: blatt(setze([" " * CW] * CH, L), 56, 94, 72))
    a, b = S.w("jeder") - 0.35, S.w("niemand") - 0.10
    g = np.zeros((CH, CW), np.float32)
    g[19, :41] = 1.0
    rng = np.random.default_rng(8)
    od = rng.permutation(CH * 2)
    for n, j in enumerate(od):
        r, h = divmod(int(j), 2)
        v = fin(t, a + 1.9 * (n / 54) ** 0.6, 0.10)
        s = slice(0, 41) if h == 0 else slice(41, 80)
        g[r, s] = max(g[r, s].max(), v)
    k = fin(t, b, 0.5)
    # ein Suchlicht springt von Tag zu Tag und findet nichts
    f = np.full((CH, CW), 1 - 0.70 * k, np.float32)
    if t > b:
        i = int((t - b) / 0.16)
        if t < S.dur - 0.7:
            r, h = divmod(int(np.random.default_rng(900 + i).integers(6, 40)), 2)
            f[r, slice(0, 41) if h == 0 else slice(41, 80)] = 1.25
    f *= 1 - fin(t, S.dur - 0.55, 0.45)
    kk = ease(clamp((t - S.w('jeder') + 0.45) / 2.3))
    z = lerp(0.823, 0.44, kk)
    feld(c, tex, g * 0, z, lerp(20.0 / 80, 0.5, kk), lerp(19.5 / 27, 0.47, kk), 1.0, (1, 1, 1), g * f * 0.95, (960, 480))


def s10(c, u, t, S):
    """im Schacht nach oben, Buchstaben steigen zum Licht, davor ein Mensch, der schwebt"""
    y = -30 + 7 * t
    ro = 0.25 + 0.16 * t
    bib(c, (0.15, y, -0.1), (0.0, y + 10, 0.02), t, 78, ro, nebel=34)
    c.glow(960, 540, 120, (1.0, 0.86, 0.62), 1.0, 1)
    c.glow(960, 540, 420, (0.5, 0.42, 0.30), 0.55, 1)
    def mk():
        rng = np.random.default_rng(31)
        n = 230
        return rng.integers(0, 26, n), rng.random(n) * 6.283, 0.35 + rng.random(n) * 1.5, rng.random(n)
    q, a, r, z = X.merk("steigen", mk)
    lay = np.zeros((H, W), np.float32)
    zz = ((z + t * 0.09) % 1.0) * 6 + 0.55
    for i in range(len(q)):
        x_, y_ = 960 + math.cos(a[i] + ro + t * 0.2) * r[i] / zz[i] * 620, 540 + math.sin(a[i] + ro + t * 0.2) * r[i] / zz[i] * 620
        g = X.glyph(ABC[q[i]], 96, "Montserrat-300")
        X.stempel(lay, g[0] if isinstance(g, tuple) else g, x_, y_, clamp(1.15 - zz[i] / 6) * clamp((zz[i] - 0.55) * 3), 0.62 / zz[i])
    c.img += np.clip(lay, 0, 1)[..., None] * WARM * 0.9
    X.figur(c, 960, 548 + 8 * math.sin(t * 1.3), lerp(230, 280, u), 0.10 * math.sin(t * 0.8), 0.9, pose=X.STEHT)


def s11(c, u, t, S):
    """erst der Mensch vor dem Buch, dann nur noch der Satz, den die Stimme gerade abliest"""
    b = S.w("Oder") - 0.28
    if t < b:
        q = ease(t / b)
        o = B.ort(BUCH)
        bib(c, (lerp(0.9, 0.4, q), 1.95, lerp(2.6, -3.6, q)), (0.12, 1.75, 6.2), t, 52, 0, glut=1.1 + 0.1 * math.sin(t * 5), nebel=30, lampe=0.65, figur=(mensch(), 0, 0, 0.70, -0.32, 1.78))
        X.schnee(c, t, 150, 9, (5, 10), 0.35, rgb=(1, 0.85, 0.6))
        return
    s = "oder liest du nur vor"
    j, i = 13, 29
    tex = meer("s11", [(j, i, s)], 444)
    e = S.end("vor")
    hell = welle_hell(t, 9, 0.21, 0.12) * fin(t, b - 0.05, 0.25) * (1 - fin(t, e + 0.35, 0.7))
    g = np.zeros((CH, CW), np.float32)
    n = 0
    for w in s.split(" "):
        tw = S.w("Oder") if w == "oder" else S.w(w, S_n(S, w))
        for q in range(len(w)):
            g[j, i + n + q] = fin(t, tw - 0.05 + 0.02 * q, 0.10)
        n += len(w) + 1
    feld(c, tex, hell, lerp(0.80, 1.18, ease((t - b) / (S.dur - b))), 0.494, 0.5, 1.0, (0.72, 0.95, 1.0), g, (960, 500))


def S_n(S, w):
    """letztes Vorkommen des Worts in der Szene"""
    return sum(w.lower() in q[0].lower() for q in S.words) - 1


SHOTS = [
    dict(lines=["Es gibt ein Buch, in dem steht, wie du stirbst."], vis=s0, title_out=0.1, licht=dict(x=960, y=500, r=1150, rand=0.34, e=1.45, kon=1.12, neb=0.14),
         title=[("wie du", 170, 130, 180, "wie", dict(fade=0.12)), ("stirbst", 300, 960, 760, "stirbst", dict(anchor="m", fade=0.14))]),
    dict(lines=["Und das ist kein Märchen. Das ist Mathematik."], vis=s1, title_out=0.1, licht=dict(x=960, y=520, r=1200, rand=0.35, kon=1.0),
         title=[("Mathematik", 260, 960, 500, "Mathematik", dict(anchor="m"))]),
    dict(lines=[("1941 erfindet ein Schriftsteller eine Bibliothek mit jeder möglichen Kombination aus Buchstaben.", "Neunzehnhunderteinundvierzig erfindet ein Schriftsteller eine Bibliothek mit jeder möglichen Kombination aus Buchstaben.")], vis=s2,
         licht=dict(x=960, y=480, r=1050, rand=0.25, kon=1.05), title=[("1941", 330, 960, 470, "Neunzehnhunderteinundvierzig", dict(anchor="m", out=2.9))]),
    dict(lines=["Darin steht jedes Buch, das es je gab. Jedes, das nie geschrieben wurde. Und eins über dein ganzes Leben."], vis=s3, title_out=0.1,
         licht=dict(x=960, y=500, r=1050, rand=0.22), title=[("jedes Buch", 210, 130, 180, "jedes", dict(out=2.75)), ("nie geschrieben", 210, 960, 470, "nie", dict(anchor="m", out=5.6)), ("dein Leben", 260, 960, 790, "ganzes", dict(anchor="m"))]),
    dict(lines=["Es sind so viele, dass das ganze Universum zu klein dafür wäre."], vis=s4, title_out=0.1, hold=0.5, licht=dict(x=960, y=540, r=1500, rand=0.75, kon=1.0, neb=0.10),
         title=[("1,8 Millionen Stellen", 170, 960, 800, "klein", dict(anchor="m"))]),
    dict(lines=["Später leitete er wirklich eine Nationalbibliothek. Da konnte er schon nicht mehr lesen."], vis=s5, licht=dict(x=900, y=500, r=1050, rand=0.25),
         title=[("nicht mehr", 210, 960, 470, "nicht", dict(anchor="m"))]),
    dict(lines=["Und jetzt wird es krank: Diese Bibliothek gibt es. Im Internet.", ("Jede mögliche Seite mit 3200 Zeichen ist schon da.", "Jede mögliche Seite mit dreitausendzweihundert Zeichen ist schon da.")], vis=s6, title_out=0.35, hold=0.35,
         licht=dict(x=960, y=500, r=1100, rand=0.30), title=[("Es gibt sie", 260, 960, 470, "Diese", dict(anchor="m", out=4.75)), ("Im Internet", 260, 960, 470, "Internet", dict(anchor="m", out=6.9)), ("schon da", 290, 960, 470, "schon", dict(anchor="m"))]),
    dict(lines=["Ich hab es ausprobiert. Der Satz, den ich gerade sage, steht hier schon.", ("Regal 4, Band 30, Seite 238.", "Regal vier, Band dreißig, Seite zweihundertachtunddreißig.")], vis=s7, title_out=0.05, hold=0.3,
         licht=dict(x=960, y=500, r=1300, rand=0.45, kon=1.0), title=[("Regal 4", 116, 150, 810, "Regal"), ("Band 30", 116, 930, 810, "Band", dict(anchor="m")), ("Seite 238", 116, 1790, 810, "Seite", dict(anchor="r"))]),
    dict(lines=["Dein Name steht da. Deine letzte Nachricht. Und der Tag, an dem du stirbst."], vis=s8, licht=dict(x=960, y=500, r=1400, rand=0.45, kon=1.0)),
    dict(lines=["Nur steht daneben auch jeder falsche Tag. Und niemand kann dir sagen, welche Seite stimmt."], vis=s9, licht=dict(x=960, y=500, r=1300, rand=0.35, kon=1.0)),
    dict(lines=["Alles, was du jemals sagen wirst, steht dort also schon."], vis=s10, cut=True, title_out=0.0, licht=dict(x=960, y=540, r=1000, rand=0.25),
         title=[("alles", 330, 960, 230, "Alles", dict(anchor="m"))]),
    dict(lines=["Hast du dann jemals etwas Neues gesagt? Oder liest du nur vor?"], vis=s11, tail=1.6, licht=dict(x=960, y=500, r=1150, rand=0.35, kon=1.0),
         title=[("etwas Neues?", 210, 960, 190, "etwas", dict(anchor="m", out=3.0))]),
]
STILL = {0: (0.02, 0.3, 0.6, 0.95), 1: (0.3, 0.75, 0.95), 2: (0.15, 0.45, 0.85), 3: (0.15, 0.5, 0.65, 0.78, 0.97), 4: (0.12, 0.4, 0.92), 5: (0.3, 0.72, 0.9), 6: (0.1, 0.3, 0.5, 0.72, 0.95), 7: (0.12, 0.4, 0.58, 0.95),
         8: (0.2, 0.55, 0.95), 9: (0.15, 0.45, 0.75), 10: (0.2, 0.8), 11: (0.1, 0.45, 0.72, 0.95)}


def audio(fx, vo, S, total, add, SR):
    """Lampen gehen aus, Tasten beim Suchen, leises Rascheln beim Flug"""
    from scipy.signal import butter, sosfiltfilt
    rng = np.random.default_rng(4)

    def klack(f=240, d=0.22, g=1.0):
        t = np.arange(int(d * SR)) / SR
        y = np.sin(2 * np.pi * f * t) * np.exp(-t * 38) + 0.5 * np.sin(2 * np.pi * f * 2.7 * t) * np.exp(-t * 70)
        y += sosfiltfilt(butter(2, [500, 3200], "band", fs=SR, output="sos"), rng.normal(0, 1, len(t))) * np.exp(-t * 90) * 0.8
        return (y / np.abs(y).max() * g).astype(np.float32)
    b = S[5].t0 + S[5].w("konnte") - 0.15
    for i in range(4):
        add(fx, klack(150 - 18 * i, 0.3), b + 0.42 * i, 0.34)
    a = S[9].t0 + S[9].w("jeder") - 0.35
    for n in range(0, 54, 3):
        add(fx, klack(620, 0.08), a + 1.9 * (n / 54) ** 0.6, 0.055)
    t0 = S[2].t0
    for n in range(26):
        add(fx, klack(480 + 60 * (n % 3), 0.07), t0 + 0.05 + n * 0.105 + 0.02 * rng.random(), 0.06)
