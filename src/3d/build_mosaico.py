"""Build a detailed ESP-Mosaico model in Blender and export it as GLB for three.js.

Run:  /Applications/Blender.app/Contents/MacOS/Blender -b -P build_mosaico.py -- [--render]
Units: 1 Blender unit = 1 mm while modelling; the export is scaled to metres x10 (1 unit = 1 cm).
Dimensions are estimated from Espressif's ESP-Mosaico V1.2 photos (2.16" 480x480 screen), not measured.
Parts are exported as separate top-level nodes so the page can pull them apart:
  BackCover, Baseboard, Coreboard, Shell, Screen, CameraModule
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# ------------------------------------------------------------------ dimensions (mm)
W = 48.0          # outer width / depth of the main body
R = 7.0           # corner radius (seen from the front)
Z_BACK = (0.0, 1.2)          # back cover
Z_SHELL = (1.2, 12.2)        # white shell side walls
Z_BASE = 2.4                 # baseboard bottom (1.0 mm PCB)
Z_CORE = 7.4                 # coreboard bottom (1.0 mm PCB)
Z_GLASS = (12.2, 13.2)       # front glass
BOARD = 44.0

# ------------------------------------------------------------------ scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ materials
def mat(name, color, rough=.5, metal=0.0, coat=0.0, image=None, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if coat and "Coat Weight" in p.inputs: p.inputs["Coat Weight"].default_value = coat
    if image:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, image))
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        if emit:
            nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
            p.inputs["Emission Strength"].default_value = emit
    return m

M = {
    "white":  mat("ShellWhite", (0.90, 0.90, 0.88), rough=.42),
    "orange": mat("AccentOrange", (0.90, 0.30, 0.09), rough=.4),
    "glass":  mat("GlassBlack", (0.006, 0.006, 0.008), rough=.05, coat=1.0),
    "screen": mat("Display", (1, 1, 1), rough=.2, image="screen.jpg", emit=0.9),
    "dark":   mat("DarkPlastic", (0.025, 0.025, 0.03), rough=.55),
    "slot":   mat("SlotBlack", (0.01, 0.01, 0.012), rough=.9),
    "grey":   mat("ButtonGrey", (0.72, 0.72, 0.72), rough=.45),
    "gold":   mat("Gold", (0.86, 0.66, 0.32), rough=.28, metal=1.0),
    "silver": mat("Silver", (0.80, 0.80, 0.82), rough=.22, metal=1.0),
    "pcb":    mat("PCB", (0.02, 0.02, 0.024), rough=.6),
    "core":   mat("CoreboardTop", (1, 1, 1), rough=.55, image="coreboard.png"),
    "basetx": mat("BaseboardTop", (1, 1, 1), rough=.55, image="baseboard.png"),
    "back":   mat("BackCoverPrint", (1, 1, 1), rough=.5, image="backcover.jpg"),
    "lab_r":  mat("LabelRight", (1, 1, 1), rough=.6, image="label_right.jpg"),
    "lab_l":  mat("LabelLeft", (1, 1, 1), rough=.6, image="label_left.jpg"),
    "batt":   mat("BatteryWrap", (1, 1, 1), rough=.25, image="battery.jpg"),
    "red":    mat("WireRed", (0.75, 0.05, 0.04), rough=.4),
    "jst":    mat("JSTWhite", (0.95, 0.94, 0.9), rough=.5),
    "lens":   mat("Lens", (0.0, 0.0, 0.0), rough=.02, coat=1.0),
}

# ------------------------------------------------------------------ geometry helpers
def link(obj, part):
    bpy.context.collection.objects.link(obj); obj["part"] = part; return obj

def rrect_outline(w, h, r, seg=14):
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3); pts = []
    for cx, cy, a0 in [(w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)]:
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return pts

def prism(name, part, w, h, r, z0, z1, material, x=0, y=0, bevel=0.0, seg=14):
    """Rounded-rectangle block (corners rounded as seen from the front)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bot = [bm.verts.new((x+px, y+py, z0)) for px, py in rrect_outline(w, h, r, seg)]
    top = [bm.verts.new((x+px, y+py, z1)) for px, py in rrect_outline(w, h, r, seg)]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    n = len(bot)
    for i in range(n): bm.faces.new((bot[i], bot[(i+1) % n], top[(i+1) % n], top[i]))
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), part); ob.data.materials.append(material)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(60)
    return ob

def box(name, part, cx, cy, cz, sx, sy, sz, material, rz=0.0, bevel=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), part); ob.location = (cx, cy, cz); ob.rotation_euler[2] = rz
    ob.data.materials.append(material)
    if bevel:
        bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2
    return ob

def cyl(name, part, cx, cy, cz, r, depth, material, axis="Z", seg=32):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), part); ob.location = (cx, cy, cz)
    if axis == "X": ob.rotation_euler[1] = math.radians(90)
    if axis == "Y": ob.rotation_euler[0] = math.radians(90)
    ob.data.materials.append(material); return ob

def tex_face(name, part, w, h, r, cx, cy, cz, material, normal="+Z", u_flip=False):
    """Flat rounded rectangle with planar UVs (for printed artwork)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    pts = rrect_outline(w, h, r, 10)
    vs = [bm.verts.new((px, py, 0)) for px, py in pts]
    face = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop in face.loops:
        u = loop.vert.co.x / w + .5; v = loop.vert.co.y / h + .5
        loop[uv].uv = ((1 - u) if u_flip else u, v)
    bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me), part)
    # columns = where the plane's x (reading direction), y (up) and normal end up, as seen by a viewer facing it
    basis = {"+Z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "-Z": ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
             "+X": ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "-X": ((0, -1, 0), (0, 0, 1), (-1, 0, 0)),
             "+Y": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), "-Y": ((1, 0, 0), (0, 0, 1), (0, -1, 0))}[normal]
    from mathutils import Matrix
    m3 = Matrix((basis[0], basis[1], basis[2])).transposed()
    ob.matrix_world = Matrix.Translation((cx, cy, cz)) @ m3.to_4x4()
    ob.data.materials.append(material); return ob

def bool_cut(target, cutter):
    m = target.modifiers.new("cut", "BOOLEAN"); m.object = cutter; m.operation = "DIFFERENCE"; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = target; target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

def wire(name, part, pts, r, material):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = link(bpy.data.objects.new(name, cu), part); ob.data.materials.append(material); return ob

def tx(px):  # coreboard / baseboard texture pixel (2048) -> mm (x right)
    return (px / 2048 - .5) * BOARD
def ty(py):  # texture pixel (y down) -> mm (y up)
    return (.5 - py / 2048) * BOARD

# ================================================================== BACK COVER
P = "BackCover"
prism("back_plate", P, W, W, R, *Z_BACK, M["dark"], bevel=.35)
tex_face("back_print", P, W - 1.2, W - 1.2, R - .6, 0, 0, Z_BACK[0] - .01, M["back"], normal="-Z")
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl("back_screw", P, sx * 19.6, sy * 19.6, Z_BACK[0] - .08, 1.15, .2, M["silver"], seg=24)
        box("back_screw_slot", P, sx * 19.6, sy * 19.6, Z_BACK[0] - .19, 1.4, .22, .05, M["slot"], rz=math.radians(45))

# ================================================================== BASEBOARD
P = "Baseboard"
zb = Z_BASE + 1.0
prism("base_pcb", P, BOARD, BOARD, 2.2, Z_BASE, zb, M["pcb"])
tex_face("base_print", P, BOARD, BOARD, 2.2, 0, 0, zb + .01, M["basetx"])
# speaker (black housing with oval membrane)
box("spk_housing", P, tx(1000), ty(250), zb + 1.6, 15.5, 7.4, 3.2, M["dark"], bevel=.4)
prism("spk_membrane", P, 9.5, 4.2, 2.1, zb + 3.2, zb + 3.35, M["glass"], x=tx(1000), y=ty(250))
# BTB connector (60-pin)
box("btb_body", P, tx(1000), ty(560), zb + .55, 13.5, 2.6, 1.1, M["dark"])
for k in range(30):
    box("btb_pin", P, tx(1000) - 6.3 + k * .435, ty(560) + 1.05, zb + .2, .18, .5, .12, M["gold"])
    box("btb_pin2", P, tx(1000) - 6.3 + k * .435, ty(560) - 1.05, zb + .2, .18, .5, .12, M["gold"])
# battery 501220 (5 x 12 x 20 mm) in amber polyimide with label
box("battery", P, tx(1000), ty(1160), zb + 2.6, 20.0, 12.0, 5.0, M["batt"], bevel=.9)
tex_face("battery_label", P, 13.0, 7.4, .3, tx(1000) + 2.6, ty(1160), zb + 5.12, M["batt"])
# expansion headers (2 x 10, female) on both edges
for sx in (-1, 1):
    box("header", P, sx * 18.6, ty(1020), zb + 3.75, 5.0, 25.6, 7.5, M["dark"], bevel=.25)
    for r in range(10):
        for c in range(2):
            box("header_hole", P, sx * 18.6 + (c - .5) * 2.54, ty(1020) - 11.43 + r * 2.54, zb + 7.51, .9, .9, .04, M["slot"])
            box("header_pin", P, sx * (18.6 - 3.3) + (c * .0), ty(1020) - 11.43 + r * 2.54, zb + 1.1, .5, .5, 2.2, M["silver"])
# JST battery connectors + wires
for sx in (-1, 1):
    box("jst", P, sx * 15.6, ty(1880), zb + 1.6, 5.4, 4.2, 3.2, M["jst"], bevel=.25)
    for k, mm in enumerate([M["red"], M["dark"]]):
        wire("bat_wire", P, [(tx(1000) + sx * 9.6, ty(1160) - 3 + k * 1.2, zb + 3.2),
                              (sx * 12.5, ty(1660) + k * .8, zb + 2.6),
                              (sx * 15.6 + (k - .5) * 1.4, ty(1880) + 1.4, zb + 2.2)], .42, mm)
# power IC (TLV62569) and passives
box("pmic", P, tx(1000), ty(1660), zb + .4, 2.2, 2.2, .8, M["dark"])

# ================================================================== COREBOARD
P = "Coreboard"
zc = Z_CORE + 1.0
prism("core_pcb", P, BOARD, BOARD, 2.2, Z_CORE, zc, M["pcb"])
tex_face("core_print", P, BOARD, BOARD, 2.2, 0, 0, zc + .01, M["core"])
# ESP32-S31 QFN, rotated 45 degrees like the real board
box("esp32_s31", P, tx(690), ty(600), zc + .45, 8.2, 8.2, .9, M["dark"], rz=math.radians(45), bevel=.12)
for k in range(4):  # the silver frame around the chip silkscreen
    pass
# PSRAM / flash packages
box("psram", P, tx(690), ty(1025), zc + .5, 6.2, 5.0, 1.0, M["dark"], bevel=.1)
box("flash", P, tx(965), ty(1025), zc + .5, 4.6, 5.0, 1.0, M["dark"], bevel=.1)
box("imu", P, tx(1080), ty(930), zc + .45, 2.6, 2.6, .9, M["dark"], bevel=.08)
box("inductor", P, tx(1660), ty(1210), zc + .9, 3.0, 3.0, 1.8, M["dark"], bevel=.25)
box("crystal", P, tx(1060), ty(240), zc + .4, 2.6, 1.8, .8, M["silver"], bevel=.1)
for (px, py, w, h) in [(1400, 1250, 3.2, 2.4), (700, 1250, 3.2, 2.4), (1220, 1470, 3.6, 2.2), (1430, 1560, 2.6, 2.2), (560, 1450, 2.8, 2.8)]:
    box("ic", P, tx(px + 40), ty(py + 30), zc + .35, w, h, .7, M["dark"], bevel=.06)
# display FPC / BTB on the top side
box("disp_btb", P, tx(1720), ty(1450), zc + .6, 5.6, 2.2, 1.2, M["dark"])
for k in range(13):
    box("disp_btb_pin", P, tx(1720) - 2.6 + k * .43, ty(1450) + 1.0, zc + .25, .16, .45, .12, M["gold"])
# USB-C receptacle on the bottom edge, mouth facing -Y
box("usbc_shell", P, tx(1024), -BOARD/2 + 3.2, Z_CORE - 1.65, 8.94, 7.3, 3.26, M["silver"], bevel=1.2)
box("usbc_mouth", P, tx(1024), -BOARD/2 - .15, Z_CORE - 1.65, 7.6, .6, 2.0, M["slot"], bevel=.8)
box("usbc_tongue", P, tx(1024), -BOARD/2 + .4, Z_CORE - 1.65, 5.6, .8, .7, M["dark"])
# side push buttons (BOOT / ON-OFF) under the board, at the bottom edge
for sx in (-1, 1):
    box("tact", P, sx * 10.8, -BOARD/2 + 1.6, Z_CORE - .9, 4.2, 3.0, 1.8, M["silver"], bevel=.2)
# charge LED + mic
box("chr_led", P, tx(980), ty(1740), zc + .25, 1.6, .8, .5, M["orange"])
box("mic", P, tx(560), -BOARD/2 + 2.0, Z_CORE - .55, 3.5, 2.7, 1.1, M["silver"], bevel=.1)

# ================================================================== SHELL
P = "Shell"
shell = prism("shell_body", P, W, W, R, *Z_SHELL, M["white"])
inner = prism("shell_cut", P, W - 3.0, W - 3.0, R - 1.5, Z_SHELL[0] - 1, Z_SHELL[1] + 1, M["white"])
bool_cut(shell, inner)
bv = shell.modifiers.new("bevel", "BEVEL"); bv.width = .45; bv.segments = 3; bv.limit_method = "ANGLE"; bv.angle_limit = math.radians(60)
# inner rim the glass sits on
rim = prism("shell_rim", P, W - 3.0, W - 3.0, R - 1.5, Z_SHELL[1] - 1.4, Z_SHELL[1] - .8, M["white"])
rim_cut = prism("rim_cut", P, W - 8.0, W - 8.0, R - 3.5, Z_SHELL[1] - 2, Z_SHELL[1], M["white"])
bool_cut(rim, rim_cut)
zs_mid = (Z_SHELL[0] + Z_SHELL[1]) / 2
# bottom edge (-Y): BOOT, USB-C opening, ON/OFF, mic + charge LED windows
box("usb_opening", P, 0, -W/2 + .02, Z_CORE - 1.65, 9.6, .12, 3.7, M["slot"], bevel=.05)
for sx in (-1, 1):
    box("side_button", P, sx * 10.8, -W/2 - .25, Z_CORE - .9, 9.0, .9, 2.4, M["grey"], bevel=.4)
    for k in range(9):
        box("button_rib", P, sx * 10.8 - 3.6 + k * .9, -W/2 - .72, Z_CORE - .9, .25, .08, 1.6, M["white"])
for k in range(7):
    box("led_window", P, -5.4 + k * 1.8, -W/2 + .02, Z_SHELL[1] - 3.2, .75, .12, .75, M["slot"] if k == 0 else M["grey"])
# top edge (+Y): speaker slots + orange AI key
for k in range(7):
    box("speaker_slot", P, -12.0 + k * 2.1, W/2 - .02, zs_mid + .6, .85, .12, 2.6, M["slot"], bevel=.05)
box("ai_key", P, 10.5, W/2 + .25, zs_mid + .6, 4.6, .9, 4.2, M["orange"], bevel=.45)
for k in range(5):
    box("ai_rib", P, 10.5 - 1.6 + k * .8, W/2 + .72, zs_mid + .6, .22, .08, 3.4, M["orange"])
# left / right faces: pin label strip + 2 x 10 grille
for sx, lab in ((1, "lab_r"), (-1, "lab_l")):
    tex_face("pin_label", P, 22.0, 4.4, .2, sx * (W/2 + .015), 0, Z_SHELL[1] - 3.2, M[lab], normal="+X" if sx > 0 else "-X")
    for r in range(10):
        for c in range(2):
            box("grille", P, sx * (W/2 - .02), -11.7 + r * 2.6, Z_SHELL[0] + 2.6 + c * 2.2, .12, .8, .8, M["slot"])
    for sy in (-1, 1):  # module latch slots
        box("latch", P, sx * (W/2 + .05), sy * 17.0, zs_mid, .3, 1.6, 6.0, M["grey"], bevel=.1)

# ================================================================== SCREEN
P = "Screen"
prism("glass", P, W - 1.4, W - 1.4, R - .7, *Z_GLASS, M["glass"], bevel=.35)
prism("display", P, W - 6.0, W - 6.0, R - 2.4, Z_GLASS[1] + .005, Z_GLASS[1] + .02, M["screen"])
# planar UVs for the display image
disp = bpy.data.objects["display"]; me = disp.data
uvl = me.uv_layers.new(name="UVMap")
for poly in me.polygons:
    for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co
        uvl.data[li].uv = (v.x / (W - 6.0) + .5, v.y / (W - 6.0) + .5)

# ================================================================== CAMERA MODULE (left slot)
P = "CameraModule"
cx = -W/2 - 8.4
prism("cam_body", P, 15.0, 44.0, 3.2, .6, 12.6, M["white"], x=cx, bevel=.45)
box("cam_seam", P, cx + 3.2, 0, 12.62, .25, 40.0, .05, M["grey"])
cyl("cam_ring", P, cx - 1.2, 7.0, 12.85, 5.2, .5, M["orange"], seg=48)
cyl("cam_ring_in", P, cx - 1.2, 7.0, 13.05, 3.0, .3, M["dark"], seg=40)
cyl("cam_lens", P, cx - 1.2, 7.0, 13.15, 1.9, .3, M["lens"], seg=40)
cyl("cam_lens_glint", P, cx - 1.8, 7.6, 13.32, .45, .04, M["grey"], seg=16)
for sy in (-1, 1):
    box("cam_screw", P, cx + 4.6, sy * 15.5, 12.62, 1.6, 1.6, .06, M["grey"])
for r in range(10):  # pins that plug into the side header
    box("cam_pin", P, -W/2 - .6, -11.43 + r * 2.54, Z_BASE + 4.6, 1.8, .45, .45, M["silver"])

# ------------------------------------------------------------------ join each part into one object
def ensure_uvs():
    """Give every mesh a 'UVMap' layer so joining keeps the printed faces' UVs intact."""
    for o in list(bpy.data.objects):
        if o.type == "CURVE":
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
            bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target="MESH")
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
            if o.name.startswith("battery") and not o.name.startswith("battery_label"):
                bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
                bpy.ops.uv.cube_project(cube_size=20.0); bpy.ops.object.mode_set(mode="OBJECT")
        else:
            o.data.uv_layers[0].name = "UVMap"

def join_part(name):
    obs = [o for o in bpy.data.objects if o.get("part") == name]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
        if o.type == "CURVE":
            bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target="MESH")
    obs = [o for o in bpy.data.objects if o.get("part") == name]
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.convert(target="MESH")  # applies remaining modifiers
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = name; ob.data.name = name
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    return ob

PARTS = ["BackCover", "Baseboard", "Coreboard", "Shell", "Screen", "CameraModule"]
ensure_uvs()
objs = {p: join_part(p) for p in PARTS}
for ob in objs.values():
    for poly in ob.data.polygons: poly.use_smooth = False
    if hasattr(ob.data, "set_sharp_from_angle"): ob.data.set_sharp_from_angle(angle=math.radians(35))

# ------------------------------------------------------------------ export (mm -> cm units)
for ob in objs.values():
    ob.select_set(True)
bpy.ops.object.select_all(action="SELECT")
for ob in objs.values():
    ob.location *= .1; ob.scale = (.1, .1, .1)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
glb = os.path.join(OUT, "mosaico.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                          export_image_format="JPEG", export_jpeg_quality=88, export_yup=True)
print("EXPORTED", glb, os.path.getsize(glb))

# ------------------------------------------------------------------ preview render (optional)
if "--render" in ARGS:
    world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .9
    for loc, e in [((30, -30, 40), 2500), ((-30, -10, 25), 900), ((0, 40, 30), 700)]:
        L = bpy.data.lights.new("l", "AREA"); L.energy = e * .01; L.size = 3
        lo = bpy.data.objects.new("l", L); scene.collection.objects.link(lo); lo.location = Vector(loc) * .1
        lo.rotation_euler = (Vector((0, 0, 0)) - lo.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = 15
    cam.location = (9, -9, 9); cam.rotation_euler = (Vector((0, 0, .6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try: scene.render.engine = eng; break
        except Exception: pass
    if scene.render.engine == "CYCLES": scene.cycles.samples = 48
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
    scene.render.film_transparent = False
    def shot(name, explode):
        offs = {"BackCover": 0, "Baseboard": 1.6, "Coreboard": 3.2, "Shell": 4.8, "Screen": 6.6}
        base = {k: objs[k].location.copy() for k in objs}
        for k, dz in offs.items(): objs[k].location.z = base[k].z + dz * explode
        objs["CameraModule"].location.x = base["CameraModule"].x - 2.2 * explode
        scene.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
        for k in objs: objs[k].location = base[k]
    cam.data.ortho_scale = 11; shot("preview_assembled.png", 0)
    cam.data.ortho_scale = 17; cam.location = (9, -9, 12); shot("preview_exploded.png", 1)
    print("RENDERED with", scene.render.engine)
