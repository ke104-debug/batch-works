"""動画008r チョコレートのナイフ 写実寄りの版。Cycles で描く。

参考: 0秒博士の動画の質感。青空、草地、木、自然な光、実物大の人物と小物。
使い方: blender -b -P ep_choco_real.py -- <beats.json> <出力フォルダ> [preview|FRAME_START-FRAME_END]
素材は scripts/video/assets/ に置く。無ければ空はBlender内蔵の空、地面は手続きの模様で代える。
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
random.seed(8)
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


M_CHOC = pbr("choc", (0.07, 0.028, 0.012), 0.22, coat=0.3)
M_CHOC_RAW = pbr("choc_raw", (0.09, 0.04, 0.02), 0.65)
M_SLUDGE = pbr("sludge", (0.05, 0.025, 0.012), 0.85)
M_BLOOM = pbr("bloom", (0.72, 0.66, 0.58), 0.9)
M_STEEL = pbr("steel", (0.8, 0.8, 0.82), 0.22, metal=1.0)
M_DARK = pbr("darkmetal", (0.05, 0.05, 0.05), 0.4, metal=0.6)
M_WOOD = pbr("wood", (0.45, 0.3, 0.18), 0.55, tex="wood", tex_scale=1.5)
M_GRASS = pbr("grass", (0.22, 0.4, 0.12), 0.9, tex="grass", tex_scale=0.12, tint=(0.55, 1.25, 0.35))
M_SKIN = pbr("skin", (0.78, 0.53, 0.4), 0.5, sss=0.15)
M_HAIR = pbr("hair", (0.06, 0.04, 0.03), 0.6)
M_SHIRT = pbr("shirt", (0.62, 0.08, 0.07), 0.85)
M_JEANS = pbr("jeans", (0.12, 0.18, 0.32), 0.85)
M_SHOE = pbr("shoe", (0.9, 0.9, 0.9), 0.6)
M_EYE = pbr("eye", (0.02, 0.02, 0.02), 0.2)
M_WATER = pbr("water", (0.6, 0.8, 1.0), 0.05, coat=1.0)
M_WHITE = pbr("white", (0.85, 0.86, 0.88), 0.35)
M_RED = pbr("red", (0.8, 0.05, 0.03), 0.4)
M_BANANA = pbr("banana", (0.85, 0.65, 0.08), 0.55)
M_BANANA_IN = pbr("banana_in", (0.95, 0.9, 0.7), 0.7)
M_STONE = pbr("stone", (0.32, 0.36, 0.4), 0.8)
M_TRUNK = pbr("trunk", (0.25, 0.17, 0.1), 0.9)
M_LEAF = pbr("leaf", (0.12, 0.3, 0.08), 0.8)
M_CLOTH = pbr("cloth", (0.92, 0.9, 0.85), 0.9)
M_GOLD = pbr("gold", (1.0, 0.75, 0.2), 0.3, metal=1.0)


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


# ---------------------------------------------------------------- 野外 草地と木と机
ground = box("ground", (0, 0, -0.05), (80, 80, 0.1), M_GRASS)
for i in range(26):
    ang = random.uniform(math.radians(40), math.radians(140))
    dist = random.uniform(9, 24)
    x, y = dist * math.cos(ang), dist * math.sin(ang)
    hgt = random.uniform(3.5, 7.0)
    tr = empty(f"tree{i}", (x, y, 0))
    cyl(f"trunk{i}", (0, 0, hgt * 0.25), 0.18, hgt * 0.5, M_TRUNK, parent=tr, verts=10)
    for j in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=hgt * random.uniform(0.22, 0.3),
                                              location=(random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6),
                                                        hgt * random.uniform(0.55, 0.85)))
        lf = bpy.context.object
        bpy.ops.object.shade_smooth()
        _obj(f"leaf{i}_{j}", M_LEAF, tr, None)
TOP = 0.76
table = empty("table", (0, 0, 0))
box("table_top", (0, 0, TOP - 0.025), (1.3, 0.75, 0.05), M_WOOD, table, bevel=0.008)
for sx in (-0.58, 0.58):
    for sy in (-0.3, 0.3):
        box(f"leg{sx}{sy}", (sx, sy, (TOP - 0.05) / 2), (0.05, 0.05, TOP - 0.05), M_WOOD, table)
box("board", (-0.15, 0.02, TOP + 0.01), (0.5, 0.28, 0.02), M_WOOD, bevel=0.004)

# ---------------------------------------------------------------- 人物 実物大 赤いシャツとジーンズ
HERO = (0.45, 0.12, 0)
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


# ---------------------------------------------------------------- チョコのナイフ 実寸 約35cm
def blade_outline(n=40):
    top, pts = 0.1, []
    for i in range(n + 1):
        x = 0.5 - 1.4 * i / n
        t = (0.5 - x) / 1.4
        pts.append((x, -0.1 + 0.2 * t ** 2.6))
    pts += [(-0.9, top), (0.5, top)]
    return pts


KS = 0.2


def choco_knife(name, loc, mat=M_CHOC):
    par = empty(name, loc)
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    vs = [bm.verts.new((x * KS, 0, z * KS)) for x, z in blade_outline()]
    bm.faces.new(vs)
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new(name + "_body", mesh)
    sc.collection.objects.link(body)
    body.parent = par
    so = body.modifiers.new("sol", "SOLIDIFY")
    so.thickness = 0.012
    so.offset = 0
    bv = body.modifiers.new("bv", "BEVEL")
    bv.width = 0.002
    bv.segments = 2
    body.data.materials.append(mat)
    box(name + "_guard", (0.53 * KS, 0, 0), (0.012, 0.018, 0.06), mat, par, bevel=0.003)
    box(name + "_handle", (0.8 * KS, 0, -0.002), (0.1, 0.02, 0.028), mat, par, bevel=0.006)
    return par


def held_knife(name, mat=M_CHOC):
    """右手で柄を持つナイフ。刃は腕の先へ伸びる。"""
    k = choco_knife(name, (0, 0, 0), mat)
    k.parent = armR
    k.location = (0, -0.01, HAND - 0.8 * KS)
    k.rotation_euler = (0, math.radians(-90), 0)
    return k


# ---------------------------------------------------------------- 失敗1 水が一滴でドロドロ
s1, e1 = start("f1"), end("f1")
f_drop = at("f1", "one drop")
f_seize = at("f1", "seizes")
pot = empty("pot", (-0.3, 0.0, TOP + 0.01))
cyl("pot_body", (0, 0, 0.06), 0.1, 0.12, M_STEEL, parent=pot, bevel=0.004)
cyl("pot_handle", (0.17, 0, 0.1), 0.011, 0.16, M_DARK, rot=(0, math.radians(90), 0), parent=pot)
melt = cyl("pot_choc", (0, 0, 0.121), 0.092, 0.004, M_CHOC, parent=pot)
cyl("pot_rim_in", (0, 0, 0.1195), 0.094, 0.002, M_DARK, parent=pot)
drop = sphere("drop", (-0.3, 0.0, 1.5), 0.012, M_WATER, scale=(1, 1, 1.4))
key(drop, f_drop, loc=(-0.3, 0.0, 1.5))
key(drop, f_drop + 8, loc=(-0.3, 0.0, TOP + 0.12))
show(drop, f_drop, f_drop + 8)
for i in range(11):
    a = i / 11 * 2 * math.pi
    r = 0.055 if i % 2 else 0.025
    lp = sphere(f"lump{i}", (r * math.cos(a), r * math.sin(a), 0.125), random.uniform(0.022, 0.032), M_SLUDGE, pot, seg=12)
    key(lp, f_drop + 8, scale=0.01)
    key(lp, f_drop + 13, scale=1.3)
    key(lp, f_drop + 17, scale=1.0)
    show(lp, f_drop + 8, e1)
show(melt, 1, f_drop + 9)
spat = box("spatula", (0, 0, 0), (0.012, 0.012, 0.25), M_WOOD)
spat.parent = armR
spat.location = (0, -0.01, HAND - 0.1)
show(spat, 1, e1)
for j in range(0, max(f_drop, 2), 6):
    arm(armR, 1 + j, (0, math.radians(43 + (5 if j % 12 else -5)), 0))
arm(armR, f_drop + 6, R_WORK)
arm(armR, f_seize + 4, R_REST)
surprised(f_seize, e1)
show(pot, 1, end("f2"))

# ---------------------------------------------------------------- 失敗2 型に流すが柔らかくて外れない
s2, e2 = start("f2"), end("f2")
f_soft, f_pull = at("f2", "soft"), at("f2", "won't")
mold = empty("mold", (-0.12, -0.04, TOP + 0.03))
box("mold_tray", (0, 0, 0), (0.42, 0.13, 0.02), M_STEEL, mold, bevel=0.003)
mk = choco_knife("knife_mold", (0, 0, 0), M_CHOC_RAW)
mk.parent = mold
mk.location = (-0.01, 0, 0.012)
mk.rotation_euler = (math.radians(90), 0, 0)
key(pot, s2, loc=(-0.3, 0.0, TOP + 0.01), rot=(0, 0, 0))
key(pot, s2 + 8, loc=(-0.25, 0.0, TOP + 0.16), rot=(0, math.radians(75), 0))
key(pot, s2 + 26, loc=(-0.25, 0.0, TOP + 0.16), rot=(0, math.radians(75), 0))
key(pot, s2 + 33, loc=(-0.45, 0.15, TOP + 0.01), rot=(0, 0, 0))
stream = cyl("stream", (-0.2, -0.02, TOP + 0.09), 0.008, 0.12, M_CHOC)
show(stream, s2 + 8, s2 + 26)
key(mk, s2 + 8, scale=(1, 1, 0.02))
key(mk, s2 + 26, scale=(1, 1, 1))
key(mold, f_pull - 3, loc=(-0.12, -0.04, TOP + 0.03), rot=(0, 0, 0))
for j in range(6):
    key(mold, f_pull + j * 3, loc=(-0.12, -0.04, TOP + 0.12), rot=(0, math.radians(6 if j % 2 else -6), 0))
key(mold, e2, loc=(-0.12, -0.04, TOP + 0.03), rot=(0, 0, 0))
show(mold, s2, e2)
arm(armR, f_pull - 3, R_WORK)
arm(armR, f_pull + 2, (0, math.radians(55), 0))
arm(armR, e2, (0, math.radians(55), 0))
arm(armR, e2 + 4, R_REST)
surprised(f_soft, e2)

# ---------------------------------------------------------------- 失敗3 白い筋が出て崩れる
s3, e3 = start("f3"), end("f3")
f_streak, f_crumble = at("f3", "White"), at("f3", "crumbles")
stand = box("stand", (-0.1, 0.02, TOP + 0.03), (0.08, 0.06, 0.06), M_WOOD, bevel=0.004)
k3 = choco_knife("knife_bloom", (-0.1, -0.01, TOP + 0.2), M_CHOC_RAW)
k3.rotation_euler = (0, math.radians(-70), 0)
for i in range(8):
    st_ = box(f"streak{i}", ((-0.75 + i * 0.16) * KS, -0.007, (0.02 * math.sin(i * 1.7)) * KS),
              (0.008, 0.002, 0.026), M_BLOOM, k3)
    st_.rotation_euler = (0, math.radians(25), 0)
    show(st_, f_streak + i * 2, f_crumble)
show(k3, s3, f_crumble)
show(stand, s3, e3)
for i in range(18):
    c = box(f"crumb{i}", (0, 0, 0), (0.018, 0.012, 0.016), M_CHOC_RAW, bevel=0.003)
    p0 = (-0.1 + random.uniform(-0.05, 0.05), -0.01, TOP + 0.1 + random.uniform(0, 0.25))
    key(c, f_crumble, loc=p0, rot=(0, 0, 0))
    key(c, f_crumble + 10, loc=(p0[0] + random.uniform(-0.15, 0.15), -0.03 + random.uniform(-0.05, 0.05), TOP + 0.01),
        rot=(random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3)))
    show(c, f_crumble, e3)
surprised(f_crumble, e3)

# ---------------------------------------------------------------- 温度の上げ下げ テンパリング
st, et = start("temper"), end("temper")
f_melt, f_cool, f_warm, f_snap = at("temper", "melt it"), at("temper", "cool"), at("temper", "warm"), at("temper", "snaps")
bowl = cyl("bowl", (-0.05, 0.02, TOP + 0.04), 0.09, 0.08, M_WHITE, bevel=0.005)
bowl_c = cyl("bowl_choc", (-0.05, 0.02, TOP + 0.081), 0.082, 0.004, M_CHOC)
thermo = empty("thermo", (-0.08, 0.02, TOP + 0.06))
thermo.rotation_euler = (0, math.radians(-15), 0)
cyl("thermo_body", (0, 0, 0.13), 0.008, 0.26, M_WHITE, parent=thermo)
bar = box("thermo_bar", (0, -0.009, 0.03), (0.005, 0.002, 0.2), M_RED, thermo)
for f_, h in ((st, 0.15), (f_melt + 6, 1.0), (f_cool + 6, 0.45), (f_warm + 6, 0.62)):
    key(bar, f_, scale=(1, 1, h), loc=(0, -0.009, 0.03 + 0.1 * h))
show([bowl, bowl_c, thermo], st, f_snap - 3)
bar_l = box("bar_l", (-0.13, -0.03, TOP + 0.012), (0.08, 0.16, 0.014), M_CHOC, bevel=0.002)
bar_r = box("bar_r", (-0.05, -0.03, TOP + 0.012), (0.08, 0.16, 0.014), M_CHOC, bevel=0.002)
key(bar_l, f_snap, loc=(-0.13, -0.03, TOP + 0.012), rot=(0, 0, 0))
key(bar_l, f_snap + 6, loc=(-0.15, -0.03, TOP + 0.03), rot=(0, math.radians(-25), 0))
key(bar_r, f_snap, loc=(-0.05, -0.03, TOP + 0.012), rot=(0, 0, 0))
key(bar_r, f_snap + 6, loc=(-0.03, -0.03, TOP + 0.03), rot=(0, math.radians(25), 0))
show([bar_l, bar_r], f_snap - 3, et)

# ---------------------------------------------------------------- 失敗4 手の熱で溶ける
s4, e4 = start("f4"), end("f4")
f_melt4 = at("f4", "melts")
hk = held_knife("knife_hand")
show(hk, s4, end("f6"))
arm(armR, s4, R_REST)
arm(armR, s4 + 6, R_HOLD)
arm(armR, e4, R_HOLD)
for i in range(10):
    d_ = sphere(f"drip{i}", (0, 0, 0), 0.007, M_CHOC, scale=(1, 1, 1.6), seg=10)
    fs = f_melt4 + i * 2
    p0 = (-0.31 + random.uniform(-0.02, 0.02), -0.02, 1.22)
    key(d_, fs, loc=p0, scale=(0.5, 0.5, 0.8))
    key(d_, fs + 9, loc=(p0[0], -0.02, TOP + 0.01), scale=(1, 1, 1.6))
    show(d_, fs, fs + 9)
key(hk, f_melt4, scale=(1, 1, 1))
key(hk, e4, scale=(0.9, 1, 0.8))
surprised(f_melt4, e4)

# ---------------------------------------------------------------- 失敗5 薄く研ぐと折れる
s5, e5 = start("f5"), end("f5")
f_snap5 = at("f5", "snaps")
stone = box("whetstone", (-0.42, -0.02, TOP + 0.018), (0.2, 0.07, 0.035), M_STONE, bevel=0.003)
show(stone, s5, end("win"))
key(hk, s5, scale=(1, 1, 1))
for j in range(0, max(f_snap5 - s5, 1), 6):
    arm(armR, s5 + j, (0, math.radians(47 + (4 if j % 12 else -4)), 0))
arm(armR, f_snap5, (0, math.radians(47), 0))
arm(armR, e5, (0, math.radians(47), 0))
tip = choco_knife("knife_tip", (0, 0, 0))
for n in ("knife_tip_guard", "knife_tip_handle"):
    bpy.data.objects[n].hide_render = True
tip.scale = (0.45, 1, 1)
key(tip, f_snap5, loc=(-0.45, -0.02, TOP + 0.05), rot=(0, 0, 0))
key(tip, f_snap5 + 7, loc=(-0.45, -0.12, TOP + 0.3), rot=(0, math.radians(200), math.radians(40)))
key(tip, f_snap5 + 15, loc=(-0.62, -0.2, TOP + 0.01), rot=(0, math.radians(360), math.radians(60)))
show(tip, f_snap5, e5)
key(hk, f_snap5 - 1, scale=(1, 1, 1))
key(hk, f_snap5, scale=(0.6, 1, 1), interp="CONSTANT")
key(hk, e5, scale=(0.6, 1, 1))
surprised(f_snap5, e5)

# ---------------------------------------------------------------- 失敗6 冷蔵庫から出すと水滴で白くなる
s6, e6 = start("f6"), end("f6")
f_water, f_white = at("f6", "water"), at("f6", "white")
fr = empty("fridge", (-1.05, 0.25, 0))
box("fridge_body", (0, 0, 0.85), (0.62, 0.62, 1.7), M_WHITE, fr, bevel=0.02)
door = empty("fridge_door", (0.31, -0.32, 0), fr)
box("door_panel", (-0.31, 0, 0.85), (0.62, 0.04, 1.68), M_WHITE, door, bevel=0.015)
box("door_handle", (-0.56, -0.04, 1.05), (0.025, 0.03, 0.35), M_STEEL, door, bevel=0.005)
box("fridge_inside", (0, -0.28, 0.85), (0.56, 0.02, 1.6), pbr("fridge_in", (0.75, 0.85, 0.95), 0.4, emit=0.6), fr)
show(fr, s6, e6)
key(door, s6, rot=(0, 0, 0))
key(door, s6 + 8, rot=(0, 0, math.radians(-105)))
key(door, s6 + 30, rot=(0, 0, math.radians(-105)))
key(door, s6 + 38, rot=(0, 0, 0))
key(hk, s6, scale=(1, 1, 1))
arm(armR, s6, R_HOLD)
arm(armR, e6, R_HOLD)
for i in range(16):
    bd = sphere(f"bead{i}", (0, 0, 0), 0.0035, M_WATER, seg=10)
    bd.parent = hk
    bd.location = (random.uniform(-0.17, 0.08), -0.008, random.uniform(-0.012, 0.016))
    key(bd, f_water + i, scale=0.01)
    key(bd, f_water + i + 4, scale=1.0)
    show(bd, f_water + i, e6)
haze = box("haze", (-0.04, -0.0065, 0.0), (0.26, 0.001, 0.035), M_BLOOM, hk)
show(haze, f_white, e6)
surprised(f_white, e6)

# ---------------------------------------------------------------- 成功 冷やして研いでバナナを切る
sw, ew = start("win"), end("win")
f_slice = at("win", "slices")
wk = held_knife("knife_win")
show(wk, sw, end("end"))
arm(armR, sw, R_WORK)
for j in range(0, max(f_slice - 10 - sw, 1), 6):
    arm(armR, sw + j, (0, math.radians(47 + (4 if j % 12 else -4)), 0))
banana = empty("banana", (-0.3, -0.02, TOP + 0.04))
halves = []
for i, dx in enumerate((-0.045, 0.045)):
    h_ = cyl(f"ban{i}", (dx, 0, 0), 0.02, 0.09, M_BANANA, rot=(0, math.radians(90), 0), parent=banana)
    cyl(f"ban_cut{i}", (dx * 0.01 + (0.0 if i else 0.0), 0, 0), 0.0195, 0.002, M_BANANA_IN, rot=(0, math.radians(90), 0), parent=h_)
    halves.append(h_)
show(banana, f_slice - 14, ew)
arm(armR, f_slice - 6, R_HOLD)
arm(armR, f_slice, (0, math.radians(40), 0))
arm(armR, ew, (0, math.radians(40), 0))
for i, h_ in enumerate(halves):
    dx = -0.035 if i == 0 else 0.035
    key(h_, f_slice, loc=tuple(h_.location))
    key(h_, f_slice + 6, loc=(h_.location[0] + dx, 0, 0))

# ---------------------------------------------------------------- 最後 掲げて喜ぶ
se = start("end")
f_end_show = LAST - int(0.8 * FPS)
arm(armR, se, R_UP)
arm(armL, se, (0, math.radians(-150), 0))
for j in range(2):
    key(hero, se + 2 + j * 8, loc=HERO)
    key(hero, se + 6 + j * 8, loc=(HERO[0], HERO[1], 0.12))
    key(hero, se + 10 + j * 8, loc=HERO)
# 飾り台のナイフの接写
show_k = choco_knife("knife_show", (-0.1, -0.05, TOP + 0.12))
show_k.rotation_euler = (0, math.radians(-25), 0)
show_k.scale = (1.2, 1.2, 1.2)
show(show_k, f_end_show, LAST)
cloth = box("cloth", (-0.1, 0.0, TOP + 0.003), (0.55, 0.3, 0.004), M_CLOTH)
show(cloth, f_end_show, LAST)
key(show_k, f_end_show, rot=(0, math.radians(-22), 0))
key(show_k, LAST, rot=(0, math.radians(-28), math.radians(6)))

# ---------------------------------------------------------------- カメラ 実写の寄り 少し動かす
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


T = TOP
shot(1, f_drop + 3, (-0.27, -0.55, T + 0.32), (-0.3, 0, T + 0.08), (-0.28, -0.45, T + 0.3), (-0.3, 0, T + 0.08))
shot(f_drop + 4, e1, (0.25, -1.6, 1.35), (0.1, 0.05, 1.1), (0.22, -1.45, 1.35), (0.1, 0.05, 1.12))
shot(s2, f_pull - 1, (-0.15, -0.75, T + 0.45), (-0.15, 0, T + 0.05), (-0.13, -0.68, T + 0.42), (-0.14, 0, T + 0.05))
shot(f_pull, e2, (0.15, -1.5, 1.25), (0.05, 0.05, 1.0), (0.13, -1.35, 1.25), (0.05, 0.05, 1.02))
shot(s3, e3, (-0.08, -0.6, T + 0.25), (-0.1, 0, T + 0.17), (-0.07, -0.5, T + 0.24), (-0.1, 0, T + 0.15))
shot(st, f_snap - 4, (-0.05, -0.5, T + 0.45), (-0.06, 0.02, T + 0.09), (-0.04, -0.45, T + 0.42), (-0.06, 0.02, T + 0.09))
shot(f_snap - 3, et, (-0.09, -0.42, T + 0.25), (-0.09, 0, T + 0.02), (-0.09, -0.38, T + 0.24), (-0.09, 0, T + 0.02))
shot(s4, e4, (-0.28, -1.55, 1.3), (-0.3, 0.05, 1.18), (-0.3, -1.4, 1.28), (-0.32, 0.05, 1.18))
shot(s5, f_snap5 - 1, (-0.32, -0.75, T + 0.38), (-0.35, 0, T + 0.1), (-0.32, -0.68, T + 0.36), (-0.35, 0, T + 0.1))
shot(f_snap5, e5, (0.1, -1.5, 1.2), (-0.1, 0.05, 0.95), (0.08, -1.4, 1.2), (-0.1, 0.05, 0.97))
shot(s6, f_water - 1, (-0.2, -2.4, 1.35), (-0.45, 0.1, 1.05), (-0.15, -2.1, 1.35), (-0.4, 0.1, 1.08))
shot(f_water, e6, (-0.52, -0.62, 1.25), (-0.55, 0, 1.18), (-0.52, -0.56, 1.25), (-0.55, 0, 1.18))
shot(sw, f_slice - 1, (-0.25, -0.75, T + 0.4), (-0.28, 0, T + 0.07), (-0.25, -0.68, T + 0.38), (-0.28, 0, T + 0.07))
shot(f_slice, ew, (-0.3, -0.45, T + 0.2), (-0.3, 0, T + 0.04), (-0.3, -0.42, T + 0.19), (-0.3, 0, T + 0.04))
shot(se, f_end_show - 1, (0.3, -2.4, 1.45), (0.4, 0.1, 1.2), (0.32, -2.1, 1.45), (0.4, 0.1, 1.25))
shot(f_end_show, LAST, (-0.1, -0.42, T + 0.2), (-0.1, 0, T + 0.12), (-0.1, -0.36, T + 0.19), (-0.1, 0, T + 0.12))

for o in [cam, cam.data]:
    ad = o.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
            for i, kp_ in enumerate(pts):
                kp_.interpolation = "LINEAR"
                nxt = pts[i + 1] if i + 1 < len(pts) else None
                if nxt is not None and int(nxt.co.x) in CUTS:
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
        # 途中で止まっても続きから描けるよう、1コマずつ画像で保存し、描いた分は飛ばす
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 92
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.filepath = str((OUT / os.environ.get("WHYIN60_FRAMES", "frames2")).resolve()) + "\\f_"
        # 描画中はPCをスリープさせない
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
