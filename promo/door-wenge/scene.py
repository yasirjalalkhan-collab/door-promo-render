"""Doors & Wood promo: builds the wenge door scene once, then renders the frames
listed in plan.json that belong to this worker.
usage: python scene.py WORKER NWORKERS OUTDIR [samples]
"""
import sys, os, math, json
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
worker, nwork, outdir = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
samples = int(sys.argv[4]) if len(sys.argv) > 4 else 16
resx, resy = 720, 1280
shot = "plan"
open_deg = 0.0
os.makedirs(outdir, exist_ok=True)

IN = 0.0254
W, H, T = 39 * IN, 81 * IN, 1.5 * IN        # door: 39 x 81 x 1.5 in (given)
TEX = os.path.join(HERE, "assets", "wenge_tile.jpg")
TEX_W, TEX_L = 0.28, 0.88                    # real size the board photo covers (m), approx

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
img = bpy.data.images.load(TEX)


def wood_mat(name, vertical=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    mp = nt.nodes.new("ShaderNodeMapping")
    # random offset per part so each piece shows different grain
    rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = 'MULTIPLY'; rnd.inputs[1].default_value = 37.0
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(oi.outputs["Random"], rnd.inputs[0])
    nt.links.new(rnd.outputs[0], comb.inputs[0])
    nt.links.new(rnd.outputs[0], comb.inputs[2])
    nt.links.new(comb.outputs[0], mp.inputs["Location"])
    if vertical:
        mp.inputs["Scale"].default_value = (1 / TEX_W, 1 / TEX_W, 1 / TEX_L)
    else:  # rails: grain runs across
        mp.inputs["Rotation"].default_value = (0, math.radians(90), 0)
        mp.inputs["Scale"].default_value = (1 / TEX_L, 1 / TEX_W, 1 / TEX_W)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = img
    tx.projection = 'BOX'
    tx.projection_blend = 0.15
    tx.extension = "REPEAT"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
    # slight warm tint, raw wood is matte
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (1.0, 0.80, 0.62, 1)
    nt.links.new(tx.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], b.inputs["Base Color"])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.2
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tx.outputs["Color"], bw.inputs[0])
    nt.links.new(bw.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.72
    nt.links.new(b.outputs[0], o.inputs[0])
    return m


MV = wood_mat("WengeV", True)
MH = wood_mat("WengeH", False)


def plain(name, col, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = col
    p.inputs["Roughness"].default_value = rough
    return m


def box(name, x0, x1, z0, z1, y0, y1, mat, parent=None, bev=0.12 * IN):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    if bev:
        m = ob.modifiers.new("bev", 'BEVEL'); m.width = bev; m.segments = 2
    if parent:
        ob.parent = parent
    return ob


def raised_panel(name, x0, x1, z0, z1, thick, bevel, rise, parent):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bm = bmesh.new()
    hy, ry = thick / 2, thick / 2 + rise
    ring = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    inner = [(x0 + bevel, z0 + bevel), (x1 - bevel, z0 + bevel), (x1 - bevel, z1 - bevel), (x0 + bevel, z1 - bevel)]
    rings = {}
    for side in (-1, 1):
        o = [bm.verts.new((x, side * hy, z)) for x, z in ring]
        i = [bm.verts.new((x, side * ry, z)) for x, z in inner]
        rings[side] = o
        for k in range(4):
            n = (k + 1) % 4
            bm.faces.new([o[k], o[n], i[n], i[k]])
        bm.faces.new(i)
    for k in range(4):
        n = (k + 1) % 4
        bm.faces.new([rings[1][k], rings[-1][k], rings[-1][n], rings[1][n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    me.materials.append(MV)
    ob.parent = parent
    return ob


# ---------------- door (hinged on its left edge) ----------------
hinge = bpy.data.objects.new("Hinge", None)
scene.collection.objects.link(hinge)
hinge.location = (-W / 2, 0, 0)
door = bpy.data.objects.new("Door", None)
scene.collection.objects.link(door)
door.parent = hinge
door.location = (W / 2, 0, 0)

stile, top_rail, mid_rail, bot_rail = 5 * IN, 5 * IN, 6 * IN, 9 * IN
y0, y1 = -T / 2, T / 2
box("StileL", -W / 2, -W / 2 + stile, 0, H, y0, y1, MV, door)
box("StileR", W / 2 - stile, W / 2, 0, H, y0, y1, MV, door)
ix0, ix1 = -W / 2 + stile, W / 2 - stile
box("RailBot", ix0, ix1, 0, bot_rail, y0, y1, MH, door)
box("RailTop", ix0, ix1, H - top_rail, H, y0, y1, MH, door)
mid_c = bot_rail + (H - top_rail - bot_rail) * 0.45
box("RailMid", ix0, ix1, mid_c - mid_rail / 2, mid_c + mid_rail / 2, y0, y1, MH, door)
box("Mull1", -stile / 2, stile / 2, bot_rail, mid_c - mid_rail / 2, y0, y1, MV, door)
box("Mull2", -stile / 2, stile / 2, mid_c + mid_rail / 2, H - top_rail, y0, y1, MV, door)
g, pt, bev, rise = 0.2 * IN, 0.45 * IN, 1.7 * IN, 0.52 * IN
panels = [("P_BL", ix0, -stile / 2, bot_rail, mid_c - mid_rail / 2),
          ("P_BR", stile / 2, ix1, bot_rail, mid_c - mid_rail / 2),
          ("P_TL", ix0, -stile / 2, mid_c + mid_rail / 2, H - top_rail),
          ("P_TR", stile / 2, ix1, mid_c + mid_rail / 2, H - top_rail)]
for nm, a, b_, c, d in panels:
    raised_panel(nm, a - g, b_ + g, c - g, d + g, pt, bev, rise, door)

# simple brushed-steel lever handle (front and back)
steel = plain("Steel", (0.55, 0.55, 0.57, 1), 0.3)
steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
hx, hz = W / 2 - 2.5 * IN, 38 * IN
for s in (-1, 1):
    yb = s * T / 2
    box("Rose%d" % s, hx - 0.9 * IN, hx + 0.9 * IN, hz - 0.9 * IN, hz + 0.9 * IN,
        min(yb, yb + s * 0.3 * IN), max(yb, yb + s * 0.3 * IN), steel, door, bev=0.25 * IN)
    box("Lever%d" % s, hx - 4.5 * IN, hx + 0.4 * IN, hz - 0.35 * IN, hz + 0.35 * IN,
        min(yb + s * 1.6 * IN, yb + s * 2.3 * IN), max(yb + s * 1.6 * IN, yb + s * 2.3 * IN), steel, door, bev=0.2 * IN)
    box("Neck%d" % s, hx - 0.3 * IN, hx + 0.3 * IN, hz - 0.3 * IN, hz + 0.3 * IN,
        min(yb, yb + s * 2.0 * IN), max(yb, yb + s * 2.0 * IN), steel, door, bev=0.1 * IN)

hinge.rotation_euler = (0, 0, math.radians(open_deg))   # opens away from camera

# ---------------- frame (chaukhat) and room ----------------
fw, fd = 3 * IN, 5 * IN          # frame face width, frame depth
gap = 0.12 * IN
FX0, FX1, FZ1 = -W / 2 - gap, W / 2 + gap, H + gap
MF = wood_mat("FrameV", True)
box("JambL", FX0 - fw, FX0, 0, FZ1, -fd / 2, fd / 2, MF)
box("JambR", FX1, FX1 + fw, 0, FZ1, -fd / 2, fd / 2, MF)
box("Head", FX0 - fw, FX1 + fw, FZ1, FZ1 + fw, -fd / 2, fd / 2, MH)

wallm = plain("Wall", (0.55, 0.52, 0.48, 1), 0.85)
wt, wy = 0.12, fd / 2 - 0.12 / 2 - 0.01
ox0, ox1, oz1 = FX0 - fw, FX1 + fw, FZ1 + fw
box("WallL", -3.0, ox0, 0, 3.0, wy - wt / 2, wy + wt / 2, wallm, bev=0)
box("WallR", ox1, 3.0, 0, 3.0, wy - wt / 2, wy + wt / 2, wallm, bev=0)
box("WallT", ox0, ox1, oz1, 3.0, wy - wt / 2, wy + wt / 2, wallm, bev=0)
skm = plain("Skirt", (0.12, 0.08, 0.06, 1), 0.5)
box("SkirtL", -3.0, ox0, 0, 0.09, -fd / 2 - 0.012, wy - wt / 2, skm, bev=0.003)
box("SkirtR", ox1, 3.0, 0, 0.09, -fd / 2 - 0.012, wy - wt / 2, skm, bev=0.003)

box("Ceiling", -3, 3, 3.0, 3.05, -6, 3.1, plain("Ceil", (0.85, 0.84, 0.82, 1)), bev=0)
floorm = plain("Floor", (0.45, 0.45, 0.46, 1), 0.3)
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, -3, 0))
bpy.context.object.data.materials.append(floorm)

# next room behind the door: warm light spilling through when it opens
box("BackWall", -3, 3, 0, 3, 3.0, 3.1, plain("Back", (0.85, 0.78, 0.66, 1)), bev=0)
bpy.ops.object.light_add(type='AREA', location=(0.2, 1.6, 2.3))
bl = bpy.context.object; bl.data.energy = 220; bl.data.size = 2.0
bl.data.color = (1.0, 0.85, 0.65)

# ---------------- lights in the room ----------------
def area(name, loc, energy, size, target=(0, 0, 1.0), color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object; l.name = name
    l.data.energy = energy; l.data.size = size; l.data.color = color
    d = Vector(target) - Vector(loc)
    l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

area("Key", (1.6, -2.6, 2.6), 80, 2.0, color=(1.0, 0.96, 0.9))
area("Fill", (-2.2, -2.4, 1.6), 40, 2.5)
area("Top", (0, -1.2, 2.95), 50, 1.6, target=(0, -1.2, 0))
if True:
    area("Rake", (-1.2, -0.25, 1.9), 240, 0.35, target=(0, 0, 1.0), color=(1.0, 0.93, 0.85))

world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.5, 0.52, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

# ---------------- camera per shot ----------------
cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd)
scene.collection.objects.link(cam); scene.camera = cam


def aim(loc, target, lens):
    cam.location = loc; cd.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()



rake = bpy.data.objects["Rake"]
RAKE_E = rake.data.energy


def lerp(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(len(a))]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def setup(kind, u):
    """kind: open | dims | close | end ; u in 0..1 = progress through that shot"""
    rake.data.energy = RAKE_E if kind == "close" else 0.0
    if kind == "open":
        hinge.rotation_euler = (0, 0, math.radians(72 * ease((u - 0.08) / 0.85)))
        e = ease(u)
        aim(lerp((0.70, -3.70, 1.28), (0.40, -2.75, 1.20), e), lerp((0.02, 0, 1.10), (0.0, 0, 1.06), e), 30)
    elif kind == "dims":
        hinge.rotation_euler = (0, 0, 0)
        aim((0, -4.4, 1.05), (0, 0, 1.05), 35)
    elif kind == "close":
        hinge.rotation_euler = (0, 0, math.radians(-30))
        bpy.context.view_layer.update()
        M = door.matrix_world
        e = ease(u)
        aim(M @ Vector(lerp((1.20, -0.80, 0.95), (1.05, -0.68, 0.90), e)),
            M @ Vector(lerp((0.30, 0, 0.50), (0.26, 0, 0.52), e)), 42)
    elif kind == "end":
        hinge.rotation_euler = (0, 0, math.radians(72))
        aim((0.40, -2.75, 1.20), (0.0, 0, 1.06), 30)
    bpy.context.view_layer.update()


scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.render.resolution_x, scene.render.resolution_y = resx, resy
scene.view_settings.view_transform = 'AgX' if 'AgX' in [e.identifier for e in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
scene.view_settings.exposure = -0.6
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 94


def px(p):
    v = world_to_camera_view(scene, cam, Vector(p))
    return [v.x * resx, (1 - v.y) * resy]


plan = json.load(open(os.path.join(HERE, "plan.json")))["renders"]
mine = [r for i, r in enumerate(plan) if i % nwork == worker]
for r in mine:
    out = os.path.join(outdir, r["id"] + ".jpg")
    if os.path.exists(out):
        continue
    setup(r["kind"], r["u"])
    dw = door.matrix_world
    pts = {
        "door_bl": px(dw @ Vector((-W / 2, -T / 2, 0))),
        "door_br": px(dw @ Vector((W / 2, -T / 2, 0))),
        "door_tl": px(dw @ Vector((-W / 2, -T / 2, H))),
        "edge_mid": px(dw @ Vector((W / 2, 0, 0.30))),
        "panel_bevel": px(dw @ Vector((ix1 - g - bev * 0.5, -pt / 2 - rise * 0.5, bot_rail + 6 * IN))),
        "grain": px(dw @ Vector((W / 2 - stile / 2, -T / 2, 0.55))),
    }
    json.dump(pts, open(os.path.join(outdir, r["id"] + ".json"), "w"))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("rendered", r["id"], flush=True)
