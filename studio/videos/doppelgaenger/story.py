"""Es gibt dich zweimal – Tegmarks Doppelgänger im unendlichen Universum (VOID-Stil).

Fakten: Max Tegmark, "Parallel Universes", Scientific American (Mai 2003): Ist der Raum unendlich und
überall ähnlich mit Materie gefüllt, existiert eine identische Kopie von dir in ca. 10^10^28 m Entfernung
(konservative Abschätzung, Zählung der möglichen Quantenzustände eines Hubble-Volumens).
10^28 Sekunden ≈ 3·10^20 Jahre; die letzten Roten Zwerge erlöschen in ~10^13–10^14 Jahren.
"""
import math
from gfx import fin, ease, lerp, clamp

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
CX, CY = 540, 800
TEMPO = 1.08


# ---------------------------------------------------------------- Szenen-Bausteine
def hook(g, u, t, S):
    g.dust(n=160, seed=4, gain=0.35, drift=(0, -6), t=t, twinkle=0.5)
    z = lerp(1.0, 1.08, u)
    g.star(950, 760, 3.0, 0.8, 1.0)
    g.sphere(CX - 60, CY + 220, 330 * z, spin=2.2 + t * 0.02, light=(0.75, -0.45, 0.35), gain=1.05, sat=0.45)
    a = fin(t, S.w("zweites") - 0.2, 0.7)
    g.sphere(800, 640, 30, spin=2.2 + t * 0.02, light=(0.75, -0.45, 0.35), gain=a * 1.1, atmo=0.8 * a, sat=0.45)


def twins(g, u, t, S):
    g.dust(n=120, seed=6, gain=0.3, t=t)
    xa, xb, y = 170, 910, CY
    p = fin(t, 0.1, 1.4)
    g.line(xa, y, xb, y, p, 0.6, 1.8)
    g.circle(xa, y, 17, 1, 0.8, fill=0.9)
    g.circle(xb, y, 17 * fin(t, 0.9, 0.5), 1, 0.8, fill=0.9)
    g.label("DU", xa, y + 60, 28, 0.8)
    g.label("DU", xb, y + 60, 28, 0.8 * fin(t, 1.0, 0.5))
    g.label("GLEICHES GESICHT", CX, y - 200, 26, 0.7 * fin(t, S.w("Gesicht") - 0.2, 0.4))
    g.label("GLEICHE ERINNERUNGEN", CX, y - 145, 26, 0.7 * fin(t, S.w("Erinnerungen") - 0.2, 0.4))
    j = fin(t, S.w("jetzt") - 0.1, 0.4)
    if j > 0:
        pulse = 0.5 + 0.5 * math.sin((t - S.w("jetzt")) * 5)
        g.circle(xb, y, 34 + 14 * pulse, 1, 0.5 * j)
        g.label("JETZT", xb - 10, y - 80, 26, 0.8 * j)


def galaxy(name, z=(1.0, 1.15), w=1150, cy=CY, gain=1.0, rot=0.0, drot=0.0, sat=0.12, crop=None, inner=0.4):
    def f(g, u, t, S):
        g.photo(name, z=lerp(z[0], z[1], ease(u * 0.5 + 0.5 * u)), cy=cy, w=w, gain=gain * fin(t, -0.4, 0.8),
                rot=rot + drot * t, sat=sat, crop=crop, inner=inner)
    return f


def warp(g, u, t, S):
    g.warp(t, speed=0.18 + 0.1 * u, gain=0.9)
    g.glow(CX, 820, 70, 0.12)


def particles(g, u, t, S):
    import numpy as np
    rng = np.random.default_rng(21)
    n = 46
    pts = rng.uniform(0, 1, (n, 2))
    vel = rng.normal(0, 1, (n, 2))
    box = 300
    g.circle(CX, CY, box * 1.0, fin(t, 0, 1.0), 0.35)
    for (x, y), (vx, vy) in zip(pts, vel):
        a = 2 * math.pi * x
        r = math.sqrt(y) * (box - 30)
        px = CX + r * math.cos(a) + 18 * math.sin(t * 0.9 * vx + vy)
        py = CY + r * math.sin(a) + 18 * math.cos(t * 0.8 * vy + vx)
        g.dot(px, py, 3.2, 0.85 * fin(t, 0.2 + x * 0.6, 0.3))
    g.label("TEILCHEN", CX, CY + box + 60, 26, 0.7 * fin(t, 0.8, 0.5))


def arrangements(g, u, t, S):
    import numpy as np
    cols, rows, s, gap = 5, 7, 120, 32
    x0 = CX - (cols * s + (cols - 1) * gap) / 2
    y0 = CY - (rows * s + (rows - 1) * gap) / 2 - 20
    rng = np.random.default_rng(5)
    k = 0
    for r in range(rows):
        for c in range(cols):
            a = fin(t, 0.15 + k * 0.05, 0.3)
            x, y = x0 + c * (s + gap), y0 + r * (s + gap)
            if a > 0:
                g.line(x, y, x + s, y, a, 0.35)
                g.line(x + s, y, x + s, y + s, a, 0.35)
                g.line(x + s, y + s, x, y + s, a, 0.35)
                g.line(x, y + s, x, y, a, 0.35)
                for _ in range(5):
                    g.dot(x + rng.uniform(15, s - 15), y + rng.uniform(15, s - 15), 2.6, 0.8 * a)
            k += 1
    g.label("ENDLICH VIELE ANORDNUNGEN", CX, y0 - 60, 24, 0.75 * fin(t, 0.3, 0.6))


def cells(g, u, t, S, highlight=False):
    """Wabe aus "Universums-Blasen" – nur 5 Muster, also wiederholen sie sich."""
    import numpy as np
    r, dx = 78, 172
    dy = dx * 0.866
    drift = t * 10
    pats = []
    for v in range(5):
        rr = np.random.default_rng(100 + v)
        pats.append([(rr.uniform(0, 6.28), math.sqrt(rr.uniform(0.05, 1)) * r * 0.72) for _ in range(7)])
    A = B = None
    for row in range(-1, 10):
        for col in range(-1, 7):
            x = 110 + col * dx + (dx / 2 if row % 2 else 0)
            y = 420 + row * dy - drift % dy - (int(drift // dy) * 0)
            idx = (row + int(drift // dy)) * 3 + col * 2
            v = idx % 5
            if y < 360 or y > 1260 or x < 40 or x > 1040:
                continue
            dist = math.hypot(x - CX, y - CY)
            a = fin(t, dist / 900, 0.5)
            fade = clamp((y - 360) / 120) * clamp((1260 - y) / 120)
            g.circle(x, y, r, a, 0.38 * fade)
            for ang, rad in pats[v]:
                g.dot(x + rad * math.cos(ang), y + rad * math.sin(ang), 3.2, 0.85 * a * fade)
            if highlight and v == 2:
                if A is None and y > 480:
                    A = (x, y)
                elif A and B is None and math.hypot(x - A[0], y - A[1]) > 520 and y < 1160:
                    B = (x, y)
    if highlight and A and B:
        h = fin(t, S.w("irgendwann") - 0.2, 0.6)
        for x, y in (A, B):
            g.circle(x, y, r + 8, h, 0.95, 2.2)
        g.line(A[0], A[1], B[0], B[1], h, 0.55, 1.6)
        g.label("IDENTISCH", (A[0] + B[0]) / 2, (A[1] + B[1]) / 2 - 36, 24, 0.85 * h)


def planet(g, u, t, S):
    g.dust(n=200, seed=8, gain=0.3, t=t)
    g.sphere(330, CY + 40, 380 * lerp(1.0, 1.06, u), tex="2k_moon", spin=1.0 + t * 0.03, light=(0.95, -0.25, -0.18),
             sat=0.0, gain=1.25, atmo=0.25, ambient=0.0)
    g.star(860, 600, 5.5, 1.2 * fin(t, -0.4, 0.8), 1.3)


def city(g, u, t, S):
    g.photo("iss070e062746", z=lerp(1.25, 1.45, u), cy=CY, w=1200, sat=0.25, gain=fin(t, -0.4, 0.6) * 1.2,
            inner=0.3)


def deepfield(g, u, t, S):
    g.photo("GSFC_20171208_Archive_e001651", z=lerp(1.0, 1.35, ease(u)), cy=CY, w=1300, sat=0.35,
            gain=fin(t, -0.4, 0.6) * 1.3, inner=0.35)


def earth_close(g, u, t, S):
    g.sphere(CX, CY + 120, 420 * lerp(1.0, 1.05, u), spin=1.4 + t * 0.03, light=(-0.2, -0.75, 0.35), gain=1.1)


def tegmark(g, u, t, S):
    g.photo("PIA04213", z=lerp(1.25, 1.4, u), cy=CY, w=1150, sat=0.1, gain=fin(t, -0.4, 0.8) * 1.2, rot=-0.35,
            inner=0.35)
    g.label("MAX TEGMARK · 2003", CX, 1180, 26, 0.75 * fin(t, S.w("Tegmark") - 0.1, 0.5))


def tower(g, u, t, S):
    g.photo("PIA15226", z=lerp(1.0, 1.12, u), cy=CY + 40, w=1250, sat=0.1, gain=0.55 * fin(t, -0.4, 0.8), inner=0.3)


def last_star(g, u, t, S):
    fade = 1 - fin(t, S.w("erlischt") + 0.1, 1.4)
    g.dust(n=260, seed=14, gain=0.35 * (0.35 + 0.65 * fade), t=t)
    g.star(CX, CY, 4.5, 1.2 * fade + 0.02, 1.0 * fade)
    # Nullen laufen durch
    n = int(clamp(t / max(0.1, S.w("erlischt"))) * 22)
    if n:
        g.label("1" + "0" * n, CX, CY + 230, 26, 0.6 * fade, track=0.3)


def apart(g, u, t, S):
    g.dust(n=120, seed=6, gain=0.3, t=t)
    xa, xb, y = 170, 910, CY
    br = fin(t, S.w("niemals"), 0.8)
    g.line(xa, y, lerp(xb, CX - 60, br), y, 1, 0.6 * (1 - 0.4 * br), 1.8)
    g.line(xb, y, CX + 60, y, br, 0.6 * 0.6 * br, 1.8)
    g.circle(xa, y, 17, 1, 0.8, fill=0.9)
    g.circle(xb, y, 17, 1, 0.8, fill=0.9)
    g.label("DU", xa, y + 60, 28, 0.8)
    g.label("DU", xb, y + 60, 28, 0.8)
    g.label("NIE ERREICHBAR", CX, y - 110, 26, 0.75 * br)


def far(g, u, t, S):
    g.dust(n=300, seed=15, gain=0.3, t=t, twinkle=0.5)
    pulse = 0.85 + 0.15 * math.sin(t * 3)
    g.sphere(CX, CY, 34, spin=2.0 + t * 0.03, light=(0.6, -0.4, 0.6), gain=1.15)
    g.glow(CX, CY, 70, 0.1 * pulse)
    g.label("ER IST DA", CX, CY + 100, 26, 0.75 * fin(t, S.w("da") - 0.2, 0.5))


def many(g, u, t, S):
    import numpy as np
    rng = np.random.default_rng(31)
    g.dust(n=160, seed=6, gain=0.25, t=t)
    g.sphere(CX, CY, 34, spin=2.0 + t * 0.03, light=(0.6, -0.4, 0.6), gain=1.15)
    for i in range(70):
        ang, rad = rng.uniform(0, 6.28), rng.uniform(140, 620)
        a = fin(t, 0.2 + i * 0.03, 0.4)
        g.dot(CX + rad * math.cos(ang), CY + rad * math.sin(ang) * 1.2, 4.5 * (1 - rad / 900), 0.85 * a)


def branches(g, u, t, S):
    # verzweigende Lebenslinien (wie das Diagramm der Vorlage)
    x0, y0 = 150, CY
    xm = 380
    g.dot(x0, y0, 9, 0.9)
    g.label("DU", x0, y0 + 50, 28, 0.8)
    g.line(x0, y0, xm, y0, fin(t, 0.1, 0.6), 0.6)
    ends = [(860, CY - 300, "ANGESPROCHEN", S.w("angesprochen")),
            (900, CY - 20, "WEGGEWISCHT", S.w("weggewischt")),
            (840, CY + 260, "GENAU WIE DU", S.w("dasselbe"))]
    for i, (x, y, lab, tw) in enumerate(ends):
        p = fin(t, 0.5 + i * 0.25, 0.8)
        g.line(xm, y0, x, y, p, 0.55)
        g.circle(x, y, 22, fin(t, 1.1 + i * 0.25, 0.6), 0.7)
        hi = fin(t, tw - 0.25, 0.4)
        g.circle(x, y, 7, 1, 0.9 * hi, fill=0.9 * hi)
        g.label(lab, min(x, 1040 - len(lab) * 11), y + 58, 21, 0.8 * hi, anchor="mm")
    # unendlich viele weitere Zweige
    k = fin(t, S.w("unendlich") - 0.2, 1.2)
    if k > 0:
        for i in range(26):
            yy = CY - 520 + i * 41.6
            g.line(xm, y0, 980, yy, k, 0.18)


def outro(g, u, t, S):
    hook(g, u * 0.5, t + 99, S)


SHOTS = [
    dict(lines=["Irgendwo da draußen gibt es dich ein zweites Mal."], vis=hook,
         title=("ES GIBT DICH ZWEIMAL", None, dict(y=430, fade=0.3))),
    dict(lines=["Gleiches Gesicht. Gleiche Erinnerungen.", "Und genau jetzt schaut er dasselbe Video wie du."],
         vis=twins),
    dict(lines=["Klingt verrückt. Ist aber simple Mathematik."],
         vis=galaxy("GSFC_20171208_Archive_e000877", z=(1.05, 1.25), w=1200, sat=0.15)),
    dict(lines=["Der Weltraum könnte unendlich groß sein."], vis=warp,
         title=("UNENDLICH", "unendlich")),
    dict(lines=["Aber alles darin besteht aus denselben winzigen Teilchen."], vis=particles),
    dict(lines=["Und die lassen sich nur auf endlich viele Arten anordnen."],
         vis=arrangements),
    dict(lines=["Unendlich viel Platz. Aber nur endlich viele Möglichkeiten."], vis=cells,
         title=("ENDLICH VIELE MÖGLICHKEITEN", "Möglichkeiten", dict(y=330, size=40))),
    dict(lines=["Wenn das stimmt, muss sich irgendwann alles wiederholen."],
         vis=lambda g, u, t, S: cells(g, u, t + 5, S, True),
         title=("ALLES WIEDERHOLT SICH", "wiederholen", dict(y=330))),
    dict(lines=["Jeder Planet."], vis=planet),
    dict(lines=["Jeder Mensch."], vis=city),
    dict(lines=["Jeder Gedanke."], vis=deepfield),
    dict(lines=["Auch du."], vis=earth_close, title=("AUCH DU.", "du", dict(y=360))),
    dict(lines=["Der Physiker Max Tegmark hat ausgerechnet, wie weit er entfernt ist."],
         vis=tegmark),
    dict(lines=[("Ungefähr 10 hoch 10 hoch 28 Meter.", "Ungefähr zehn hoch zehn hoch achtundzwanzig Meter.")], vis=tower,
         title=("10^10^28 METER", None, dict(size=64))),
    dict(lines=["Schreibst du jede Sekunde eine Null davon auf, bist du nicht fertig, wenn der letzte Stern erlischt."],
         vis=last_star),
    dict(lines=["Ihr werdet euch niemals begegnen."], vis=apart),
    dict(lines=["Aber er ist da."], vis=far),
    dict(lines=["Und er ist nicht der Einzige."], vis=many),
    dict(lines=["Es gibt Versionen von dir, die sie endlich angesprochen haben.", "Die dieses Video weggewischt haben.",
                "Und unendlich viele, die genau jetzt dasselbe denken wie du."], vis=branches),
    dict(lines=["Würdest du ihn treffen wollen?"], vis=outro, tail=2.0,
         title=("WÜRDEST DU IHN TREFFEN?", None, dict(y=430))),
]
