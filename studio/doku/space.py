"""Cinematic space scenes for the documentary-style videos (runs inside bpy)."""
import bpy, math, os, random
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "assets", "tex")
FPS = 25
W, H = 960, 540


def reset(quality="final"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = 6 if quality == "final" else 3
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.04
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 2
    cy.diffuse_bounces = 1
    cy.glossy_bounces = 1
    cy.transparent_max_bounces = 2
    cy.denoising_prefilter = "FAST"
    cy.denoising_input_passes = "RGB"
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93
    return sc


def _img(name):
    return bpy.data.images.load(os.path.join(TEX, name), check_existing=True)


def stars(strength=0.35, rot_z=0.0, tint=(1, 1, 1)):
    """Milky Way panorama as background (not lighting the planets much)."""
    w = bpy.data.worlds.new("Stars")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_z))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = _img("8k_stars_milky_way.jpg")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = (*tint, 1)
    # light path: camera sees stars, objects get (almost) no light from them
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY"
    mx.inputs[1].default_value = strength
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(mx.outputs[0], bg.inputs["Strength"])
    return w


def sun_light(direction=(-1, 0.3, 0.1), strength=5.0, color=(1.0, 0.96, 0.9)):
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy, d.color, d.angle = strength, color, math.radians(0.6)
    o = bpy.data.objects.new("Sun", d)
    bpy.context.collection.objects.link(o)
    v = Vector(direction).normalized()
    # light points along its -Z: from sun towards scene = -direction
    o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    o["dir"] = tuple(v)
    return o


def sun_disc(loc, radius=1.0, strength=60, color=(1.0, 0.9, 0.75)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=loc)
    o = bpy.context.object
    m = bpy.data.materials.new("SunDisc")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    o.data.materials.append(m)
    _camera_only(o)
    return o


def _front_only(nt, node):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], inv.inputs[1])
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    nt.links.new(node.outputs[0], m.inputs[0])
    nt.links.new(inv.outputs[0], m.inputs[1])
    return m


def _camera_only(o):
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        if hasattr(o, attr):
            setattr(o, attr, False)


def _sphere(name, r, loc, seg=192):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.shade_smooth()
    return o


def _light_factor(nt, sun_dir, sharp=6.0, offset=0.0):
    """Returns node output ~1 on the day side, 0 on the night side (world space)."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = sun_dir
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    m = nt.nodes.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value = -1 / sharp + offset
    m.inputs["From Max"].default_value = 1 / sharp + offset
    nt.links.new(dot.outputs["Value"], m.inputs["Value"])
    return m.outputs["Result"]


def earth(loc=(0, 0, 0), r=1.0, sun=None, night=1.0, spin=(0, 0), f1=100, tilt=23.4, rot0=0, clouds=True,
          atmo=(0.25, 0.5, 1.0), atmo_strength=3.0):
    """Earth with day map, city lights on the night side, clouds and a glowing atmosphere rim.
    spin=(deg_start, deg_end) rotation over the shot."""
    sdir = Vector(sun["dir"]) if sun else Vector((-1, 0, 0))
    root = bpy.data.objects.new("EarthRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = (math.radians(tilt), 0, 0)
    e = _sphere("Earth", r, (0, 0, 0))
    e.parent = root
    m = bpy.data.materials.new("Earth")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    day = nt.nodes.new("ShaderNodeTexImage")
    day.image = _img("8k_earth_daymap.jpg")
    nt.links.new(day.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.75
    p.inputs["Specular IOR Level"].default_value = 0.3
    nightt = nt.nodes.new("ShaderNodeTexImage")
    nightt.image = _img("8k_earth_nightmap.jpg")
    lf = _light_factor(nt, sdir, 5.0)
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lf, inv.inputs[1])
    mulc = nt.nodes.new("ShaderNodeMix")
    mulc.data_type = "RGBA"
    mulc.blend_type = "MULTIPLY"
    mulc.inputs["Factor"].default_value = 1.0
    mulc.inputs["B"].default_value = (1.0, 0.72, 0.38, 1)
    gam = nt.nodes.new("ShaderNodeGamma")
    gam.inputs["Gamma"].default_value = 2.4
    nt.links.new(nightt.outputs["Color"], gam.inputs["Color"])
    nt.links.new(gam.outputs["Color"], mulc.inputs["A"])
    nt.links.new(mulc.outputs["Result"], p.inputs["Emission Color"])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.name = "NightStrength"
    st.inputs[1].default_value = night * 14.0
    nt.links.new(inv.outputs[0], st.inputs[0])
    nt.links.new(st.outputs[0], p.inputs["Emission Strength"])
    e.data.materials.append(m)
    e["night_node"] = "NightStrength"
    if clouds:
        c = _sphere("Clouds", r * 1.006, (0, 0, 0), 128)
        c.parent = root
        cm = bpy.data.materials.new("Clouds")
        cm.use_nodes = True
        cm.blend_method = "BLEND" if hasattr(cm, "blend_method") else None
        nt2 = cm.node_tree
        p2 = nt2.nodes["Principled BSDF"]
        ct = nt2.nodes.new("ShaderNodeTexImage")
        ct.image = _img("8k_earth_clouds.jpg")
        p2.inputs["Base Color"].default_value = (1, 1, 1, 1)
        p2.inputs["Roughness"].default_value = 1.0
        nt2.links.new(ct.outputs["Color"], p2.inputs["Alpha"])
        c.data.materials.append(cm)
        c.visible_shadow = False
    # atmosphere: fresnel rim, only on the lit side (plus a thin twilight band)
    a = _sphere("Atmo", r * 1.025, (0, 0, 0), 96)
    a.parent = root
    am = bpy.data.materials.new("Atmo")
    am.use_nodes = True
    nt3 = am.node_tree
    nt3.nodes.remove(nt3.nodes["Principled BSDF"])
    out = nt3.nodes["Material Output"]
    lw = nt3.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    pw = nt3.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    nt3.links.new(lw.outputs["Facing"], pw.inputs[0])
    lf3 = _light_factor(nt3, sdir, 2.5, offset=-0.1)
    mul = nt3.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt3.links.new(pw.outputs[0], mul.inputs[0])
    nt3.links.new(lf3, mul.inputs[1])
    mul = _front_only(nt3, mul)
    em = nt3.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*atmo, 1)
    sm = nt3.nodes.new("ShaderNodeMath")
    sm.operation = "MULTIPLY"
    sm.inputs[1].default_value = atmo_strength
    nt3.links.new(mul.outputs[0], sm.inputs[0])
    nt3.links.new(sm.outputs[0], em.inputs["Strength"])
    tr = nt3.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt3.nodes.new("ShaderNodeAddShader")
    nt3.links.new(em.outputs[0], ad.inputs[0])
    nt3.links.new(tr.outputs[0], ad.inputs[1])
    nt3.links.new(ad.outputs[0], out.inputs[0])
    a.data.materials.append(am)
    _camera_only(a)
    # spin around own axis
    e.rotation_euler[2] = math.radians(rot0 + spin[0])
    e.keyframe_insert("rotation_euler", frame=1)
    e.rotation_euler[2] = math.radians(rot0 + spin[1])
    e.keyframe_insert("rotation_euler", frame=f1)
    linear(e)
    if clouds:
        c.rotation_euler[2] = math.radians(rot0 + spin[0] * 1.15)
        c.keyframe_insert("rotation_euler", frame=1)
        c.rotation_euler[2] = math.radians(rot0 + spin[1] * 1.15)
        c.keyframe_insert("rotation_euler", frame=f1)
        linear(c)
    return root, e


def night_lights(earth_obj, keys):
    """Animate city lights: keys = [(frame, strength0..1), ...]"""
    node = earth_obj.data.materials[0].node_tree.nodes["NightStrength"]
    sock = node.inputs[1]
    for f, v in keys:
        sock.default_value = v * 14.0
        sock.keyframe_insert("default_value", frame=f)


def planet(name, tex, loc=(0, 0, 0), r=1.0, spin=(0, 20), f1=100, tilt=10, rot0=0, sun=None, atmo=None,
           atmo_strength=1.5, rough=0.9, emit=0.0):
    root = bpy.data.objects.new(name + "Root", None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = (math.radians(tilt), 0, 0)
    o = _sphere(name, r, (0, 0, 0))
    o.parent = root
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = _img(tex)
    nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Specular IOR Level"].default_value = 0.2
    if emit:
        nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emit
    o.data.materials.append(m)
    o.rotation_euler[2] = math.radians(rot0 + spin[0])
    o.keyframe_insert("rotation_euler", frame=1)
    o.rotation_euler[2] = math.radians(rot0 + spin[1])
    o.keyframe_insert("rotation_euler", frame=f1)
    linear(o)
    if atmo and sun:
        a = _sphere(name + "Atmo", r * 1.02, (0, 0, 0), 96)
        a.parent = root
        am = bpy.data.materials.new(name + "Atmo")
        am.use_nodes = True
        nt3 = am.node_tree
        nt3.nodes.remove(nt3.nodes["Principled BSDF"])
        lw = nt3.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.3
        pw = nt3.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        pw.inputs[1].default_value = 2.5
        nt3.links.new(lw.outputs["Facing"], pw.inputs[0])
        lf3 = _light_factor(nt3, Vector(sun["dir"]), 2.5, offset=-0.1)
        mul = nt3.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt3.links.new(pw.outputs[0], mul.inputs[0])
        nt3.links.new(lf3, mul.inputs[1])
        mul = _front_only(nt3, mul)
        sm = nt3.nodes.new("ShaderNodeMath")
        sm.operation = "MULTIPLY"
        sm.inputs[1].default_value = atmo_strength
        nt3.links.new(mul.outputs[0], sm.inputs[0])
        em = nt3.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*atmo, 1)
        nt3.links.new(sm.outputs[0], em.inputs["Strength"])
        tr = nt3.nodes.new("ShaderNodeBsdfTransparent")
        ad = nt3.nodes.new("ShaderNodeAddShader")
        nt3.links.new(em.outputs[0], ad.inputs[0])
        nt3.links.new(tr.outputs[0], ad.inputs[1])
        nt3.links.new(ad.outputs[0], nt3.nodes["Material Output"].inputs[0])
        a.data.materials.append(am)
        _camera_only(a)
    return root, o


def ring(loc=(0, 0, 0), r=2.0, thickness=0.06, color=(1.0, 0.55, 0.2), strength=12, tilt=(78, 0, 15)):
    """Glowing accretion-like ring around a black core ('the filter')."""
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=thickness, major_segments=192, minor_segments=16,
                                     location=loc, rotation=[math.radians(a) for a in tilt])
    t = bpy.context.object
    t.scale = (1, 1, 0.15)
    m = bpy.data.materials.new("Ring")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    # streaky structure: noise stretched along the ring
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6, 6, 40)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8
    cr = nt.nodes.new("ShaderNodeMapRange")
    cr.inputs["From Min"].default_value = 0.35
    cr.inputs["From Max"].default_value = 0.7
    cr.inputs["To Min"].default_value = 0.15
    cr.inputs["To Max"].default_value = 1.6
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], cr.inputs["Value"])
    nt.links.new(cr.outputs["Result"], mul.inputs[0])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    t.data.materials.append(m)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r * 0.55, location=loc)
    core = bpy.context.object
    cm = bpy.data.materials.new("Core")
    cm.use_nodes = True
    nt2 = cm.node_tree
    nt2.nodes.remove(nt2.nodes["Principled BSDF"])
    em2 = nt2.nodes.new("ShaderNodeEmission")
    em2.inputs["Color"].default_value = (0, 0, 0, 1)
    nt2.links.new(em2.outputs[0], nt2.nodes["Material Output"].inputs[0])
    core.data.materials.append(cm)
    return t, core


def star_field(n=1500, spread=60, depth=(5, 200), seed=1, size=0.04):
    """3D point stars for fly-through shots."""
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size)
    proto = bpy.context.object
    m = bpy.data.materials.new("StarPt")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 25
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    proto.data.materials.append(m)
    proto.hide_render = True
    coll = bpy.context.collection
    for i in range(n):
        o = bpy.data.objects.new(f"st{i}", proto.data)
        coll.objects.link(o)
        o.location = (rnd.uniform(-spread, spread), rnd.uniform(*depth), rnd.uniform(-spread, spread) * 0.6)
        s = rnd.uniform(0.4, 1.6)
        o.scale = (s, s, s)


def linear(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    curves = list(getattr(act, "fcurves", []) or [])
    if not curves:
        for layer in getattr(act, "layers", []):
            for strip in layer.strips:
                for cb in strip.channelbags:
                    curves.extend(cb.fcurves)
    for fc in curves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def camera(loc, target, lens=50, loc2=None, target2=None, f1=100, ease=False, shake=0.0, roll=0.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.01
    cd.clip_end = 5000
    c = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(c)
    t = bpy.data.objects.new("CamT", None)
    bpy.context.collection.objects.link(t)
    t.location = target
    con = c.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = t, "TRACK_NEGATIVE_Z", "UP_Y"
    bpy.context.scene.camera = c
    c.location = loc
    if loc2:
        c.keyframe_insert("location", frame=1)
        c.location = loc2
        c.keyframe_insert("location", frame=f1)
        if not ease:
            linear(c)
    if target2:
        t.keyframe_insert("location", frame=1)
        t.location = target2
        t.keyframe_insert("location", frame=f1)
        if not ease:
            linear(t)
    if shake:
        t.keyframe_insert("location", frame=1)
        for fc in (t.animation_data.action.fcurves if hasattr(t.animation_data.action, "fcurves") and len(t.animation_data.action.fcurves) else []):
            n = fc.modifiers.new("NOISE")
            n.strength, n.scale = shake, 40
    return c, t


# ------------------------------------------------------------------ Voyager + Golden Record
def _mat(name, color, metallic=0.0, rough=0.5, bump_noise=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    if bump_noise:
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 40
        nz.inputs["Detail"].default_value = 6
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_noise
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    if emit:
        p.inputs["Emission Color"].default_value = (*emit[0], 1)
        p.inputs["Emission Strength"].default_value = emit[1]
    return m


def _cyl(r, depth, loc, rot=(0, 0, 0), mat=None, verts=24, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc,
                                        rotation=[math.radians(a) for a in rot])
    o = bpy.context.object
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _rod(a, b, r, mat, parent, verts=8):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    o.parent = parent
    return o


def voyager(loc=(0, 0, 0), rot=(0, 0, 0)):
    """Procedural Voyager probe (metres). Dish faces +Z. Returns root empty."""
    root = bpy.data.objects.new("Voyager", None)
    bpy.context.collection.objects.link(root)
    white = _mat("VgWhite", (0.78, 0.78, 0.76), 0.0, 0.45)
    foil = _mat("VgFoil", (0.55, 0.42, 0.18), 1.0, 0.28, bump_noise=0.35)
    dark = _mat("VgDark", (0.05, 0.05, 0.055), 0.6, 0.4)
    alu = _mat("VgAlu", (0.6, 0.6, 0.62), 1.0, 0.35)
    gold = _mat("VgGold", (1.0, 0.72, 0.3), 1.0, 0.3, emit=((1.0, 0.68, 0.25), 0.35))
    # high-gain dish: paraboloid surface of revolution
    R, depth, rings, seg = 1.83, 0.42, 16, 64
    verts, faces = [], []
    for i in range(rings + 1):
        r = R * i / rings
        for j in range(seg):
            t = 2 * math.pi * j / seg
            verts.append((r * math.cos(t), r * math.sin(t), depth * (r / R) ** 2))
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new("Dish")
    me.from_pydata(verts, [], faces)
    dish = bpy.data.objects.new("Dish", me)
    bpy.context.collection.objects.link(dish)
    me.materials.append(white)
    sol = dish.modifiers.new("t", "SOLIDIFY")
    sol.thickness = 0.03
    dish.parent = root
    dish.location = (0, 0, 0.05)
    for p in me.polygons:
        p.use_smooth = True
    # sub-reflector on 4 struts
    sub = _cyl(0.22, 0.05, (0, 0, 1.25), mat=white, parent=root)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        _rod((1.45 * math.cos(t), 1.45 * math.sin(t), 0.33), (0.18 * math.cos(t), 0.18 * math.sin(t), 1.24), 0.012,
             alu, root)
    # decagonal bus with foil
    bus = _cyl(0.89, 0.47, (0, 0, -0.32), mat=foil, verts=10, parent=root)
    _cyl(0.5, 0.12, (0, 0, -0.62), mat=dark, verts=16, parent=root)   # propellant tank bottom
    # golden record on a bus face
    t = math.radians(90)
    rec = _cyl(0.155, 0.012, (0.87 * math.cos(t), 0.87 * math.sin(t), -0.32), rot=(0, 90, 90), mat=gold,
               verts=48, parent=root)
    _cyl(0.025, 0.014, (0.875 * math.cos(t), 0.875 * math.sin(t), -0.32), rot=(0, 90, 90), mat=dark, verts=16,
         parent=root)
    # RTG boom (-X) with 3 finned cylinders
    _rod((-0.85, 0, -0.32), (-3.2, 0, -0.55), 0.03, alu, root)
    for k in range(3):
        x = -1.9 - 0.52 * k
        c = _cyl(0.2, 0.42, (x, 0, -0.44 - 0.04 * k), rot=(0, 90, 0), mat=dark, verts=12, parent=root)
        for f in range(6):
            a = math.radians(30 + 60 * f)
            fin = _cyl(0.004, 0.4, (x, 0.27 * math.cos(a), -0.44 - 0.04 * k + 0.27 * math.sin(a)), rot=(0, 90, 0),
                       mat=dark, verts=4, parent=root)
            fin.scale = (1, 20, 1)
    # science boom (+X) with scan platform
    _rod((0.85, 0, -0.3), (2.6, 0, -0.1), 0.035, alu, root)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(2.75, 0, -0.1))
    plat = bpy.context.object
    plat.scale = (0.35, 0.3, 0.25)
    plat.data.materials.append(foil)
    plat.parent = root
    _cyl(0.07, 0.4, (2.75, -0.3, 0.05), rot=(90, 0, 0), mat=dark, parent=root)
    _cyl(0.05, 0.3, (2.9, -0.28, -0.12), rot=(90, 0, 0), mat=dark, parent=root)
    # magnetometer boom (long thin truss) and two plasma-wave whip antennas
    _rod((0.3, -0.85, -0.3), (2.0, -13.0, -0.9), 0.018, alu, root, verts=6)
    _rod((-0.3, -0.7, -0.5), (-6.0, -8.0, -2.0), 0.008, alu, root, verts=5)
    _rod((-0.4, -0.6, -0.5), (-8.5, -3.5, -2.2), 0.008, alu, root, verts=5)
    root.location = loc
    root.rotation_euler = [math.radians(a) for a in rot]
    return root


def golden_record(loc=(0, 0, 0), rot=(0, 0, 0), r=1.0, cover=False, spin=(0, 0), f1=100):
    """Gold disc. cover=False: grooved record side; cover=True: engraved cover (pulsar map etc.)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=r, depth=r * 0.02, location=loc,
                                        rotation=[math.radians(a) for a in rot])
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("Gold")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Metallic"].default_value = 1.0
    p.inputs["Base Color"].default_value = (1.0, 0.7, 0.28, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    bp = nt.nodes.new("ShaderNodeBump")
    if not cover:
        p.inputs["Roughness"].default_value = 0.22
        p.inputs["Anisotropic"].default_value = 0.85
        tg = nt.nodes.new("ShaderNodeTangent")
        tg.direction_type = "RADIAL"
        tg.axis = "Z"
        nt.links.new(tg.outputs["Tangent"], p.inputs["Tangent"])
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "RINGS"
        wv.inputs["Scale"].default_value = 38
        wv.inputs["Distortion"].default_value = 0.15
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        bp.inputs["Strength"].default_value = 0.25
        nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
        # label in the centre
        gr = nt.nodes.new("ShaderNodeVectorMath")
        gr.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], gr.inputs[0])
        lab = nt.nodes.new("ShaderNodeMath")
        lab.operation = "LESS_THAN"
        lab.inputs[1].default_value = r * 0.33
        nt.links.new(gr.outputs["Value"], lab.inputs[0])
        rmix = nt.nodes.new("ShaderNodeMix")
        rmix.inputs["A"].default_value = 0.22
        rmix.inputs["B"].default_value = 0.45
        nt.links.new(lab.outputs[0], rmix.inputs["Factor"])
        nt.links.new(rmix.outputs["Result"], p.inputs["Roughness"])
    else:
        p.inputs["Roughness"].default_value = 0.3
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = _img("golden_cover.png")
        img.image.colorspace_settings.name = "Non-Color"
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.5 / r, 0.5 / r, 1)
        mp.inputs["Location"].default_value = (0.5, 0.5, 0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
        bp.inputs["Strength"].default_value = 0.6
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(img.outputs["Color"], bp.inputs["Height"])
        col = nt.nodes.new("ShaderNodeMix")
        col.data_type = "RGBA"
        col.inputs["A"].default_value = (1.0, 0.7, 0.28, 1)
        col.inputs["B"].default_value = (0.45, 0.27, 0.08, 1)
        nt.links.new(img.outputs["Color"], col.inputs["Factor"])
        nt.links.new(col.outputs["Result"], p.inputs["Base Color"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 18
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = 0.22
        rm.inputs["To Max"].default_value = 0.42
        nt.links.new(nz.outputs["Fac"], rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], p.inputs["Roughness"])
    nt.links.new(bp.outputs["Normal"], p.inputs["Normal"])
    o.data.materials.append(m)
    if spin != (0, 0):
        o.rotation_mode = "XYZ"
        base = list(o.rotation_euler)
        o.rotation_euler = (base[0], base[1], math.radians(spin[0]))
        o.keyframe_insert("rotation_euler", frame=1)
        o.rotation_euler = (base[0], base[1], math.radians(spin[1]))
        o.keyframe_insert("rotation_euler", frame=f1)
        linear(o)
    return o


def area_light(loc, target, size=2.0, energy=200, color=(1, 0.95, 0.85)):
    d = bpy.data.lights.new("Area", "AREA")
    d.size, d.energy, d.color = size, energy, color
    o = bpy.data.objects.new("Area", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(loc) - Vector(target)).to_track_quat("Z", "Y").to_euler()
    return o


# ------------------------------------------------------------------ astronaut + better black hole
def _capsule(a, b, r, mat, parent):
    o = _rod(a, b, r, mat, parent, verts=16)
    for p in (a, b):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=p)
        s = bpy.context.object
        s.data.materials.append(mat)
        s.parent = parent
        bpy.ops.object.shade_smooth()
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    return o


def astronaut(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, glow=None, suit=(0.85, 0.85, 0.83)):
    """Simple spacesuit figure (~1.8 units tall, facing -Y). glow=(color, strength) makes it emissive."""
    root = bpy.data.objects.new("Astronaut", None)
    bpy.context.collection.objects.link(root)
    em = (glow[0], glow[1]) if glow else None
    white = _mat("Suit", suit, 0.0, 0.6, bump_noise=0.15, emit=em)
    visor = _mat("Visor", (1.0, 0.65, 0.25), 1.0, 0.08)
    pack = _mat("Pack", (0.7, 0.7, 0.68), 0.2, 0.5, emit=em)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.25))
    torso = bpy.context.object
    torso.scale = (0.46, 0.3, 0.62)
    bv = torso.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = 0.12, 4
    torso.data.materials.append(white)
    torso.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.25, 0.32))
    bp = bpy.context.object
    bp.scale = (0.42, 0.22, 0.6)
    b2 = bp.modifiers.new("b", "BEVEL")
    b2.width, b2.segments = 0.05, 3
    bp.data.materials.append(pack)
    bp.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.21, location=(0, -0.02, 0.78))
    h = bpy.context.object
    bpy.ops.object.shade_smooth()
    h.data.materials.append(white)
    h.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.17, location=(0, -0.08, 0.79))
    v = bpy.context.object
    v.scale = (1.0, 0.85, 0.8)
    bpy.ops.object.shade_smooth()
    v.data.materials.append(visor)
    v.parent = root
    # arms (slightly spread) and legs
    _capsule((0.27, 0, 0.48), (0.42, -0.08, 0.12), 0.085, white, root)
    _capsule((0.42, -0.08, 0.12), (0.5, -0.22, -0.18), 0.08, white, root)
    _capsule((-0.27, 0, 0.48), (-0.45, -0.05, 0.15), 0.085, white, root)
    _capsule((-0.45, -0.05, 0.15), (-0.55, -0.2, -0.12), 0.08, white, root)
    _capsule((0.13, 0, -0.1), (0.2, -0.05, -0.55), 0.1, white, root)
    _capsule((0.2, -0.05, -0.55), (0.22, 0.05, -0.98), 0.095, white, root)
    _capsule((-0.13, 0, -0.1), (-0.22, 0.02, -0.52), 0.1, white, root)
    _capsule((-0.22, 0.02, -0.52), (-0.3, 0.12, -0.92), 0.095, white, root)
    root.location = loc
    root.rotation_euler = [math.radians(a) for a in rot]
    root.scale = (scale, scale, scale)
    return root


def black_hole(loc=(0, 0, 0), r=2.6, tilt=8, strength=2.6, color=(1.0, 0.36, 0.08), halo=True):
    """Interstellar-like black hole: thin accretion disk (doppler-brighter on one side), photon ring, black core."""
    t, core = ring(loc, r, 0.16, color, strength, tilt=(tilt, 0, 0))
    t.scale = (1, 1, 0.12)
    nt = t.data.materials[0].node_tree
    # doppler beaming: left side brighter
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = r
    mr.inputs["From Max"].default_value = -r
    mr.inputs["To Min"].default_value = 0.45
    mr.inputs["To Max"].default_value = 1.9
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    em = [n for n in nt.nodes if n.type == "EMISSION"][0]
    src = em.inputs["Strength"].links[0].from_socket
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(src, mul.inputs[0])
    nt.links.new(mr.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs[0], em.inputs["Strength"])
    core.scale = (0.95, 0.95, 0.95)
    if halo:
        hl, hc = ring((loc[0], loc[1] + 0.05, loc[2]), r * 0.57, 0.035, color, strength * 0.8, tilt=(90, 0, 0))
        hl.scale = (1, 1, 1)
        hc.hide_render = True
        # thin bright photon ring
        pr, pc = ring((loc[0], loc[1] - 0.02, loc[2]), r * 0.535, 0.008, (1.0, 0.75, 0.5), strength * 3, tilt=(90, 0, 0))
        pr.scale = (1, 1, 1)
        pc.hide_render = True
    return t, core


def disk_light(loc=(0, 0, 0), energy=400, color=(1.0, 0.45, 0.15)):
    d = bpy.data.lights.new("Disk", "POINT")
    d.energy, d.color, d.shadow_soft_size = energy, color, 2.0
    o = bpy.data.objects.new("Disk", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


def _annulus(name, r0, r1, seg=160, rings=10):
    verts, faces = [], []
    for i in range(rings + 1):
        r = r0 + (r1 - r0) * i / rings
        for j in range(seg):
            t = 2 * math.pi * j / seg
            verts.append((r * math.cos(t), r * math.sin(t), 0))
    for i in range(rings):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def _disk_material(name, r0, r1, strength, doppler=True, streaks=(5, 5, 60)):
    """Emission + transparent: hot white-yellow inner edge -> deep orange -> fades out; noise streaks; doppler."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    out = nt.nodes["Material Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    rr = nt.nodes.new("ShaderNodeMapRange")          # 0 at inner edge, 1 at outer edge
    rr.inputs["From Min"].default_value = r0
    rr.inputs["From Max"].default_value = r1
    nt.links.new(ln.outputs["Value"], rr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (1.0, 0.85, 0.6, 1)
    cr.elements[1].position, cr.elements[1].color = 1.0, (0.25, 0.03, 0.0, 1)
    e = cr.elements.new(0.18)
    e.color = (1.0, 0.45, 0.1, 1)
    e2 = cr.elements.new(0.5)
    e2.color = (0.75, 0.16, 0.02, 1)
    nt.links.new(rr.outputs["Result"], ramp.inputs["Fac"])
    # intensity falls off outward (and a soft inner edge)
    fall = nt.nodes.new("ShaderNodeMath")
    fall.operation = "POWER"
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(rr.outputs["Result"], inv.inputs[1])
    nt.links.new(inv.outputs[0], fall.inputs[0])
    fall.inputs[1].default_value = 2.2
    # streaks along the orbit
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = streaks
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.5
    nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["From Min"].default_value = 0.3
    st.inputs["From Max"].default_value = 0.72
    st.inputs["To Min"].default_value = 0.35
    st.inputs["To Max"].default_value = 1.5
    nt.links.new(nz.outputs["Fac"], st.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(fall.outputs[0], mul.inputs[0])
    nt.links.new(st.outputs["Result"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = strength
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    last = mul2
    if doppler:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        dp = nt.nodes.new("ShaderNodeMapRange")
        dp.inputs["From Min"].default_value = r1
        dp.inputs["From Max"].default_value = -r1
        dp.inputs["To Min"].default_value = 0.35
        dp.inputs["To Max"].default_value = 2.0
        nt.links.new(sep.outputs["X"], dp.inputs["Value"])
        mul3 = nt.nodes.new("ShaderNodeMath")
        mul3.operation = "MULTIPLY"
        nt.links.new(mul2.outputs[0], mul3.inputs[0])
        nt.links.new(dp.outputs["Result"], mul3.inputs[1])
        last = mul3
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(last.outputs[0], em.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ad = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(em.outputs[0], ad.inputs[0])
    nt.links.new(tr.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs[0])
    return m


def gargantua(loc=(0, 0, 0), rs=1.4, tilt=6, strength=6.0, spin=(0, 25), f1=100, lensed=True):
    """Interstellar-style black hole: black shadow, wide glowing disk, lensed disk arc over/under the shadow."""
    strength *= 0.55
    root = bpy.data.objects.new("BH", None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=rs)
    core = bpy.context.object
    cm = bpy.data.materials.new("Shadow")
    cm.use_nodes = True
    n2 = cm.node_tree
    n2.nodes.remove(n2.nodes["Principled BSDF"])
    e2 = n2.nodes.new("ShaderNodeEmission")
    e2.inputs["Color"].default_value = (0, 0, 0, 1)
    n2.links.new(e2.outputs[0], n2.nodes["Material Output"].inputs[0])
    core.data.materials.append(cm)
    core.parent = root
    disk = _annulus("Disk", rs * 1.25, rs * 4.2)
    disk.data.materials.append(_disk_material("DiskM", rs * 1.25, rs * 4.2, strength))
    disk.parent = root
    disk.rotation_euler = (math.radians(tilt), 0, math.radians(spin[0]))
    disk.keyframe_insert("rotation_euler", frame=1)
    disk.rotation_euler = (math.radians(tilt), 0, math.radians(spin[1]))
    disk.keyframe_insert("rotation_euler", frame=f1)
    linear(disk)
    if lensed:   # the far side of the disk, bent over and under the shadow (faces the -Y camera)
        halo = _annulus("Lensed", rs * 1.02, rs * 1.9)
        halo.data.materials.append(_disk_material("LensM", rs * 1.02, rs * 1.9, strength * 0.9, streaks=(4, 4, 4)))
        halo.parent = root
        halo.rotation_euler = (math.radians(90), 0, 0)
        halo.location = (0, 0.02, 0)
        pr = _annulus("Photon", rs * 1.0, rs * 1.035, seg=200, rings=1)
        pm = bpy.data.materials.new("PhotonM")
        pm.use_nodes = True
        n3 = pm.node_tree
        n3.nodes.remove(n3.nodes["Principled BSDF"])
        e3 = n3.nodes.new("ShaderNodeEmission")
        e3.inputs["Color"].default_value = (1.0, 0.8, 0.55, 1)
        e3.inputs["Strength"].default_value = strength * 2.5
        n3.links.new(e3.outputs[0], n3.nodes["Material Output"].inputs[0])
        pr.data.materials.append(pm)
        pr.parent = root
        pr.rotation_euler = (math.radians(90), 0, 0)
        pr.location = (0, -0.01, 0)
    return root
