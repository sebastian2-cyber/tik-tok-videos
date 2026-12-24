"""Was passiert, wenn die Sonne verschwindet? Zeitstrahl in Du-Form. Doku-Stil, Pro-Schnitt."""
import math
import bpy
from space import *

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3",  # Dean – warm, friendly, calm
             stability=0.5, similarity_boost=0.75, style=0.0)
HOOK = "WAS MACHST DU IN *8* *MINUTEN?*"
HOOK_T = 3.2
BLOOM = 0.6


def _keys(sock, keys, attr="default_value"):
    for f, v in keys:
        setattr(sock, attr, v)
        sock.keyframe_insert(attr, frame=f)


def _void(color=(0, 0, 0)):
    w = bpy.data.worlds.new("Void")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*color, 1)
    return w


def _ice(e, amount):
    """Mix the day map towards ice-white (frozen Earth)."""
    m = e.data.materials[0]
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    src = p.inputs["Base Color"].links[0].from_socket
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["Factor"].default_value = amount
    mx.inputs["B"].default_value = (0.82, 0.9, 1.0, 1)
    nt.links.new(src, mx.inputs["A"])
    nt.links.new(mx.outputs["Result"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.4
    return mx


# ---------------------------------------------------------------- scenes
def s_sunrise(n):
    C, O, R = (-0.45, 0.12), (0.0, -1.0), 1.0
    def miss(e):
        dy, dz = math.cos(e), math.sin(e)
        py, pz = O[0] - C[0], O[1] - C[1]
        tt = py * dy + pz * dz
        return math.hypot(py - tt * dy, pz - tt * dz) - R
    lo, hi = -1.2, 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if miss(mid) < 0 else (lo, mid)
    e = hi
    es = e + math.radians(3.5)
    stars(0.25, rot_z=10)
    s = sun_light((0, math.cos(es), math.sin(es)), 7)
    earth((0, 0, -1.0), 1.0, s, night=1.0, spin=(300, 304), f1=n, tilt=0, atmo_strength=8)
    sun_disc((0, C[0] + 120 * math.cos(es), C[1] + 120 * math.sin(es)), 2.2, 120)
    et0, et1 = e + math.radians(6), e + math.radians(8)
    camera((0, C[0], C[1]), (0, C[0] + 5 * math.cos(et0), C[1] + 5 * math.sin(et0)), lens=28,
           target2=(0, C[0] + 5 * math.cos(et1), C[1] + 5 * math.sin(et1)), f1=n)


def s_sun_small(n):
    stars(0.2, rot_z=320)
    sun_disc((6, 60, 1.5), 1.4, 90)
    s = sun_light((-0.1, 1, 0.02), 5)
    earth((-0.3, 0, 0), 0.08, s, night=0.6, spin=(0, 3), f1=n, clouds=False, atmo_strength=4)
    camera((-0.05, -0.65, 0.02), (1.2, 30, 0.4), lens=35, loc2=(-0.08, -0.6, 0.02), f1=n)


def s_earth_dark(n):
    stars(0.2, rot_z=150)
    s = sun_light((0, 1, 0.1), 0.0)
    earth((0, 0, 0), 1.0, s, night=1.0, spin=(150, 156), f1=n, atmo_strength=0.0)
    camera((0, -3.4, 0.3), (0, 0, 0), lens=40, loc2=(0, -3.0, 0.3), f1=n)


def s_moon_off(n):
    stars(0.3, rot_z=200)
    s = sun_light((-1, -0.35, 0.25), 5.5)
    planet("Moon", "2k_moon.jpg", (0, 0, 0), 1.0, spin=(0, 6), f1=n, tilt=5, rough=0.95)
    off = int(n * 0.62)
    _keys(s.data, [(1, 5.5), (off, 5.5), (off + 2, 0.0)], "energy")
    camera((0.4, -3.6, 0.3), (0, 0, 0), lens=40, loc2=(0.3, -3.2, 0.25), f1=n)


def _orbit_ring(r=10.0, strength=0.6):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.025, major_segments=256, minor_segments=8)
    t = bpy.context.object
    m = bpy.data.materials.new("Orbit")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.6, 0.75, 1.0, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    t.data.materials.append(m)
    return t


def s_orbit_leave(n, start=0.0, end=1.0):
    stars(0.35, rot_z=40)
    _orbit_ring()
    sun_light((-1, 0.2, 0.6), 0.6, color=(0.7, 0.8, 1.0))
    root, e = earth((10, 0, 0), 0.9, sun_light((0, 0.3, -1), 0.0), night=1.6, spin=(0, 20), f1=n, clouds=False, atmo_strength=0)
    root.location = (10, 14 * start, 0)
    root.keyframe_insert("location", frame=1)
    root.location = (10 + 1.5 * end, 14 * end, 0)
    root.keyframe_insert("location", frame=n)
    linear(root)
    cy = 7 * (start + end)
    camera((4, cy - 11, 9), (9.5, cy, 0), lens=32, loc2=(4.5, cy - 9.5, 8), target2=(10, cy + 1, 0), f1=n)


def s_earth_fly(n):
    stars(0.5, rot_z=100)
    sun_light((-1, -0.2, 0.5), 0.5, color=(0.7, 0.8, 1.0))
    root, e = earth((-6, 0, 0), 1.0, sun_light((0, 1, 0), 0.0), night=1.0, spin=(90, 110), f1=n, atmo_strength=0)
    root.keyframe_insert("location", frame=1)
    root.location = (6, 0, 0)
    root.keyframe_insert("location", frame=n)
    linear(root)
    bpy.context.scene.render.use_motion_blur = True
    camera((0, -6.0, 0.4), (0, 0, 0), lens=35, f1=n)


def s_dark_cold(n):
    stars(0.25, rot_z=140)
    sun_light((-1, 0.9, 0.1), 0.35, color=(0.6, 0.7, 1.0))
    root, e = earth((0, 0, 0), 1.0, sun_light((-0.2, 1, -0.2), 0.0), night=1.0, spin=(130, 136), f1=n, atmo_strength=0)
    camera((0.35, -2.7, 0.5), (-0.2, 0, 0.35), lens=34, loc2=(0.3, -2.5, 0.48), f1=n)


def s_lights_out(n):
    stars(0.25, rot_z=140)
    sun_light((-1, 0.9, 0.1), 0.35, color=(0.6, 0.7, 1.0))
    root, e = earth((0, 0, 0), 1.0, sun_light((-0.2, 1, -0.2), 0.0), night=1.0, spin=(20, 26), f1=n, atmo_strength=0)
    k = [(1, 1.0), (int(n * 0.3), 1.0), (int(n * 0.4), 0.5), (int(n * 0.45), 0.85), (int(n * 0.6), 0.2),
         (int(n * 0.85), 0.0), (n, 0.0)]
    night_lights(e, k)
    camera((0.35, -2.7, 0.5), (-0.2, 0, 0.35), lens=34, loc2=(0.3, -2.5, 0.48), f1=n)


def s_frost(n, amount=0.4, a1=None):
    stars(0.25, rot_z=260)
    s = sun_light((-1, -0.6, 0.4), 1.6, color=(0.65, 0.78, 1.0))
    root, e = earth((0, 0, 0), 1.0, s, night=0.12, spin=(250, 262), f1=n, atmo=(0.5, 0.7, 1.0), atmo_strength=1.0)
    mx = _ice(e, amount)
    if a1 is not None:
        _keys(mx.inputs["Factor"], [(1, amount), (n, a1)])
    camera((0.4, -3.2, 0.6), (0, 0, 0.1), lens=40, loc2=(0.3, -2.9, 0.5), f1=n)


def _rock_mat():
    m = bpy.data.materials.new("Rock")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.05, 0.045, 0.04, 1)
    p.inputs["Roughness"].default_value = 0.9
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 6
    nz.inputs["Detail"].default_value = 10
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.8
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    # faint bioluminescent bacterial mats
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 14
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.08
    mr.inputs["To Min"].default_value = 0.6
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(v.outputs["Distance"], mr.inputs["Value"])
    p.inputs["Emission Color"].default_value = (0.2, 0.9, 0.8, 1)
    nt.links.new(mr.outputs["Result"], p.inputs["Emission Strength"])
    return m


def s_vent(n, close=False):
    _void((0.0, 0.004, 0.01))
    rock = _rock_mat()
    bpy.ops.mesh.primitive_plane_add(size=60)
    fl = bpy.context.object
    sub = fl.modifiers.new("s", "SUBSURF")
    sub.subdivision_type, sub.levels, sub.render_levels = "SIMPLE", 6, 6
    tex = bpy.data.textures.new("n", "CLOUDS")
    tex.noise_scale = 3.0
    dp = fl.modifiers.new("d", "DISPLACE")
    dp.texture, dp.strength = tex, 1.2
    fl.data.materials.append(rock)
    import random as _r
    rnd = _r.Random(3)
    tex2 = bpy.data.textures.new("n2", "CLOUDS")
    tex2.noise_scale = 0.45
    smoke = bpy.data.materials.new("Smoke")
    smoke.use_nodes = True
    nt = smoke.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    df.inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.6
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3
    nz.inputs["Detail"].default_value = 8
    mm = nt.nodes.new("ShaderNodeMath")
    mm.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], mm.inputs[0])
    nt.links.new(nz.outputs["Fac"], mm.inputs[1])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(mm.outputs[0], inv.inputs[1])
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(inv.outputs[0], mx.inputs["Fac"])
    nt.links.new(df.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    for (x, y, h, r) in [(0, 6, 5.0, 1.1), (-3.2, 9, 3.4, 0.8), (3.0, 11, 4.2, 0.9)]:
        z = 0
        k = 0
        while z < h:
            rr = r * (1 - 0.55 * z / h) * rnd.uniform(0.8, 1.15)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=rr,
                                                  location=(x + rnd.uniform(-0.15, 0.15), y + rnd.uniform(-0.15, 0.15), z))
            c = bpy.context.object
            c.scale = (1, 1, 0.85)
            d2 = c.modifiers.new("d", "DISPLACE")
            d2.texture, d2.strength = tex2, 0.45 * rr
            c.data.materials.append(rock)
            z += rr * 1.1
            k += 1
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.18, location=(x, y, z - 0.1))
        g = bpy.context.object
        gm = bpy.data.materials.new("Hot")
        gm.use_nodes = True
        nt2 = gm.node_tree
        nt2.nodes.remove(nt2.nodes["Principled BSDF"])
        em = nt2.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 0.3, 0.04, 1)
        em.inputs["Strength"].default_value = 6
        nt2.links.new(em.outputs[0], nt2.nodes["Material Output"].inputs[0])
        g.data.materials.append(gm)
        disk_light((x, y, z + 0.3), 150 * r, (1.0, 0.4, 0.1))
        # black smoke plume, widening upward
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r * 0.25, radius2=r * 1.6, depth=7, location=(x, y, z + 3.4))
        pl = bpy.context.object
        sp = pl.modifiers.new("s", "SUBSURF")
        sp.levels = sp.render_levels = 2
        dp3 = pl.modifiers.new("d", "DISPLACE")
        dp3.texture, dp3.strength = tex, 0.6
        pl.data.materials.append(smoke)
        pl.hide_render = True
    # marine snow drifting down
    star_field(500, 12, (0, 22), seed=4, size=0.012)
    m = bpy.data.materials["StarPt"]
    em = [x for x in m.node_tree.nodes if x.type == "EMISSION"][0]
    em.inputs["Color"].default_value = (0.6, 0.85, 1.0, 1)
    em.inputs["Strength"].default_value = 4
    if close:
        camera((1.2, 1.5, 3.2), (0, 6, 4.2), lens=40, loc2=(0.8, 2.6, 3.6), f1=n)
    else:
        camera((2.5, -6.5, 2.2), (0, 7, 2.4), lens=30, loc2=(2.0, -4.8, 2.3), f1=n)


PHOTO = lambda path, z0=1.0, z1=1.12, pan=(0, 0, 0.02, -0.01): dict(photo=path, zoom=(z0, z1), pan=pan)

SHOTS = [
    dict(lines=["Wenn die Sonne jetzt verschwinden würde,", "würdest du es acht Minuten lang nicht merken."],
         kw=("8 MINUTEN", "serif", "acht"), photo=PHOTO("nasa/iss040e080833.jpg", 1.0, 1.16, (0.0, 0.0, 0.0, 0.03))),
    dict(lines=["So lange braucht ihr Licht bis zu uns."], kw=("8:20", "hud", "Licht"), scene=s_sun_small),
    dict(lines=["Du würdest einfach weitermachen.", "Lachen. Scrollen. Schlafen."], kw=("Scrollen", "glitch", "Scrollen"),
         photo=PHOTO("nasa/iss070e062746.jpg", 1.0, 1.15, (0.0, 0.0, 0.03, 0.02))),
    dict(lines=["Und dann, ohne Warnung:"], photo=PHOTO("nasa/iss059e027932.jpg", 1.0, 1.06, (-0.02, 0.0, -0.04, 0.0))),
    dict(lines=["Schwarz."], kw=("SCHWARZ.", "serif", "Schwarz"), blackout=True, scene=s_earth_dark),
    dict(lines=["Ein paar Sekunden später wird auch der Mond dunkel."], kw=("Mond", "knock", "Mond"), scene=s_moon_off),
    dict(lines=["Im selben Moment verschwindet auch ihre Schwerkraft."], kw=("Schwerkraft", "glitch", "Schwerkraft"),
         scene=lambda n: s_orbit_leave(n, 0.0, 0.35)),
    dict(lines=["Die Erde fliegt aus ihrer Bahn.", "Geradeaus ins All."], kw=("geradeaus", "glitch", "Geradeaus"),
         scene=lambda n: s_orbit_leave(n, 0.35, 1.0)),
    dict(lines=["Mit dreißig Kilometern pro Sekunde."], kw=("30 km/s", "hud", "Kilometern"), scene=s_earth_fly),
    dict(lines=["Am Anfang ist es nur dunkel.", "Und kalt."], scene=s_dark_cold),
    dict(lines=["Nach einer Woche: im Schnitt minus achtzehn Grad."], kw=("−18 °C", "hud", "achtzehn"),
         scene=lambda n: s_frost(n, 0.15, 0.4)),
    dict(lines=["Pflanzen bekommen kein Licht mehr.", "Sie sterben. Und mit ihnen die Tiere."],
         kw=("sterben", "knock", "sterben"), scene=s_lights_out),
    dict(lines=["Nach einem Jahr: minus dreiundsiebzig Grad."], kw=("−73 °C", "hud", "dreiundsiebzig"),
         scene=lambda n: s_frost(n, 0.55, 0.85)),
    dict(lines=["Die Ozeane frieren zu.", "Aber nur oben."], kw=("nur oben", "glitch", "oben"),
         photo=PHOTO("nasa/iss071e046021.jpg", 1.0, 1.18, (0.0, 0.0, -0.03, 0.02))),
    dict(lines=["Unter dem Eis bleibt das Wasser flüssig.", "Für Millionen von Jahren."],
         photo=PHOTO("nasa/iss030e162344.jpg", 1.05, 1.2, (0.0, 0.0, 0.04, 0.0))),
    dict(lines=["Und ganz unten, an heißen Quellen am Meeresgrund,", "lebt etwas weiter."],
         kw=("lebt", "knock", "lebt"), scene=s_vent),
    dict(lines=["Bakterien. Ohne Sonne. Ohne uns."], scene=lambda n: s_vent(n, True)),
    dict(lines=["Und wir? Ein paar Menschen könnten es schaffen.", "Mit Erdwärme. Zum Beispiel auf Island."],
         kw=("Island", "knock", "Island"), photo=PHOTO("nasa/iss068e021122.jpg", 1.0, 1.15, (0.0, 0.0, 0.03, -0.02))),
    dict(lines=["Aber das Krasseste ist:"], photo=PHOTO("nasa/iss061e123824.jpg", 1.0, 1.1, (0.0, 0.0, 0.02, 0.0))),
    dict(lines=["Wenn es genau jetzt passiert wäre, wüsstest du es nicht."], kw=("JETZT", "serif", "jetzt"),
         photo=PHOTO("nasa/iss040e080833.jpg", 1.08, 1.22, (0.0, 0.0, 0.03, 0.02))),
    dict(lines=["Dir blieben noch acht Minuten."], kw=("8:00", "hud", "acht"), scene=s_sunrise),
    dict(lines=["Was machst du damit?"], kw=("WAS MACHST DU?", "serif", "machst"), scene=s_sun_small, tail=2.4),
]
