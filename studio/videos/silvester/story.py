"""Silvester: Wir schießen Raketen in den Himmel – 2022 hat der Himmel zurückgeschossen (GRB 221009A).

Fakten: 9.10.2022, hellster je gemessener Gammablitz, etwa einmal in 10.000 Jahren (NASA/LSU); blendete die meisten Gamma-Detektoren im All (NASA);
störte die Ionosphäre stundenlang (Hayes & Gallagher 2022, Piersanti 2023); rund 2 Milliarden Lichtjahre; sterbender Stern wird Schwarzes Loch;
in Sekunden so viel Energie wie die Sonne in 10 Milliarden Jahren (NASA); 10-s-Blitz in ≈6500 Lichtjahren: Ozon weltweit −35 % (Thomas u. a. 2005);
Ordovizium-Aussterben vor ≈440 Mio. Jahren, ≈85 % der Arten, Gammablitz nur Hypothese (Melott 2004); WR 104: Bahn 30–40° gekippt (Hill, Keck 2025).
Stern-Szenen: NASA Goddard / Conceptual Image Lab (gemeinfrei), Einzelbilder liegen in cache/silvester/grb (siehe hol.sh)."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "void"))
import wide as V
import rt
import extras as X
import feuerwerk as F
from wide import W, H, fin, ease, lerp, clamp, asset, cv2, proj, llh, cap_ring

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
MAX_PAUSE = 0.52
FADE_OUT = 0.25
LEAD = 0.35
SUB_SATZ = True
BLITZ = 0.46         # hier ist der Blitz die Pointe
LOWER = ("an schießen wir in den hat der zurückgeschossen am trifft uns stärkste je gemessen haben fast jeder im wird blind sogar unsere gerät durcheinander "
         "abgefeuert vor von einem gerade stirbt er mehr raus als ihrem ganzen passiert das unserer genügen und ein ist weg starben rund aller manche "
         "glauben es war genau so gibt einen hier nicht dem du siehst dich schon getroffen dieser könnte genauso enden lange dachte man zielt auf wurde "
         "nachgemessen wohl daneben dann zählen lieber selbst solange noch können drei lass zwei schreib mir was machen willst eins folg falls um viel zu hell keine")

L = [
 ["An Silvester schießen wir Raketen in den Himmel."],
 [("2022 hat der Himmel zurückgeschossen.", "Zweitausendzweiundzwanzig hat der Himmel zurückgeschossen.")],
 [("Am 9. Oktober trifft uns der stärkste Blitz, den wir je gemessen haben.", "Am neunten Oktober trifft uns der stärkste Blitz, den wir je gemessen haben."), "Fast jeder Detektor im All wird blind."],
 ["Sogar unsere Atmosphäre gerät durcheinander."],
 [("Abgefeuert vor 2 Milliarden Jahren. Von einem Stern, der gerade stirbt.", "Abgefeuert vor zwei Milliarden Jahren. Von einem Stern, der gerade stirbt.")],
 ["In Sekunden schießt er mehr Energie raus als unsere Sonne in ihrem ganzen Leben."],
 [("Passiert das in unserer Nähe, genügen 10 Sekunden. Und ein Drittel der Ozonschicht ist weg.", "Passiert das in unserer Nähe, genügen zehn Sekunden. Und ein Drittel der Ozonschicht ist weg.")],
 [("Vor 440 Millionen Jahren starben rund 85 Prozent aller Arten. Manche Forscher glauben: Es war genau so ein Blitz.", "Vor vierhundertvierzig Millionen Jahren starben rund fünfundachtzig Prozent aller Arten. Manche Forscher glauben: Es war genau so ein Blitz.")],
 ["An Silvester gibt es einen Countdown. Hier nicht."],
 ["In dem Moment, in dem du den Blitz siehst, hat er dich schon getroffen."],
 [("Und dieser Stern könnte genauso enden. Lange dachte man, er zielt auf uns. 2025 wurde nachgemessen: wohl daneben. Wohl.", "Und dieser Stern könnte genauso enden. Lange dachte man, er zielt auf uns. Zweitausendfünfundzwanzig wurde nachgemessen: wohl daneben. Wohl.")],
 [("Dann zählen wir lieber selbst, solange wir noch können. Drei: Lass ein Like da. Zwei: Schreib mir, was du 2027 noch machen willst. Eins: Folg mir.", "Dann zählen wir lieber selbst, solange wir noch können. Drei: Lass ein Like da. Zwei: Schreib mir, was du zweitausendsiebenundzwanzig noch machen willst. Eins: Folg mir.")],
 ["Und falls es um Mitternacht viel zu hell wird ... das war keine Rakete."]]

BX = 1270          # hier schlägt der Strahl ein (neben der Uhr)
GOLD, ROT, EIS = (1.0, 0.76, 0.42), (1.0, 0.30, 0.20), (0.62, 0.86, 1.0)


# ---------------------------------------------------------------- Uhr, die bis zum letzten Blitz läuft
def ende():
    """globale Zeit des letzten Einschlags (kurz nach dem Wort Rakete)"""
    def mk():
        import json
        P = json.load(open(os.path.join(V.ROOT, "cache", "silvester", "plan16.json")))
        s = V.Sh(P["shots"][-1])
        return s.t0 + s.end("Rakete") + 0.10
    return X.merk("silv_ende", mk)


def folg():
    def mk():
        import json
        s = V.Sh(json.load(open(os.path.join(V.ROOT, "cache", "silvester", "plan16.json")))["shots"][11])
        return s.t0 + s.w("Folg")
    return X.merk("silv_folg", mk)


def uhr(c, T, v=0.75, y=78, size=46, rgb=(1, 1, 1), text=None):
    r = max(0.0, ende() - T)
    s = text or f"{int(r) // 60:02d}:{int(r) % 60:02d}:{int(r * 100) % 100:02d}"
    b = size * 0.60
    w = [b * (0.55 if q == ":" else 1.0) for q in s]
    x = 960 - sum(w) / 2
    for q, wi in zip(s, w):
        c.label(q, x + wi / 2, y, size, v, "mm", "Montserrat-300", rgb=rgb, shadow=0.7)
        x += wi


def uhrrot(T):
    """letzte 10 Sekunden: Uhr wird größer und rot"""
    k = ease(clamp((T - ende() + 10) / 8))
    return dict(size=int(46 + 44 * k), y=78 + 26 * k, v=0.75 + 0.2 * k, rgb=(1, lerp(1, 0.42, k), lerp(1, 0.32, k)))


# ---------------------------------------------------------------- Bausteine
def strahl(c, x0, y0, x1, y1, b0, b1, v=1.0, rgb=(0.80, 0.92, 1.0)):
    """Lichtstrahl als Fläche von (x0,y0) Breite b0 nach (x1,y1) Breite b1, weicher Hof"""
    dx, dy = x1 - x0, y1 - y0
    d2 = dx * dx + dy * dy
    s = ((X.xx - x0) * dx + (X.yy - y0) * dy) / d2
    q = np.abs((X.xx - x0) * dy - (X.yy - y0) * dx) / math.sqrt(d2)
    b = np.maximum(b0 + (b1 - b0) * np.clip(s, 0, 1), 0.5)
    lg = math.sqrt(d2)
    k = np.exp(-(np.maximum(-s, 0) * lg / (b * 1.2)) ** 2) * np.exp(-(np.maximum(s - 1, 0) * lg / (b * 1.2)) ** 2)      # runde, weiche Enden
    a = (np.exp(-(q / b) ** 2) * 1.3 + 0.42 * np.exp(-q / (b * 3.2)) + 0.12 * np.exp(-q / (b * 11))) * k * v
    c.img += a[..., None].astype(np.float32) * np.array(rgb, np.float32)


def film(c, f, gain=1.0, zoom=1.0, x=960, y=540, sat=0.75, rot=0.0):
    """Einzelbild der NASA-Animation; Magenta wird zu kaltem Weißblau"""
    f0 = int(clamp(f, 1, 1519))
    u = float(clamp(f, 1, 1519) - f0)
    ims = []
    for q in (f0, f0 + 1):
        im = cv2.imread(os.path.join(V.ROOT, "cache", "silvester", "grb", f"{q:04d}.jpg"))
        if im is None:
            raise SystemExit("NASA-Einzelbilder fehlen: bash videos/silvester/hol.sh")
        ims.append(im[..., ::-1].astype(np.float32) / 255)
        if u < 0.03:
            break
    p = ims[0] if len(ims) == 1 else ims[0] * (1 - u) + ims[1] * u
    r, g, b = p[..., 0], p[..., 1], p[..., 2]
    mag = np.clip(np.minimum(r, b) - g, 0, 1)[..., None]
    p = p * (1 - 0) + mag * np.array([-0.45, 1.05, 0.05], np.float32)
    p = np.clip(p, 0, 1) ** 1.45
    l = p.mean(2, keepdims=True)
    p = l + (p - l) * sat
    if zoom != 1 or rot or x != 960 or y != 540:
        M = cv2.getRotationMatrix2D((x, y), rot, zoom)
        M[0, 2] += 960 - x
        M[1, 2] += 540 - y
        p = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    c.img += np.maximum(p, 0) * gain


def gott():
    def mk():
        import importlib.util as iu
        s = iu.spec_from_file_location("gott_story", os.path.join(V.ROOT, "videos", "gott", "story.py"))
        m = iu.module_from_spec(s)
        s.loader.exec_module(m)
        return m
    return X.merk("gott_story", mk)


def erde(c, cam, licht, gain=1.0, fov=34, cx=960, cy=540, nacht=True, atmo=0.8, spin=0.0):
    c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, fov=fov, light=licht, atmo=atmo, ss=2, spin=spin, clouds=asset("8k_earth_clouds"),
                     night=asset("8k_earth_nightmap") if nacht else None, spec=0.3, cx=cx, cy=cy), gain, 0.5, tint=(0.80, 0.95, 1.05), gamma=1.12)


def riss(c, t, x, y, hell=1.0):
    """kurzer Blitz + Druckwelle (t = Zeit seit dem Treffer)"""
    if t >= 0:
        c.img += np.array([0.75, 0.88, 1.0], np.float32) * (hell * math.exp(-t * 11))
        c.img = X.stoss(c.img.astype(np.float32), float(t), float(x), float(y), 34, 1700, 170, 1.0)


# ---------------------------------------------------------------- 0 Feuerwerk
RAK0 = [(-0.34, 1090, 330, 470, 340, "gold", "kugel", 11), (-0.55, 380, 330, 330, 220, "rot", "kugel", 18), (-0.12, 1600, 250, 300, 200, "eis", "kugel", 19), (0.20, 700, 250, 340, 220, "rot", "kugel", 12), (0.80, 1530, 270, 330, 230, "eis", "kugel", 13),
        (1.18, 800, 230, 300, 230, "gold", "weide", 14), (1.55, 1250, 400, 300, 200, "rot", "ring", 15), (1.90, 560, 330, 420, 300, "gold", "kugel", 16),
        (2.05, 1500, 350, 380, 260, "eis", "kugel", 17)]


def s0(c, u, t, S):
    c.stars(160, 3, 0.25)
    h = F.himmel(c, t, RAK0)
    F.stadt(c, t, mensch=(1600, 230), hell=min(0.7, 0.5 * h))


def s1(c, u, t, S):
    """Feuerwerk friert ein, Stadt geht aus, der Himmel schießt"""
    aus, tr = S.w("Himmel") - 0.35, S.w("zurück")
    T = S.t0 + 0.10 * t
    k = 1 - ease(clamp((t - aus + 0.5) / 0.45))
    c.stars(220, 3, 0.35)
    if k > 0:
        F.himmel(c, T, RAK0, gain=0.85 * k)
    fl = 1.0 if t < aus - 0.25 else (0.35 if int(t * 23) % 2 else 0.8) * (t < aus + 0.12)
    F.stadt(c, t * 0.25, fenster=fl, mensch=(1600, 230), hell=0.35 * k + 0.9 * math.exp(-max(0, t - tr) * 1.2) * (t > tr))
    q = t - tr
    if q > -0.5:
        c.glow(BX, -40, 260, EIS, 0.55 * ease(clamp((q + 0.5) / 0.5)), 1)
    if q > 0:
        z = math.exp(-q * 0.55)
        F_ = 1 + 0.10 * math.sin(t * 61) * z
        strahl(c, BX, -20, BX, 800, 5 + 26 * math.exp(-q * 7), 5 + 30 * math.exp(-q * 7), 1.05 * z * F_)
        c.glow(BX, 790, 170, EIS, 0.75 * z, 1)
        c.fog(BX, 700, 800, (0.20, 0.27, 0.34), 0.55 * z, ry=420)
        riss(c, q, BX, 780, 0.6)
    if t > S.w("hat"):
        uhr(c, S.t0 + t, v=0.75 * fin(t, S.w("hat"), 0.2))


# ---------------------------------------------------------------- 2 Treffer, Messkurve
def s2(c, u, t, S):
    T = S.t0 + t
    kurve = S.w("Fast")
    if t < kurve:
        tr = S.w("Blitz")
        q = t - tr
        cam = llh(28 + 5 * u, 20 + 10 * t * 0.5) * lerp(5.4, 4.5, ease(u))
        c.stars(420, 8, 0.55, dx=-t * 6)
        erde(c, cam, (-0.35, 0.25, -0.75), 1.15, cx=1090, cy=600)
        if q < 0:                                              # die Front kommt
            k = clamp((t - 0.4) / (tr - 0.4))
            c.glow(1920 - 40 * k, 120, 90 + 200 * k ** 3, EIS, 0.35 + 1.1 * k ** 3, 1)
            c.flare(1920 - 40 * k, 120, 0.3 + 0.8 * k ** 3, 0.3 + 0.7 * k ** 2, EIS)
        else:
            z = math.exp(-q * 1.1)
            strahl(c, 1960, 60, 1325, 470, 46, 30 + 26 * math.exp(-q * 5), 0.95 * z)
            R = 332 * lerp(1.0, 1.2, ease(u))
            r = np.hypot(X.xx - 1090, X.yy - 600)
            w = np.clip(((X.xx - 1090) * 0.92 - (X.yy - 600) * 0.39) / np.maximum(r, 1), 0, 1)
            hof = np.exp(-np.abs(r - R) / 26) * w ** 1.5 * 1.5 + (r < R) * w ** 3 * 0.35
            c.img += (hof * z)[..., None].astype(np.float32) * np.array(EIS, np.float32)
            riss(c, q, 1325, 470, 0.8)
        uhr(c, T)
        return
    # Messkurve
    q = t - kurve
    a, b = S.w("Detektor") - kurve, S.w("blind") - kurve
    for i in range(1, 9):
        c.line(200, 160 + i * 80, 1720, 160 + i * 80, 0.07, 1)
    for i in range(20):
        c.line(200 + i * 80, 240, 200 + i * 80, 800, 0.05, 1)
    rng = np.random.default_rng(5)
    n = 760
    x = np.linspace(200, 1720, n)
    rau = rng.normal(0, 1, n)
    s = x / 1720
    p0 = 0.55
    y = 742 + rau * 5
    y = y - np.where(s > p0, 2400 * (1 - np.exp(-np.clip(s - p0, 0, 1) * 5.5)) * (1 + 0.05 * rau), 0)
    kopf = 200 + 1520 * (0.50 * clamp(q / a) + 0.13 * clamp((q - a) / (b - a)))
    m = x <= kopf
    aus = q > b
    y = np.where(y < 236, 236 + 5 * np.abs(rau), y)            # Anschlag: Detektor am Limit
    if not aus:
        c.poly(np.stack([x[m], y[m]], 1), 0.95, 3, rgb=EIS, glow=0.9)
        c.dot(x[m][-1], y[m][-1], 7, 1.0, (1, 1, 1), 0.9)
        if y[m][-1] < 300:
            c.img *= 1 + 0.25 * math.sin(t * 90)
    else:
        z = q - b
        c.poly(np.stack([x[m], y[m]], 1), 0.45 * math.exp(-z * 5), 3, rgb=EIS, glow=0.9)
        c.line(200, 742, 1720, 742, 0.8 * fin(z, 0.12, 0.05), 2, rgb=ROT, glow=0.8)
        riss(c, z, x[m][-1], 240, 0.35)
    c.label("GAMMASTRAHLUNG", 204, 206, 30, 0.6, "lm", "RobotoCondensed-400", 0.12)
    c.label("LIMIT", 1716, 206, 30, 0.75 if q > a else 0.4, "rm", "RobotoCondensed-400", 0.12, ROT if q > a else (1, 1, 1))
    c.line(200, 236, 1720, 236, 0.35 if q > a else 0.15, 2, rgb=ROT if q > a else (1, 1, 1))
    uhr(c, T)


# ---------------------------------------------------------------- 3 Atmosphäre zittert
def s3(c, u, t, S):
    k = S.w("durcheinander")
    cam = np.array([0.0, 0.62, 1.50])
    ziel = (0.0, 0.92, -0.4)
    c.stars(300, 14, 0.5)
    c.over(rt.planet(W, H, asset("8k_earth_daymap"), cam, ziel, 46, 0.03, (-0.9, 0.35, -0.35), 0.13 + 0.004 * t, asset("8k_earth_nightmap"),
                     asset("8k_earth_clouds"), 0.13, atmo=1.0, ss=2), 1.1, 0.5, tint=(0.8, 0.95, 1.05), gamma=1.1)
    q0 = np.array([0.18, 0.93, 0.32])
    a = 0.012 + 0.020 * ease(clamp((t - 0.5) / 1.6))
    for i in range(22):                                       # Hülle aus Wellenlinien
        w = 0.05 + i * 0.075 + (t * 0.16) % 0.075
        P = cap_ring(q0, w, 260, 1.0)
        ph = np.linspace(0, 2 * np.pi, 260)
        r = 1.055 + a * np.sin(ph * 9 + t * 7 + i * 1.7) * np.sin(ph * 4 - t * 5 + i)
        P = P * r[:, None]
        x, y, z = proj(P, cam, ziel, 46, 0.03)
        ok = (z > 0.05) & ((P @ cam) > 0.80)
        if ok.sum() < 6:
            continue
        x, y = x[ok], y[ok]
        j = int(np.argmax(np.hypot(np.diff(x, append=x[0]), np.diff(y, append=y[0]))))
        x, y = np.roll(x, -j - 1), np.roll(y, -j - 1)
        v = 0.55 * math.exp(-w * 1.1) * fin(t, 0.10 + w * 0.45, 0.2)
        c.poly(np.stack([x, y], 1), v, 2, rgb=(0.45, 1.0, 0.86), glow=1.1)
    if t > k:
        c.img = X.welle(c.img, t, 960, 420, 11 * fin(t, k, 0.2), 170, 520, 0, 0.25)
    if t < 0.4:
        riss(c, t, 1100, 330, 0.3)
    uhr(c, S.t0 + t + (0.7 * math.sin(t * 40) if t > k else 0))


# ---------------------------------------------------------------- 4 Rückflug, Stern
def s4(c, u, t, S):
    st = S.w("Von") + 0.35
    if t < st:
        k = clamp(t / st)
        G = gott()
        G.feld(c, lerp(2.3, 0.62, ease(k)), t * 3 + 4, gain=1.25, groesse=1.1, spur=230 * math.sin(math.pi * k) ** 2, weg=lerp(5.0, 8.4, k))
        c.warp(-t, 1.1, 260, 6, 0.55)
        c.glow(960, 540, 60 + 260 * k ** 6, (1, 0.9, 0.75), 0.25 + 1.2 * k ** 8, 1)
    else:
        q = t - st
        e = S.w("stirbt") - st
        z = q - e
        zo = 1.05 + 0.10 * q + (0 if z < 0 else -0.25 * ease(clamp(z / 0.55)))
        g = 1.0 * (1 + 0.16 * math.sin(t * 19) * clamp(q / e) + 0.10 * math.sin(t * 31) * clamp(q / e))
        if z > 0:
            g *= 1 - 0.72 * ease(clamp(z / 0.5))
        film(c, 132 + q * 24, 0.85 * g * fin(q, 0, 0.25), zo, sat=0.8)
        if z > 0:
            c.img = X.stoss(c.img, 0.6 - z, 960, 540, -40, 1300, 120, 0.7) if z < 0.6 else c.img
    uhr(c, S.t0 + t)


def s5(c, u, t, S):
    """Jets brechen aus, dann weit weg: zwei Strahlen durch die Hülle"""
    a, b = S.w("schießt"), S.w("als")
    if t < b:
        if t < a:
            f = 340 + 34 * t / a
            zi = 1.0 + 0.04 * math.sin(t * 55) * clamp(t / a)
        else:
            q = (t - a) / (b - a)
            f = 378 + 690 * q ** 0.85
            zi = 1.0
        film(c, f, 0.95, zi, sat=0.8)
        if t > a:
            riss(c, t - a, 1200, 420, 0.55)
    else:
        q = t - b
        film(c, 1190 + 62 * q, 1.25, 1.0 + 0.05 * q, sat=0.85)
        riss(c, q, 960, 540, 0.45)
        v = fin(t, S.w("Sonne"), 0.3)
        c.dot(430, 330, 6, v, (1, 0.86, 0.6), 0.9)
        c.label("UNSERE SONNE", 430, 380, 30, 0.8 * v, "mm", "RobotoCondensed-400", 0.12)
    uhr(c, S.t0 + t)


# ---------------------------------------------------------------- 6 zehn Sekunden, Ozon
def s6(c, u, t, S):
    a, d = S.w("zehn"), S.w("Drittel")
    cx, cy = 960, 535
    cam = llh(18, 30 + 3 * t) * 5.6
    c.stars(400, 21, 0.5, dx=-3 * t)
    q = t - a
    an = clamp(q / 0.15) * (1 - ease(clamp((t - d - 0.9) / 0.6)))
    fl = 0.9 + 0.1 * math.sin(t * 70)
    erde(c, cam, (0.80, 0.30, 0.15), 0.95 + 0.25 * an, cx=cx, cy=cy, nacht=False)
    R = 540 / math.tan(math.radians(17)) / math.sqrt(5.6 ** 2 - 1)
    if t > a:
        strahl(c, 1980, 180, cx + R * 0.86, cy - R * 0.36, 95, 80, 0.55 * an * fl)
        riss(c, q, cx + R, cy - 80, 0.7)
    # Ozonhülle: Bogen aus Punkten, ein Drittel löst sich auf
    n = 2600
    rng = np.random.default_rng(8)
    w = rng.random(n) * 2 * np.pi
    rr = R * (1.115 + 0.035 * rng.normal(0, 1, n))
    mitte = -0.36                                              # Richtung des Strahls
    ab = np.abs((w - mitte + np.pi) % (2 * np.pi) - np.pi)
    weg = ab < np.pi / 3
    k = np.where(weg, np.clip((t - d - 0.6 * ab / (np.pi / 3)) / 0.9, 0, 1), 0) ** 1.4
    fx = np.cos(w) * rr - k * (240 + 300 * rng.random(n)) + np.sin(w * 7 + t * 3) * k * 40
    fy = np.sin(w) * rr + k * (rng.random(n) - 0.35) * 260
    v = (0.35 + 0.65 * rng.random(n)) * (1 - k) * fin(t, 0.25, 0.7) * 0.95
    m = v > 0.02
    c.dots(cx + fx[m], cy + fy[m], 1.7 + 0.8 * rng.random(m.sum()), v[m], (0.42, 0.78, 1.0))
    bogen = np.linspace(mitte + np.pi / 3, mitte + 2 * np.pi - np.pi / 3, 200)
    c.poly(np.stack([cx + np.cos(bogen) * R * 1.115, cy + np.sin(bogen) * R * 1.115], 1), 0.35 * fin(t, 0.3, 0.6), 3, rgb=(0.42, 0.78, 1.0), glow=1.2)
    bw = np.linspace(mitte - np.pi / 3, mitte + np.pi / 3, 90)
    c.poly(np.stack([cx + np.cos(bw) * R * 1.115, cy + np.sin(bw) * R * 1.115], 1), 0.35 * fin(t, 0.3, 0.6) * (1 - ease(clamp((t - d) / 0.7))), 3, rgb=(0.42, 0.78, 1.0), glow=1.2)
    v = fin(t, S.w("Nähe") - 0.1, 0.25)
    c.flare(1840, 215, 0.45, v * (1 + 0.3 * math.sin(t * 9)) * (1 if t < a else 0), EIS)
    c.label("NÄHER ALS 6.500 LICHTJAHRE", 1790, 150, 30, 0.8 * v * (1 - fin(t, a + 1.2, 0.3)), "rm", "RobotoCondensed-400", 0.10)
    c.label("OZONSCHICHT", cx - R * 1.32, cy + R * 0.62, 30, 0.75 * fin(t, 0.6, 0.4), "rm", "RobotoCondensed-400", 0.12, (0.6, 0.85, 1.0))
    uhr(c, S.t0 + t)


# ---------------------------------------------------------------- 7 Urmeer
def tier(art, n=220):
    """Silhouetten aus dem Ordovizium, Kopf nach rechts/oben; Maske n x n + feine Innenlinien"""
    def mk():
        s = n * 2
        m, i = np.zeros((s, s), np.uint8), np.zeros((s, s), np.uint8)
        P = lambda *q: (np.array(q, float) * s).astype(np.int32)
        el = lambda im, x, y, a, b, w=0, v=255, d=-1: cv2.ellipse(im, (int(x * s), int(y * s)), (int(a * s), int(b * s)), w, 0, 360, v, d, cv2.LINE_AA)
        if art == 0:                                          # Trilobit
            el(m, .5, .27, .27, .17)
            for j in range(11):
                y = .36 + j * .038
                b = .24 - .0135 * j
                cv2.fillPoly(m, [P((.5 - b, y + .03), (.5 - b * .9, y - .012), (.5 + b * .9, y - .012), (.5 + b, y + .03), (.5, y + .03))], 255)
                cv2.line(i, tuple(P(.5 - b * .92, y + .022)), tuple(P(.5 + b * .92, y + .022)), 255, max(1, s // 130), cv2.LINE_AA)
            el(m, .5, .80, .10, .08)
            for g in (-1, 1):
                cv2.polylines(m, [P((.5 + g * .25, .28), (.5 + g * .29, .45), (.5 + g * .27, .60))], False, 255, max(2, s // 45), cv2.LINE_AA)
                cv2.polylines(m, [P((.5 + g * .07, .12), (.5 + g * .13, .03), (.5 + g * .24, .0))], False, 255, max(1, s // 90), cv2.LINE_AA)
                el(i, .5 + g * .13, .26, .035, .05, 0, 255, max(1, s // 130))
                cv2.line(i, tuple(P(.5 + g * .08, .34)), tuple(P(.5 + g * .035, .84)), 255, max(1, s // 130), cv2.LINE_AA)
            el(i, .5, .25, .075, .10, 0, 255, max(1, s // 130))
        elif art == 1:                                        # Orthoceras: gerader Kegel mit Armen
            cv2.fillPoly(m, [P((.03, .5), (.70, .405), (.73, .5), (.70, .595))], 255)
            el(m, .74, .5, .065, .085)
            for j in range(9):
                x = .14 + j * .065
                b = .095 * (x - .03) / .67
                cv2.ellipse(i, (int(x * s), s // 2), (int(.012 * s), int(b * s)), 0, -90, 90, 255, max(1, s // 130), cv2.LINE_AA)
            for j in range(7):
                a = (j - 3) * .13
                q = np.linspace(0, 1, 14)
                cv2.polylines(m, [np.stack([(.78 + .19 * q) * s, (.5 + a * .35 + a * .5 * q + .018 * np.sin(q * 7 + j)) * s], 1).astype(np.int32)], False, 255, max(2, s // 70), cv2.LINE_AA)
            el(i, .755, .475, .014, .014)
        elif art == 2:                                        # Seelilie
            q = np.linspace(0, 1, 20)
            cv2.polylines(m, [np.stack([(.5 + .04 * np.sin(q * 4)) * s, (1 - .55 * q) * s], 1).astype(np.int32)], False, 255, s // 34, cv2.LINE_AA)
            el(m, .47, .42, .065, .07)
            for j in range(11):
                a = (j - 5) * .16
                cv2.polylines(m, [np.stack([(.47 + (a * .45 * q + a * .22 * q ** 3)) * s, (.40 - .34 * q * (1 - .10 * abs(j - 5) * q)) * s], 1).astype(np.int32)], False, 255, max(2, s // 60), cv2.LINE_AA)
        elif art == 3:                                        # Armfüßer
            cv2.fillPoly(m, [P(*[(.5 + .32 * math.cos(a) * (1 - .25 * max(0, -math.sin(a))), .5 + .27 * math.sin(a)) for a in np.linspace(0, 6.283, 60)])], 255)
            for j in range(13):
                a = math.pi * (.08 + .84 * j / 12)
                cv2.line(i, tuple(P(.5, .27)), tuple(P(.5 + .31 * math.cos(a), .5 + .26 * math.sin(a))), 255, max(1, s // 130), cv2.LINE_AA)
        elif art == 4:                                        # Seeskorpion
            el(m, .5, .20, .11, .10)
            for j in range(10):
                b = (.115 - .009 * j)
                cv2.rectangle(m, tuple(P(.5 - b, .28 + j * .048)), tuple(P(.5 + b, .322 + j * .048)), 255, -1)
            cv2.fillPoly(m, [P((.47, .75), (.53, .75), (.5, .97))], 255)
            for g in (-1, 1):
                for j in range(4):
                    cv2.polylines(m, [P((.5 + g * .08, .26 + j * .03), (.5 + g * (.24 + .02 * j), .24 + j * .07), (.5 + g * (.30 + .02 * j), .34 + j * .08))], False, 255, max(2, s // 55), cv2.LINE_AA)
                cv2.polylines(m, [P((.5 + g * .07, .14), (.5 + g * .20, .06), (.5 + g * .16, .0))], False, 255, max(3, s // 40), cv2.LINE_AA)
        else:                                                 # Qualle
            cv2.ellipse(m, (s // 2, int(.34 * s)), (int(.24 * s), int(.22 * s)), 0, 180, 360, 255, -1, cv2.LINE_AA)
            for j in range(9):
                q = np.linspace(0, 1, 24)
                cv2.polylines(m, [np.stack([(.5 + (j - 4) * .05 + .03 * np.sin(q * 8 + j)) * s, (.33 + (.40 + .06 * (j % 3)) * q) * s], 1).astype(np.int32)], False, 200, max(1, s // 100), cv2.LINE_AA)
        a = cv2.resize(m, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        b = cv2.resize(i, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
        rand = np.clip(a - cv2.GaussianBlur(a, (0, 0), n * .035), 0, 1) * 1.5
        ob = np.clip(a - np.roll(np.roll(a, max(1, n // 60), 0), max(1, n // 90), 1), 0, 1)
        return np.clip(a * (.20 + .30 * (1 - y)) + rand * .7 + ob * .7 + b * .35 * a, 0, 1.4).astype(np.float32), a
    return X.merk(("tier", art, n), mk)


def setz(c, art, x, y, s, w=0.0, v=1.0, n=220, rgb=(0.55, 0.86, 0.92), deck=1.0):
    g, a = tier(art, n)
    M = cv2.getRotationMatrix2D((n / 2, n / 2), w, s / n)
    R = int(s * 0.75) + 3
    M[0, 2] += R - n / 2 + x - int(x)
    M[1, 2] += R - n / 2 + y - int(y)
    fl = cv2.INTER_AREA if s < n * 0.6 else cv2.INTER_LINEAR
    g, a = cv2.warpAffine(g, M, (2 * R, 2 * R), flags=fl), cv2.warpAffine(a, M, (2 * R, 2 * R), flags=fl)
    X0, Y0 = int(x) - R, int(y) - R
    x0, y0, x1, y1 = max(0, X0), max(0, Y0), min(W, X0 + 2 * R), min(H, Y0 + 2 * R)
    if x1 <= x0 or y1 <= y0:
        return
    sl = (slice(y0 - Y0, y1 - Y0), slice(x0 - X0, x1 - X0))
    c.img[y0:y1, x0:x1] = c.img[y0:y1, x0:x1] * (1 - deck * a[sl])[..., None] + g[sl][..., None] * v * np.array(rgb, np.float32)


def tierstaub(art, n=700):
    def mk():
        g, a = tier(art, 220)
        rng = np.random.default_rng(art + 40)
        py, px = np.nonzero(a > 0.5)
        i = rng.integers(0, len(px), n)
        return (px[i] + rng.random(n)) / 220 - 0.5, (py[i] + rng.random(n)) / 220 - 0.5, rng.random(n), rng.random(n)
    return X.merk(("tierstaub", art, n), mk)


def raster():
    def mk():
        rng = np.random.default_rng(17)
        tot = np.zeros(100, bool)
        tot[rng.permutation(100)[:85]] = True
        return rng.integers(0, 6, 100), tot, rng.random(100), rng.uniform(-14, 14, 100)
    return X.merk("raster", mk)


def meer(c, t, licht=1.0):
    y = X.yy / H
    c.img += (np.exp(-y * 2.6) * 0.20 * licht)[..., None] * np.array([0.30, 0.85, 1.0], np.float32)
    st = np.zeros((H, W), np.float32)
    for i, (x0, b, w, p) in enumerate(((520, 90, 0.16, 0.0), (800, 130, 0.05, 1.3), (1050, 80, -0.04, 2.1), (1300, 150, -0.12, 3.0), (1560, 70, -0.2, 4.2))):
        x = x0 + 40 * math.sin(t * 0.35 + p) - (X.yy) * w * 1.4
        st += np.exp(-((X.xx - x) / (b * (0.5 + y))) ** 2) * (0.55 + 0.45 * math.sin(t * 0.9 + p))
    c.img += (st * np.exp(-y * 2.3) * 0.16 * licht)[..., None] * np.array([0.45, 0.92, 1.0], np.float32)


def s7(c, u, t, S):
    a, b, f = S.w("starben") - 0.25, S.w("fünfundachtzig"), S.w("Manche") - 0.15
    arten, tot, q, wi = raster()
    if t < a:                                                 # mitten im Urmeer
        k = ease(clamp(t / a))
        meer(c, t)
        X.schnee(c, t, 260, 3, (4, 10), 0.5)
        for art, x, y, s, w, v in ((2, 250, 890, 460, 0, .28), (2, 420, 930, 330, 5, .24), (2, 1700, 900, 520, -4, .30), (5, 420, 300, 230, 6, .45), (5, 1560, 250, 170, -8, .38),
                                   (0, 640, 640, 300, -62, .8), (4, 1420, 660, 330, 70, .62), (1, 960, 380, 640, 7, 1.0), (3, 1130, 800, 130, 20, .5), (0, 1240, 800, 150, 40, .5)):
            sch = s / 400
            setz(c, art, x + (18 * t * sch * (1 if art != 5 else -.4)) + (x - 960) * 0.10 * k, y + 14 * math.sin(t * 1.1 + x) * sch, s * (1 + 0.10 * k), w + 3 * math.sin(t * 0.9 + x), v, 440 if s > 280 else 220)
    elif t < f:                                               # 100 Arten, 85 verschwinden
        g = t - a
        meer(c, t, 0.55)
        z = lerp(1.55, 1.0, ease(clamp(g / 0.9)))
        for i in range(100):
            y, x = divmod(i, 20)
            px, py = 960 + (x - 9.5) * 82 * z, 572 + (y - 2) * 116 * z
            if not (-80 < px < W + 80 and -80 < py < H + 80):
                continue
            z0 = b - a + 0.05 + 1.35 * q[i]
            k = clamp((g - z0) / 0.9) if tot[i] else 0.0
            w = wi[i] + 4 * math.sin(t * 1.3 + i) + (0 if arten[i] != 1 else 10)
            if k <= 0:
                hell = 0.95 if not tot[i] or g < z0 - 0.12 else 1.8
                setz(c, int(arten[i]), px, py, 92 * z, w, hell, 220, rgb=(0.55, 0.86, 0.92) if tot[i] else (1.0, 0.82, 0.55))
            else:
                dx, dy, r1, r2 = tierstaub(int(arten[i]), 160)
                e = k ** 1.4
                c.dots(px + dx * 92 * z + e * (40 + 130 * r1), py + dy * 92 * z - e * (20 + 110 * r2), 1.2, 0.9 * (1 - k) * (0.3 + 0.7 * r2), (0.6, 0.88, 0.95))
    else:                                                     # von unten zur Oberfläche: der Blitz
        g = t - f
        z = t - S.end("Blitz") + 0.04          # Einschlag nach dem Wort, sonst verschluckt der Knall es
        nz = V.noise2(480, 270, 5, 3)
        yy, xx = X.yy, X.xx
        tief = np.clip((yy - 120) / 900, 0, 1)
        we = np.sin(xx * 0.012 * (1.6 - tief) + t * 1.3) + np.sin(xx * 0.021 * (1.6 - tief) - t * 1.7 + yy * 0.02) + np.sin(yy * 0.045 * (1.4 - tief) + t * 0.9)
        r = np.hypot(xx - 1190, (yy - 260) * 1.7)
        fen = np.exp(-(r / 420) ** 2)
        la = np.exp(-np.abs(we) * 3.0)
        h = 0.46 + (0 if z < 0 else 2.4 * math.exp(-z * 1.3)) + 0.18 * clamp(g / 2.4) ** 2
        c.img += (la * (0.10 + fen) * 0.55 * h + fen * 0.35 * h)[..., None].astype(np.float32) * np.array([0.45, 0.88, 1.0], np.float32)
        X.schnee(c, t, 200, 3, (4, 10), 0.4)
        for i, (art, x, y, s, w) in enumerate(((1, 700, 660, 420, 18), (0, 1240, 700, 230, -30), (5, 1430, 430, 210, 8), (1, 1080, 520, 190, 160), (0, 480, 470, 130, 50))):
            setz(c, art, x + 14 * t * (1 if art == 1 else .4), y - 10 * g, s, w + 3 * math.sin(t + i), 0.10 + 0.25 * h, 440 if s > 200 else 220)
        if z >= 0:
            strahl(c, 1210, -20, 1150, 1250, 26, 120, 0.55 * math.exp(-z * 1.6))
            riss(c, z, 1200, 250, 0.35)
    uhr(c, S.t0 + t)


# ---------------------------------------------------------------- 8 Countdown – hier nicht
RAK8 = [(0.05, 430, 330, 260, 170, "eis", "kugel", 35), (0.45, 1510, 300, 280, 180, "rot", "kugel", 36), (1.10, 960, 400, 420, 260, "gold", "kugel", 31), (1.60, 960, 400, 420, 260, "rot", "kugel", 32), (2.06, 960, 400, 460, 300, "gold", "kugel", 33)]


def s8(c, u, t, S):
    aus = S.w("Hier") - 0.05
    if t < aus:
        h = F.himmel(c, t, RAK8, gain=0.85)
        F.stadt(c, t, mensch=(1600, 230), hell=min(0.7, 0.5 * h))
        z = [S.w("Silvester"), S.w("gibt"), S.w("Countdown")]
        for i, a in enumerate(z):
            b = z[i + 1] if i < 2 else aus
            if a <= t < b:
                k = (t - a) / max(0.3, b - a)
                c.label("321"[i], 960, 420, int(420 + 60 * (1 - math.exp(-k * 3)) // 12 * 12), 0.95 * min(1, k * 8 + 0.3), "mm", "Montserrat-300", shadow=0.7)
        uhr(c, S.t0 + t)
    else:
        q = t - aus
        c.stars(120, 5, 0.12)
        if q < 0.5:                                          # Uhr zerfällt
            rng = np.random.default_rng(int(t * 24))
            s = "".join(":" if j in (2, 5) else str(rng.integers(0, 10)) for j in range(8))
            uhr(c, S.t0 + t, text=s, v=0.8 * (rng.random() > 0.25), rgb=(1, 0.4, 0.3), y=78 + int(rng.integers(-3, 4)))
        else:
            uhr(c, 0, text="--:--:--", v=0.5 if int(t * 2.4) % 2 else 0.22, rgb=(1, 0.4, 0.3))


# ---------------------------------------------------------------- 9 du siehst den Blitz
def s9(c, u, t, S):
    a, b = S.end("siehst") - 0.04, S.w("getroffen")
    q = t - a
    c.stars(700, 41, 1.0, dx=-2 * t)
    y = X.yy
    c.img += (np.exp(-((y - 860) / 190) ** 2) * 0.13)[..., None] * np.array([0.5, 0.75, 1.0], np.float32)
    sx, sy = 1140, 250
    k = clamp(t / a)
    c.dot(sx, sy, 2.4 + 1.6 * k, 1.0, (1, 1, 1), 0.5 + 0.5 * k)
    if q >= 0:
        z = math.exp(-q * 0.9)
        c.flare(sx, sy, 1.7, 1.25 * z, EIS)
        strahl(c, sx, sy, 830, 1040, 12, 150, 0.50 * z)
        c.fog(960, 520, 1200, (0.18, 0.25, 0.32), 0.7 * z)
    # Hügel
    h = 885 + 70 * ((X.xx - 830) / 900) ** 2 - 8 * np.sin(X.xx * 0.008)
    m = np.clip((X.yy - h) / 2, 0, 1)
    c.img = c.img * (1 - m)[..., None] + (m * np.exp(-(X.yy - h) / 40) * (0.02 + (0.10 * math.exp(-q * 0.9) if q > 0 else 0)))[..., None].astype(np.float32)
    s, x = 360, 830
    fy = 893 - 0.53 * s
    if t < b:
        X.figur(c, x, fy, s, 0, 0.8 + (1.1 * math.exp(-q * 0.9) if q > 0 else 0), pose=X.STEHT, farbe=(0.8, 0.92, 1.0), von=(0.7, -0.7))
    else:
        X.staub(c, x, fy, s, clamp((t - b) / 1.15), t, 5200, pose=X.STEHT, rgb=(0.8, 0.92, 1.0), v=1.0)
    if q >= 0:
        riss(c, q, sx, sy, 0.95)
    uhr(c, 0, text="--:--:--", v=0.5 if int((S.t0 + t) * 2.4) % 2 else 0.22, rgb=(1, 0.4, 0.3))


# ---------------------------------------------------------------- 10 WR 104: Windrad aus Staub, zielt auf uns
def windrad():
    def mk():
        n = 1500
        y, x = (np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5) / (n / 2)
        r, a = np.hypot(x, y), np.arctan2(y, x)
        rng = np.random.default_rng(5)
        ab = 0.235                                            # Abstand der Windungen
        ph = (r / ab - a / (2 * np.pi)) % 1.0
        gl = np.zeros((90, 360), np.float32)
        for g, w in ((8, 1.0), (18, .7), (40, .5)):
            z = rng.normal(0, 1, (g, g * 4)).astype(np.float32)
            z[:, -1] = z[:, 0]
            gl += w * cv2.resize(z, (360, 90), interpolation=cv2.INTER_CUBIC)
        kl = cv2.remap(gl, ((((r / ab - ph) * 60 + a * 57.3) % 358)).astype(np.float32), np.clip(r * 85, 0, 88).astype(np.float32), cv2.INTER_LINEAR)
        # Vorderkante scharf, nach innen weich
        d = np.exp(-((ph - 0.50) / 0.085) ** 2) + 0.55 * np.exp(-np.clip(0.50 - ph, 0, 1) / 0.13) * (ph < 0.50)
        v = d * np.exp(-r * 1.75) * np.clip((0.97 - r) * 5, 0, 1) * np.clip(r / 0.05, 0, 1) * (0.75 + 0.25 * np.clip(kl, -2, 2))
        fein = cv2.GaussianBlur(rng.normal(0, 1, (n, n)).astype(np.float32), (0, 0), 1.6) * 2.6
        v = np.clip(v * (1 + 0.16 * fein), 0, None) * 1.9
        return np.stack([v ** 1.05 * 1.0, v ** 1.35 * 0.62, v ** 1.8 * 0.30], 2).astype(np.float32)
    return X.merk("windrad", mk)


def rad(c, t, x, y, s, kipp=0.0, achse=-0.5, gain=1.0):
    """s = Halbmesser in px, kipp = Neigung in Grad, achse = Bildwinkel der Kippachse"""
    T = windrad()
    n = T.shape[0]
    q = math.cos(math.radians(kipp))
    ca, sa = math.cos(achse), math.sin(achse)
    A = np.array([[ca, -sa], [sa, ca]]) @ np.diag([1, q]) @ np.array([[ca, sa], [-sa, ca]])
    w = -t * 0.55
    B = A @ np.array([[math.cos(w), -math.sin(w)], [math.sin(w), math.cos(w)]]) * (s / (n / 2))
    M = np.zeros((2, 3), np.float32)
    M[:, :2] = B
    M[:, 2] = np.array([x, y]) - B @ np.array([n / 2, n / 2])
    c.img += np.maximum(cv2.warpAffine(T, M, (W, H), flags=cv2.INTER_LINEAR), 0) * gain
    c.glow(x, y, 26, (1, 0.94, 0.85), 1.3 * gain)
    c.glow(x, y, 120, (1, 0.72, 0.42), 0.55 * gain, 1)


def kreuz(c, x, y, r, v, rgb, t, dreh=0.0):
    c.circle(x, y, r, v, 2, rgb=rgb, glow=0.7)
    c.circle(x, y, r * 0.55, 0.5 * v, 2, rgb=rgb)
    for i in range(4):
        a = i * math.pi / 2 + dreh
        c.line(x + math.cos(a) * r * 0.80, y + math.sin(a) * r * 0.80, x + math.cos(a) * r * 1.28, y + math.sin(a) * r * 1.28, v, 3, rgb=rgb, glow=0.7)


def s10(c, u, t, S):
    zi, ms, da, wo = S.w("zielt"), S.w("nachgemessen"), S.w("daneben"), S.w("Wohl", 1)
    c.stars(420, 51, 0.5, dx=-2 * t)
    x, y = 960, 470
    s = lerp(330, 560, ease(clamp(t / zi))) + 30 * clamp((t - zi) / 6)
    ki = 38 * ease(clamp((t - ms) / 1.2))
    rad(c, t + 3, x, y, s, ki, -0.55, 0.95)
    if t > zi - 0.6:
        k = ease(clamp((t - zi + 0.6) / 0.55))
        r = lerp(640, 200, k)
        X_, Y_ = x, y
        rot = clamp((t - zi) / 0.12)
        rgb = tuple(lerp(1.0, q, rot) for q in ROT)
        if t > ms:                                            # Achse kippt weg
            w = ease(clamp((t - ms) / 1.2))
            X_, Y_ = x + 470 * w, y - 230 * w
            ru = clamp((t - ms - 0.8) / 0.4)
            rgb = tuple(lerp(q, w_, ru) for q, w_ in zip(ROT, (0.75, 0.9, 1.0)))
            for i in range(7):                                # Spur der Achse
                c.dot(lerp(x, X_, i / 7), lerp(y, Y_, i / 7), 3, 0.7 * w, rgb, 0.3)
            r = lerp(200, 120, w)
        if t > wo:                                            # "Wohl." – zuckt zurück
            z = t - wo
            w2 = 0.42 * (1 - math.exp(-z * 9))
            X_, Y_ = lerp(X_, x, w2) + 6 * math.sin(t * 70) * math.exp(-z * 3), lerp(Y_, y, w2)
            rgb = ROT
        blink = 1.0 if t < zi or t > ms or int((t - zi) * 9) % 2 == 0 else 0.55
        kreuz(c, X_, Y_, r, 0.95 * k * blink, rgb, t, dreh=(1 - k) * 1.2)
        if zi < t < zi + 0.6:
            riss(c, t - zi, x, y, 0.3)
    c.label("WR 104", 150, 210, 46, 0.9 * fin(t, S.w("Stern"), 0.3), "lm", "RobotoCondensed-400", 0.10)
    c.label("8.000 LICHTJAHRE ENTFERNT", 150, 262, 30, 0.6 * fin(t, S.w("Stern") + 0.2, 0.3), "lm", "RobotoCondensed-400", 0.10)
    uhr(c, 0, text="--:--:--", v=(0.5 if int((S.t0 + t) * 2.4) % 2 else 0.22) * (1 - clamp((t - S.dur + 0.3) / 0.3)), rgb=(1, 0.4, 0.3))


# ---------------------------------------------------------------- 11 Drei, zwei, eins
FORM = ((960, 350, 250, 240, "rot", "herz", 61), (960, 390, 240, 300, "eis", "blase", 62), (960, 385, 200, 250, "gold", "plus", 63))


def raks11(S):
    t = [S.w("Lass"), S.w("Schreib"), S.w("Folg")]
    R = [(ti,) + f for ti, f in zip(t, FORM)]
    R += [(t[1] + 1.45, 420, 300, 240, 150, "gold", "kugel", 71), (t[1] + 2.0, 1530, 260, 250, 150, "rot", "kugel", 72), (t[0] + 0.9, 1560, 330, 200, 120, "gold", "kugel", 73)]
    return R


def s11(c, u, t, S):
    T = S.t0 + t
    c.stars(260, 3, 0.35)
    h = F.himmel(c, t, raks11(S), gain=1.25)
    F.stadt(c, t, mensch=(1600, 230), hell=min(0.7, 0.5 * h))
    k = fin(t, S.w("selbst"), 0.25)
    a, weg = S.w("selbst"), S.w("können")
    if t < a:                                                 # die tote Uhr kommt groß zurück …
        z = 1 + 0.05 * math.sin(t * 50) * clamp(t / a) ** 2
        uhr(c, 0, text="--:--:--", v=(0.9 if int(t * 9) % 3 else 0.35) * fin(t, 0.0, 0.25), y=430, size=int(200 * z) // 4 * 4, rgb=(1, 0.36, 0.26))
    elif t < weg + 0.55:                                      # … springt an und fliegt nach oben an ihren Platz
        m = ease(clamp((t - weg) / 0.55))
        an = math.exp(-(t - a) * 6)
        uhr(c, T, v=lerp(1.0, 0.75, m), y=lerp(430, 78, m), size=int(lerp(200, 46, m)), rgb=(1, 1 - 0.6 * an, 1 - 0.7 * an))
        c.fog(960, 430, 700, (0.10, 0.13, 0.16), 0.55 * (1 - m) * (0.4 + 0.6 * an))
        riss(c, t - a, 960, 430, 0.22)
    else:
        uhr(c, T, **{**uhrrot(T), "v": 0.75 * k + 0.2 * clamp((T - ende() + 10) / 8)})
    for w, z, n in (("Drei", "3", "Lass"), ("Zwei:", "2", "Schreib"), ("Eins", "1", "Folg")):
        a, b = S.w(w) - 0.04, S.w(n) - 0.02
        if a <= t < b:
            q = (t - a) / (b - a)
            c.label(z, 960, 420, 444, min(1, (t - a) * 12) * (1 - 0.4 * q), "mm", "Montserrat-300", shadow=0.7)


# ---------------------------------------------------------------- 12 keine Rakete
def s12(c, u, t, S):
    T = S.t0 + t
    e = ende() - S.t0
    a = S.w("hell") - 0.5
    if t < e:
        k = clamp((t - a) / (e - a))
        c.stars(300, 3, 0.45 * (1 - k))
        c.fog(BX, 120, 1300, (0.42, 0.55, 0.66), 0.95 * k ** 2.0, ry=700)
        c.glow(BX, -60, 230 + 330 * k, EIS, 0.15 * clamp(t) + 1.5 * k ** 2.2, 1)
        F.himmel(c, T - folg(), [(0.0,) + FORM[2]], gain=1.25)
        F.stadt(c, t, mensch=(1600, 230), hell=0.12 + 0.8 * k ** 2, fenster=1.0 if t < a + 1.0 or int(t * 17) % 3 else 0.35)
        if k > 0.3:
            c.img = X.welle(c.img, t, BX, 0, 7 * (k - 0.3), 190, 420, 0, 0.18 * k)
        uhr(c, T, **uhrrot(T))
        return
    q = t - e
    c.img += np.array([0.85, 0.95, 1.0], np.float32) * 1.6 * math.exp(-q * 11)
    if q < 0.30:
        strahl(c, BX, -20, BX, 1100, 60 + 500 * q, 90 + 500 * q, 1.3 * math.exp(-q * 14))
    if q < 0.55:
        uhr(c, T, **{**uhrrot(T), "v": 0.95 if int(q * 14) % 2 == 0 else 0.3})
    # Schlussbild: die drei Zeichen glimmen noch
    for i, (x, typ, f) in enumerate(((620, "herz", "rot"), (960, "blase", "eis"), (1300, "plus", "gold"))):
        v = fin(q, 0.55 + 0.16 * i, 0.22)
        if v <= 0:
            continue
        P, _, ph, hl = F._teile(210, typ, 80 + i)
        z = 1 + 0.25 * math.exp(-(q - 0.55 - 0.16 * i) * 7)
        yy = 560 + (6 if typ == "blase" else 0)
        c.dots(x + P[:, 0] * 74 * z, yy + P[:, 1] * 74 * z, 2.3, v * hl * (0.85 + 0.15 * np.sin(ph + t * 17)), F.FARBE[f])
        c.glow(x, yy, 95, F.FARBE[f], 0.22 * v, 1)
        c.label(("LIKE", "KOMMENTAR", "FOLGEN")[i], x, 690, 34, 0.85 * v, "mm", "RobotoCondensed-400", 0.14)


tz = lambda v: f"{int(round(v)):,}".replace(",", ".")
M = lambda **k: dict(anchor="m", **k)
IDX = [
    dict(vis=s0, title_out=-0.05, licht=dict(x=1000, y=420, r=1400, rand=0.45, kon=1.0, e=0.80, sat=0.95, neb=0.05), title=[("Silvester", 190, 960, 560, -0.6, M(fade=0.05))]),
    dict(vis=s1, cut=True, title_out=0.0, licht=dict(x=1000, y=450, r=1400, rand=0.45, kon=1.0, e=0.85, sat=0.8, neb=0.05),
         title=[("2022", 260, 960, 430, 0.12, M(out=1.75)), ("zurückgeschossen", 150, 960, 460, "zurück", M())]),
    dict(vis=s2, title_out=0.25, hold=0.15, licht=dict(x=960, y=520, r=1300, rand=0.4, kon=1.0, e=0.95, sat=0.75, neb=0.10),
         title=[("9. Oktober 2022", 96, 200, 300, "neunten", dict(out=2.42)), ("stärkster Blitz", 150, 200, 240, "stärkste", dict(out=4.6, fade=0.2)), ("blind", 230, 960, 500, "blind", M(fade=0.1))]),
    dict(vis=s3, title_out=0.0, licht=dict(x=960, y=480, r=1300, rand=0.4, kon=1.0, e=0.95, sat=0.8, neb=0.08), title=[("Chaos in der Ionosphäre", 100, 960, 200, "Atmosphäre", M())]),
    dict(vis=s4, title_out=0.0, hold=0.3, licht=dict(x=960, y=520, r=1200, rand=0.35, kon=1.0, e=0.95, sat=0.8, neb=0.08),
         title=[("0", 170, 960, 480, "vor", M(out=3.55, count=(0, 2e9, 1.25, tz))), ("Jahre", 80, 960, 620, "Jahren", M(out=3.55)), ("stirbt", 210, 960, 500, "stirbt", M())]),
    dict(vis=s5, cut=True, title_out=0.0, licht=dict(x=960, y=500, r=1300, rand=0.4, kon=1.05, e=0.80, sat=0.8, neb=0.06),
         title=[("10 Milliarden Jahre", 100, 1340, 770, "ganzen", M(fade=0.2))]),
    dict(vis=s6, title_out=0.0, licht=dict(x=960, y=510, r=1200, rand=0.35, kon=1.0, e=0.95, sat=0.8, neb=0.08),
         title=[("10 s", 170, 240, 470, "zehn", dict(out=4.1, count=(10, 0, 2.2, lambda v: f"{int(math.ceil(v))} s"))), ("−35 %", 150, 1640, 640, "Drittel", M())]),
    dict(vis=s7, title_out=0.0, licht=dict(x=960, y=480, r=1300, rand=0.35, kon=1.0, e=1.05, sat=0.8, neb=0.08),
         title=[("vor 440 Mio. Jahren", 120, 960, 200, "vierhundert", M(out=2.5)), ("85 %", 150, 960, 190, "fünfundachtzig", M(out=5.9, count=(0, 85, 1.2, lambda v: f"{int(round(v))} %"))),
                ("nicht bewiesen", 110, 960, 760, "glauben", M(out=8.6))]),
    dict(vis=s8, cut=True, title_out=0.0, hold=0.45, licht=dict(x=960, y=440, r=1400, rand=0.45, kon=1.0, e=0.80, sat=0.95, neb=0.05), title=[("hier nicht", 170, 960, 500, "nicht", M(fade=0.12))]),
    dict(vis=s9, title_out=0.0, hold=0.55, licht=dict(x=1000, y=520, r=1300, rand=0.4, kon=1.0, e=0.95, sat=0.7, neb=0.06), title=[("getroffen", 170, 1370, 560, "getroffen", M(fade=0.12))]),
    dict(vis=s10, title_out=0.0, hold=0.25, licht=dict(x=960, y=480, r=1300, rand=0.35, kon=1.0, e=0.95, sat=0.9, neb=0.06),
         title=[("auf uns", 170, 960, 760, "auf", M(out=6.45, fade=0.12)), ("2025", 170, 420, 740, 6.85, M(out=9.0)), ("daneben", 150, 960, 760, "daneben", M(out=10.44, fade=0.12)), ("… wohl.", 200, 960, 740, 10.46, M(fade=0.08))]),
    dict(vis=s11, title_out=0.55, licht=dict(x=960, y=440, r=1400, rand=0.45, kon=1.0, e=0.85, sat=0.95, neb=0.05),
         title=[("Like", 170, 960, 690, "Like", M(out=6.1, fade=0.12)), ("Kommentar", 150, 960, 700, "mir", M(out=10.2, fade=0.12)), ("Folgen", 170, 960, 690, "Folg", M(fade=0.12))]),
    dict(vis=s12, title_out=0.0, tail=2.9, licht=dict(x=960, y=460, r=1400, rand=0.45, kon=1.0, e=0.85, sat=0.85, neb=0.05), title=[("Guten Rutsch.", 150, 960, 330, 5.45, M(fade=0.15))]),
]
SHOTS = [dict(lines=l, **q) for l, q in zip(L, IDX)]
STILL = {0: (0.05, 0.5, 0.95), 1: (0.2, 0.62, 0.8), 2: (0.25, 0.45, 0.72, 0.97), 3: (0.8,), 4: (0.3, 0.75, 0.96), 5: (0.45, 0.85), 6: (0.5, 0.92), 7: (0.2, 0.5, 0.58, 0.96),
         8: (0.45, 0.95), 9: (0.45, 0.65, 0.95), 10: (0.3, 0.52, 0.82, 0.97), 11: (0.3, 0.41, 0.62, 0.95), 12: (0.3, 0.62, 0.78, 0.95)}


# ---------------------------------------------------------------- Geräusche
def audio(fx, vo, S, total, add, SR):
    kn = [F.knall(SR, 1, 0.15), F.knall(SR, 2, 0.4), F.knall(SR, 3, 0.7), F.knall(SR, 4, 0.3)]
    kni = [F.knistern(SR, i) for i in range(3)]
    pf = F.pfeifen(SR)
    ein, tk, tk2 = F.einschlag(SR), F.tick(SR), F.tick(SR, False)

    def rak(t, g=1.0, j=0, pfiff=True):
        if pfiff and t > 0.72:
            add(fx, pf, t - 0.72, 0.075 * g)
        add(fx, kn[j % 4], max(0, t), 0.50 * g)
        add(fx, kni[j % 3], max(0, t + 0.22), 0.13 * g)

    def sog(t, d=1.5, g=0.42):
        add(fx, F.sog(SR, d), t - d, g)
    # 0: Feuerwerk, reißt am Schnitt ab
    for j, r in enumerate(RAK0):                              # die letzten leiser, sonst verschluckt der Knall „Himmel“
        rak(max(r[0], 0.06 * j if j < 3 else 0), 0.95 if j == 0 else (0.52 if r[0] < 1.4 else 0.26), j, j in (3, 5))
    i0 = int(S[1].t0 * SR)
    fx[i0:i0 + int(1.9 * SR)] *= np.concatenate([np.linspace(1, 0, int(0.10 * SR)), np.zeros(int(1.9 * SR) - int(0.10 * SR))]).astype(np.float32)
    # 1: Stille, Sog, Treffer
    a = S[1].t0 + S[1].w("zurück")
    sog(a, 1.25, 0.5)
    add(fx, ein, a, 0.72)
    # 2
    a = S[2].t0 + S[2].w("Blitz")
    sog(a, 1.7, 0.34)
    add(fx, ein, a, 0.62)
    p0, p1 = S[2].t0 + S[2].w("Fast"), S[2].t0 + S[2].w("blind")
    t = p0
    while t < p1:                                             # Zähler wird schneller, dann Dauerton
        add(fx, tk, t, 0.16)
        t += lerp(0.26, 0.030, clamp((t - p0) / (p1 - p0 - 0.25)))
    n = int(0.75 * SR)
    z = np.arange(n) / SR
    add(fx, (np.sin(2 * np.pi * 980 * z) * np.interp(z, [0, 0.01, 0.6, 0.75], [0, 1, 0.8, 0])).astype(np.float32), p1, 0.10)
    # 5
    a = S[5].t0 + S[5].w("schießt")
    sog(a, 1.2, 0.34)
    add(fx, ein, a, 0.62)
    # 6: zehn Schläge
    a = S[6].t0 + S[6].w("zehn")
    add(fx, ein, a, 0.40)
    for i in range(10):
        add(fx, tk if i % 2 else tk2, a + 2.2 * (1 - (1 - i / 10) ** (1 / 3)), 0.24)
    # 7
    a = S[7].t0 + S[7].end("Blitz") - 0.04
    sog(a, 1.8, 0.20)
    add(fx, ein, a, 0.60)
    # 8: drei Raketen, dann nichts
    for j, w in enumerate(("Silvester", "gibt", "Countdown")):
        rak(S[8].t0 + S[8].w(w), 0.55, j, False)
        add(fx, tk, S[8].t0 + S[8].w(w), 0.4)
    i0 = int((S[8].t0 + S[8].w("Hier") - 0.05) * SR)
    i1 = int((S[9].t0 + 0.3) * SR)
    f = np.zeros(i1 - i0, np.float32)
    f[:int(0.06 * SR)] = np.linspace(1, 0, int(0.06 * SR))
    fx[i0:i1] *= f
    # 9: Sog bis zu dem Moment, in dem du ihn siehst
    a = S[9].t0 + S[9].end("siehst") - 0.04
    sog(a, 2.0, 0.22)
    add(fx, ein, a, 0.78)
    # 10: Zielpiepen
    a, b = S[10].t0 + S[10].w("zielt"), S[10].t0 + S[10].w("Zweitausend")
    t = a - 0.6
    while t < b:
        add(fx, tk, t, 0.24)
        t += 0.111 if t > a else 0.2
    add(fx, tk2, S[10].t0 + S[10].w("Wohl", 1), 0.5)
    # 11
    for j, r in enumerate(raks11(S[11])):
        rak(S[11].t0 + r[0], 0.40 if j < 3 else 0.28, j)
    # Uhr tickt bis Null, am Ende doppelt so schnell
    e = S[12].t0 + S[12].end("Rakete") + 0.10
    t0 = S[11].t0 + S[11].w("selbst")
    add(fx, ein, t0 - 0.02, 0.26)
    for j in range(2):
        rak(S[8].t0 + RAK8[j][0], 0.30, j + 1, False)
    for i in range(int(e - t0) + 1):
        add(fx, tk if i % 2 else tk2, e - i, 0.26 if i > 6 else 0.36)
        if i < 5:
            add(fx, tk2, e - i - 0.5, 0.24)
    sog(e, 2.6, 0.55)
    add(fx, ein, e, 0.80)
