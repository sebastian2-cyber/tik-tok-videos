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
