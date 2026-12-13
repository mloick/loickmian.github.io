"""Loick's guide: a chibi astronaut, modelled, rigged and animated in Blender, exported as GLB.
Run: /tmp/bvenv/bin/python astro.py OUT.glb [preview.png]"""
import bpy, bmesh, math, sys
from mathutils import Vector, Euler

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/astro.glb"
preview = sys.argv[2] if len(sys.argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = 30

# ---------------- materials ----------------
def mat(name, base, rough=.4, metal=0., emit=None, estr=0., coat=0., film=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*base, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if coat: p.inputs["Coat Weight"].default_value = coat; p.inputs["Coat Roughness"].default_value = .08
    if film and "Thin Film Thickness" in p.inputs: p.inputs["Thin Film Thickness"].default_value = film; p.inputs["Thin Film IOR"].default_value = 1.6
    if emit: p.inputs["Emission Color"].default_value = (*emit, 1); p.inputs["Emission Strength"].default_value = estr
    return m

def lin(h):  # sRGB hex -> linear
    c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

SUIT = mat("Suit", lin("eef1f8"), rough=.38, coat=.6)
TRIM = mat("Trim", lin("c7d0e4"), rough=.45)
DARK = mat("Dark", lin("1c2440"), rough=.5)
VISOR = mat("Visor", lin("0b1430"), rough=.04, metal=.9, film=380)
CYAN = mat("Glow", lin("67e8f9"), rough=.3, emit=lin("67e8f9"), estr=4)
BLUE = mat("Patch", lin("3b82f6"), rough=.35)
GOLD = mat("Gold", lin("ffc46b"), rough=.25, metal=1)

# ---------------- helpers ----------------
def smooth(o, lv=1):
    for p in o.data.polygons: p.use_smooth = True
    if lv:
        s = o.modifiers.new("sub", "SUBSURF"); s.levels = lv; s.render_levels = lv
    return o

def sphere(name, r, loc, scale=(1, 1, 1), m=SUIT, seg=32, ring=16, sub=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m)
    return smooth(o, sub)

def cube(name, size, loc, bevel=.08, m=SUIT, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(m)
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = seg
    for p in o.data.polygons: p.use_smooth = True
    return o

def capsule(name, r, length, loc, m=SUIT, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=length, location=loc, rotation=rot)
    c = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(c.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES")
    bm.to_mesh(c.data); bm.free()
    c.name = name; c.data.materials.append(m)
    # round the ends with a cast-to-sphere-free trick: add caps as spheres and join
    parts = [c]
    for s in (-1, 1):
        d = Vector((0, 0, s * length / 2)); d.rotate(Euler(rot))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=Vector(loc) + d)
        parts.append(bpy.context.object)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.join()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=.002); bpy.ops.object.mode_set(mode="OBJECT")
    return smooth(c, 1)

def torus(name, R, r, loc, rot=(0, 0, 0), m=TRIM):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=40, minor_segments=12)
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    return smooth(o, 1)

# ---------------- body parts (chibi proportions: big head) ----------------
HEAD = Vector((0, 0, 1.55))
helmet = sphere("Helmet", .62, HEAD, (1, .96, .94), SUIT, 48, 24)
visor = sphere("Visor", .5, HEAD + Vector((0, -.33, -.03)), (.92, .6, .7), VISOR, 48, 24)
rim = torus("VisorRim", .45, .04, HEAD + Vector((0, -.5, -.03)), (math.radians(90), 0, 0), TRIM); rim.scale = (1.02, 1, .76)
ear_l = sphere("EarL", .14, HEAD + Vector((-.6, 0, 0)), (.55, 1, 1), TRIM)
ear_r = sphere("EarR", .14, HEAD + Vector((.6, 0, 0)), (.55, 1, 1), TRIM)
antenna = capsule("Antenna", .018, .32, HEAD + Vector((.33, .06, .62)), DARK, (0, math.radians(-18), 0))
tip = sphere("AntennaTip", .055, HEAD + Vector((.385, .06, .8)), (1, 1, 1), CYAN, 16, 8, 0)
collar = torus("Collar", .36, .07, (0, 0, .98), (0, 0, 0), TRIM)

torso = sphere("Torso", .46, (0, 0, .62), (1, .82, 1.05), SUIT, 40, 20)
belt = torus("Belt", .43, .045, (0, 0, .36), (0, 0, 0), TRIM); belt.scale = (1, .84, 1)
panel = cube("ChestPanel", (.36, .08, .22), (0, -.37, .7), .03, DARK)
btns = []
for i, (c, x) in enumerate([(CYAN, -.09), (BLUE, 0), (GOLD, .09)]):
    b = sphere(f"Btn{i}", .032, (x, -.415, .7), (1, .6, 1), c, 16, 8, 0); btns.append(b)
pack = cube("Backpack", (.62, .26, .62), (0, .42, .72), .09, TRIM)
for s in (-1, 1):
    cube(f"Tank{s}", (.14, .14, .5), (s * .2, .55, .72), .06, SUIT)
patch = cube("Patch", (.2, .05, .2), (-.48, -.06, .9), .04, BLUE); patch.rotation_euler = (0, 0, math.radians(-12))

# arms: upper arm capsule + glove, pivot at shoulder
SH_L, SH_R = Vector((-.46, 0, .9)), Vector((.46, 0, .9))
arm_l = capsule("ArmL", .12, .34, SH_L + Vector((-.08, 0, -.2)), SUIT, (0, math.radians(-22), 0))
arm_r = capsule("ArmR", .12, .34, SH_R + Vector((.08, 0, -.2)), SUIT, (0, math.radians(22), 0))
cuff_l = torus("CuffL", .115, .03, SH_L + Vector((-.17, 0, -.4)), (0, math.radians(-22), 0))
cuff_r = torus("CuffR", .115, .03, SH_R + Vector((.17, 0, -.4)), (0, math.radians(22), 0))
glove_l = sphere("GloveL", .13, SH_L + Vector((-.2, 0, -.5)), (1, .9, 1.05), TRIM)
glove_r = sphere("GloveR", .13, SH_R + Vector((.2, 0, -.5)), (1, .9, 1.05), TRIM)
# legs
leg_l = capsule("LegL", .14, .2, (-.19, 0, .12), SUIT)
leg_r = capsule("LegR", .14, .2, (.19, 0, .12), SUIT)
boot_l = cube("BootL", (.26, .34, .16), (-.19, -.04, -.08), .07, DARK)
boot_r = cube("BootR", (.26, .34, .16), (.19, -.04, -.08), .07, DARK)

# ---------------- rig ----------------
bpy.ops.object.armature_add(location=(0, 0, 0)); rig = bpy.context.object; rig.name = "Rig"
arm = rig.data; arm.name = "RigData"
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.edit_bones; root = eb[0]; root.name = "root"; root.head = (0, 0, 0); root.tail = (0, 0, .3)
def bone(n, h, t, parent):
    b = eb.new(n); b.head = h; b.tail = t; b.parent = eb[parent]; return b
bone("body", (0, 0, .3), (0, 0, .98), "root")
bone("head", (0, 0, 1.0), (0, 0, 1.6), "body")
bone("arm.L", SH_L, SH_L + Vector((-.2, 0, -.5)), "body")
bone("arm.R", SH_R, SH_R + Vector((.2, 0, -.5)), "body")
bone("leg.L", (-.19, 0, .3), (-.19, 0, -.1), "body")
bone("leg.R", (.19, 0, .3), (.19, 0, -.1), "body")
bpy.ops.object.mode_set(mode="OBJECT")

groups = {
    "head": [helmet, visor, rim, ear_l, ear_r, antenna, tip],
    "body": [collar, torso, belt, panel, pack, patch, *btns] + [o for o in bpy.data.objects if o.name.startswith("Tank")],
    "arm.L": [arm_l, cuff_l, glove_l], "arm.R": [arm_r, cuff_r, glove_r],
    "leg.L": [leg_l, boot_l], "leg.R": [leg_r, boot_r],
}
for bn, objs in groups.items():
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bn
        o.matrix_world = mw

# ---------------- animation ----------------
pb = rig.pose.bones
for p in pb: p.rotation_mode = "XYZ"
def key(action_name, frames, fn):
    a = bpy.data.actions.new(action_name); rig.animation_data_create(); rig.animation_data.action = a
    for f in frames:
        scn.frame_set(f)
        for p in pb: p.location = (0, 0, 0); p.rotation_euler = (0, 0, 0)
        fn(f)
        for p in pb:
            p.keyframe_insert("location", frame=f); p.keyframe_insert("rotation_euler", frame=f)
    for fc in getattr(a, "fcurves", []):
        for k in fc.keyframe_points: k.interpolation = "BEZIER"
    trk = rig.animation_data.nla_tracks.new(); trk.name = action_name; trk.strips.new(action_name, frames[0], a)
    rig.animation_data.action = None
    return a

R = math.radians
def idle(f):  # 4 s loop: float, breathe, look around softly
    k = (f - 1) / 120 * 2 * math.pi
    pb["root"].location = (0, math.sin(k) * .06, 0)            # bone Y axis points up the bone (= world Z)
    pb["body"].rotation_euler = (math.sin(k) * R(3), 0, math.sin(k * .5) * R(4))
    pb["head"].rotation_euler = (math.sin(k + 1) * R(4), math.sin(k * .5) * R(10), math.sin(k) * R(3))
    pb["arm.L"].rotation_euler = (math.sin(k + .5) * R(8), 0, math.sin(k) * R(5))
    pb["arm.R"].rotation_euler = (math.sin(k + 1.5) * R(8), 0, -math.sin(k) * R(5))
    pb["leg.L"].rotation_euler = (math.sin(k + 2) * R(10), 0, 0)
    pb["leg.R"].rotation_euler = (math.sin(k + 2.6) * R(10), 0, 0)
key("Idle", list(range(1, 122, 5)), idle)

def wave(f):  # 2 s: arm up, three waves, down
    u = (f - 1) / 60
    up = min(1, u / .2) if u < .8 else max(0, (1 - u) / .2)
    up = up * up * (3 - 2 * up)
    w = math.sin((u - .2) / .6 * 3 * 2 * math.pi) * R(22) * (1 if .2 < u < .8 else 0)
    pb["arm.R"].rotation_euler = (0, w * .3, up * R(150) + w)
    pb["head"].rotation_euler = (R(-6) * up, R(-8) * up, R(-6) * up)
    pb["body"].rotation_euler = (0, 0, R(5) * up)
    pb["root"].location = (0, .05 * up, 0)
key("Wave", list(range(1, 62, 3)), wave)

def hello(f):  # 1.2 s hop + spin, played on arrival
    u = (f - 1) / 36
    pb["root"].location = (0, math.sin(u * math.pi) * .35, 0)
    pb["root"].rotation_euler = (0, u * 2 * math.pi, 0)
    pb["arm.L"].rotation_euler = (0, 0, -math.sin(u * math.pi) * R(70))
    pb["arm.R"].rotation_euler = (0, 0, math.sin(u * math.pi) * R(70))
    pb["leg.L"].rotation_euler = (math.sin(u * math.pi) * R(25), 0, 0)
    pb["leg.R"].rotation_euler = (-math.sin(u * math.pi) * R(25), 0, 0)
key("Hello", list(range(1, 38, 3)), hello)

# ---------------- preview render (EEVEE) ----------------
if preview:
    bpy.ops.object.camera_add(location=(1.9, -4.6, 1.5), rotation=(R(84), 0, R(22))); scn.camera = bpy.context.object
    bpy.context.object.data.lens = 50
    bpy.ops.object.light_add(type="AREA", location=(-2, -3, 4)); L = bpy.context.object; L.data.energy = 900; L.data.size = 4; L.rotation_euler = (R(40), R(-25), 0)
    bpy.ops.object.light_add(type="POINT", location=(2.5, 2, 2.5)); bpy.context.object.data.energy = 600; bpy.context.object.data.color = lin("67e8f9")
    w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*lin("0a1430"), 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
    scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = 24; scn.cycles.use_denoising = False
    scn.render.resolution_x = scn.render.resolution_y = 640; scn.render.filepath = preview
    scn.frame_set(1)
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as e:
        print("render failed", e)

# ---------------- export ----------------
for o in bpy.data.objects:
    if o.type == "CAMERA" or o.type == "LIGHT": o.select_set(False)
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True, export_animations=True,
    export_animation_mode="NLA_TRACKS", export_cameras=False, export_lights=False, export_yup=True,
    export_draco_mesh_compression_enable=False)
print("exported", out)
