"""Du stirbst zweimal – Sturz in ein Schwarzes Loch (POV). Doku-Stil, schneller Pro-Schnitt."""
import math
import bpy
from space import *

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3",  # Dean – warm, friendly, calm
             stability=0.5, similarity_boost=0.75, style=0.0)
HOOK = "WARTE AUF *TOD* *NR.* *2*"
HOOK_T = 3.2
BLOOM = 0.3

ORANGE = (1.0, 0.42, 0.12)


def _bh(strength=6.0, rs=1.1, tilt=6, n=100):
    return gargantua((0, 0, 0), rs, tilt, strength, spin=(0, 12), f1=n)


def _rim(strength=1.6):
    return sun_light((-0.6, -0.4, 1.0), strength, color=(0.7, 0.8, 1.0))


def _spin(o, rot0, rot1, f1, ease=False):
    o.rotation_euler = [math.radians(a) for a in rot0]
    o.keyframe_insert("rotation_euler", frame=1)
    o.rotation_euler = [math.radians(a) for a in rot1]
    o.keyframe_insert("rotation_euler", frame=f1)
    if not ease:
        linear(o)


def _move(o, l0, l1, f1, ease=False):
    o.location = l0
    o.keyframe_insert("location", frame=1)
    o.location = l1
    o.keyframe_insert("location", frame=f1)
    if not ease:
        linear(o)


# ---------------------------------------------------------------- scenes
def s_hook(n):
    stars(0.35, rot_z=60, tint=(1, 0.9, 0.85))
    _bh(n=n)
    disk_light((0, 0.5, 0.6), 1800, ORANGE)
    _rim(0.6)
    a = astronaut(scale=0.32, suit=(0.5, 0.5, 0.5))
    _move(a, (0.7, -5.2, 0.55), (0.25, -3.0, 0.2), n)
    _spin(a, (20, 10, 30), (60, -20, 80), n)
    camera((0, -9.5, 0.35), (0, 0, 0), lens=42, loc2=(0, -8.3, 0.25), f1=n)


def s_orbit(n, side=1):
    stars(0.35, rot_z=60 + 40 * side, tint=(1, 0.9, 0.85))
    _bh(3.6, n=n)
    camera((-4.5 * side, -8.0, 1.6), (0, 0, 0), lens=38, loc2=(3.0 * side, -8.6, 1.0), f1=n)


def s_core_far(n):
    stars(2.0, rot_z=255)
    gargantua((2.5, 70, 0.6), 2.5, 6, 9.0, spin=(0, 10), f1=n)
    camera((0, 0, 0), (-1.0, 10, 0.2), lens=30, target2=(0.6, 10, 0.25), f1=n)


def s_friends(n):
    stars(0.35, rot_z=90, tint=(1, 0.9, 0.85))
    _bh(n=n)
    disk_light((0, 0.5, 0.4), 1500, ORANGE)
    _rim(0.5)
    a = astronaut((-1.1, -6.6, -0.55), (0, 0, 20), 0.45, suit=(0.45, 0.45, 0.45))
    _spin(a, (5, 0, 20), (8, 0, 24), n)
    camera((-1.9, -8.9, -0.3), (0.2, 0, 0.1), lens=35, loc2=(-1.7, -8.6, -0.25), f1=n)


def s_slowing(n):
    stars(0.3, rot_z=20, tint=(1, 0.85, 0.8))
    _bh(5.0, n=n)
    disk_light((0, -1.0, 0.8), 900, ORANGE)
    _rim(0.5)
    a = astronaut((0.0, -4.2, 0.0), scale=0.5, suit=(0.45, 0.45, 0.45))
    _spin(a, (10, 0, 30), (24, -4, 52), n, ease=True)
    camera((0.9, -7.4, 0.5), (0.0, -3.0, 0.1), lens=40, loc2=(0.75, -7.0, 0.45), f1=n)


def s_frozen(n, fade=False):
    bpy.context.scene.world = None
    stars(0.15, rot_z=20, tint=(1, 0.6, 0.55))
    s = sun_light((0.4, 1, 0.3), 4.0, color=(1.0, 0.25, 0.12))
    if fade:
        s.data.energy = 4.0
        s.data.keyframe_insert("energy", frame=1)
        s.data.energy = 0.05
        s.data.keyframe_insert("energy", frame=n)
    a = astronaut((0, 0, 0), (12, 0, 38), 1.0)
    camera((1.6, -3.1, 0.7), (0, 0, 0.25), lens=50, loc2=(1.45, -2.9, 0.65), f1=n)


def s_gone(n):
    stars(0.3, rot_z=40, tint=(1, 0.9, 0.85))
    _bh(5.5, n=n)
    camera((0, -10.5, 0.4), (0, 0, 0), lens=45, loc2=(0, -10.0, 0.4), f1=n)


def s_burn(n):
    stars(0.2, rot_z=70, tint=(1, 0.8, 0.7))
    _bh(4.2, n=n)
    disk_light((0, -1.0, 0.3), 2200, ORANGE)
    a = astronaut((0.25, -3.3, 0.05), scale=0.42, glow=((1.0, 0.35, 0.08), 0.0))
    # glow ramps up: suit and pack emission
    for mname in ("Suit", "Pack"):
        for m in bpy.data.materials:
            if m.name.startswith(mname):
                sock = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                sock.default_value = 0.0
                sock.keyframe_insert("default_value", frame=1)
                sock.default_value = 1.2
                sock.keyframe_insert("default_value", frame=n)
    _spin(a, (30, 10, 20), (40, 6, 26), n)
    camera((1.1, -6.2, 0.6), (0.2, -3.3, 0.1), lens=50, loc2=(0.9, -5.6, 0.5), f1=n)


def s_top(n):
    stars(0.3, rot_z=100, tint=(1, 0.9, 0.85))
    gargantua((0, 0, 0), 1.1, 22, 3.4, spin=(0, 12), f1=n)
    camera((0, -7.5, 3.0), (0, 0, -0.2), lens=36, loc2=(0, -6.4, 2.4), f1=n)


def s_calm(n):
    stars(0.4, rot_z=180)
    gargantua((0, 8, 0), 1.1, 6, 5.0, spin=(0, 10), f1=n)
    sun_light((-0.4, 1, 0.3), 1.2, color=(1.0, 0.5, 0.2))
    a = astronaut((0, 0, 0), (0, 0, 0), 0.8, suit=(0.35, 0.35, 0.36))
    _spin(a, (-8, 4, 170), (-4, 8, 186), n)
    camera((0.3, -4.0, 0.3), (0, 4, 0.1), lens=40, loc2=(0.25, -3.5, 0.25), f1=n)


def s_cross(n):
    stars(0.35, rot_z=60, tint=(1, 0.9, 0.85))
    _bh(3.8, n=n)
    bpy.context.scene.render.use_motion_blur = True
    bpy.context.scene.render.motion_blur_shutter = 1.2
    camera((0, -8.0, 0.25), (0, 0, 0), lens=30, loc2=(0, -1.2, 0.02), f1=n)


def s_inside(n, tint=(1.0, 0.35, 0.15)):
    w = bpy.data.worlds.new("Void")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    star_field(900, 25, (3, 160), seed=9, size=0.03)
    m = bpy.data.materials["StarPt"]
    em = [x for x in m.node_tree.nodes if x.type == "EMISSION"][0]
    em.inputs["Color"].default_value = (*tint, 1)
    em.inputs["Strength"].default_value = 12
    bpy.context.scene.render.use_motion_blur = True
    bpy.context.scene.render.motion_blur_shutter = 2.0
    camera((0, 0, 0), (0, 50, 0), lens=24, loc2=(0, 70, 0), target2=(0, 120, 0), f1=n)


def s_future(n):
    stars(0.0)
    gargantua((0, 0, 0), 1.1, 0, 3.2, spin=(0, 30), f1=n, lensed=False)   # face-on: ring closing around you
    camera((0, -0.01, 9.0), (0, 0, 0), lens=30, loc2=(0, -0.01, 4.0), f1=n)


def s_countdown(n):
    w = bpy.data.worlds.new("Void")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    disk_light((0.3, 0.6, -2.2), 160, (1.0, 0.25, 0.08))
    a = astronaut((0, 0, 0), (0, 0, 0), 0.8, suit=(0.5, 0.5, 0.5))
    _spin(a, (-20, 10, 160), (-8, 14, 190), n)
    camera((0.2, -5.0, 0.6), (0, 0, -0.1), lens=40, loc2=(0.15, -4.4, 0.5), f1=n)


def s_spaghetti(n):
    w = bpy.data.worlds.new("Void")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    disk_light((1.2, 1.0, -1.0), 400, (1.0, 0.35, 0.1))
    sun_light((-0.5, -1, 0.3), 1.0, color=(0.7, 0.8, 1.0))
    a = astronaut((0, 0, 0), (0, 0, 0), 1.0, suit=(0.3, 0.3, 0.3))
    a.rotation_euler = (math.radians(170), 0, math.radians(205))
    a.keyframe_insert("scale", frame=1)
    a.scale = (0.28, 0.28, 5.0)
    a.keyframe_insert("scale", frame=n)
    bpy.context.scene.render.use_motion_blur = True
    camera((0.6, -5.5, 0.0), (0, 0, -0.5), lens=35, loc2=(0.5, -6.5, -0.6), target2=(0, 0, -1.5), f1=n)


def s_tod2(n):
    w = bpy.data.worlds.new("Void")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    disk_light((1.0, -1.0, 0.0), 260, (1.0, 0.3, 0.08))
    a = astronaut((0, 0, 0), (175, 0, 25), 1.0)
    a.scale = (0.12, 0.12, 14.0)
    camera((0.4, -6.0, 0.0), (0, 0, 0), lens=30, loc2=(0.35, -7.5, 0.0), f1=n)


def s_two(n):
    stars(0.3, rot_z=60, tint=(1, 0.9, 0.85))
    gargantua((0, 7, 0.3), 1.1, 6, 5.0, spin=(0, 10), f1=n)
    disk_light((0, 3, 0.4), 500, ORANGE)
    _rim(0.5)
    astronaut((-0.9, 0, 0), (0, 0, 195), 0.9, glow=((1.0, 0.22, 0.03), 0.8), suit=(0.3, 0.12, 0.05))
    astronaut((0.9, 0, 0), (0, 0, 165), 0.9, suit=(0.35, 0.37, 0.42))
    camera((0, -4.6, 0.35), (0, 0, 0.25), lens=40, loc2=(0, -4.2, 0.32), f1=n)


def s_end(n):
    stars(0.35, rot_z=60, tint=(1, 0.9, 0.85))
    _bh(6.0, n=n)
    disk_light((0, 0.5, 0.4), 1200, ORANGE)
    _rim(0.4)
    a = astronaut((0, -5.0, -0.25), (0, 0, 180), 0.55, suit=(0.4, 0.4, 0.4))
    _spin(a, (0, 0, 180), (4, 2, 186), n)
    camera((0, -7.6, -0.45), (0, 0, 0.2), lens=40, loc2=(0, -8.4, -0.5), f1=n)


SHOTS = [
    dict(lines=["Wenn du in ein Schwarzes Loch fällst, stirbst du zweimal."], kw=("ZWEIMAL", "serif", "zweimal"),
         scene=s_hook),
    dict(lines=["Und laut einigen Physikern sind beide Tode echt."], kw=("echt", "glitch", "echt"),
         scene=lambda n: s_orbit(n, 1)),
    dict(lines=[("Stell dir vor, du fliegst auf Sagittarius A* zu,", "Stell dir vor, du fliegst auf Sagittarius A Stern zu,")],
         kw=("SGR A*", "hud", "Sagittarius"), scene=s_core_far),
    dict(lines=["das Monster im Zentrum unserer Galaxie."], kw=("Monster", "knock", "Monster"),
         scene=lambda n: s_orbit(n, -1)),
    dict(lines=["Vier Millionen Mal schwerer als die Sonne."], kw=("4 Mio. × Sonne", "hud", "Millionen"), scene=s_top),
    dict(lines=["Deine Freunde bleiben in sicherer Entfernung und schauen zu."], scene=s_friends),
    dict(lines=["Je näher du kommst, desto langsamer wirkst du für sie."], kw=("langsamer", "glitch", "langsamer"),
         scene=s_slowing),
    dict(lines=["Du frierst ein."], kw=("eingefroren", "knock", "frierst"), scene=s_frozen),
    dict(lines=["Dein Bild wird rot. Dann dunkel.", "Dann bist du weg."], kw=("weg.", "glitch", "weg"),
         scene=lambda n: s_frozen(n, True)),
    dict(lines=["Für sie überquerst du die Grenze nie."], kw=("nie", "glitch", "nie"), scene=s_gone),
    dict(lines=["Du verbrennst am Rand zu Strahlung."], kw=("verbrannt", "knock", "verbrennst"), scene=s_burn),
    dict(lines=["Tod Nummer eins."], kw=("TOD #1", "serif", "Tod"), scene=s_top),
    dict(lines=["Aber du selbst?", "Du merkst nichts."], kw=("nichts", "glitch", "nichts"), scene=s_calm),
    dict(lines=["Kein Knall. Keine Wand.", "Du fliegst einfach durch."], scene=s_cross),
    dict(lines=["Ab jetzt gibt es kein Zurück.", "Nicht mal Licht entkommt."], kw=("kein Zurück", "glitch", "Zurück"),
         scene=s_inside),
    dict(lines=["Raum und Zeit tauschen die Rollen."], kw=("RAUM / ZEIT", "hud", "Raum"), scene=s_future),
    dict(lines=["Die Mitte ist kein Ort mehr vor dir.", "Sie ist deine Zukunft."], kw=("Zukunft", "knock", "Zukunft"),
         scene=lambda n: s_inside(n, (1.0, 0.6, 0.3))),
    dict(lines=["Und du hast noch ungefähr eine Minute."], kw=("00:60", "hud", "Minute"), scene=s_countdown),
    dict(lines=["Dann wirst du in die Länge gezogen.", "Wie Spaghetti."], kw=("Spaghetti", "glitch", "Spaghetti"),
         scene=s_spaghetti),
    dict(lines=["Tod Nummer zwei."], kw=("TOD #2", "serif", "Tod"), scene=s_tod2),
    dict(lines=["Zwei Tode. Zwei Versionen von dir."], kw=("2 Versionen", "glitch", "Versionen"), scene=s_two),
    dict(lines=["Und bis heute streiten Physiker, welche davon die echte ist."], scene=s_gone),
    dict(lines=["Welche Version bist du?"], kw=("WELCHE?", "serif", "Welche"), scene=s_end, tail=2.4),
]
