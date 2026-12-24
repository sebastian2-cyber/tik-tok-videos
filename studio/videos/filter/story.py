"""Der Große Filter – Doku-Stil (dunkel, filmisch, Glitch-Schlagwörter, gelbe Untertitel)."""
import math
import bpy
from space import *

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3",  # Dean – warm, friendly, calm
             stability=0.5, similarity_boost=0.75, style=0.0)

# Each shot: lines (sub = shown, say = spoken if different), kw = (word shown big, style, word in line that triggers it)
# styles: glitch | knock | serif | hud


def s_mars(n):
    stars(0.25, rot_z=40)
    s = sun_light((-1, -0.25, 0.3), 5.5)
    planet("Mars", "8k_mars.jpg", (0, 0, 0), 1.0, spin=(80, 92), f1=n, tilt=20, sun=s, atmo=(1.0, 0.55, 0.35),
           atmo_strength=1.5)
    camera((0.6, -3.4, 0.25), (-0.2, 0, 0.1), lens=40, loc2=(0.45, -2.8, 0.2), f1=n)


def s_earth_night(n):
    stars(0.3, rot_z=120)
    s = sun_light((-1, 0.75, 0.2), 6)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(150, 158), f1=n)
    camera((0.2, -3.0, 0.45), (-0.35, 0, 0.3), lens=32, loc2=(0.1, -2.7, 0.4), f1=n)


def s_milky(n):
    stars(2.2, rot_z=260)
    camera((0, 0, 0), (-2.0, 10, 0.4), lens=26, target2=(1.5, 10, 0.9), f1=n)


def s_flythrough(n):
    stars(1.2, rot_z=260)
    star_field(2200, 45, (2, 240), seed=2, size=0.06)
    bpy.context.scene.render.use_motion_blur = True
    bpy.context.scene.render.motion_blur_shutter = 1.6
    camera((0, 0, 0), (0, 50, 0), lens=22, loc2=(0, 120, 0), target2=(0, 170, 0), f1=n)


def s_earth_spin_dark(n):
    stars(0.25, rot_z=300)
    s = sun_light((-1, 0.95, -0.1), 5)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(40, 52), f1=n, tilt=10)
    camera((-0.9, -2.6, -0.35), (0, 0, 0.15), lens=38, loc2=(-0.75, -2.4, -0.3), f1=n)


def s_filter(n):
    stars(0.35, rot_z=60, tint=(1, 0.9, 0.85))
    t, core = ring((0, 0, 0), 2.6, 0.16, (1.0, 0.28, 0.04), 2.2, tilt=(7, 0, 0))
    t.scale = (1, 1, 0.12)
    halo, _c = ring((0, 0.0, 0), 1.48, 0.035, (1.0, 0.3, 0.05), 1.8, tilt=(90, 0, 0))
    halo.scale = (1, 1, 1)
    _c.hide_render = True
    core.scale = (0.95, 0.95, 0.95)
    camera((0, -9, 0.0), (0, 0, 0), lens=45, loc2=(0, -7.6, 0.0), f1=n)


def s_earth_pass(n):
    stars(0.3, rot_z=80)
    s = sun_light((0.2, 1, 0.25), 6)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(200, 210), f1=n)
    camera((-2.2, -1.6, 0.4), (0, 0, 0), lens=30, loc2=(2.0, -1.9, 0.5), target2=(0.2, 0, 0), f1=n)


def s_sunrise(n):
    """Like the original 'Scarier' shot: sun rising over Earth's limb."""
    C, O, R = (-0.45, 0.12), (0.0, -1.0), 1.0   # camera (y,z), earth centre (y,z)
    def miss(e):
        dy, dz = math.cos(e), math.sin(e)
        py, pz = O[0] - C[0], O[1] - C[1]
        tt = py * dy + pz * dz
        return math.hypot(py - tt * dy, pz - tt * dz) - R
    lo, hi = -1.2, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if miss(mid) < 0 else (lo, mid)
    e = hi                                    # elevation of the limb seen from the camera
    es = e + math.radians(1.6)
    stars(0.25, rot_z=10)
    s = sun_light((0, math.cos(es), math.sin(es)), 7)
    earth((0, 0, -1.0), 1.0, s, night=1.0, spin=(300, 304), f1=n, tilt=0, atmo_strength=8)
    sun_disc((0, C[0] + 120 * math.cos(es), C[1] + 120 * math.sin(es)), 1.3, 160)
    et0, et1 = e + math.radians(5), e + math.radians(6.5)
    camera((0, C[0], C[1]), (0, C[0] + 5 * math.cos(et0), C[1] + 5 * math.sin(et0)), lens=30,
           target2=(0, C[0] + 5 * math.cos(et1), C[1] + 5 * math.sin(et1)), f1=n)


def s_earth_full(n):
    stars(0.3, rot_z=150)
    s = sun_light((-0.35, -1, 0.25), 6)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(10, 22), f1=n)
    camera((0, -4.2, 0.3), (0, 0, 0), lens=50, loc2=(0, -3.7, 0.3), f1=n)


def s_earth_mars(n):
    stars(0.3, rot_z=220)
    s = sun_light((-1, 0.4, 0.1), 6)
    earth((-0.9, 0, 0), 0.75, s, night=1.0, spin=(60, 66), f1=n)
    planet("Mars", "8k_mars.jpg", (1.4, 3.5, 0.15), 0.42, spin=(0, 6), f1=n, sun=s, atmo=(1, 0.55, 0.35))
    camera((0.1, -4.6, 0.35), (0.2, 1.0, 0.1), lens=35, loc2=(0.3, -4.1, 0.35), f1=n)


def s_zoom_out(n):
    stars(0.55, rot_z=260)
    star_field(1400, 40, (-30, 160), seed=5, size=0.035)
    camera((0, 10, 0), (0, 60, 0), lens=30, loc2=(0, -25, 0), target2=(0, 40, 0), f1=n)


def s_sun_small(n):
    stars(0.2, rot_z=320)
    sun_disc((6, 60, 1.5), 0.9, 70)
    s = sun_light((-0.1, 1, 0.02), 5)
    earth((-0.3, 0, 0), 0.08, s, night=0.6, spin=(0, 3), f1=n, clouds=False, atmo_strength=4)
    camera((-0.05, -0.65, 0.02), (1.2, 30, 0.4), lens=35, loc2=(-0.08, -0.6, 0.02), f1=n)


def s_earth_red(n):
    stars(0.25, rot_z=100, tint=(1, 0.6, 0.55))
    s = sun_light((-1, 0.6, 0.2), 5, color=(1.0, 0.55, 0.42))
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(250, 258), f1=n, atmo=(0.9, 0.35, 0.25), atmo_strength=3)
    camera((0.3, -2.9, 0.5), (-0.3, 0, 0.3), lens=34, loc2=(0.2, -2.6, 0.45), f1=n)


def s_lights_out(n):
    stars(0.25, rot_z=140)
    s = sun_light((-1, 0.9, 0.1), 3)
    root, e = earth((0, 0, 0), 1.0, s, night=1.0, spin=(130, 136), f1=n)
    k = [(1, 1.0), (int(n * 0.25), 1.0), (int(n * 0.3), 0.55), (int(n * 0.33), 0.9), (int(n * 0.45), 0.3),
         (int(n * 0.48), 0.6), (int(n * 0.65), 0.08), (int(n * 0.8), 0.0), (n, 0.0)]
    night_lights(e, k)
    camera((0.35, -2.7, 0.5), (-0.2, 0, 0.35), lens=34, loc2=(0.3, -2.5, 0.48), f1=n)


def s_earth_alone(n):
    stars(0.4, rot_z=30)
    s = sun_light((-1, 0.6, 0.2), 5)
    earth((0, 0, 0), 1.0, s, night=0.9, spin=(170, 172), f1=n)
    camera((0, -6, 0.4), (0, 0, 0), lens=40, loc2=(0, -16, 0.6), f1=n)


PHOTO = lambda path, z0=1.0, z1=1.12, pan=(0, 0, 0.02, -0.01): dict(photo=path, zoom=(z0, z1), pan=pan)

SHOTS = [
    dict(lines=["Wenn wir Leben auf dem Mars finden,", "wäre das die schlimmste Nachricht für die Menschheit."],
         kw=("schlimmste", "glitch", "schlimmste"), scene=s_mars),
    dict(lines=["Klingt verrückt.", "Aber hör kurz zu."], scene=s_earth_night),
    dict(lines=[("Das Universum ist 13,8 Milliarden Jahre alt.", "Das Universum ist dreizehn Komma acht Milliarden Jahre alt.")],
         kw=("13,8 Mrd. Jahre", "hud", "Universum"), scene=s_milky),
    dict(lines=["Allein in unserer Galaxie gibt es hunderte Milliarden Planeten."],
         kw=("Planeten", "glitch", "Planeten"), scene=s_flythrough),
    dict(lines=["Und trotzdem: Stille.", "Kein Signal. Keine Besucher. Nichts."],
         kw=("Stille", "knock", "Stille"), photo=PHOTO("nasa/PIA26147.jpg", 1.05, 1.2, (0.0, 0.0, 0.04, 0.02))),
    dict(lines=["Irgendetwas hält Leben davon ab, sich im All auszubreiten."],
         kw=("Irgendetwas", "glitch", "Irgendetwas"), scene=s_earth_spin_dark),
    dict(lines=["Forscher nennen das den Großen Filter."],
         kw=("DER GROSSE FILTER", "serif", "Großen"), scene=s_filter),
    dict(lines=["Die einzige Frage ist:", "Liegt er hinter uns… oder vor uns?"],
         kw=("hinter uns?", "glitch", "hinter"), scene=s_earth_pass),
    dict(lines=["Wenn Leben extrem selten ist,", "haben wir den Filter schon geschafft."],
         kw=("geschafft", "glitch", "geschafft"), scene=s_sunrise),
    dict(lines=["Dann sind wir etwas Besonderes."], kw=("besonders", "glitch", "Besonderes"), scene=s_earth_full),
    dict(lines=["Aber wenn Leben sogar auf dem Mars entstanden ist,", "direkt nebenan,"],
         kw=("nebenan", "glitch", "nebenan"), scene=s_earth_mars),
    dict(lines=["dann ist Leben nicht selten.", "Dann ist es überall."], kw=("überall", "glitch", "überall"),
         scene=s_zoom_out),
    dict(lines=["Und dann gibt es nur einen Grund, warum wir trotzdem niemanden hören."], scene=s_sun_small),
    dict(lines=["Der Filter liegt noch vor uns."], kw=("vor uns", "knock", "vor"), scene=s_earth_red),
    dict(lines=["Irgendetwas löscht Zivilisationen aus,", "bevor sie es zu den Sternen schaffen."],
         kw=("ausgelöscht", "glitch", "löscht"), scene=s_lights_out),
    dict(lines=[("2025 hat die NASA in einem Marsgestein", "Zwanzig fünfundzwanzig hat die NASA in einem Marsgestein")],
         photo=PHOTO("nasa/PIA26344.jpg", 1.0, 1.14, (0.0, 0.0, 0.05, 0.0))),
    dict(lines=["die bisher stärksten möglichen Spuren von Leben gefunden."], kw=("Spuren", "knock", "Spuren"),
         photo=PHOTO("nasa/PIA26368.jpg", 1.05, 1.25, (0.0, 0.0, -0.03, 0.02))),
    dict(lines=["Vielleicht sollten wir hoffen,", "dass sie sich irren."], kw=("IRREN.", "serif", "irren"),
         scene=s_earth_alone, tail=2.2),
]
