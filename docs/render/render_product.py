"""RemoteButton の製品写真を Blender (Cycles) で書き出す。

先に prepare_models.py で build/ にモデルを用意しておくこと（README.md 参照）。

    blender -b -P render_product.py -- [--shots hero,exploded,open,pcb] [--samples 160] [--res 1600x1067]
    # または pip の bpy モジュールで
    python3 render_product.py -- --shots hero

出力: docs/images/render_<shot>.png
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
OUT = os.path.abspath(os.path.join(HERE, "..", "images"))
MM = 0.001

# LED の色（ファームウェアの「PC 電源 ON」= 緑）
LED_COLOR = (0.15, 1.0, 0.35)


# ---------------------------------------------------------------------------
# 引数
# ---------------------------------------------------------------------------
def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = {"shots": "hero,exploded,open,pcb", "samples": 160, "res": "1600x1067"}
    for i in range(0, len(argv) - 1, 2):
        a[argv[i].lstrip("-")] = argv[i + 1]
    a["shots"] = a["shots"].split(",")
    a["samples"] = int(a["samples"])
    a["res"] = tuple(int(v) for v in a["res"].split("x"))
    return a


# ---------------------------------------------------------------------------
# マテリアル
# ---------------------------------------------------------------------------
def principled(name, color, rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def mat_pla(name="PLA white"):
    """白い PLA：表面下散乱で LED の光がにじむ。側面に積層痕のバンプ"""
    m = principled(name, (0.93, 0.93, 0.91), rough=0.48,
                   **{"Subsurface Weight": 1.0, "Subsurface Scale": 1.2 * MM,
                      "Subsurface Radius": (1.0, 0.9, 0.75), "Specular IOR Level": 0.35})
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.wave_profile = "SIN"
    period = 0.2 * MM  # 積層ピッチ 0.2 mm
    wave.inputs["Scale"].default_value = 2 * math.pi / (20 * period)
    wave.inputs["Distortion"].default_value = 0.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.02 * MM
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_led():
    m = principled("LED lens", (0.9, 1.0, 0.92), rough=0.15,
                   **{"Transmission Weight": 0.6, "IOR": 1.5,
                      "Emission Color": (*LED_COLOR, 1.0), "Emission Strength": 6.0})
    return m


MATS = {}


def board_mats():
    MATS["gold"] = principled("ENIG gold", (1.0, 0.78, 0.42), rough=0.22, metal=1.0)
    MATS["tin"] = principled("Tin", (0.82, 0.82, 0.8), rough=0.28, metal=1.0)
    MATS["copper"] = principled("Copper", (0.95, 0.6, 0.4), rough=0.3, metal=1.0)
    MATS["mask"] = principled("Solder mask", (0.02, 0.16, 0.07), rough=0.28,
                              **{"Coat Weight": 0.5, "Coat Roughness": 0.1})
    MATS["silk"] = principled("Silkscreen", (0.92, 0.92, 0.9), rough=0.7)
    MATS["fr4"] = principled("FR4", (0.45, 0.38, 0.22), rough=0.6)
    MATS["black"] = principled("Black plastic", (0.015, 0.015, 0.017), rough=0.38)
    MATS["res"] = principled("Resistor body", (0.55, 0.72, 0.85), rough=0.35)
    MATS["led"] = mat_led()
    MATS["xiao_pcb"] = principled("XIAO PCB", (0.012, 0.012, 0.014), rough=0.45)
    MATS["shield"] = principled("Shield", (0.85, 0.86, 0.88), rough=0.18, metal=1.0,
                                **{"Anisotropic": 0.4})


def classify(color, alpha):
    r, g, b = color[:3]
    if b > 0.3 and r < 0.1:
        return "led"
    if r + g + b < 0.2:
        return "black"
    if abs(r - 0.75) < 0.03 and abs(g - 0.46) < 0.03:
        return "res"
    if abs(r - 0.71) < 0.03 and abs(g - 0.5) < 0.03:
        return "gold"
    if abs(r - 0.7) < 0.05 and g > 0.55 and b < 0.05:
        return "gold"
    if abs(g - 0.2) < 0.03 and abs(r - 0.08) < 0.03:
        return "mask"
    if r > 0.95 and g > 0.95:
        return "silk"
    if abs(r - 0.3) < 0.02 and abs(g - 0.3) < 0.02:
        return "fr4"
    return "tin"


def restyle(obj):
    for slot in obj.material_slots:
        m = slot.material
        if m is None or m.name in [v.name for v in MATS.values()]:
            continue
        b = m.node_tree.nodes.get("Principled BSDF")
        col = b.inputs["Base Color"].default_value
        slot.material = MATS[classify(col, b.inputs["Alpha"].default_value)]


# ---------------------------------------------------------------------------
# 読み込み
# ---------------------------------------------------------------------------
def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def load_pcb():
    """基板（色なしの部品）を読み、部品は個別モデル（色つき）に差し替える"""
    objs = import_glb(os.path.join(BUILD, "pcb.glb"))
    refs = json.load(open(os.path.join(BUILD, "refs.json")))
    root = bpy.data.objects.new("PCB", None)
    bpy.context.scene.collection.objects.link(root)
    cache = {}
    parts = []
    for o in objs:
        if o.type != "MESH":
            continue
        ref, _, idx = o.name.partition(".")
        idx = int(idx) if idx.isdigit() else 0
        if ref in refs and idx < len(refs[ref]):
            model = refs[ref][idx]
            if model not in cache:
                cache[model] = [m for m in import_glb(os.path.join(BUILD, "models", model + ".glb")) if m.type == "MESH"]
                for m in cache[model]:
                    m.hide_render = True
                    m.hide_viewport = True
            for src in cache[model]:
                new = src.copy()
                bpy.context.scene.collection.objects.link(new)
                new.parent = None
                new.matrix_world = o.matrix_world @ src.matrix_world
                new.hide_render = new.hide_viewport = False
                new.name = f"{ref}:{model}"
                parts.append(new)
            o.hide_render = o.hide_viewport = True
        else:
            o.name = "board:" + o.name
            parts.append(o)
    for p in parts:
        mw = p.matrix_world.copy()
        p.parent = root
        p.matrix_world = mw
        if p.name.startswith("U1:XIAO"):
            style_xiao(p)
        else:
            restyle(p)
        for poly in p.data.polygons:
            poly.use_smooth = True
    return root


def style_xiao(o):
    """XIAO の簡易モデル（単一ソリッド）を高さ・位置で塗り分ける"""
    o.data = o.data.copy()
    o.data.materials.clear()
    for k in ("gold", "xiao_pcb", "shield"):
        o.data.materials.append(MATS[k])
    mw = o.matrix_world
    zs = [(mw @ v.co).z for v in o.data.vertices]
    xs = [(mw @ v.co).x for v in o.data.vertices]
    zmin, zmax = min(zs), max(zs)
    pcb_bot = zmax - 4.4 * MM
    pcb_top = pcb_bot + 1.2 * MM
    for p in o.data.polygons:
        c = mw @ p.center
        if c.z < pcb_bot - 0.05 * MM:
            p.material_index = 0
        elif c.z < pcb_top + 0.05 * MM and abs(p.normal.z) < 0.5 or c.z < pcb_top - 0.05 * MM:
            p.material_index = 1
        elif abs(c.z - pcb_top) < 0.05 * MM:
            p.material_index = 1
        else:
            p.material_index = 2


def load_stl(path, name, mat):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path, global_scale=MM)
    o = [x for x in bpy.data.objects if x not in before][0]
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat)
    # 平面は平らに、曲面はなめらかに
    o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


# ---------------------------------------------------------------------------
# スタジオ
# ---------------------------------------------------------------------------
def cyclorama(color, rough=0.6, size=1.2, radius=0.25):
    """床から壁へなめらかに曲がるホリゾント"""
    prof = []
    for i in range(0, 25):
        prof.append((-size + i * (size - 0.0) / 24, 0.0))
    for i in range(1, 17):
        a = math.radians(90 * i / 16)
        prof.append((radius * math.sin(a), radius * (1 - math.cos(a))))
    prof = [(y, z) for y, z in prof]
    prof.append((radius, size))
    bm = bmesh.new()
    half = size * 1.5
    rows = []
    for y, z in prof:
        rows.append([bm.verts.new((-half, y, z)), bm.verts.new((half, y, z))])
    for a, b in zip(rows, rows[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))
    me = bpy.data.meshes.new("Cyclorama")
    bm.to_mesh(me)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Cyclorama", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(principled("Backdrop", color, rough=rough))
    return o


def area_light(name, loc, target, size, power, color=(1, 1, 1), shape="RECTANGLE", size_y=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y or size
    ld.energy = power
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def point_light(name, loc, power, color, radius=1.0 * MM):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.color = color
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def look_at(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=85, fstop=None, focus=None):
    cd = bpy.data.cameras.new("Camera")
    cd.lens = lens
    cd.clip_start = 2 * MM
    cd.clip_end = 20
    o = bpy.data.objects.new("Camera", cd)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


def setup_render(samples, res):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 12
    sc.cycles.transmission_bounces = 12
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.threads_mode = "AUTO"


def world(color, strength):
    w = bpy.data.worlds.new("World")
    w.color = color
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


# ---------------------------------------------------------------------------
# シーン
# ---------------------------------------------------------------------------
def build_device(p, lid_dz=None, pcb_dz=0.0, with_lid=True):
    """ケース・基板・LED の光を組み立てた位置に置く。戻り値は {名前: obj}"""
    board_mats()
    pla = mat_pla()
    base = load_stl(os.path.join(BUILD, "case_base.stl"), "Case base", pla)
    objs = {"base": base}
    if with_lid:
        lid = load_stl(os.path.join(BUILD, "case_lid.stl"), "Case lid", pla)
        lid.location.z += (lid_dz or 0.0)
        objs["lid"] = lid
    pcb = load_pcb()
    pcb.location.z = p["PCB_Z0"] * MM + pcb_dz
    objs["pcb"] = pcb
    # LED の内側に小さな点光源（レンズの発光だけだとケースを透かす光が弱い）
    led_z = (p["PCB_Z1"] + p["LED_TOP_ABOVE_PCB"] - 3.0) * MM + pcb_dz
    objs["led"] = point_light("LED glow", (p["LED_X"] * MM, p["LED_Y"] * MM, led_z), 0.12, LED_COLOR, radius=1.5 * MM)
    return objs


def center_xy(p):
    return Vector((p["PCB_W"] / 2 * MM, p["PCB_D"] / 2 * MM, 0))


def shot_hero(p, a):
    """組み立てた状態。暗いスタジオで LED が蓋と前面から透ける"""
    reset()
    setup_render(a["samples"], a["res"])
    world((0.01, 0.011, 0.013), 1.0)
    objs = build_device(p)
    objs["led"].data.energy = 1.3
    c = center_xy(p)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.type in ("MESH", "EMPTY", "LIGHT"):
            o.location -= Vector((c.x, c.y, 0))
    cyclorama((0.035, 0.037, 0.042), rough=0.45, radius=0.3).location.y = 0.12
    area_light("Key", (-0.22, -0.18, 0.26), (0, 0, 0.012), 0.22, 2.2, (1.0, 0.97, 0.93))
    area_light("Fill", (0.25, -0.2, 0.06), (0, 0, 0.015), 0.3, 0.35, (0.85, 0.9, 1.0))
    area_light("Rim", (0.12, 0.25, 0.14), (0, 0, 0.02), 0.06, 3.0, (0.8, 0.88, 1.0), size_y=0.4)
    camera((0.135, -0.205, 0.095), (0.0, 0.002, 0.014), lens=85, fstop=11,
           focus=(0.005, -0.018, 0.015))
    render("hero")


def shot_exploded(p, a):
    """分解図：本体・基板・蓋を縦に離して浮かせる"""
    reset()
    setup_render(a["samples"], a["res"])
    world((0.75, 0.77, 0.8), 0.05)
    objs = build_device(p, lid_dz=62 * MM, pcb_dz=34 * MM)
    objs["led"].data.energy = 0.05
    c = center_xy(p)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.type in ("MESH", "EMPTY", "LIGHT"):
            o.location -= Vector((c.x, c.y, 0))
    cyclorama((0.42, 0.44, 0.48), rough=0.7, radius=0.35).location.y = 0.16
    area_light("Key", (-0.25, -0.2, 0.32), (0, 0, 0.04), 0.3, 3.0, (1.0, 0.97, 0.94))
    area_light("Fill", (0.3, -0.15, 0.12), (0, 0, 0.04), 0.35, 0.8, (0.88, 0.93, 1.0))
    area_light("Rim", (0.05, 0.3, 0.25), (0, 0, 0.04), 0.4, 2.0, (1, 1, 1), size_y=0.08)
    camera((0.24, -0.32, 0.17), (0.0, 0.0, 0.05), lens=75, fstop=16)
    render("exploded")


def shot_open(p, a):
    """蓋を外して基板が収まっている様子"""
    reset()
    setup_render(a["samples"], a["res"])
    world((0.01, 0.011, 0.013), 1.0)
    objs = build_device(p, with_lid=False)
    objs["led"].data.energy = 0.04
    c = center_xy(p)
    for o in bpy.context.scene.objects:
        if o.parent is None and o.type in ("MESH", "EMPTY", "LIGHT"):
            o.location -= Vector((c.x, c.y, 0))
    cyclorama((0.035, 0.037, 0.042), rough=0.45, radius=0.3).location.y = 0.12
    area_light("Key", (-0.12, -0.1, 0.3), (0, 0, 0.01), 0.2, 2.2, (1.0, 0.97, 0.93))
    area_light("Fill", (0.2, -0.15, 0.15), (0, 0, 0.01), 0.3, 0.5, (0.85, 0.9, 1.0))
    area_light("Rim", (0.0, 0.25, 0.2), (0, 0, 0.02), 0.3, 2.0, (0.8, 0.88, 1.0), size_y=0.06)
    camera((0.075, -0.14, 0.2), (0.001, 0.0, 0.008), lens=75, fstop=8)
    render("open")


def shot_pcb(p, a):
    """基板のアップ：低い角度、浅い被写界深度"""
    reset()
    setup_render(a["samples"], a["res"])
    world((0.01, 0.011, 0.013), 1.0)
    board_mats()
    pcb = load_pcb()
    pcb.location = Vector((-p["PCB_W"] / 2 * MM, -p["PCB_D"] / 2 * MM, 0.0))
    pcb.location.z = 2.0 * MM  # 裏のリードが床にめり込まないよう少し浮かせる
    lx = (p["LED_X"] - p["PCB_W"] / 2) * MM
    ly = (p["LED_Y"] - p["PCB_D"] / 2) * MM
    point_light("LED glow", (lx, ly, (2.0 + p["PCB_Z1"] - p["PCB_Z0"] + 6.5) * MM), 0.04, LED_COLOR, radius=1.2 * MM)
    floor = cyclorama((0.02, 0.021, 0.024), rough=0.25, radius=0.3)
    floor.location.y = 0.12
    area_light("Key", (-0.15, -0.05, 0.2), (0, 0, 0), 0.15, 1.8, (1.0, 0.96, 0.92))
    area_light("Rim", (0.12, 0.2, 0.06), (0, 0, 0.004), 0.05, 2.5, (0.75, 0.85, 1.0), size_y=0.3)
    area_light("Fill", (0.2, -0.15, 0.08), (0, 0, 0), 0.25, 0.3, (0.85, 0.9, 1.0))
    camera((0.11, -0.12, 0.075), (0.0, 0.0, 0.006), lens=85, fstop=5.6,
           focus=(lx + 2 * MM, ly, 0.008))
    render("pcb")


def render(name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"render_{name}.png")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path)


SHOTS = {"hero": shot_hero, "exploded": shot_exploded, "open": shot_open, "pcb": shot_pcb}

if __name__ == "__main__":
    args = parse_args()
    params = json.load(open(os.path.join(BUILD, "params.json")))
    for s in args["shots"]:
        SHOTS[s](params, args)
