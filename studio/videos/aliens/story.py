"""Was, wenn wir die Aliens sind? – Panspermie, sauber als Frage erzählt."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
from wide import W, H, fin, ease, lerp, clamp, asset, proj, llh

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.10
FADE_OUT = 0.6
LOWER = ("früher dabei was das ist es er ein eine der die dieser wenn bis und aber mit von so seit vielleicht darin auf manche hat dann ob dabei "
         "klingt hör lag die rund viereinhalb falls irgendwann selbst in alle")
FOG = (0.12, 0.125, 0.14)


def mars(c, cam, target=(0, 0, 0), fov=30, light=(1, 0.35, 0.6), gain=1.35, s=0.75, spin=0.0, ss=2, **k):
    k.setdefault("atmo", 0.35)
    k.setdefault("atm", (1.0, 0.75, 0.55))
    c.over(rt.planet(W, H, asset("8k_mars"), cam, target, fov=fov, light=light, spin=spin, ss=ss, **k), gain=gain, sat=s)


def earth(c, cam, target=(0, 0, 0), fov=30, light=(1, 0.4, 0.4), gain=1.25, s=0.55, spin=0.0, ss=2, **k):
    k.setdefault("atmo", 0.9)
    c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, target, fov=fov, light=light, spin=spin, ss=ss, clouds=asset("8k_earth_clouds"),
                     spec=0.45, **k), gain=gain, sat=s)


def meteor(c, x0, y0, x1, y1, k, w=6, v=1.0, tail=0.35):
    if k <= 0 or k >= 1.25:
        return
    g = min(1, k * 6) * (1 - clamp((k - 0.85) / 0.35)) * v
    for i in range(22):
        q = clamp(k - tail * i / 22 * min(1, k * 2))
        c.dot(lerp(x0, x1, q), lerp(y0, y1, q), w * (1 - i / 24), g * (1 - i / 22) ** 1.4, (1, 0.80, 0.55), glow=0)
    q = clamp(k)
    c.glow(lerp(x0, x1, q), lerp(y0, y1, q), w * 4, (1, 0.85, 0.65), 1.1 * g)


# ---------------------------------------------------------------- Szenen
def s0(c, u, t, S):
    """Astronaut im Lichtkegel, A L I E N S steht hinter ihm"""
    c.fog(960, 420, 760, (0.26, 0.28, 0.31), ry=700)
    c.fog(960, 1000, 700, (0.12, 0.12, 0.13), ry=160)
    c.title()
    V.cutout(c, "aldrin_cut", 960, 128 - 10 * u, 1010 + 50 * u, 0.98, 0.35)


def s1(c, u, t, S):
    c.photo("as11-40-5903", 3.9 + 0.7 * u, 0.516, 0.098, 1.05, 0.5, dst=(960, 500))
    c.fog(960, 540, 1000, (0.03, 0.03, 0.04))


def s2(c, u, t, S):
    c.photo("PIA26716", 1.10 + 0.10 * u, 0.5, 0.52, 0.95, 0.35, gamma=1.1)
    tn = S.w("nichts")
    live = 1 - fin(t, tn - 0.15, 0.25)
    n = 700
    x = np.linspace(0, W, n)
    rng = np.random.default_rng(int(max(0.0, t + 2) * 15))
    y = np.convolve(rng.normal(0, 1, n), np.ones(5) / 5, "same") * 34 * live + np.sin(x / 31 + t * 9) * 16 * live
    c.poly(np.stack([x, 800 + y * np.sin(np.linspace(0, np.pi, n))], 1), 0.85, 2, glow=0.8)
    for i in range(4):
        r = (t * 170 + i * 150) % 600
        c.circle(960, 330, 60 + r, 0.30 * (1 - r / 600) * live, 2, ry=(60 + r) * 0.55)


def s3(c, u, t, S):
    """Blick ins All, dann schwenkt die Kamera nach unten auf die Erde"""
    k = ease((t - S.w("falschen") + 0.15) / 1.05)
    e = V.C()
    if k < 0.98:
        e.photo("GSFC_20171208_Archive_e001651", 1.30 + 0.05 * u, 0.5, lerp(0.42, 0.60, k), 1.15, 0.65)
    c.img = e.img * (1 - ease((k - 0.45) / 0.5))
    if k > 0.02:
        cam = llh(28, 10) * 3.3
        c.stars(260, 7, 0.5 * k, dy=-900 * k)
        earth(c, cam, fov=36, light=llh(10, 60) + np.array([0, 0.5, 0]), cx=960, cy=lerp(1750, 640, k), gain=1.2, spin=t * 0.004)
    if 0.05 < k < 0.95:
        n = int(60 * math.sin(math.pi * k)) | 1
        c.img = V.cv2.blur(c.img, (1, max(1, n)))


def s4(c, u, t, S):
    tb = S.w("Darin") - 0.2
    if t < tb:
        q = t / tb
        c.photo("NHQ202309240007", 1.35 + 0.35 * q, lerp(0.47, 0.42, q), lerp(0.60, 0.64, q), 0.92, 0.45)
        k = ease((t - 0.7) / 0.5)
        return
    q = t - tb
    c.photo("Bennu_Sample2", 1.06 + 0.05 * q, 0.30, 0.62, 0.85, 0.35, gamma=1.35)


def s5(c, u, t, S):
    """Staub wirbelt, die fünf Buchstaben leuchten auf"""
    c.fog(960, 520, 900, (0.16, 0.155, 0.16))
    a_ = 0.6 + t * 0.16
    cam = (5 * math.sin(a_), 1.2, 5 * math.cos(a_))
    R_, U_, F_ = rt.basis(cam, (0, 0, 0))
    dimk = lerp(0.95, 0.30, fin(t, S.w("Zucker") - 0.3, 0.8))
    c.over(rt.rock(W, H, V.rockmap(3), cam, light=R_ * 0.8 + U_ * 0.55 - F_ * 0.3, fov=2 * math.degrees(math.atan(540 / (lerp(400, 470, u) * 5))), cx=960, cy=520,
                   step=2, ambient=0.02), 1.4 * dimk, 0.4)
    rng = np.random.default_rng(3)
    n = 1700
    a = rng.random(n) * 6.28
    r = 120 + 900 * rng.random(n) ** 0.7
    w = 0.35 / (0.4 + r / 700)
    z = 0.6 + 0.6 * rng.random(n)
    x = 960 + np.cos(a + w * t) * r * 1.1
    y = 500 + np.sin(a + w * t) * r * 0.55
    c.dots(x, y, 1.2 + 2.6 * rng.random(n) ** 3, (0.25 + 0.65 * rng.random(n)) * fin(t, 0, 0.5), (1.0, 0.92, 0.82))
    tb = S.w("fünf")
    for wrd, tx, ty in (("Zucker", 960, 190), ("Aminosäuren", 960, 330)):
        c.label(wrd, tx, ty, 130, 0.92 * fin(t, S.w(wrd), 0.35), "mm", "Montserrat-300")
    for i, l in enumerate("ACGTU"):
        v = fin(t, tb + 0.13 * i, 0.3)
        x = 960 + (i - 2) * 250
        c.circle(x, 610, 88, 0.85 * v, 3, v, glow=0.7)
        c.label(l, x, 604, 110, v, "mm", "Montserrat-300")
        if i:
            c.line(x - 162, 610, x - 88, 610, 0.5 * v, 2)


def s6(c, u, t, S):
    c.stars(300, 5, 0.5)
    cam = llh(20, -20) * 1.9
    earth(c, cam + np.array([0, 0.75, 0]), llh(20, -20) * 0.2 + np.array([0, 0.78, 0]), fov=44, light=llh(25, 65) + np.array([0, 0.3, 0]), gain=1.15, spin=t * 0.004)
    rng = np.random.default_rng(9)
    for i in range(26):
        st = rng.uniform(-0.4, S.dur - 0.2)
        x = rng.uniform(-100, 1700)
        L = rng.uniform(300, 640)
        meteor(c, x, rng.uniform(-160, 160), x + L, rng.uniform(420, 860), (t - st) / rng.uniform(0.7, 1.3), rng.uniform(2.5, 6), 0.95)


def s7(c, u, t, S):
    c.photo("S85-39565", 1.16 + 0.12 * u, 0.48, 0.47, 0.72, 0.55, gamma=1.55, tint=(1.0, 0.94, 0.88))


def s8(c, u, t, S):
    """Einschlag auf dem Mars, ein Brocken fliegt zur Erde"""
    c.fog(500, 500, 800, (0.15, 0.11, 0.09))
    c.stars(360, 21, 0.55)
    ti = S.w("Einschlag")
    X0, Y0 = 470, 560
    mars(c, (0, 0.5, 4.6), fov=34, light=(0.55, 0.35, 0.75), cx=X0, cy=Y0, spin=0.1 + t * 0.004)
    earth(c, (0.3, 0.8, 9.5), fov=34, light=(-0.8, 0.35, 0.6), cx=1560, cy=360, spin=0.55 + t * 0.004)
    hx, hy = 590, 400
    q = t - ti
    if q > 0:
        c.glow(hx, hy, 60 + 60 * q, (1, 0.72, 0.42), 1.8 * math.exp(-q * 1.1), 1.7)
        rng = np.random.default_rng(3)
        n = 160
        a, v = rng.normal(-0.75, 0.55, n), rng.uniform(40, 330, n)
        rr = v * (1 - np.exp(-q * 0.8)) * 1.3
        c.dots(hx + np.cos(a) * rr, hy + np.sin(a) * rr, 1.0 + 2.0 * rng.random(n), 0.95 * math.exp(-q * 0.35) * rng.random(n), (1, 0.78, 0.55))
        k = clamp((q - 0.25) / max(1.0, S.w("gefallen") - ti - 0.1))
        P = lambda z: (lerp(hx, 1530, z), lerp(hy, 330, z) - 250 * math.sin(math.pi * z) * 0.9)
        pts = [P(z) for z in np.linspace(0, k, 60)]
        c.poly(pts, 0.55, 2, glow=0.5)
        x, y = P(k)
        c.over(rt.rock(W, H, V.rockmap(3), (5 * math.sin(t), 1.2, 5 * math.cos(t)), light=(0.3, 0.7, 0.6), fov=2 * math.degrees(math.atan(540 / (26 * 5))), cx=x, cy=y,
                       step=1), 1.6, 0.4)
        if k >= 1:
            z = t - ti - 0.25 - max(1.0, S.w("gefallen") - ti - 0.1)
            c.glow(1530, 330, 34, (1, 0.9, 0.7), 1.6 * math.exp(-z * 2.0))


def s9(c, u, t, S):
    tb = S.w("Manche") - 0.2
    if t < tb:
        c.photo("PIA25022", 1.12 + 0.12 * t / tb, 0.45, 0.45, 0.98, 0.6, gamma=1.1)
        c.fog(960, 1000, 1000, (0.02, 0.02, 0.025))
        return
    q = t - tb
    c.fog(900, 300, 900, (0.14, 0.10, 0.085))
    c.stars(300, 14, 0.5)
    a = 0.4 + q * 0.03
    mars(c, (1.95 * math.sin(a), 0.62, 1.95 * math.cos(a)), (0.0, 0.42, 0), fov=50, light=(-0.75, 0.55, 0.75), gain=1.55, spin=0.42)


def s10(c, u, t, S):
    """Auge: in der Pupille spiegelt sich der Mars"""
    z = lerp(1.25, 1.75, ease(u))
    j = 4 * math.sin(t * 3.3)
    c.photo("iris", z, 0.5, 0.5, 0.95, 0.75, dst=(960 + j, 540), fit="cover")
    s = max(W, H) / 2000 * z
    R = 0.295 * 1000 * s
    b = V.C()
    mars(b, (0, 0.35, 5), light=(-0.7, 0.5, 0.7), cx=960 + j, cy=540, fov=2 * math.degrees(math.atan(540 / (R * 0.72 * 5))), gain=1.35, spin=0.1 + t * 0.012, ss=2)
    c.img += b.img * fin(t, 0.0, 0.5)
    c.glow(960 + j - R * 0.62, 540 - R * 0.62, 30 * z, (0.95, 0.97, 1.0), 0.8, 2)
    yy = np.arange(H, dtype=np.float32)[:, None]        # Schatten der Lider
    xx = np.arange(W, dtype=np.float32)[None]
    top = 1 / (1 + np.exp(-(yy - (120 + 0.00022 * (xx - 960) ** 2)) / 50))
    bot = 1 / (1 + np.exp((yy - (1010 - 0.00016 * (xx - 960) ** 2)) / 55))
    c.img *= (0.03 + 0.97 * top * bot)[..., None]


def helix(c, t, red, cy=540, amp=235, gain=1.0, n=52, zoom=1.0):
    rng = np.random.default_rng(11)
    virus = set(rng.choice(n, max(1, round(n * 0.08)), replace=False).tolist())
    L = []
    for i in range(n):
        x = 960 + (i - n / 2 + 0.5) * 46 * zoom
        a = i * 0.40 + t * 0.9
        y1, z1 = math.sin(a) * amp, math.cos(a)
        a2 = a + 2.4
        y2, z2 = math.sin(a2) * amp, math.cos(a2)
        yb = cy + (x - 960) * 0.16
        L.append((i, x, yb + y1, z1, yb + y2, z2))
    for i, x, y1, z1, y2, z2 in L:      # Sprossen
        v = 0.16 + 0.30 * (0.5 + 0.25 * (z1 + z2))
        if i in virus and red > 0:
            c.line(x, y1, x, y2, lerp(v, 1.0, red) * gain, 7, rgb=(1.0, 0.25, 0.18), glow=1.6 * red)
        else:
            c.line(x, y1, x, y2, v * gain, 4, rgb=(0.8, 0.9, 1.0))
    for s in (0, 1):                      # Stränge
        P = [(q[1], q[2] if s == 0 else q[4]) for q in L]
        Z = [q[3] if s == 0 else q[5] for q in L]
        for i in range(n - 1):
            c.line(*P[i], *P[i + 1], (0.22 + 0.55 * (0.5 + 0.5 * Z[i])) * gain, 5 if Z[i] > 0 else 3, rgb=(0.88, 0.94, 1.0))
        for (x, y), z in zip(P, Z):
            c.dot(x, y, (6 + 4.5 * z) * zoom, (0.45 + 0.5 * (0.5 + 0.5 * z)) * gain, glow=0)


def s11(c, u, t, S):
    c.fog(960, 520, 950, FOG)
    helix(c, t, fin(t, S.w("acht") - 0.1, 0.5), 620, 215, fin(t, 0.0, 0.5), zoom=1.0 + 0.06 * u)


def s12(c, u, t, S):
    c.fog(960, 520, 900, (0.13, 0.105, 0.095))
    c.stars(420, 33, 0.65, dx=t * 7)
    mars(c, (0.6, 0.9, lerp(7.4, 8.4, u)), fov=34, light=(-0.9, 0.35, 0.25), cx=1290, cy=500, spin=0.1 + t * 0.004, gain=1.5)


def s13(c, u, t, S):
    tb = S.w("Dabei") - 0.2
    if t < tb:
        q = t / tb
        c.photo("GSFC_20171208_Archive_e001651", 1.2 + 0.5 * q, 0.42, 0.55, 1.1, 0.6)
        k = ease((t - 0.3) / 0.8)
        s = lerp(420, 250, k)
        x, y = 960 + 90 * math.sin(t * 0.9), 520 + 50 * math.cos(t * 1.1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                c.line(x + sx * s, y + sy * s * 0.7, x + sx * (s - 70), y + sy * s * 0.7, 0.9 * k, 3)
                c.line(x + sx * s, y + sy * s * 0.7, x + sx * s, y + sy * (s * 0.7 - 70), 0.9 * k, 3)
        return
    q = t - tb
    c.photo("iss013e49645", lerp(1.02, 1.62, ease(q / (S.dur - tb))), 0.335, 0.54, 0.92, 0.5, gamma=1.15)


SHOTS = [
    dict(lines=["Was, wenn wir die Aliens sind?"], vis=s0, licht=dict(r=1150, rand=0.5, kon=1.1, ziel=0.11), hold=0.25, title_out=0.1,
         title=[("ALIENS", 250, 960, 420, "Aliens", dict(anchor="m", track=0.62, drift=0, fade=0.25))]),
    dict(lines=["Klingt verrückt. Aber hör kurz zu."], vis=s1),
    dict(lines=["Seit über sechzig Jahren lauschen wir ins All. Und hören: nichts."], vis=s2, hold=0.9,
         title=[("60 Jahre", 210, 960, 230, "sechzig", dict(anchor="m", out=3.3)), ("nichts", 300, 960, 480, "nichts", dict(anchor="m"))]),
    dict(lines=["Vielleicht suchen wir in der falschen Richtung."], vis=s3, title_out=0.4,
         title=[("falsche", 130, 150, 210, "falschen"), ("Richtung", 230, 190, 370, "Richtung")]),
    dict(lines=["2023 landete diese Kapsel in der Wüste. Darin: Staub vom Asteroiden Bennu. Viereinhalb Milliarden Jahre alt."], vis=s4,
         title=[("2023", 240, 130, 230, 0.15, dict(out=2.4)), ("Bennu", 260, 990, 330, "Bennu")]),
    dict(lines=["Und in diesem Staub fanden Forscher Zucker, Aminosäuren und alle fünf Buchstaben unseres Erbguts."], vis=s5),
    dict(lines=["Die Zutaten für Leben fallen also vom Himmel."], vis=s6, title_out=0.3, hold=0.55,
         title=[("vom", 120, 960, 180, "vom"), ("Himmel", 210, 1000, 320, "vom", dict(fade=0.6))]),
    dict(lines=["Und dieser Stein hier? Lag in der Antarktis. Aber er kommt vom Mars."], vis=s7, title_out=0.3, hold=0.7,
         title=[("vom", 130, 960, 640, "vom"), ("Mars", 300, 1080, 740, "Mars")]),
    dict(lines=["Ein Einschlag hat ihn ins All geschleudert. Irgendwann ist er auf die Erde gefallen."], vis=s8),
    dict(lines=["Früher gab es dort Flüsse und Seen. Manche Forscher fragen deshalb ganz ernsthaft: Hat das Leben auf dem Mars angefangen, und ist dann zu uns gefallen?"], vis=s9,
         title=[("Flüsse", 170, 140, 220, "Flüsse", dict(out=2.5)), ("Seen", 230, 330, 390, "Seen", dict(out=2.5)), ("Leben?", 260, 960, 200, "Leben", dict(anchor="m"))]),
    dict(lines=["Dann wärst du ein Marsianer."], vis=s10, cut=True, hold=0.45,
         title=[("Marsianer", 270, 960, 745, "Marsianer", dict(anchor="m"))]),
    dict(lines=["Und selbst in dir steckt etwas Fremdes. Rund acht Prozent deiner DNA stammen von uralten Viren."], vis=s11,
         title=[("8 %", 330, 960, 240, "acht", dict(anchor="m", count=(0, 8, 0.6, lambda v: f"{v:.0f} %"))), ("Viren", 170, 1270, 270, "Viren")]),
    dict(lines=["Ob wir vom Mars kommen? Das weiß bis heute niemand."], vis=s12, title_out=0.3, hold=0.8,
         title=[("niemand", 220, 130, 420, "niemand"), ("weiß es", 130, 270, 580, "niemand", dict(fade=0.6))]),
    dict(lines=["Aber falls es stimmt, dann suchen wir den ganzen Himmel nach Aliens ab. Dabei müssten wir nur in den Spiegel schauen."], vis=s13, tail=2.4,
         title=[("Spiegel", 280, 1200, 700, "Spiegel", dict(anchor="m"))]),
]
STILL = {0: (0.1, 0.6, 0.97), 2: (0.4, 0.95), 3: (0.3, 0.6, 0.97), 4: (0.25, 0.75), 5: (0.55, 0.97), 8: (0.3, 0.65, 0.97), 9: (0.25, 0.75), 11: (0.35, 0.95), 13: (0.35, 0.8, 0.97)}


def audio(fx, vo, S, total, add, SR):
    """Radio-Rauschen, das bei „nichts“ abreißt"""
    s = S[2]
    n = int((s.w("nichts") - 0.05) * SR)
    rng = np.random.default_rng(1)
    x = V.MD.bandpass(rng.normal(0, 1, n), 500, 3200)
    x = x / np.abs(x).max()
    t = np.arange(n) / SR
    x *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t + 3 * np.sin(2 * np.pi * 0.23 * t))) * np.minimum(1, t / 0.5) * np.minimum(1, (n / SR - t) / 0.03)
    add(fx, x.astype(np.float32), s.t0, 0.085)
