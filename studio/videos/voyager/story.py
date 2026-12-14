"""Voyager 1 – die Karte zu uns. Doku-Stil (aktuell: 1 Lichttag am 18.11.2026, wochenlang stumm)."""
import math
import bpy
from space import *

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3",  # Dean – warm, friendly, calm
             stability=0.5, similarity_boost=0.75, style=0.0)

PULSAR = (-0.36, -0.36)          # where the pulsar map sits on the cover (object coords)
RECORD = (0.0, 0.87, -0.32)


def _far_sun(direction=(1, -0.6, 0.35), size=0.5, strength=400):
    d = Vector(direction).normalized() * 400
    sun_disc(tuple(d), size, strength)


# ---------------------------------------------------------------- golden record
def s_cover_hook(n):
    stars(0.05)
    golden_record((0, 0, 0), (0, 0, 0), 1.0, cover=True)
    area_light((1.6, 0.8, 0.9), (PULSAR[0], PULSAR[1], 0), 1.2, 170)
    area_light((-2.0, -2.5, 0.6), (PULSAR[0], PULSAR[1], 0), 3.0, 40, (0.6, 0.7, 1.0))
    camera((PULSAR[0] + 0.05, PULSAR[1] - 0.75, 0.55), (PULSAR[0] + 0.05, PULSAR[1], 0), lens=40,
           loc2=(PULSAR[0] - 0.12, PULSAR[1] - 0.55, 0.4), target2=(PULSAR[0] - 0.05, PULSAR[1] + 0.02, 0), f1=n)


def s_record_spin(n):
    stars(0.05)
    golden_record((0, 0, 0), (0, 0, 0), 1.0, cover=False, spin=(0, -40), f1=n)
    area_light((0.6, 2.2, 0.5), (0, 0, 0), 0.5, 5)
    area_light((1.8, -1.2, 0.35), (0, 0, 0), 0.15, 6, (1.0, 0.85, 0.6))
    area_light((-2.2, -0.3, 0.25), (0, 0, 0), 0.4, 8, (1.0, 0.8, 0.6))
    camera((0.9, -1.9, 0.45), (0.15, 0.1, 0), lens=50, loc2=(0.4, -1.75, 0.35), target2=(-0.05, 0.1, 0), f1=n)


def s_cover_map(n):
    stars(0.05)
    golden_record((0, 0, 0), (0, 0, 0), 1.0, cover=True)
    area_light((-1.2, 0.9, 0.7), (PULSAR[0], PULSAR[1], 0), 1.0, 240)
    px, py = PULSAR
    camera((px - 0.25, py - 0.12, 0.5), (px - 0.2, py, 0), lens=50, loc2=(px + 0.3, py - 0.12, 0.42),
           target2=(px + 0.28, py, 0), f1=n)


# ---------------------------------------------------------------- Voyager
def _voyager_light(strength=4.0):
    s = sun_light((1, -0.6, 0.35), strength, color=(1.0, 0.95, 0.88))
    _far_sun()
    return s


def s_voyager_hero(n):
    stars(0.45, rot_z=200)
    _voyager_light()
    voyager((0, 0, 0), (0, 0, 0))
    camera((6.5, -9.0, 2.4), (0.2, 0, -0.2), lens=35, loc2=(5.2, -7.6, 1.9), f1=n)


def s_voyager_side(n):
    stars(0.4, rot_z=80)
    _voyager_light()
    voyager((0, 0, 0), (0, 0, 25))
    camera((-7.5, -6.0, 1.0), (0.3, 0, -0.1), lens=40, loc2=(-5.5, -8.0, 1.6), f1=n)


def s_voyager_dark(n):
    stars(0.3, rot_z=140)
    sun_light((-0.3, 1, 0.2), 4.5, color=(0.75, 0.85, 1.0))
    voyager((0, 0, 0), (0, 0, -30))
    camera((1.5, -8.5, -1.8), (0, 0, 0), lens=45, loc2=(1.2, -7.4, -1.5), f1=n)


def s_voyager_record(n):
    stars(0.3, rot_z=10)
    _voyager_light(5)
    voyager((0, 0, 0), (0, 0, 0))
    rx, ry, rz = RECORD
    area_light((rx + 0.9, ry + 1.2, rz + 0.6), RECORD, 0.6, 60)
    camera((rx - 1.6, ry + 4.2, rz + 1.0), RECORD, lens=40, loc2=(rx - 0.35, ry + 1.25, rz + 0.15), f1=n)


def s_voyager_away(n):
    stars(0.5, rot_z=250)
    _voyager_light()
    v = voyager((0, 0, 0), (0, 0, 60))
    v.keyframe_insert("location", frame=1)
    v.location = (3, 60, 3)
    v.keyframe_insert("location", frame=n)
    linear(v)
    camera((0, -10, 0.5), (0, 5, 0.3), lens=40, target2=(0.5, 20, 1.0), f1=n)


def s_voyager_last(n):
    stars(0.55, rot_z=300)
    s = sun_light((-1, -0.3, 0.3), 3)
    sun_disc((-300, 60, 90), 0.9, 500)
    voyager((0, 0, 0), (0, 0, 120))
    camera((3, -30, 1.0), (0, 0, 0), lens=55, loc2=(3, -42, 1.4), f1=n)


# ---------------------------------------------------------------- space / earth
def s_flythrough(n):
    stars(1.2, rot_z=260)
    star_field(2200, 45, (2, 240), seed=3, size=0.06)
    bpy.context.scene.render.use_motion_blur = True
    bpy.context.scene.render.motion_blur_shutter = 1.6
    camera((0, 0, 0), (0, 50, 0), lens=22, loc2=(0, 120, 0), target2=(0, 170, 0), f1=n)


def s_milky(n):
    stars(2.2, rot_z=260)
    camera((0, 0, 0), (-2.0, 10, 0.4), lens=26, target2=(1.5, 10, 0.9), f1=n)


def s_sun_small(n):
    stars(0.2, rot_z=320)
    sun_disc((6, 60, 1.5), 0.9, 70)
    s = sun_light((-0.1, 1, 0.02), 5)
    earth((-0.3, 0, 0), 0.08, s, night=0.6, spin=(0, 3), f1=n, clouds=False, atmo_strength=4)
    camera((-0.05, -0.65, 0.02), (1.2, 30, 0.4), lens=35, loc2=(-0.08, -0.6, 0.02), f1=n)


def s_earth_spin_dark(n):
    stars(0.25, rot_z=300)
    s = sun_light((-1, 0.95, -0.1), 5)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(100, 112), f1=n, tilt=10)
    camera((-0.9, -2.6, -0.35), (0, 0, 0.15), lens=38, loc2=(-0.75, -2.4, -0.3), f1=n)


def s_earth_red(n):
    stars(0.25, rot_z=100, tint=(1, 0.6, 0.55))
    s = sun_light((-1, 0.6, 0.2), 5, color=(1.0, 0.55, 0.42))
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(330, 338), f1=n, atmo=(0.9, 0.35, 0.25), atmo_strength=3)
    camera((0.3, -2.9, 0.5), (-0.3, 0, 0.3), lens=34, loc2=(0.2, -2.6, 0.45), f1=n)


def s_lights_out(n):
    stars(0.25, rot_z=140)
    s = sun_light((-1, 0.9, 0.1), 3)
    root, e = earth((0, 0, 0), 1.0, s, night=1.0, spin=(20, 26), f1=n)
    k = [(1, 1.0), (int(n * 0.3), 1.0), (int(n * 0.4), 0.5), (int(n * 0.45), 0.85), (int(n * 0.6), 0.2),
         (int(n * 0.85), 0.0), (n, 0.0)]
    night_lights(e, k)
    camera((0.35, -2.7, 0.5), (-0.2, 0, 0.35), lens=34, loc2=(0.3, -2.5, 0.48), f1=n)


def s_earth_alone(n):
    stars(0.4, rot_z=30)
    s = sun_light((-1, 0.6, 0.2), 5)
    earth((0, 0, 0), 1.0, s, night=0.9, spin=(170, 172), f1=n)
    camera((0, -6, 0.4), (0, 0, 0), lens=40, loc2=(0, -16, 0.6), f1=n)


PHOTO = lambda path, z0=1.0, z1=1.12, pan=(0, 0, 0.02, -0.01): dict(photo=path, zoom=(z0, z1), pan=pan)

SHOTS = [
    dict(lines=[("1977 hat die NASA Aliens eine Karte geschickt,",
                 "Neunzehnhundertsiebenundsiebzig hat die NASA Aliens eine Karte geschickt,"),
                "die verrät, wo wir wohnen."],
         kw=("Karte", "glitch", "Karte"), scene=s_cover_hook),
    dict(lines=["Und sie fliegt immer noch."], scene=s_voyager_hero),
    dict(lines=["Sie hängt an Voyager 1,", "dem am weitesten entfernten Objekt der Menschheit."],
         kw=("VOYAGER 1", "hud", "Voyager"), scene=s_voyager_side),
    dict(lines=["Im November hat sie eine Grenze geknackt,", "die noch nie etwas von uns erreicht hat:"],
         kw=("Grenze", "glitch", "Grenze"), scene=s_flythrough),
    dict(lines=["Einen Lichttag."], kw=("EIN LICHTTAG", "serif", "Lichttag"),
         photo=PHOTO("nasa/PIA23645.jpg", 1.0, 1.15, (0.0, 0.0, 0.0, -0.03))),
    dict(lines=[("Selbst Licht braucht jetzt 24 Stunden bis zu ihr.", "Selbst Licht braucht jetzt vierundzwanzig Stunden bis zu ihr.")],
         kw=("24 Std.", "hud", "Licht"), photo=PHOTO("nasa/PIA25136.jpg", 1.0, 1.12, (0.0, 0.0, 0.03, 0.0))),
    dict(lines=["Und genau in diesen Tagen ist sie verstummt."], kw=("verstummt", "knock", "verstummt"),
         photo=PHOTO("nasa/PIA26147.jpg", 1.05, 1.2, (0.0, 0.0, -0.03, 0.02))),
    dict(lines=["Fast vier Wochen lang kamen keine Daten mehr."], kw=("keine Daten", "glitch", "Daten"),
         scene=s_voyager_dark),
    dict(lines=[("Dann hat die NASA sie aus 26 Milliarden Kilometern wieder wachgerüttelt.",
                 "Dann hat die NASA sie aus fast sechsundzwanzig Milliarden Kilometern wieder wachgerüttelt.")],
         kw=("26 Mrd. km", "hud", "Milliarden"), scene=s_milky),
    dict(lines=["Aber das eigentlich Krasse ist, was sie bei sich trägt."], scene=s_voyager_record),
    dict(lines=["Eine goldene Schallplatte."], kw=("DIE GOLDENE PLATTE", "serif", "goldene"), scene=s_record_spin),
    dict(lines=[("Grüße in 55 Sprachen. Musik. Bilder von uns Menschen.",
                 "Grüße in fünfundfünfzig Sprachen. Musik. Bilder von uns Menschen.")],
         kw=("55 Sprachen", "glitch", "Sprachen"), photo=PHOTO("nasa/PIA21741.jpg", 1.0, 1.15, (0.0, 0.0, 0.0, 0.04))),
    dict(lines=[("Und auf dem Cover: eine Karte aus 14 Pulsaren.", "Und auf dem Cover: eine Karte aus vierzehn Pulsaren.")],
         kw=("14 Pulsare", "hud", "Pulsaren"), scene=s_cover_map),
    dict(lines=["Wer sie findet, kann damit unsere Sonne aufspüren."], kw=("Sonne", "knock", "Sonne"),
         scene=s_sun_small),
    dict(lines=["Stephen Hawking hat genau davor gewarnt."], kw=("Hawking", "glitch", "Hawking"),
         scene=s_earth_spin_dark),
    dict(lines=["Wenn Aliens uns besuchen, endet das vielleicht wie bei Kolumbus.",
                "Nur sind diesmal wir die Ureinwohner."],
         kw=("Kolumbus", "knock", "Kolumbus"), scene=s_earth_red),
    dict(lines=["Bald geht Voyager der Strom aus.", "Aber die Platte soll eine Milliarde Jahre halten."],
         kw=("1 Mrd. Jahre", "hud", "Milliarde"), scene=s_voyager_away),
    dict(lines=["Länger, als es uns vielleicht gibt."], scene=s_lights_out),
    dict(lines=["Die Frage ist also nicht, ob sie jemand findet.", "Sondern wer."],
         kw=("WER.", "serif", "wer"), scene=s_voyager_last),
    dict(lines=["Mutig… oder der größte Fehler der Menschheit?"], kw=("FEHLER?", "serif", "Fehler"),
         scene=s_earth_alone, tail=2.4),
]
