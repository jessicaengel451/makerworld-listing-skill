"""Blender (3.3) Cycles product renders of a Gridfinity holder with a generic stand-in bottle.

blender -b -P render_holder.py -- <holder.stl> <walmart|rinvoq|none> <out.png> <samples> <w> <h> [view]
view: hero (3/4 view, bottle in) | empty (holder only, higher angle) |
      front / side (orthographic, rinvoq only: 120 mm over image height, z=51 mm at image centre, for dimension arrows)
Scene units: 1 Blender unit = 1 mm. The stand-in bottle has no label and no pills.
"""
import math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
STL, KIND, OUT = argv[0], argv[1], argv[2]
SAMPLES, W, H = int(argv[3]), int(argv[4]), int(argv[5])
VIEW = argv[6] if len(argv) > 6 else "hero"
HDRI = "/Applications/Blender.app/Contents/Resources/3.3/datafiles/studiolights/world/studio.exr"
BG = (0.105, 0.105, 0.118)
FLOOR_Z = 6.0                      # pocket floor height inside the holder


def lin(c): return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
def rgba(c): return (*lin(c), 1.0)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:  # noqa: BLE001
    print("GPU unavailable, using CPU:", e)
scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 16; scene.cycles.transmission_bounces = 16; scene.cycles.glossy_bounces = 8
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Filmic"; scene.view_settings.look = "Medium High Contrast"
scene.render.filepath = OUT


def world(strength=0.6):
    w = bpy.data.worlds.new("world"); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(HDRI)
    be = nt.nodes.new("ShaderNodeBackground"); be.inputs["Strength"].default_value = strength
    bd = nt.nodes.new("ShaderNodeBackground"); bd.inputs["Color"].default_value = rgba(BG)
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(env.outputs["Color"], be.inputs["Color"])
    nt.links.new(lp.outputs["Is Diffuse Ray"], mx.inputs[0]); nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs["Fac"]); nt.links.new(bd.outputs[0], mix.inputs[1]); nt.links.new(be.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def softbox(name, loc, size, strength, target):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0], size[1], 1)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
    o.data.materials.append(m); o.visible_camera = False; o.visible_shadow = False


def orbit(target, dist, elev, azim):
    e, a = math.radians(elev), math.radians(azim); t = Vector(target)
    return t + Vector((math.sin(a) * math.cos(e) * dist, -math.cos(a) * math.cos(e) * dist, math.sin(e) * dist))


def principled(name, color, rough=0.45, spec=0.5, transmission=0.0, ior=1.45, layer_lines=0.0, absorb=None, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgba(color); p.inputs["Roughness"].default_value = rough
    p.inputs["Specular"].default_value = spec; p.inputs["Transmission"].default_value = transmission
    p.inputs["IOR"].default_value = ior; p.inputs["Metallic"].default_value = metal
    if layer_lines:
        tc = nt.nodes.new("ShaderNodeTexCoord"); bump = nt.nodes.new("ShaderNodeBump"); wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"; wave.bands_direction = "Z"; wave.wave_profile = "SIN"
        wave.inputs["Scale"].default_value = 2 * math.pi / 20 / 0.2; wave.inputs["Distortion"].default_value = 0.0
        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"]); nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        bump.inputs["Strength"].default_value = layer_lines; bump.inputs["Distance"].default_value = 0.03
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    if absorb:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = rgba(absorb[0])
        va.inputs["Density"].default_value = absorb[1]; nt.links.new(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def smooth(o, mat, bevel=None):
    o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 6; b.limit_method = "NONE"
    return o


def cyl(r, h, z, mat, bevel=None, verts=128):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, z + h / 2))
    return smooth(bpy.context.object, mat, bevel)


def rbox(w, d, h, z, mat, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z + h / 2)); o = bpy.context.object
    o.scale = (w, d, h); bpy.ops.object.transform_apply(scale=True)
    return smooth(o, mat, bevel)


# --- holder ---------------------------------------------------------------
world(0.6)
bpy.ops.import_mesh.stl(filepath=STL); holder = bpy.context.selected_objects[0]
bm = bmesh.new(); bm.from_mesh(holder.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(holder.data); bm.free()
holder.data.use_auto_smooth = True; holder.data.auto_smooth_angle = math.radians(32)
for p in holder.data.polygons: p.use_smooth = True
holder.data.materials.append(principled("holder", (0.13, 0.40, 0.38), rough=0.45, spec=0.45, layer_lines=0.18))

# --- generic stand-in bottle (no label, no pills) ---------------------------
if KIND == "walmart" and VIEW in ("hero",):
    amber = principled("amber", (1.0, 0.52, 0.06), rough=0.15, spec=0.6, transmission=0.45, ior=1.5, absorb=((1.0, 0.65, 0.12), 0.004))
    blue = principled("blue", (0.05, 0.16, 0.62), rough=0.35, spec=0.5)
    cyl(24.35, 84, FLOOR_Z, amber, bevel=2.5)
    cyl(25.2, 3, FLOOR_Z + 84, amber)
    cyl(27.0, 20, FLOOR_Z + 86, blue, bevel=1.2)
    cyl(23.5, 5, FLOOR_Z + 106, blue, bevel=1.0)
    TOP = FLOOR_Z + 111
elif KIND == "rinvoq" and VIEW in ("hero", "front", "side"):
    white = principled("white", (0.92, 0.92, 0.90), rough=0.38, spec=0.5)
    grey = principled("grey", (0.07, 0.07, 0.075), rough=0.55, spec=0.35)
    rbox(47.4, 47.2, 58, FLOOR_Z, white, 5.5)
    rbox(38, 38, 16, FLOOR_Z + 52, white, 7)
    cyl(17, 6, FLOOR_Z + 66, white)
    cyl(22.0, 6, FLOOR_Z + 70, white, bevel=0.8)
    cyl(21.0, 20, FLOOR_Z + 75, grey, bevel=4.0)
    TOP = FLOOR_Z + 96
    # Product name on the front face (the bottle's own name only: no strength, NDC or other label text).
    bpy.ops.object.text_add(location=(0, -23.7, FLOOR_Z + 34), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.data.body = "RINVOQ"; t.data.size = 7.5; t.data.extrude = 0.08
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.materials.append(principled("ink", (0.02, 0.02, 0.025), rough=0.5, spec=0.2))
else:
    TOP = 30

# --- stage ----------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 0)); fl = bpy.context.object
fl.data.materials.append(principled("backdrop", BG, rough=0.9, spec=0.2))
tgt = (0, 0, 51) if VIEW in ("front", "side") else (0, 0, TOP * 0.45 if VIEW == "hero" else 14)
softbox("key", orbit(tgt, 380, 50, -55), (260, 200), 6, tgt)
softbox("fill", orbit(tgt, 420, 20, 70), (300, 220), 1.6, tgt)
softbox("rim", orbit(tgt, 380, 35, 160), (220, 300), 9, tgt)
softbox("top", orbit(tgt, 350, 85, 0), (160, 160), 3, tgt)
cam = bpy.data.cameras.new("cam"); cam.lens = 90; cam.clip_start = 1; cam.clip_end = 20000
if VIEW in ("front", "side"):
    cam.type = "ORTHO"; cam.ortho_scale = 120.0; loc = orbit(tgt, 600, 0, 0 if VIEW == "front" else 90)
elif VIEW == "hero": cam.sensor_width = 36; loc = orbit(tgt, 470 if W >= H else 430, 24, -32)
else: loc = orbit(tgt, 330, 42, -32)
co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co); co.location = loc
co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); scene.camera = co
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
