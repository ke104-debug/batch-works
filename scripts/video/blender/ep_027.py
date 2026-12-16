"""動画027 This Boat Takes 4 Failures to Cross the Lake。Cycles で描く。

ep_choco_real.py のアーキテクチャを踏襲した手作り回。
使い方: blender -b -P ep_027.py -- <beats.json> <出力フォルダ> [preview|FRAME_START-FRAME_END]
素材は scripts/video/assets/ に置く（blender-real.yml が取得する sky.hdr / grass / wood のみ前提）。
無ければ空はBlender内蔵の空で代える。水は不透明マテリアル＋アニメするバンプで「液体」と読ませる。
"""
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
BEATS = json.load(open(ARGS[0]))
OUT = Path(ARGS[1])
MODE = ARGS[2] if len(ARGS) > 2 else "full"
FPS = 24
W, H = 540, 960
random.seed(27)
ASSETS = Path("scripts/video/assets").resolve()
B = {b["name"]: b for b in BEATS["beats"]}


def F(sec):
    return int(round(sec * FPS)) + 1


def start(name):
    return F(B[name]["start"])


def end(name):
    b = B[name]
    nxt = [x for x in BEATS["beats"] if x["start"] > b["start"]]
    return F(nxt[0]["start"]) - 1 if nxt else F(BEATS["total"])


def at(name, word, extra=0.0):
    b = B[name]
    i = b["text"].find(word)
    i = 0 if i < 0 else i
    return F(b["start"] + b["dur"] * i / max(len(b["text"]), 1) + extra)


LAST = F(BEATS["total"])

# ---------------------------------------------------------------- 描画の設定
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 10
sc.cycles.adaptive_threshold = 0.05
sc.render.use_persistent_data = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 4
import os
GPU = os.environ.get("WHYIN60_GPU") == "1"
if GPU:
    W, H = int(os.environ.get("WHYIN60_W", 720)), int(os.environ.get("WHYIN60_H", 1280))
    sc.cycles.samples = int(os.environ.get("WHYIN60_SAMPLES", 20))
    cp = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            cp.compute_device_type = kind
            cp.get_devices()
            if any(d.type == kind for d in cp.devices):
                break
        except Exception:
            pass
    for d in cp.devices:
        d.use = d.type != "CPU"
    sc.cycles.device = "GPU"
    print("GPU devices", [(d.name, d.type, d.use) for d in cp.devices])
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, LAST
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.3
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
wn = world.node_tree
bg = wn.nodes.get("Background")
hdr = ASSETS / "sky.hdr"
if hdr.exists():
    env = wn.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(hdr))
    mp = wn.nodes.new("ShaderNodeMapping")
    tc = wn.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
    wn.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    wn.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    wn.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
else:
    sky = wn.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(40)
    sky.sun_rotation = math.radians(210)
    wn.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35
sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = 3.2
sun_d.angle = math.radians(3)
sun_d.color = (1.0, 0.96, 0.9)
sun = bpy.data.objects.new("sun", sun_d)
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30))

# ---------------------------------------------------------------- 材質
MATS = {}


def pbr(name, color, rough=0.5, metal=0.0, sss=0.0, tex=None, tex_scale=1.0, emit=0.0, coat=0.0, tint=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.02, 0.008, 0.005)
    if coat:
        p.inputs["Coat Weight"].default_value = coat
    if emit:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = emit
    if tex:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (tex_scale,) * 3
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        diff = ASSETS / f"{tex}_diff.jpg"
        if diff.exists():
            im = nt.nodes.new("ShaderNodeTexImage")
            im.image = bpy.data.images.load(str(diff))
            nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
            mx = nt.nodes.new("ShaderNodeMixRGB")
            mx.blend_type = "MULTIPLY"
            mx.inputs["Fac"].default_value = 1.0 if tint else 0.0
            mx.inputs["Color2"].default_value = (*(tint or (1, 1, 1)), 1)
            nt.links.new(im.outputs["Color"], mx.inputs["Color1"])
            nt.links.new(mx.outputs["Color"], p.inputs["Base Color"])
            nor = ASSETS / f"{tex}_nor.jpg"
            if nor.exists():
                ni = nt.nodes.new("ShaderNodeTexImage")
                ni.image = bpy.data.images.load(str(nor))
                ni.image.colorspace_settings.name = "Non-Color"
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nt.links.new(mp.outputs["Vector"], ni.inputs["Vector"])
                nt.links.new(ni.outputs["Color"], nm.inputs["Color"])
                nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
        else:
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 12.0
            nz.inputs["Detail"].default_value = 8.0
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = (color[0] * 0.6, color[1] * 0.6, color[2] * 0.6, 1)
            ramp.color_ramp.elements[1].color = (*color, 1)
            nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
            nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    MATS[name] = m
    return m


def water_mat():
    """§11対策: 完全透明にしない。濃い青緑＋反射コート＋動くノイズバンプで水面と読ませる。"""
    m = bpy.data.materials.new("water")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (0.03, 0.17, 0.25, 1)
    p.inputs["Roughness"].default_value = 0.07
    p.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.22, 0.22, 0.22)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.6
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.75
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.55
    bmp.inputs["Distance"].default_value = 0.6
    nt.links.new(nz.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], p.inputs["Normal"])
    try:  # 波の流れ: マッピング位置を全編でゆっくり流す
        mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=1)
        mp.inputs["Location"].default_value = (0.0, 2.4, 0.0)
        mp.inputs["Location"].keyframe_insert("default_value", frame=LAST)
    except Exception as e:
        print("water drift key failed", e)
    return m


M_WOOD = pbr("wood", (0.45, 0.3, 0.18), 0.55, tex="wood", tex_scale=1.5)
M_WOOD_DARK = pbr("wood_dark", (0.3, 0.19, 0.1), 0.7, tex="wood", tex_scale=1.2)
M_GRASS = pbr("grass", (0.22, 0.4, 0.12), 0.9, tex="grass", tex_scale=0.12, tint=(0.55, 1.25, 0.35))
M_SAND = pbr("sand", (0.62, 0.52, 0.34), 0.95)
M_WATER = water_mat()
M_FOAM = pbr("foam", (0.9, 0.95, 0.97), 0.35, coat=0.6)
M_STONE = pbr("stone", (0.23, 0.25, 0.29), 0.95)
M_PITCH = pbr("pitch", (0.04, 0.03, 0.03), 0.25, coat=0.5)
M_ROPE = pbr("rope", (0.42, 0.32, 0.18), 0.9)
M_CLOTH = pbr("cloth", (0.92, 0.9, 0.85), 0.9)
M_STEEL = pbr("steel", (0.8, 0.8, 0.82), 0.22, metal=1.0)
M_DARK = pbr("darkmetal", (0.05, 0.05, 0.05), 0.4, metal=0.6)
M_SKIN = pbr("skin", (0.78, 0.53, 0.4), 0.5, sss=0.15)
M_HAIR = pbr("hair", (0.06, 0.04, 0.03), 0.6)
M_SHIRT = pbr("shirt", (0.62, 0.08, 0.07), 0.85)
M_JEANS = pbr("jeans", (0.12, 0.18, 0.32), 0.85)
M_SHOE = pbr("shoe", (0.9, 0.9, 0.9), 0.6)
M_EYE = pbr("eye", (0.02, 0.02, 0.02), 0.2)
M_TRUNK = pbr("trunk", (0.25, 0.17, 0.1), 0.9)
M_LEAF = pbr("leaf", (0.12, 0.3, 0.08), 0.8)
M_WHITE = pbr("white", (0.9, 0.9, 0.88), 0.5)
M_ORANGE = pbr("orange", (0.9, 0.5, 0.08), 0.5)


def _obj(name, mat, parent=None, loc=None):
    o = bpy.context.object
    o.name = name
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
        if loc is not None:
            o.location = loc
    return o


def box(name, loc, size, mat, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bv", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return _obj(name, mat, parent, loc)


def cyl(name, loc, r, depth, mat, rot=(0, 0, 0), verts=32, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    if bevel:
        mod = o.modifiers.new("bv", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = "ANGLE"
    return _obj(name, mat, parent, loc)


def sphere(name, loc, r, mat, parent=None, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.shade_smooth()
    return _obj(name, mat, parent, loc)


def capsule(name, length, r, mat, parent=None, loc=(0, 0, 0)):
    """下向きに伸びる丸い棒。親の原点が上端。"""
    par = bpy.data.objects.new(name, None)
    sc.collection.objects.link(par)
    if parent:
        par.parent = parent
    par.location = loc
    cyl(name + "_c", (0, 0, -length / 2), r, length, mat, parent=par, verts=20)
    sphere(name + "_e", (0, 0, -length), r, mat, parent=par, seg=16)
    return par


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    sc.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.location = loc
    return o


def key(o, frame, loc=None, rot=None, scale=None, interp=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=frame)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        o.scale = scale if isinstance(scale, (list, tuple)) else (scale,) * 3
        o.keyframe_insert("scale", frame=frame)
    if interp and o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if int(kp.co.x) == frame:
                    kp.interpolation = interp


def show(objs, f0, f1):
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    for o in objs:
        for c in [o] + list(o.children_recursive):
            c.hide_render = True
            c.keyframe_insert("hide_render", frame=1)
            c.hide_render = False
            c.keyframe_insert("hide_render", frame=max(f0, 1))
            c.hide_render = True
            c.keyframe_insert("hide_render", frame=f1 + 1)


def bob(o, f0, f1, base_loc, base_rot=(0, 0, 0), amp=1.0, period=36):
    """水上の浮き沈み。船と「乗っているキャラ」に同じ位相で使うための共通関数。"""
    f = f0
    while f <= f1:
        ph = 2 * math.pi * (f - f0) / period
        key(o, f, loc=(base_loc[0], base_loc[1], base_loc[2] + 0.045 * amp * math.sin(ph)),
            rot=(base_rot[0] + math.radians(1.1) * amp * math.sin(ph + 0.7),
                 base_rot[1] + math.radians(0.9) * amp * math.sin(ph * 0.8),
                 base_rot[2]))
        f += 12
    key(o, f1, loc=base_loc, rot=base_rot)


def splash(x, y, f0, n=9, spread=0.45, h=0.75, z0=0.0):
    """水しぶき。小球が放物線で飛んで落ちる（choco の crumb/drip と同じ流儀）。"""
    for i in range(n):
        s_ = sphere(f"splash_{x}_{y}_{f0}_{i}", (0, 0, 0), random.uniform(0.02, 0.045), M_FOAM, seg=10)
        dx, dy = random.uniform(-spread, spread), random.uniform(-spread, spread)
        key(s_, f0, loc=(x, y, z0 + 0.05), scale=0.6)
        key(s_, f0 + 6, loc=(x + dx * 0.6, y + dy * 0.6, z0 + h * random.uniform(0.7, 1.15)), scale=1.0)
        key(s_, f0 + 12, loc=(x + dx, y + dy, z0 + 0.02), scale=0.8)
        show(s_, f0, f0 + 12)


# ---------------------------------------------------------------- セット 湖と両岸
water = box("water", (0, 30, -0.03), (150, 80, 0.06), M_WATER)  # 不透明な水面 z=0
shore = box("shore", (0, -5.75, -0.05), (90, 18.5, 0.6), M_GRASS)  # 手前の岸 地面 z=0.25
sand = box("sand", (0, 3.1, 0.02), (90, 3.2, 0.34), M_SAND)        # 水際の砂
farshore = box("farshore", (0, 44, -0.05), (90, 14, 0.6), M_GRASS)  # 対岸 地面 z=0.25
for sx, hx in ((-17, 11), (16, 13)):
    sphere(f"hill{sx}", (sx, 54, -3.5), hx, M_GRASS, scale=(1.3, 1.0, 0.55), seg=24)
foam = box("foamline", (0, 3.6, 0.015), (90, 0.35, 0.012), M_FOAM)
for f_ in range(1, LAST, 48):  # 汀の泡がゆっくり寄せて返す
    key(foam, f_, loc=(0, 3.6 + 0.18 * math.sin(f_ / 22.0), 0.015))


def tree(name, x, y, hgt):
    tr = empty(name, (x, y, 0))
    cyl(name + "_trunk", (0, 0, hgt * 0.25), 0.17, hgt * 0.5, M_TRUNK, parent=tr, verts=10)
    for j in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=hgt * random.uniform(0.22, 0.3),
                                              location=(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6),
                                                        hgt * random.uniform(0.55, 0.85)))
        lf = bpy.context.object
        bpy.ops.object.shade_smooth()
        _obj(f"{name}_leaf{j}", M_LEAF, tr, None)
    return tr


for i in range(10):  # 手前の岸の木（左右に散らす）
    x = random.choice([-1, 1]) * random.uniform(5, 22)
    tree(f"treeN{i}", x, random.uniform(-3.5, 1.5), random.uniform(3.5, 6.5))
for i in range(12):  # 対岸の木（背景として常時フレームに入る）
    tree(f"treeF{i}", random.uniform(-24, 24), random.uniform(39.5, 47), random.uniform(4.0, 7.5))
for i in range(7):  # 水際の岩
    sphere(f"rock{i}", (random.uniform(-14, 14), random.uniform(2.2, 3.4), 0.1),
           random.uniform(0.25, 0.55), M_STONE, scale=(1, 0.8, 0.6), seg=12)

# ---------------------------------------------------------------- 人物 実物大 赤いシャツとジーンズ
HERO = (0.9, 0.9, 0.25)
hero = empty("hero", HERO)
hips = empty("hips", (0, 0, 0.9), hero)
for side, x in (("L", 0.1), ("R", -0.1)):
    capsule(f"leg{side}", 0.82, 0.07, M_JEANS, hips, (x, 0, 0))
    box(f"shoe{side}", (x, -0.04, 0.04), (0.11, 0.26, 0.08), M_SHOE, hero, bevel=0.02)
cyl("torso", (0, 0, 1.17), 0.19, 0.56, M_SHIRT, parent=hero, bevel=0.06)
bpy.data.objects["torso"].scale = (1.0, 0.65, 1.0)
cyl("neck", (0, 0, 1.49), 0.055, 0.1, M_SKIN, parent=hero)
head = empty("head", (0, 0, 1.62), hero)
sphere("skull", (0, 0, 0), 0.105, M_SKIN, head, scale=(0.95, 1.0, 1.18))
sphere("hair", (0, 0.015, 0.035), 0.108, M_HAIR, head, scale=(0.98, 1.03, 1.08))
for x in (-0.035, 0.035):
    sphere(f"eye{x}", (x, -0.093, 0.015), 0.012, M_EYE, head)
    box(f"brow{x}", (x, -0.098, 0.045), (0.03, 0.006, 0.007), M_HAIR, head)
sphere("nose", (0, -0.105, -0.01), 0.016, M_SKIN, head, scale=(1, 1, 1.3))
mouth = box("mouth", (0, -0.1, -0.055), (0.035, 0.006, 0.006), pbr("lip", (0.45, 0.15, 0.12), 0.5), head)
mouth_o = sphere("mouth_o", (0, -0.1, -0.06), 0.018, pbr("mouth_in", (0.2, 0.03, 0.03), 0.5), head, scale=(1, 0.5, 1.3))


def shoulder(name, x):
    s = empty(name, (x, 0, 1.4), hero)
    capsule(name + "_up", 0.3, 0.055, M_SHIRT, s, (0, 0, 0))
    capsule(name + "_lo", 0.27, 0.045, M_SKIN, s, (0, 0, -0.3))
    sphere(name + "_hand", (0, 0, -0.6), 0.048, M_SKIN, s, scale=(0.8, 1, 1.2))
    return s


armR = shoulder("armR", -0.24)
armL = shoulder("armL", 0.24)
R_REST, R_WORK, R_HOLD, R_UP = (0, math.radians(8), 0), (0, math.radians(43), 0), (0, math.radians(75), 0), (0, math.radians(160), 0)
L_REST = (0, math.radians(-8), 0)
HAND = -0.6
key(armR, 1, rot=R_REST)
key(armL, 1, rot=L_REST)
key(hero, 1, loc=HERO)
mouth_o.hide_render = True
mouth_o.keyframe_insert("hide_render", frame=1)


def surprised(f0, f1):
    for o, v0, v1 in ((mouth_o, False, True), (mouth, True, False)):
        o.hide_render = v0
        o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = v1
        o.keyframe_insert("hide_render", frame=f1 + 1)
    key(head, f0, rot=(0, 0, 0))
    key(head, f0 + 4, rot=(math.radians(-12), 0, 0))
    key(head, f1, rot=(math.radians(-12), 0, 0))
    key(head, f1 + 4, rot=(0, 0, 0))


def arm(o, f, rot):
    key(o, f, rot=rot)


# ---------------------------------------------------------------- 小物と船の部品
def barrel(name, loc, parent=None):
    par = empty(name, loc, parent)
    cyl(name + "_body", (0, 0, 0), 0.3, 0.85, M_WOOD, parent=par, verts=20, bevel=0.02)
    for dz in (-0.26, 0.26):
        cyl(name + f"_band{dz}", (0, 0, dz), 0.308, 0.045, M_DARK, parent=par, verts=20)
    return par


def held(name, build):
    """右手に持たせる道具。choco の spatula と同じ流儀で armR の子にする。"""
    par = empty(name, (0, 0, 0))
    par.parent = armR
    par.location = (0, -0.01, HAND - 0.05)
    build(par)
    return par


def _adze(par):
    cyl("adze_h", (0, 0, -0.16), 0.02, 0.34, M_WOOD_DARK, parent=par, verts=10)
    box("adze_b", (0, -0.03, -0.34), (0.16, 0.025, 0.05), M_STEEL, par, bevel=0.004)


def _hammer(par):
    cyl("ham_h", (0, 0, -0.14), 0.018, 0.3, M_WOOD_DARK, parent=par, verts=10)
    box("ham_b", (0, 0, -0.3), (0.13, 0.05, 0.05), M_DARK, par, bevel=0.004)


def _ladle(par):
    cyl("lad_h", (0, 0, -0.15), 0.016, 0.32, M_WOOD_DARK, parent=par, verts=10)
    sphere("lad_c", (0, 0, -0.32), 0.045, M_DARK, parent=par, scale=(1, 1, 0.6), seg=12)


def _paddle(par):
    cyl("pad_h", (0, 0, -0.3), 0.02, 0.65, M_WOOD, parent=par, verts=10)
    box("pad_b", (0, 0, -0.72), (0.11, 0.02, 0.3), M_WOOD, par, bevel=0.01)


adze = held("adze", _adze)
hammer = held("hammer", _hammer)
ladle = held("ladle", _ladle)
paddle = held("paddle", _paddle)
bucket = empty("bucket", (0, 0, 0))
bucket.parent = armR
bucket.location = (0, -0.02, HAND - 0.12)
cyl("bucket_body", (0, 0, -0.1), 0.11, 0.2, M_WOOD, parent=bucket, verts=16)
cyl("bucket_in", (0, 0, -0.005), 0.095, 0.01, M_WATER, parent=bucket, verts=16)

# 段階1 いかだ（丸太4本＋縄）。失敗で丸太がバラけるので丸太は個別にキーする
raft = empty("raft", (0, 2.6, 0.32))
raft_logs = []
for i, dx in enumerate((-0.45, -0.15, 0.15, 0.45)):
    lg = cyl(f"raftlog{i}", (dx, 0, 0), 0.14, 3.0, M_WOOD, rot=(math.radians(90), 0, 0), parent=raft, verts=14)
    raft_logs.append(lg)
for dy in (-1.1, 1.1):
    box(f"raftrope{dy}", (0, dy, 0.15), (1.25, 0.09, 0.05), M_ROPE, raft, bevel=0.01)
show(raft, 1, end("f1"))

# 段階2 丸木舟（太丸太＋彫り込み）。w1 は岸で彫る所から
dugout = empty("dugout", (0, 0.7, 0.62))
cyl("dug_log", (0, 0, 0), 0.34, 4.2, M_WOOD, rot=(math.radians(90), 0, 0), parent=dugout, verts=18)
hollow = box("dug_hollow", (0, 0, 0.16), (0.42, 3.3, 0.2), M_WOOD_DARK, dugout, bevel=0.05)
for dy in (-2.05, 2.05):
    sphere(f"dug_end{dy}", (0, dy, 0), 0.34, M_WOOD, parent=dugout, scale=(1, 0.5, 1), seg=14)
show(dugout, start("w1"), end("f2"))

# 段階3〜5 板張りボート（同一船体に継ぎ目→帆→キールを足していく）
boat = empty("boat", (0, 0.8, 1.02))
hull_parts = []
hull_parts.append(box("hull_bottom", (0, 0, -0.18), (1.9, 4.6, 0.09), M_WOOD, boat, bevel=0.02))
box("hull_floor", (0, 0, 0.03), (1.74, 4.45, 0.05), M_WOOD_DARK, boat, bevel=0.01)  # 水面より上の内底（船内に湖面が見えるのを防ぐ）
for sx in (-1, 1):
    hull_parts.append(box(f"hull_side1_{sx}", (sx * 0.93, 0, 0.02), (0.07, 4.6, 0.34), M_WOOD, boat, bevel=0.015))
    bpy.data.objects[f"hull_side1_{sx}"].rotation_euler = (0, sx * math.radians(14), 0)
    hull_parts.append(box(f"hull_side2_{sx}", (sx * 1.05, 0, 0.32), (0.07, 4.6, 0.3), M_WOOD, boat, bevel=0.015))
    bpy.data.objects[f"hull_side2_{sx}"].rotation_euler = (0, sx * math.radians(22), 0)
for sy in (-1, 1):
    hull_parts.append(box(f"hull_end_{sy}", (0, sy * 2.28, 0.1), (1.85, 0.07, 0.55), M_WOOD, boat, bevel=0.015))
    bpy.data.objects[f"hull_end_{sy}"].rotation_euler = (sy * math.radians(12), 0, 0)
ribs = []
for i, dy in enumerate((-1.5, -0.5, 0.5, 1.5)):
    ribs.append(box(f"rib{i}", (0, dy, -0.05), (1.8, 0.09, 0.3), M_WOOD_DARK, boat, bevel=0.01))
for dy in (-0.9, 0.9):
    hull_parts.append(box(f"bench{dy}", (0, dy, 0.3), (1.7, 0.36, 0.05), M_WOOD, boat, bevel=0.01))
tiller = box("tiller", (0, -2.6, 0.45), (0.07, 0.8, 0.07), M_WOOD_DARK, boat, bevel=0.01)
seams = []
for sx in (-1, 1):
    seams.append(box(f"seam{sx}", (sx * 1.0, 0, 0.16), (0.045, 4.55, 0.05), M_PITCH, boat))
    seams.append(box(f"seam2_{sx}", (sx * 0.9, 0, -0.1), (0.045, 4.55, 0.05), M_PITCH, boat))
sail_g = empty("sail_g", (0, 0, 0), boat)
cyl("mast", (0, 0.4, 2.9), 0.055, 5.2, M_WOOD, parent=sail_g, verts=12)
cyl("boom", (0, -0.75, 0.62), 0.04, 2.5, M_WOOD, rot=(math.radians(90), 0, 0), parent=sail_g, verts=10)
sail_mesh = bpy.data.meshes.new("sail_m")
bm = bmesh.new()
v1 = bm.verts.new((0, 0.38, 5.35))
v2 = bm.verts.new((0, 0.38, 0.7))
v3 = bm.verts.new((0, -1.95, 0.68))
bm.faces.new((v1, v2, v3))
bm.to_mesh(sail_mesh)
bm.free()
sail = bpy.data.objects.new("sail", sail_mesh)
sc.collection.objects.link(sail)
sail.parent = sail_g
sail.data.materials.append(M_CLOTH)
keel = box("keel", (0, 0, -0.62), (0.09, 2.8, 0.75), M_WOOD_DARK, boat, bevel=0.02)
ballast = []
for i, (bx, by) in enumerate(((-0.4, -0.8), (0.35, -0.6), (-0.2, 0.1), (0.4, 0.5), (-0.35, 0.9))):
    ballast.append(sphere(f"bal{i}", (bx, by, -0.02), 0.21, M_STONE, parent=boat, scale=(1, 1, 0.75), seg=12))
trestles = []
for dy in (-1.4, 1.4):
    trestles.append(box(f"trestle{dy}", (0, 0.8 + dy, 0.5), (1.7, 0.18, 0.5), M_WOOD_DARK, bevel=0.01))
show(boat, start("w2"), LAST)
show(seams, start("w3"), LAST)
show(sail_g, start("w4"), LAST)
show([keel] + ballast, start("w5"), LAST)
show(trestles, start("w2"), end("w2"))
barrels = [barrel("bar1", (-0.95, 0.4, 0.68)), barrel("bar2", (-0.3, 0.15, 0.68)), barrel("bar3", (0.42, 0.35, 0.68))]
show(barrels[1:], start("hook"), end("hook"))
show(barrels[1:], start("r3"), end("win"))
show(adze, start("w1"), end("w1"))
show(hammer, start("w2"), end("w2"))
show(ladle, start("w3"), end("w3"))
show(paddle, start("f2"), end("f2"))
show(paddle, start("slow"), end("slow"))
show(bucket, start("f3"), end("f3"))

# show(boat) が子オブジェクト全部に start("w2") の表示キーを打つため、
# 後から個別に登場させたい部品については、そのキーを取り除いて個別の show に任せる
for _o in seams + [sail_g] + list(sail_g.children_recursive) + [keel] + ballast + hull_parts + ribs:
    if _o.animation_data and _o.animation_data.action:
        for _fc in _o.animation_data.action.fcurves:
            if _fc.data_path == "hide_render":
                for _kp in list(_fc.keyframe_points):
                    if int(_kp.co.x) == start("w2"):
                        _fc.keyframe_points.remove(_kp)

# ---------------------------------------------------------------- hook いかだを組む
s, e = start("hook"), end("hook")
f_lash = at("hook", "lashes")
for i, lg in enumerate(raft_logs):
    _ox = lg.location.x
    key(lg, 1, loc=(_ox * 2.6, 0, 0))
    key(lg, f_lash, loc=(_ox, 0, 0))
    key(lg, e, loc=(_ox, 0, 0))
key(hero, 1, loc=(0.9, 0.9, 0.25), rot=(0, 0, math.radians(180)))
key(hero, s, loc=(0.9, 0.9, 0.25), rot=(0, 0, math.radians(180)))
for j in range(0, max(e - s, 1), 7):  # 縄を引く反復
    arm(armR, s + j, (0, math.radians(50 + (8 if j % 14 else -8)), 0))
    arm(armL, s + j, (0, math.radians(-50 - (8 if j % 14 else -8)), 0))
arm(armR, e, R_UP)
arm(armL, e, L_REST)

# ---------------------------------------------------------------- f1 いかだがバラける
s, e = start("f1"), end("f1")
f_roll, f_break = at("f1", "roll"), at("f1", "breaks")
key(raft, s, loc=(0, 4.6, 0.16), rot=(0, 0, 0))
bob(raft, s, f_roll - 1, (0, 4.6, 0.16), amp=0.8)
key(barrels[0], s, loc=(0.2, 4.4, 0.62), rot=(0, 0, 0))
key(hero, s, loc=(0, 4.6, 0.3), rot=(0, 0, math.radians(180)))
key(hero, f_roll - 2, loc=(0, 4.6, 0.3), rot=(0, 0, math.radians(180)))
arm(armR, f_roll, R_UP)
arm(armL, f_roll, (0, math.radians(-160), 0))
for i, lg in enumerate(raft_logs):  # 丸太が転がって離れ、沈む（横倒しの x90° を保ったまま傾ける）
    dx = (i - 1.5) * 0.75
    key(lg, f_roll, loc=(lg.location.x, 0, 0), rot=(math.radians(90), 0, 0))
    key(lg, f_break + 10, loc=(dx, random.uniform(-0.4, 0.6), -0.12),
        rot=(math.radians(90 + 22 + i * 7), math.radians(28 * i), math.radians(12 * i)))
    key(lg, e, loc=(dx * 1.3, random.uniform(-0.6, 0.9), -0.3),
        rot=(math.radians(90 + 38 + i * 9), math.radians(45 * i), math.radians(20 * i)))
key(hero, f_break, loc=(0, 4.6, 0.3), rot=(0, 0, math.radians(180)))
key(hero, f_break + 7, loc=(0, 4.9, -0.55), rot=(math.radians(-55), 0, math.radians(180)))
key(hero, e, loc=(0, 5.1, -0.62), rot=(math.radians(-30), 0, math.radians(180)))
key(barrels[0], f_break, loc=(0.2, 4.4, 0.62))
key(barrels[0], f_break + 8, loc=(1.1, 5.3, -0.25), rot=(math.radians(70), 0, 0))
bob(barrels[0], f_break + 9, end("f2"), (1.1, 5.3, -0.25), (math.radians(70), 0, 0), amp=1.2)
splash(0, 4.8, f_break, n=12, spread=0.8, h=0.9)
surprised(f_roll, e)

# ---------------------------------------------------------------- w1 丸木舟を彫る
s, e = start("w1"), end("w1")
f_chop, f_hollow = at("w1", "chops"), at("w1", "hollow")
key(dugout, s, loc=(0, 0.7, 0.62), rot=(0, 0, 0))
key(hero, s, loc=(0.85, 0.1, 0.25), rot=(0, 0, math.radians(120)))
key(hollow, s, scale=(1, 0.15, 0.4))
key(hollow, f_hollow + 12, scale=(1, 1, 1))
for j in range(0, max(f_hollow - s, 1), 6):  # 手斧の反復
    arm(armR, s + j, (0, math.radians(95 if j % 12 else 35), 0))
for i in range(7):  # 木くずが飛ぶ
    fc = f_chop + i * 7
    ch = box(f"chip{i}", (0, 0, 0), (0.05, 0.03, 0.04), M_WOOD, bevel=0.005)
    key(ch, fc, loc=(random.uniform(-0.15, 0.15), 0.6, 1.0), rot=(0, 0, 0))
    key(ch, fc + 7, loc=(random.uniform(-0.7, 0.7), random.uniform(-0.2, 1.2), 0.3),
        rot=(random.uniform(0, 3), random.uniform(0, 3), 0))
    show(ch, fc, e)
arm(armR, e, R_REST)
arm(armL, e, (0, math.radians(-140), 0))  # 彫り上がりに片手を上げる

# ---------------------------------------------------------------- f2 丸木舟が転覆する
s, e = start("f2"), end("f2")
f_rolls, f_cap = at("f2", "rolls"), at("f2", "capsizes")
key(dugout, s, loc=(0, 5.6, 0.05), rot=(0, 0, 0))
bob(dugout, s, f_rolls - 1, (0, 5.6, 0.05), amp=0.9)
key(hero, s, loc=(0, 5.3, 0.42), rot=(0, 0, math.radians(180)))
key(hero, f_rolls - 2, loc=(0, 5.3, 0.42), rot=(0, 0, math.radians(180)))
for j in range(0, max(f_rolls - s, 1), 8):  # 漕ぐ
    arm(armR, s + j, (0, math.radians(55 + (14 if j % 16 else -10)), 0))
key(dugout, f_rolls, rot=(0, math.radians(18), 0))
key(dugout, f_cap, rot=(0, math.radians(55), 0))
key(dugout, f_cap + 9, loc=(0, 5.9, -0.12), rot=(0, math.radians(128), 0))
key(dugout, e, loc=(0, 6.1, -0.15), rot=(0, math.radians(135), 0))
key(hero, f_cap, loc=(0, 5.3, 0.42), rot=(0, math.radians(30), math.radians(180)))
key(hero, f_cap + 8, loc=(0.5, 6.3, -0.6), rot=(math.radians(-40), math.radians(60), math.radians(180)))
key(hero, e, loc=(0.6, 6.5, -0.66), rot=(math.radians(-25), math.radians(50), math.radians(180)))
splash(0, 5.9, f_cap + 2, n=12, spread=0.7, h=0.85)
surprised(f_rolls, e)
show(dugout, start("payoff"), LAST)  # 対岸に引き上げた遺物として再登場
key(dugout, start("payoff"), loc=(-1.3, 38.6, 0.5), rot=(0, 0, math.radians(25)))
key(dugout, LAST, loc=(-1.3, 38.6, 0.5), rot=(0, 0, math.radians(25)))

# ---------------------------------------------------------------- w2 板張りボートを組む
s, e = start("w2"), end("w2")
f_build, f_ribs = at("w2", "builds"), at("w2", "ribs")
key(boat, s, loc=(0, 0.8, 1.02), rot=(0, 0, 0))
key(hero, s, loc=(1.5, 0.2, 0.25), rot=(0, 0, math.radians(95)))
for i, part in enumerate(hull_parts):  # 部品が1つずつ飛んできて付く
    fp = s + 4 + i * 4
    _orig = tuple(part.location)
    show(part, fp, LAST)
    key(part, fp, loc=(_orig[0], _orig[1] - 1.6, _orig[2] + 1.1))
    key(part, fp + 4, loc=_orig)
for i, rb in enumerate(ribs):
    fp = f_ribs + i * 3
    _orig = tuple(rb.location)
    show(rb, fp, LAST)
    key(rb, fp, loc=(_orig[0], _orig[1], _orig[2] + 1.0))
    key(rb, fp + 3, loc=_orig)
for j in range(0, max(e - s, 1), 6):  # 釘を打つ反復
    arm(armR, s + j, (0, math.radians(88 if j % 12 else 40), 0))
key(hero, s + 20, loc=(1.5, 0.2, 0.25))
key(hero, s + 34, loc=(-1.5, 1.4, 0.25), rot=(0, 0, math.radians(-95)))  # 反対側へ回り込む（短い移動）
arm(armL, e, (0, math.radians(-150), 0))

# ---------------------------------------------------------------- r2 浮いて安定、樽1つ
s, e = start("r2"), end("r2")
f_float, f_rides = at("r2", "floats"), at("r2", "rides")
key(boat, s, loc=(0, 5.0, 0), rot=(0, 0, 0))
bob(boat, s, e, (0, 5.0, 0), amp=0.7)
key(hero, s, loc=(0.85, 3.3, 0.25), rot=(0, 0, math.radians(180)))
key(barrels[0], s, loc=(0.85, 3.9, 0.68), rot=(0, 0, 0))
key(barrels[0], f_rides - 4, loc=(0.85, 3.9, 0.68), rot=(0, 0, 0))
key(barrels[0], f_rides + 3, loc=(0.2, 4.7, 1.0), rot=(0, 0, 0))  # 持ち上げて船内へ（同一ショット内）
key(barrels[0], f_rides + 8, loc=(0, 5.2, 0.42), rot=(0, 0, 0))
bob(barrels[0], f_rides + 9, e, (0, 5.2, 0.42), amp=0.7)
arm(armR, f_rides - 4, R_HOLD)
arm(armR, f_rides + 8, R_REST)
arm(armL, e - 6, (0, math.radians(-160), 0))  # サムズアップ
key(hero, e - 6, loc=(0.85, 3.3, 0.25))
key(hero, e, loc=(0.85, 3.3, 0.25))

# ---------------------------------------------------------------- f3 継ぎ目から浸水して沈む
s, e = start("f3"), end("f3")
f_leak, f_swamp = at("f3", "leak"), at("f3", "swamps")
key(boat, s, loc=(0.5, 14, 0), rot=(0, 0, 0))
bob(boat, s, f_leak - 1, (0.5, 14, 0), amp=0.8)
key(boat, f_swamp, loc=(0.5, 14.2, -0.18), rot=(math.radians(4), 0, 0))
key(boat, e, loc=(0.5, 14.3, -0.38), rot=(math.radians(7), 0, 0))
key(hero, s, loc=(0.5, 13.4, 0.1), rot=(0, 0, math.radians(180)))
key(hero, f_swamp, loc=(0.5, 13.4, -0.05), rot=(0, 0, math.radians(180)))
for j in range(0, max(f_swamp - f_leak, 1), 5):  # 必死に掻い出す
    arm(armR, f_leak + j, (0, math.radians(70 if j % 10 else 30), 0))
for i in range(6):  # 継ぎ目の水の糸
    jt = cyl(f"jet{i}", (0.5 + (0.95 if i % 2 else -0.95), 12.6 + i * 0.5, 0.12), 0.012, 0.5, M_FOAM, verts=8)
    jt.rotation_euler = (0, math.radians(80 if i % 2 else -80), 0)
    show(jt, f_leak + i * 2, f_swamp + 6)
key(barrels[0], s, loc=(0.5, 14.2, 0.42))
bob(barrels[0], s, f_swamp - 1, (0.5, 14.2, 0.42), amp=0.8)
key(barrels[0], f_swamp + 6, loc=(1.7, 15.4, -0.2), rot=(math.radians(65), 0, 0))  # 樽が浮いて離れる
bob(barrels[0], f_swamp + 7, e, (1.7, 15.4, -0.2), (math.radians(65), 0, 0), amp=1.2)
key(hero, e, loc=(1.7, 15.2, 0.15), rot=(0, 0, math.radians(180)))  # 最後は浮いた樽の上に立つ
arm(armR, e - 4, R_UP)
arm(armL, e - 4, (0, math.radians(-160), 0))
surprised(f_leak, e)


# ---------------------------------------------------------------- w3 継ぎ目をコーキング
s, e = start("w3"), end("w3")
f_caulk, f_pitch = at("w3", "caulks"), at("w3", "pitch")
key(boat, s, loc=(0, 0.8, 1.02), rot=(0, math.radians(10), 0))
key(boat, e, loc=(0, 0.8, 1.02), rot=(0, math.radians(10), 0))
show(trestles, s, e)
pot = empty("pot", (1.15, 0.35, 0.25))
cyl("pot_body", (0, 0, 0.14), 0.14, 0.28, M_DARK, parent=pot, verts=14)
cyl("pot_pitch", (0, 0, 0.29), 0.12, 0.02, M_PITCH, parent=pot, verts=14)
show(pot, s, e)
key(hero, s, loc=(1.65, 0.8, -0.02), rot=(math.radians(10), 0, math.radians(-90)))  # 船脇に膝立ち気味
for sm in seams:  # 黒い継ぎ目が刷毛の進行に合わせて伸びる
    key(sm, s, scale=(1, 0.04, 1))
    key(sm, f_pitch + 12, scale=(1, 1, 1))
for j in range(0, max(e - s, 1), 6):  # 刷毛を引く反復
    arm(armR, s + j, (0, math.radians(52 + (10 if j % 12 else -6)), 0))
arm(armL, e, L_REST)

# ---------------------------------------------------------------- r3 乾いた船に3樽
s, e = start("r3"), end("r3")
f_dry, f_load = at("r3", "dry"), at("r3", "load")
key(boat, s, loc=(0, 5.0, 0), rot=(0, 0, 0))
bob(boat, s, e, (0, 5.0, 0), amp=0.7)
show(bucket, s, e)
key(hero, s, loc=(0, 4.1, 0.12), rot=(0, 0, math.radians(180)))
for j in range(3):  # バケツを浸して、空っぽで返す（乾いている証拠）
    arm(armR, f_dry + j * 6, (0, math.radians(65 if j % 2 else 30), 0))
key(barrels[0], s, loc=(-0.45, 4.55, 0.45), rot=(0, 0, 0))
key(barrels[1], s, loc=(0.45, 4.55, 0.45), rot=(0, 0, 0))
key(barrels[2], s, loc=(0.9, 3.5, 0.68), rot=(0, 0, 0))
key(barrels[2], f_load + 4, loc=(0.9, 3.5, 0.68), rot=(0, 0, 0))
key(barrels[2], f_load + 11, loc=(0, 5.75, 0.45), rot=(0, 0, 0))  # 最後の1樽を積む
arm(armR, f_load, R_HOLD)
arm(armR, f_load + 11, R_REST)
key(hero, e, loc=(0, 4.1, 0.12), rot=(0, 0, math.radians(180)))

# ---------------------------------------------------------------- slow 漕いでも進まない
s, e = start("slow"), end("slow")
f_crawl = at("slow", "crawl")
for f_, by, bz in ((s, 10.0, 0.0), (s + (e - s) // 2, 11.5, 0.03), (e, 13.0, 0.0)):
    key(boat, f_, loc=(0.5, by, bz), rot=(0, 0, 0))
    key(hero, f_, loc=(0.5, by - 0.6, 0.12), rot=(0, 0, math.radians(180)))
for j in range(0, max(e - s, 1), 9):  # 長く遅いストローク
    arm(armR, s + j, (0, math.radians(58 + (16 if j % 18 else -12)), 0))
    arm(armL, s + j, (0, math.radians(-58 - (16 if j % 18 else -12)), 0))
arm(armL, f_crawl + 12, (0, math.radians(-150), 0))  # 額の汗を拭う
key(head, f_crawl + 14, rot=(math.radians(14), 0, 0))  # うなだれる
key(head, e, rot=(math.radians(14), 0, 0))

# ---------------------------------------------------------------- w4 マストと帆
s, e = start("w4"), end("w4")
f_mast, f_sail = at("w4", "mast"), at("w4", "sail")
key(boat, s, loc=(0, 4.2, 0), rot=(0, 0, 0))
bob(boat, s, e, (0, 4.2, 0), amp=0.5)
key(hero, s, loc=(0, 3.55, 0.12), rot=(0, 0, math.radians(180)))
mast_o = bpy.data.objects["mast"]
key(mast_o, s, loc=(0, -0.9, 0.8), rot=(math.radians(78), 0, 0))  # 甲板に倒してある
key(mast_o, f_mast + 16, loc=(0, 0.4, 2.9), rot=(0, 0, 0))          # 手繰って立てる
sail.hide_render = True
sail.keyframe_insert("hide_render", frame=s)
key(sail, f_sail, loc=(0, 0, -1.5))
sail.hide_render = False
sail.keyframe_insert("hide_render", frame=f_sail)
key(sail, f_sail + 10, loc=(0, 0, 0))  # 帆が上がる
arm(armR, s, R_UP)
arm(armL, s, (0, math.radians(-160), 0))
arm(armR, f_mast + 16, R_UP)
arm(armL, e - 4, (0, math.radians(-160), 0))
arm(armR, e - 4, R_UP)

# ---------------------------------------------------------------- f4 突風で転覆
s, e = start("f4"), end("f4")
f_gust, f_heel, f_under = at("f4", "gust"), at("f4", "heels"), at("f4", "under")
key(boat, s, loc=(0, 10, 0), rot=(0, math.radians(4), 0))
key(boat, f_gust, loc=(0, 10.4, 0), rot=(0, math.radians(13), 0))
key(boat, f_heel, loc=(0, 10.8, -0.06), rot=(0, math.radians(32), 0))
key(boat, f_under + 8, loc=(0, 11.4, -0.28), rot=(0, math.radians(102), 0))
key(boat, e, loc=(0, 11.6, -0.32), rot=(0, math.radians(112), 0))
key(hero, s, loc=(0, 9.4, 0.12), rot=(0, 0, math.radians(180)))
key(hero, f_heel, loc=(-0.55, 9.6, 0.3), rot=(0, math.radians(-25), math.radians(180)))  # 高い側へよじ登る
key(hero, f_under + 8, loc=(0.9, 12.2, -0.6), rot=(math.radians(-40), math.radians(55), math.radians(180)))
key(hero, e, loc=(1.0, 12.4, -0.66), rot=(math.radians(-25), math.radians(45), math.radians(180)))
for i, bb in enumerate(barrels):
    bx, by = (-0.45 + (i % 2) * 0.9, 9.55 + (i // 2) * 1.2)
    key(bb, s, loc=(bx, by, 0.45), rot=(0, 0, 0))
    key(bb, f_under + 4, loc=(bx + 1.6 + i * 0.4, by + 1.6, -0.2), rot=(math.radians(60 + i * 20), 0, 0))
    bob(bb, f_under + 5, e, (bx + 1.6 + i * 0.4, by + 1.6, -0.2), (math.radians(60 + i * 20), 0, 0), amp=1.2)
splash(0.4, 11.2, f_under + 2, n=14, spread=1.0, h=1.0)
surprised(f_gust, e)

# ---------------------------------------------------------------- w5 キールとバラスト
s, e = start("w5"), end("w5")
f_keel, f_stones = at("w5", "keel"), at("w5", "stones")
key(boat, s, loc=(0, 0.8, 1.02), rot=(0, 0, 0))
show(trestles, s, e)
key(keel, s, loc=(0, -2.0, -0.62))
key(keel, f_keel + 12, loc=(0, 0, -0.62))  # 船底へ滑り込ませる
key(hero, s, loc=(1.5, 0.1, 0.25), rot=(0, 0, math.radians(95)))
for i, st_ in enumerate(ballast):
    fp = f_stones + i * 5
    _orig = tuple(st_.location)
    st_.hide_render = True
    st_.keyframe_insert("hide_render", frame=s)
    key(st_, fp, loc=(1.35, -0.65, -0.55))  # 岸の石山（船ローカル換算）
    st_.hide_render = False
    st_.keyframe_insert("hide_render", frame=fp)
    key(st_, fp + 6, loc=_orig)
for j in range(0, max(e - f_stones, 1), 7):  # 石を抱えて入れる反復
    arm(armR, f_stones + j, (0, math.radians(72 if j % 14 else 38), 0))
    arm(armL, f_stones + j, (0, math.radians(-72 if j % 14 else -38), 0))
key(boat, e - 8, rot=(0, math.radians(3), 0))  # 揺すって試す
key(boat, e - 4, rot=(0, math.radians(-3), 0))
key(boat, e, loc=(0, 0.8, 1.02), rot=(0, 0, 0))

# ---------------------------------------------------------------- r4 突風でも起き上がる
s, e = start("r4"), end("r4")
f_hits, f_stands = at("r4", "hits"), at("r4", "stands")
key(boat, s, loc=(0, 8, 0), rot=(0, math.radians(3), 0))
key(boat, f_hits + 6, loc=(0, 8.4, -0.04), rot=(0, math.radians(27), 0))
key(boat, f_stands + 6, loc=(0, 8.7, 0), rot=(0, math.radians(6), 0))
key(boat, e, loc=(0, 8.9, 0), rot=(0, math.radians(4), 0))
key(hero, s, loc=(0, 7.4, 0.12), rot=(0, 0, math.radians(180)))
key(hero, f_hits + 6, loc=(-0.3, 7.8, 0.2), rot=(0, math.radians(-18), math.radians(180)))
key(hero, e, loc=(0, 8.3, 0.12), rot=(0, 0, math.radians(180)))
arm(armR, f_hits, (0, math.radians(30), math.radians(-55)))  # 両腕を広げて踏ん張る
arm(armL, f_hits, (0, math.radians(-30), math.radians(55)))
arm(armR, e - 4, R_UP)  # 起き上がって拳を上げる
splash(0, 10.3, f_hits, n=8, spread=0.5, h=0.6)

# ---------------------------------------------------------------- cross 帆で渡る
s, e = start("cross"), end("cross")
mid = s + (e - s) // 2
for f_, by in ((s, 6.0), (mid, 19.5), (e, 33.0)):
    # 横断は等速でないとカメラ（LINEAR）が追随できないので LINEAR 指定
    key(boat, f_, loc=(0, by, 0), rot=(0, math.radians(5), 0), interp="LINEAR")
    key(hero, f_, loc=(0, by - 0.6, 0.12), rot=(0, 0, math.radians(180)), interp="LINEAR")
    for i, bb in enumerate(barrels):
        key(bb, f_, loc=(-0.45 + (i % 2) * 0.9, by - 0.45 + (i // 2) * 1.2, 0.45), rot=(0, 0, 0), interp="LINEAR")
arm(armR, s, R_WORK)  # ティラーに片手
arm(armL, mid, (0, math.radians(-60), 0))  # シートを引く
for k in range(4):  # 舳先の飛沫と航跡
    ff = s + 14 + k * 16
    by = 6.0 + (ff - s) / max(e - s, 1) * 27.0
    splash(0, by + 2.4, ff, n=6, spread=0.35, h=0.5)
    wk = box(f"wake{k}", (0, by - 1.5, 0.02), (1.1, 2.6, 0.015), M_FOAM)
    show(wk, ff, e)

# ---------------------------------------------------------------- duck アヒルが乗る
s, e = start("duck"), end("duck")
f_land = at("duck", "lands")
for f_, by in ((s, 33.0), (e, 35.2)):
    key(boat, f_, loc=(0, by, 0), rot=(0, math.radians(3), 0))
    key(hero, f_, loc=(0, by - 0.6, 0.12), rot=(0, 0, math.radians(180)))
    for i, bb in enumerate(barrels):
        key(bb, f_, loc=(-0.45 + (i % 2) * 0.9, by - 0.45 + (i // 2) * 1.2, 0.45), rot=(0, 0, 0))
duck_g = empty("duck_g", (3.4, 28.5, 3.1))
sphere("duck_body", (0, 0, 0), 0.15, M_WHITE, parent=duck_g, scale=(1, 1.25, 0.85), seg=14)
sphere("duck_head", (0, 0.17, 0.14), 0.085, M_WHITE, parent=duck_g, seg=12)
box("duck_beak", (0, 0.27, 0.12), (0.07, 0.09, 0.03), M_ORANGE, duck_g, bevel=0.008)
box("duck_tail", (0, -0.16, 0.06), (0.09, 0.1, 0.04), M_WHITE, duck_g, bevel=0.008)
show(duck_g, s, end("win"))
key(duck_g, s, loc=(3.4, 28.5, 3.1), rot=(0, 0, math.radians(-30)))
key(duck_g, f_land, loc=(0, 37.3, 0.72), rot=(0, 0, 0))  # 舳先に着地（船は対岸近く）
key(duck_g, e, loc=(0, 37.5, 0.72), rot=(0, 0, 0))
surprised(f_land - 4, f_land + 14)
arm(armL, f_land + 12, (0, math.radians(-150), 0))  # 敬礼

# ---------------------------------------------------------------- win 対岸に届ける
s, e = start("win"), end("win")
f_rolls, f_deliv = at("win", "rolls"), at("win", "Delivered")
key(boat, s, loc=(0, 36.2, 0), rot=(0, math.radians(2), 0))
key(boat, e, loc=(0, 36.2, 0), rot=(0, math.radians(2), 0))
key(duck_g, s, loc=(0, 38.4, 0.72))
key(duck_g, e, loc=(0, 38.4, 0.72))
key(hero, s, loc=(0.9, 37.4, 0.25), rot=(0, 0, 0))
key(barrels[0], s, loc=(-0.45, 35.75, 0.45))
key(barrels[0], f_rolls + 8, loc=(-0.75, 37.7, 0.68), rot=(0, 0, math.radians(30)))
key(barrels[1], s, loc=(0.45, 35.75, 0.45))
key(barrels[1], f_rolls + 14, loc=(0.15, 38.0, 0.68), rot=(0, 0, math.radians(-20)))
key(barrels[2], s, loc=(0, 36.95, 0.45))
key(barrels[2], f_deliv + 4, loc=(-0.3, 37.85, 1.52), rot=(0, 0, 0))  # 3つ目は上に積む
arm(armR, e - 8, R_UP)
arm(armL, e - 8, (0, math.radians(-160), 0))
for j in range(2):
    key(hero, e - 8 + j * 6, loc=(0.9, 37.4, 0.25))
    key(hero, e - 5 + j * 6, loc=(0.9, 37.4, 0.38))
    key(hero, e - 2 + j * 6, loc=(0.9, 37.4, 0.25))

# ---------------------------------------------------------------- payoff 実在の丸木舟
s, e = start("payoff"), end("payoff")
key(boat, s, loc=(2.6, 35.6, 0), rot=(0, math.radians(2), 0))
key(boat, e, loc=(2.6, 35.6, 0), rot=(0, math.radians(2), 0))
key(hero, s, loc=(-0.75, 38.1, 0.78), rot=(0, 0, math.radians(-65)))  # 遺物の丸木舟に腰掛ける
for j in range(0, max(e - s, 1), 8):  # 船体をぽんぽん叩く
    arm(armR, s + j, (0, math.radians(48 + (6 if j % 16 else -4)), 0))

# ---------------------------------------------------------------- end 完成形の全景
s = start("end")
key(boat, s, loc=(1.8, 36.0, 0), rot=(0, math.radians(2), 0))
key(boat, LAST, loc=(1.8, 36.0, 0), rot=(0, math.radians(2), 0))
key(hero, s, loc=(0.3, 37.4, 0.25), rot=(0, 0, 0))
arm(armR, s, R_UP)
arm(armL, s, (0, math.radians(-160), 0))
for j in range(2):
    key(hero, s + 2 + j * 8, loc=(0.3, 37.4, 0.25))
    key(hero, s + 6 + j * 8, loc=(0.3, 37.4, 0.4))
    key(hero, s + 10 + j * 8, loc=(0.3, 37.4, 0.25))

# ---------------------------------------------------------------- カメラ 少し動かす
bpy.ops.object.camera_add()
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 40
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 36
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 4.0
CUTS = []


def look(frame, pos, target):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)
    cam.data.dof.focus_distance = d.length
    cam.data.keyframe_insert("dof.focus_distance", frame=frame)


def shot(f0, f1, p0, t0, p1=None, t1=None):
    look(f0, p0, t0)
    look(f1, p1 or p0, t1 or t0)
    CUTS.append(f0)


shot(1, end("hook"), (3.2, -4.1, 1.75), (0.5, 1.3, 0.5), (2.7, -3.2, 1.5), (0.5, 1.5, 0.5))
shot(start("f1"), end("f1"), (-1.6, 9.6, 1.6), (0, 4.9, 0.1), (-0.9, 9.9, 1.5), (0, 5.0, 0.1))
shot(start("w1"), end("w1"), (2.2, -2.35, 1.65), (0.35, 0.6, 0.8), (1.85, -1.85, 1.45), (0.35, 0.65, 0.8))
shot(start("f2"), end("f2"), (3.3, 4.6, 0.75), (0, 5.8, 0.2), (3.1, 6.8, 0.7), (0, 6.1, 0.1))
shot(start("w2"), end("w2"), (-3.6, -2.4, 2.3), (0, 0.8, 1.0), (3.3, -2.8, 2.5), (0, 0.8, 1.0))
shot(start("r2"), end("r2"), (-3.9, 0.9, 1.25), (0.3, 4.4, 0.35), (-3.5, 2.6, 1.05), (0.3, 4.8, 0.35))
shot(start("f3"), end("f3"), (-2.6, 12.2, 1.2), (0.5, 14.0, 0.15), (-2.2, 13.8, 1.0), (0.5, 14.2, 0.1))
shot(start("w3"), end("w3"), (2.7, -0.8, 1.25), (0, 0.8, 1.0), (2.5, 1.9, 1.2), (0, 0.8, 1.0))
shot(start("r3"), end("r3"), (1.6, 22.0, 2.5), (0, 5.0, 0.4), (0.6, 20.0, 2.3), (0, 5.0, 0.4))
shot(start("slow"), end("slow"), (14.0, 7.5, 3.4), (0.5, 11.5, 0.2), (13.0, 9.0, 3.1), (0.5, 12.0, 0.2))
shot(start("w4"), end("w4"), (1.7, 2.0, 0.75), (0, 4.2, 1.6), (1.9, 2.4, 2.7), (0, 4.2, 2.6))
shot(start("f4"), end("f4"), (-6.8, 8.4, 1.7), (0, 10.6, 0.4), (-5.4, 11.6, 1.35), (0, 11.3, 0.25))
shot(start("w5"), end("w5"), (1.9, -1.0, 0.75), (0, 0.8, 0.9), (-1.7, 0.1, 0.95), (0, 0.8, 0.85))
shot(start("r4"), end("r4"), (3.5, 6.8, 0.85), (0, 8.2, 0.3), (3.1, 8.8, 0.8), (0, 8.7, 0.3))
shot(start("cross"), end("cross"), (5.6, 1.5, 6.6), (0, 8.0, 0.3), (5.0, 29.0, 6.0), (0, 31.0, 0.3))
look(start("cross") + (end("cross") - start("cross")) // 2, (5.3, 16.0, 6.3), (0, 19.5, 0.3))  # 中間キーで船のベジェな進みにカメラを追随させる
shot(start("duck"), end("duck"), (1.6, 30.0, 1.35), (0, 34.6, 0.5), (1.25, 33.8, 1.2), (0, 35.2, 0.5))
shot(start("win"), end("win"), (3.5, 33.2, 1.7), (0, 37.2, 0.6), (2.5, 35.6, 1.35), (0, 37.6, 0.7))
shot(start("payoff"), end("payoff"), (-2.7, 36.6, 0.75), (-1.2, 38.5, 0.55), (-2.0, 37.5, 0.85), (-0.9, 38.3, 0.6))
shot(start("end"), LAST, (2.3, 34.6, 1.6), (0.3, 37.2, 0.6), (7.5, 25.0, 10.0), (0, 34.0, 0.3))

for o in [cam, cam.data]:
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for i, kp_ in enumerate(pts):
                kp_.interpolation = "LINEAR"
                nxt = pts[i + 1] if i + 1 < len(pts) else None
                if nxt is not None and int(nxt.co.x) in CUTS and int(nxt.co.x) - int(kp_.co.x) <= 2:
                    kp_.interpolation = "CONSTANT"

# 物体側も同じ問題がある: beat をまたぐ位置キーがベジェで滑ると、次の beat の
# 配置へ前の beat の途中から漂い始める。カット（=各 beat の開始フレーム）の
# 直前のキーだけ CONSTANT にして、配置はカットで切り替える
CUT_FRAMES = {F(b["start"]) for b in BEATS["beats"]}
for o in bpy.data.objects:
    if o == cam:
        continue
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for i, kp_ in enumerate(pts):
                nxt = pts[i + 1] if i + 1 < len(pts) else None
                if nxt is not None and int(nxt.co.x) in CUT_FRAMES:
                    kp_.interpolation = "CONSTANT"

# ---------------------------------------------------------------- 描画
OUT.mkdir(parents=True, exist_ok=True)
if MODE == "preview":
    sc.cycles.samples = 16
    for b in BEATS["beats"]:
        for frac in (0.3, 0.8):
            fr_ = F(b["start"] + b["dur"] * frac)
            sc.frame_set(fr_)
            sc.render.filepath = str(OUT / f"pv_{b['name']}_{int(frac * 100)}.png")
            import time as _t
            _t0 = _t.time()
            bpy.ops.render.render(write_still=True)
            print("PREVIEW", b["name"], fr_, "sec", round(_t.time() - _t0, 1))
else:
    if "-" in MODE:
        a_, b_ = MODE.split("-")
        sc.frame_start, sc.frame_end = int(a_), min(int(b_), LAST)
    if GPU:
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 92
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.filepath = str((OUT / os.environ.get("WHYIN60_FRAMES", "frames2")).resolve()) + "\\f_"
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception as e:
            print("keep awake failed", e)
    else:
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 93
        sc.render.filepath = str(OUT / "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", sc.frame_start, sc.frame_end)
