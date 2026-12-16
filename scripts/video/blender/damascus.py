"""ダマスカスのナイフ 30秒版の映像。Blender 4.2 の Workbench で描画する。

使い方: blender -b -P damascus.py -- <beats.json> <出力フォルダ> [preview]
preview を付けると、各場面の中ほどを1枚ずつ PNG で描画する。
付けなければ全フレームを PNG で書き出す。
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
BEATS = json.load(open(ARGS[0]))
OUT = Path(ARGS[1])
PREVIEW = len(ARGS) > 2 and ARGS[2] == "preview"
FPS = 24
W, H = 720, 1280
random.seed(7)

B = {b["name"]: b for b in BEATS["beats"]}


def F(sec):
    return int(round(sec * FPS)) + 1


def start(name):
    return F(B[name]["start"])


def end(name):
    b = B[name]
    nxt = [x for x in BEATS["beats"] if x["start"] > b["start"]]
    return F(nxt[0]["start"]) - 1 if nxt else F(BEATS["total"])


LAST = F(BEATS["total"])

# ---------------------------------------------------------------- 準備
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, LAST
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = True
sh.shadow_intensity = 0.55
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.cavity_ridge_factor = 1.2
sh.cavity_valley_factor = 1.0
sh.show_object_outline = True
sh.object_outline_color = (0.05, 0.03, 0.03)
sh.show_specular_highlight = True
sh.background_type = "WORLD"
sc.display.shadow_shift = 0.1
sc.render.film_transparent = False
world = bpy.data.worlds.new("W")
sc.world = world
world.color = (0.3, 0.22, 0.18)
sc.display.render_aa = "8"
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = 0.55

MATS = {}


def mat(color):
    key = tuple(round(c, 3) for c in color)
    if key not in MATS:
        m = bpy.data.materials.new(f"m{len(MATS)}")
        m.diffuse_color = (*color, 1.0)
        m.roughness = 0.5
        MATS[key] = m
    return MATS[key]


def link(obj, color=None):
    if color is not None:
        obj.data.materials.append(mat(color))
    return obj


def box(name, loc, size, color, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bv", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    link(o, color)
    if parent:
        o.parent = parent
        o.location = loc
    return o


def cyl(name, loc, r, depth, color, rot=(0, 0, 0), verts=16, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    link(o, color)
    if parent:
        o.parent = parent
        o.location = loc
    return o


def sphere(name, loc, r, color, seg=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(seg // 2, 4), radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.shade_smooth()
    link(o, color)
    return o


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    sc.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def text(name, body, loc, size, color, rot=(math.radians(90), 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.data.body = body
    o.data.size = size
    o.data.extrude = 0.03
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.materials.append(mat(color))
    return o


def show(objs, f0, f1):
    """f0 から f1 までだけ見えるようにする。"""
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


# 色
SKIN = (0.93, 0.66, 0.48)
BEARD = (0.35, 0.18, 0.08)
SHIRT = (0.16, 0.42, 0.85)
APRON = (0.45, 0.27, 0.13)
PANTS = (0.18, 0.18, 0.22)
BANDANA = (0.9, 0.18, 0.15)
STEEL_L = (0.82, 0.84, 0.86)
STEEL_D = (0.12, 0.12, 0.14)
GRAY = (0.52, 0.53, 0.55)
HOT = (1.0, 0.55, 0.1)
WHITEHOT = (1.0, 0.93, 0.7)
GOLD = (1.0, 0.8, 0.15)

# ---------------------------------------------------------------- 作業場
floor = box("floor", (0, 0, -0.05), (14, 8, 0.1), (0.42, 0.28, 0.17))
wall = box("wall", (0, 2.2, 2.5), (14, 0.2, 5), (0.24, 0.17, 0.14))
for i in range(-6, 7):
    box(f"plank{i}", (i * 1.0, 2.08, 2.5), (0.04, 0.05, 5), (0.19, 0.13, 0.1))
anvil = empty("anvil", (0, 0, 0))
box("anvil_base", (0, 0, 0.25), (0.5, 0.45, 0.5), (0.2, 0.2, 0.22), anvil, bevel=0.02)
box("anvil_waist", (0, 0, 0.6), (0.3, 0.3, 0.3), (0.25, 0.25, 0.27), anvil)
box("anvil_top", (0, 0, 0.82), (1.1, 0.42, 0.16), (0.3, 0.3, 0.33), anvil, bevel=0.03)
horn = cyl("anvil_horn", (-0.7, 0, 0.84), 0.1, 0.4, (0.3, 0.3, 0.33), rot=(0, math.radians(90), 0), verts=12)
horn.parent = anvil
# 炉
forge = empty("forge", (-2.3, 0.6, 0))
box("forge_body", (0, 0, 0.8), (1.4, 1.1, 1.6), (0.55, 0.2, 0.12), forge, bevel=0.04)
box("forge_hole", (0, -0.5, 0.85), (0.9, 0.2, 0.55), (1.0, 0.45, 0.05), forge)
box("forge_glow", (0, -0.58, 0.85), (0.75, 0.05, 0.4), (1.0, 0.85, 0.3), forge)
box("chimney", (0, 0.2, 2.3), (0.5, 0.5, 1.6), (0.4, 0.15, 0.1), forge)
# 道具棚の小物
box("bucket", (2.3, 0.6, 0.3), (0.5, 0.5, 0.6), (0.3, 0.32, 0.35), bevel=0.03)
box("crate", (-3.3, 1.2, 0.35), (0.7, 0.7, 0.7), (0.55, 0.38, 0.2), bevel=0.02)

# ---------------------------------------------------------------- 主人公
# 青いシャツ、赤いバンダナ、茶色のひげの鍛冶屋。オリジナルの人物。
hero = empty("hero", (1.05, -0.05, 0))
box("legL", (-0.15, 0, 0.35), (0.22, 0.25, 0.7), PANTS, hero, bevel=0.02)
box("legR", (0.15, 0, 0.35), (0.22, 0.25, 0.7), PANTS, hero, bevel=0.02)
box("body", (0, 0, 1.05), (0.62, 0.38, 0.75), SHIRT, hero, bevel=0.05)
box("apron", (0, -0.2, 0.95), (0.5, 0.04, 0.8), APRON, hero)
head = empty("head", (0, 0, 1.68), hero)
box("face", (0, 0, 0), (0.5, 0.44, 0.48), SKIN, head, bevel=0.06)
box("beard", (0, -0.2, -0.14), (0.46, 0.1, 0.26), BEARD, head, bevel=0.03)
box("mous", (0, -0.24, -0.02), (0.28, 0.06, 0.07), BEARD, head)
box("nose", (0, -0.25, 0.04), (0.09, 0.08, 0.1), (0.85, 0.5, 0.38), head)
box("eyeL", (-0.11, -0.225, 0.1), (0.07, 0.02, 0.09), (0.05, 0.05, 0.05), head)
box("eyeR", (0.11, -0.225, 0.1), (0.07, 0.02, 0.09), (0.05, 0.05, 0.05), head)
box("browL", (-0.11, -0.23, 0.17), (0.12, 0.02, 0.03), BEARD, head)
box("browR", (0.11, -0.23, 0.17), (0.12, 0.02, 0.03), BEARD, head)
box("bandana", (0, 0, 0.24), (0.54, 0.48, 0.12), BANDANA, head)
box("knot", (0.29, 0.1, 0.22), (0.08, 0.12, 0.12), BANDANA, head)
# 右腕 ハンマーを持つ 肩を軸に回す
armR = empty("armR", (-0.38, 0, 1.32), hero)
box("armR_up", (-0.3, 0, 0), (0.6, 0.16, 0.16), SHIRT, armR, bevel=0.03)
box("handR", (-0.64, 0, 0), (0.14, 0.15, 0.15), SKIN, armR, bevel=0.03)
box("hammer_handle", (-0.64, 0, -0.22), (0.05, 0.05, 0.4), (0.5, 0.33, 0.18), armR)
box("hammer_head", (-0.64, 0, -0.44), (0.28, 0.16, 0.14), (0.22, 0.22, 0.25), armR, bevel=0.02)
# 左腕 普段は下げる
armL = empty("armL", (0.38, 0, 1.32), hero)
box("armL_up", (0, 0, -0.3), (0.16, 0.16, 0.6), SHIRT, armL, bevel=0.03)
box("handL", (0, 0, -0.64), (0.15, 0.15, 0.14), SKIN, armL, bevel=0.03)

REST = (0, math.radians(-15), 0)
UP = (0, math.radians(75), 0)
HIT = (0, math.radians(-22), 0)


def swing(f_hit):
    key(armR, f_hit - 7, rot=REST)
    key(armR, f_hit - 3, rot=UP)
    key(armR, f_hit, rot=HIT)
    key(armR, f_hit + 5, rot=REST)


def sparks(name, center, f0, n=18, color=GOLD, spread=1.2, size=0.05):
    objs = []
    for i in range(n):
        o = box(f"{name}{i}", center, (size, size, size), color)
        ang = random.uniform(0, 2 * math.pi)
        vx, vz = math.cos(ang) * random.uniform(0.4, spread), abs(math.sin(ang)) * random.uniform(0.5, spread) + 0.3
        vy = random.uniform(-0.6, 0.1)
        key(o, f0, loc=center, scale=1)
        mid = Vector(center) + Vector((vx * 0.6, vy * 0.6, vz * 0.6))
        key(o, f0 + 6, loc=mid)
        endp = Vector(center) + Vector((vx, vy, vz * 0.6 - 0.6))
        key(o, f0 + 14, loc=endp, scale=0.01)
        show(o, f0, f0 + 14)
        objs.append(o)
    return objs


# ---------------------------------------------------------------- 鉄の板の束
def plates(name, loc, n=10, w=0.7, d=0.26, h=0.03, gap=0.0, colors=(STEEL_L, STEEL_D)):
    parent = empty(name, loc)
    ps = []
    for i in range(n):
        z = i * (h + gap)
        ps.append(box(f"{name}_{i}", (0, 0, z + h / 2), (w, d, h), colors[i % 2], parent))
    return parent, ps


# ---------------------------------------------------------------- ナイフ
def blade_outline(n=40):
    top, pts = 0.1, []
    for i in range(n + 1):
        x = 0.5 - 1.4 * i / n
        t = (0.5 - x) / 1.4
        pts.append((x, -0.1 + 0.2 * t ** 2.6))
    pts += [(-0.9, top), (0.5, top)]
    return pts


def inside(x, z):
    if x < -0.9 or x > 0.5 or z > 0.1:
        return False
    t = (0.5 - x) / 1.4
    return z >= -0.1 + 0.2 * t ** 2.6


def knife(name, loc, pattern=False, base=GRAY):
    parent = empty(name, loc)
    mesh = bpy.data.meshes.new(name + "_m")
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in blade_outline()]
    bm.faces.new(vs)
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new(name + "_body", mesh)
    sc.collection.objects.link(body)
    body.parent = parent
    sol = body.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.04
    sol.offset = 0
    body.data.materials.append(mat(base))
    if pattern:
        pm = bpy.data.meshes.new(name + "_pat")
        bm = bmesh.new()
        nx, nz = 140, 30
        dx, dz = 1.4 / nx, 0.2 / nz
        faces = []
        for i in range(nx):
            for j in range(nz):
                x0, z0 = -0.9 + i * dx, -0.1 + j * dz
                cx, cz = x0 + dx / 2, z0 + dz / 2
                if not inside(cx, cz):
                    continue
                v = [bm.verts.new((x0, -0.022, z0)), bm.verts.new((x0 + dx, -0.022, z0)),
                     bm.verts.new((x0 + dx, -0.022, z0 + dz)), bm.verts.new((x0, -0.022, z0 + dz))]
                f = bm.faces.new(v)
                val = math.sin(cz * 95 + 2.2 * math.sin(cx * 9.0) + 1.4 * math.sin(cx * 23 + cz * 30))
                f.material_index = 0 if val > 0 else 1
        bm.to_mesh(pm)
        bm.free()
        po = bpy.data.objects.new(name + "_pattern", pm)
        sc.collection.objects.link(po)
        po.parent = parent
        po.data.materials.append(mat((0.88, 0.9, 0.92)))
        po.data.materials.append(mat((0.1, 0.1, 0.12)))
    box(name + "_guard", (0.53, 0, 0.0), (0.06, 0.08, 0.28), (0.8, 0.6, 0.2), parent)
    box(name + "_handle", (0.8, 0, -0.01), (0.5, 0.07, 0.13), (0.38, 0.2, 0.1), parent, bevel=0.02)
    return parent


# ================================================================ 場面
TOP = 0.9  # 金床の上面

# 1 hook: 板を叩くと一瞬でナイフ
f0, f1 = start("hook"), end("hook")
stack, stack_ps = plates("stack", (-0.05, 0, TOP), n=10, gap=0.012)
show(stack, f0, f0 + int(2.55 * FPS) - 1)
swing(f0 + int(0.9 * FPS))
swing(f0 + int(1.8 * FPS))
fboom = f0 + int(2.55 * FPS)
swing(fboom)
k1 = knife("knife_hook", (-0.1, -0.05, TOP + 0.25), pattern=True)
key(k1, fboom, scale=0.01, rot=(0, 0, 0))
key(k1, fboom + 4, scale=1.25)
key(k1, fboom + 8, scale=1.0)
key(k1, f1, rot=(0, math.radians(-8), 0))
show(k1, fboom, f1)
sparks("sp_hook", (-0.05, -0.1, TOP + 0.2), fboom, n=22)
poof = []
for i in range(8):
    o = sphere(f"poof{i}", (-0.1, -0.1, TOP + 0.25), 0.12, (0.95, 0.95, 0.95), seg=8)
    a = i / 8 * 2 * math.pi
    key(o, fboom, loc=(-0.1, -0.1, TOP + 0.25), scale=0.3)
    key(o, fboom + 9, loc=(-0.1 + math.cos(a) * 0.6, -0.15, TOP + 0.25 + math.sin(a) * 0.5), scale=1.2)
    key(o, fboom + 12, scale=0.01)
    show(o, fboom, fboom + 12)

# 2 fail: ナイフが板に戻って崩れる
f0, f1 = start("fail"), end("fail")
fall_parent, fall_ps = plates("fall", (-0.1, 0, TOP + 0.1), n=10, gap=0.0)
show(fall_parent, f0, f1)
for i, p in enumerate(fall_ps):
    base = p.location.copy()
    key(p, f0 + 3, loc=base, rot=(0, 0, 0))
    side = 1 if i % 2 else -1
    tgt = base + Vector((side * random.uniform(0.5, 1.3), random.uniform(-0.6, 0.2), -TOP - 0.1 - base.z + 0.02 + i * 0.01))
    key(p, f0 + 14 + i, loc=tgt, rot=(random.uniform(-0.4, 0.4), random.uniform(-0.5, 0.5), random.uniform(-1.2, 1.2)))
# 主人公 驚く 左腕を上げる
key(armL, f0, rot=(0, 0, 0))
key(armL, f0 + 6, rot=(0, math.radians(-130), 0))
key(armL, f1, rot=(0, math.radians(-130), 0))
key(armL, f1 + 3, rot=(0, 0, 0))
key(head, f0, loc=(0, 0, 1.68))
key(head, f0 + 4, loc=(0, 0, 1.78))
key(head, f0 + 10, loc=(0, 0, 1.68))

# 3 weld: 炉で白熱、ホウ砂、叩いて一体化
f0, f1 = start("weld"), end("weld")
half = f0 + (f1 - f0) // 2
hot, hot_ps = plates("hot", (-2.3, 0.0, 0.75), n=10, gap=0.012, colors=(WHITEHOT, (1.0, 0.75, 0.35)))
show(hot, f0, half)
borax = empty("borax", (-2.0, -0.1, 1.9))
box("borax_box", (0, 0, 0), (0.35, 0.22, 0.45), (0.95, 0.95, 0.98), borax, bevel=0.02)
box("borax_label", (0, -0.115, 0), (0.28, 0.01, 0.18), (0.15, 0.45, 0.9), borax)
key(borax, f0 + 6, loc=(-1.6, -0.1, 2.3), rot=(0, 0, 0))
key(borax, f0 + 16, loc=(-2.05, -0.1, 1.75), rot=(0, math.radians(-110), 0))
show(borax, f0, half)
for i in range(30):
    o = box(f"grain{i}", (-2.25, -0.1, 1.6), (0.035, 0.035, 0.035), (1, 1, 1))
    fs = f0 + 16 + i // 2
    key(o, fs, loc=(-2.25 + random.uniform(-0.05, 0.05), -0.1, 1.6))
    key(o, fs + 8, loc=(-2.3 + random.uniform(-0.3, 0.3), random.uniform(-0.15, 0.05), 0.95))
    show(o, fs, fs + 8)
# 後半 金床で叩いて隙間が閉じる
ham, ham_ps = plates("ham", (-0.05, 0, TOP), n=10, gap=0.03, colors=(HOT, (0.85, 0.35, 0.05)))
show(ham, half + 1, f1)
hits = [half + 8, half + 18, half + 28]
for hi, fh in enumerate(hits):
    swing(fh)
    sparks(f"sp_weld{hi}", (-0.05, -0.12, TOP + 0.3), fh, n=12)
for i, p in enumerate(ham_ps):
    z0 = p.location.z
    key(p, half + 1, loc=(0, 0, z0))
    for hi, fh in enumerate(hits):
        g = 0.03 * (1 - (hi + 1) / 3)
        key(p, fh, loc=(0, 0, i * (0.03 + g) + 0.015))

# 4 fold: 層が倍々で増える 断面図
f0, f1 = start("fold"), end("fold")
FX = 10.0
box("fold_bg", (FX, 1.0, 1.5), (40, 0.1, 40), (0.13, 0.1, 0.09))
counts = [10, 20, 40, 80, 160, 320]
step = int((f1 - f0 + 1) * 0.55) // len(counts)
for ci, n in enumerate(counts):
    parent = empty(f"bil{n}", (FX, 0, 0.6))
    mesh = bpy.data.meshes.new(f"bil{n}m")
    bm = bmesh.new()
    hgt, wid = 1.6, 2.4
    for i in range(n):
        z0 = i * hgt / n
        v = [bm.verts.new((-wid / 2, 0, z0)), bm.verts.new((wid / 2, 0, z0)),
             bm.verts.new((wid / 2, 0, z0 + hgt / n)), bm.verts.new((-wid / 2, 0, z0 + hgt / n))]
        f = bm.faces.new(v)
        f.material_index = i % 2
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(f"bil{n}o", mesh)
    sc.collection.objects.link(o)
    o.parent = parent
    o.data.materials.append(mat(STEEL_L))
    o.data.materials.append(mat(STEEL_D))
    back = box(f"bil{n}back", (0, 0.15, hgt / 2), (wid, 0.3, hgt), GRAY, parent)
    fs, fe = f0 + ci * step, (f0 + (ci + 1) * step - 1) if ci < len(counts) - 1 else f1
    key(parent, fs, scale=(1.08, 1, 1.08))
    key(parent, fs + 3, scale=(1, 1, 1))
    show(parent, fs, fe)
    t = text(f"cnt{n}", f"{n} LAYERS", (FX, -0.2, 2.75), 0.42, GOLD)
    key(t, fs, scale=1.3)
    key(t, fs + 4, scale=1.0)
    show(t, fs, fe)

# 5 gray: 地味な灰色のナイフ 肩をすくめる
f0, f1 = start("gray"), end("gray")
kg = knife("knife_gray", (-0.1, -0.05, TOP + 0.2), pattern=False)
show(kg, f0, f1)
key(armL, f0, rot=(0, 0, 0))
key(armL, f0 + 5, rot=(0, math.radians(-60), math.radians(30)))
key(armL, f1, rot=(0, math.radians(-60), math.radians(30)))
key(armL, f1 + 3, rot=(0, 0, 0))
key(head, f0, rot=(0, 0, 0), loc=(0, 0, 1.68))
key(head, f0 + 6, rot=(0, math.radians(12), 0), loc=(0, 0, 1.62))
key(head, f1, rot=(0, math.radians(12), 0), loc=(0, 0, 1.62))
key(head, f1 + 3, rot=(0, 0, 0), loc=(0, 0, 1.68))
q = text("qmark", "?", (1.05, -0.3, 2.45), 0.5, GOLD)
show(q, f0 + 4, f1)

# 6 etch: 酸に浸けて模様が浮かぶ
f0, f1 = start("etch"), end("etch")
EX = 20.0
box("etch_bg", (EX, 1.2, 1.5), (40, 0.1, 40), (0.12, 0.14, 0.12))
box("etch_table", (EX, 0, 0.35), (2.6, 1.2, 0.7), (0.4, 0.27, 0.16), bevel=0.03)
box("acid", (EX, 0, 1.05), (1.9, 0.6, 0.7), (0.35, 0.85, 0.25), bevel=0.02)
box("acid_top", (EX, 0, 1.41), (1.9, 0.6, 0.02), (0.55, 0.95, 0.4))
for sx in (-1, 1):
    box(f"glass{sx}", (EX + sx * 0.97, 0, 1.1), (0.05, 0.65, 0.8), (0.75, 0.9, 0.85))
kg2 = knife("knife_etch_gray", (EX, -0.05, 1.9), pattern=False)
kp = knife("knife_etch_pat", (EX, -0.05, 1.0), pattern=True)
for k in (kg2, kp):
    k.scale = (1.3, 1.3, 1.3)
down, up = f0 + int(0.25 * (f1 - f0)), f0 + int(0.55 * (f1 - f0))
key(kg2, f0, loc=(EX, -0.05, 2.0))
key(kg2, down, loc=(EX, -0.05, 0.95))
show(kg2, f0, down)
key(kp, up, loc=(EX, -0.05, 0.95))
key(kp, up + 12, loc=(EX, -0.05, 2.0))
key(kp, f1, loc=(EX, -0.05, 2.05), rot=(0, math.radians(-5), 0))
show(kp, up, f1)
for i in range(26):
    o = sphere(f"bub{i}", (EX, -0.31, 0.8), 0.04 + random.random() * 0.03, (0.8, 1.0, 0.7), seg=8)
    fs = down + random.randint(0, max(up - down - 10, 1))
    x = EX + random.uniform(-0.8, 0.8)
    key(o, fs, loc=(x, -0.31, 0.75))
    key(o, fs + 12, loc=(x + random.uniform(-0.1, 0.1), -0.31, 1.45))
    show(o, fs, fs + 12)
sparks("shine", (EX - 0.3, -0.3, 2.0), up + 12, n=14, color=(1, 1, 1), spread=0.9, size=0.04)

# 7 twist: 古いサーベルと消える巻物
f0, f1 = start("twist"), end("twist")
TX = 30.0
box("tw_bg", (TX, 1.2, 1.5), (40, 0.1, 40), (0.18, 0.12, 0.2))
box("tw_stand", (TX, 0, 0.45), (2.4, 0.8, 0.9), (0.3, 0.18, 0.12), bevel=0.04)
sab = empty("sabre", (TX, -0.1, 1.55))
for i in range(24):
    t = i / 23
    x = -1.0 + 2.0 * t
    z = 0.35 * (1 - (2 * t - 1) ** 2) * 0.6
    ang = math.atan2(-0.42 * (2 * t - 1) * 2 / 2.0, 1)
    seg = box(f"sab{i}", (x, 0, z), (0.1, 0.04, 0.14 * (1 - 0.6 * t) + 0.04), (0.55, 0.52, 0.5), sab)
    seg.rotation_euler = (0, -ang, 0)
box("sab_hilt", (1.12, 0, -0.03), (0.32, 0.08, 0.1), (0.75, 0.6, 0.2), sab)
key(sab, f0, rot=(0, 0, math.radians(-8)))
key(sab, f1, rot=(0, 0, math.radians(8)))
show(sab, f0, f1)
scroll = empty("scroll", (TX + 0.9, -0.3, 2.6))
box("scroll_paper", (0, 0, 0), (0.9, 0.03, 0.65), (0.93, 0.85, 0.62), scroll)
for zz in (0.33, -0.33):
    cyl(f"rod{zz}", (0, 0, zz), 0.04, 1.0, (0.45, 0.28, 0.15), rot=(0, math.radians(90), 0), parent=scroll)
for li in range(4):
    box(f"line{li}", (0, -0.02, 0.18 - li * 0.12), (0.6, 0.01, 0.03), (0.35, 0.25, 0.2), scroll)
fade = f0 + int(0.65 * (f1 - f0))
key(scroll, f0, scale=1, rot=(0, 0, 0))
key(scroll, fade, scale=1, rot=(0, math.radians(10), 0))
key(scroll, fade + 10, scale=0.01, rot=(0, math.radians(200), 0))
show(scroll, f0, fade + 10)
sparks("ash", (TX + 0.9, -0.3, 2.6), fade + 6, n=16, color=(0.4, 0.38, 0.36), spread=0.8, size=0.05)

# 8 nano: 顕微鏡の中のカーボンナノチューブ
f0, f1 = start("nano"), end("nano")
NX = 40.0
box("nano_bg", (NX, 1.2, 1.5), (40, 0.1, 40), (0.03, 0.03, 0.05))
ring = cyl("scope_ring", (NX, 0.9, 1.55), 1.55, 0.1, (0.85, 0.85, 0.9), rot=(math.radians(90), 0, 0), verts=64)
disc = cyl("scope_disc", (NX, 0.8, 1.55), 1.45, 0.12, (0.08, 0.12, 0.2), rot=(math.radians(90), 0, 0), verts=64)
tube = empty("tube", (NX, 0, 1.55))
R, rings, per = 0.42, 13, 12
for r in range(rings):
    for k in range(per):
        a = (k + 0.5 * (r % 2)) / per * 2 * math.pi
        o = sphere(f"c{r}_{k}", (0, 0, 0), 0.07, (0.25, 0.85, 1.0) if r % 2 else (0.15, 0.6, 0.95), seg=8)
        o.parent = tube
        o.location = (-1.2 + r * 0.2, R * math.cos(a), R * math.sin(a))
key(tube, f0, rot=(0, 0, math.radians(-25)), scale=0.3)
key(tube, f0 + 10, scale=1.0)
key(tube, f1, rot=(math.radians(300), 0, math.radians(-25)))
show([tube, ring, disc], f0, f1)

# 9 end: ナイフを掲げて踊る
f0, f1 = start("end"), LAST
ke = knife("knife_end", (0.0, -0.1, 2.35), pattern=True)
key(ke, f0, scale=0.01)
key(ke, f0 + 5, scale=1.3)
key(ke, f0 + 9, scale=1.1)
key(ke, f1, rot=(0, 0, math.radians(25)))
show(ke, f0, f1)
for j in range(4):
    fj = f0 + 4 + j * 10
    key(hero, fj, loc=(1.05, -0.05, 0))
    key(hero, fj + 5, loc=(1.05, -0.05, 0.25))
    key(hero, fj + 10, loc=(1.05, -0.05, 0))
key(armL, f0, rot=(0, 0, 0))
key(armL, f0 + 5, rot=(0, math.radians(-160), 0))
key(armR, f0, rot=REST)
key(armR, f0 + 5, rot=(0, math.radians(110), 0))
for i in range(40):
    col = random.choice([(1, 0.3, 0.3), (0.3, 0.7, 1), GOLD, (0.4, 1, 0.5), (1, 0.5, 0.9)])
    o = box(f"conf{i}", (0, 0, 0), (0.07, 0.015, 0.05), col)
    x = random.uniform(-1.8, 2.0)
    fs = f0 + random.randint(0, 20)
    key(o, fs, loc=(x, random.uniform(-0.8, 0.3), 3.6), rot=(0, 0, 0))
    key(o, fs + 30, loc=(x + random.uniform(-0.4, 0.4), random.uniform(-0.8, 0.3), 0.4),
        rot=(random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
    show(o, fs, fs + 30)

# ---------------------------------------------------------------- カメラ
bpy.ops.object.camera_add()
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 32
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 36


def look(frame, pos, target, cut=True):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)
    if cut:
        for fc in cam.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if int(kp.co.x) == frame - 1 or int(kp.co.x) == frame:
                    pass
    return frame


CUTS = []


def shot(f0, f1, p0, t0, p1=None, t1=None):
    look(f0, p0, t0)
    look(f1, p1 or p0, t1 or t0)
    CUTS.append(f0)


s, e = start("hook"), end("fail")
shot(s, e, (0.75, -4.4, 1.95), (0.4, 0, 1.3), (0.6, -3.7, 1.85), (0.35, 0, 1.3))
s, e = start("weld"), end("weld")
half = s + (e - s) // 2
shot(s, half, (-1.9, -3.6, 1.9), (-2.2, 0, 1.15), (-2.0, -3.2, 1.8), (-2.2, 0, 1.15))
shot(half + 1, e, (0.5, -3.7, 1.9), (0.3, 0, 1.25), (0.45, -3.3, 1.8), (0.25, 0, 1.25))
s, e = start("fold"), end("fold")
shot(s, e, (FX, -6.2, 1.75), (FX, 0, 1.6), (FX, -5.8, 1.75), (FX, 0, 1.6))
s, e = start("gray"), end("gray")
shot(s, e, (0.6, -4.4, 2.0), (0.35, 0, 1.35), (0.55, -4.1, 1.95), (0.35, 0, 1.4))
s, e = start("etch"), end("etch")
shot(s, e, (EX, -5.0, 1.8), (EX, 0, 1.45), (EX, -4.3, 1.9), (EX, 0, 1.6))
s, e = start("twist"), end("twist")
shot(s, e, (TX, -5.2, 1.9), (TX, 0, 1.75), (TX + 0.2, -4.6, 1.95), (TX + 0.2, 0, 1.8))
s, e = start("nano"), end("nano")
shot(s, e, (NX, -5.4, 1.55), (NX, 0, 1.55), (NX, -4.6, 1.55), (NX, 0, 1.55))
s, e = start("end"), LAST
shot(s, e, (0.7, -5.0, 2.3), (0.5, 0, 1.75), (0.6, -4.4, 2.2), (0.5, 0, 1.8))

# 切り替わりは一瞬で、各ショットの中はなめらかに動かす
for fc in cam.animation_data.action.fcurves:
    pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
    for i, kp in enumerate(pts):
        kp.interpolation = "LINEAR"
        nxt = pts[i + 1] if i + 1 < len(pts) else None
        if nxt is not None and int(nxt.co.x) in CUTS:
            kp.interpolation = "CONSTANT"

# 板や小物の動きは弾むように
for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action and o is not cam:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == "hide_render":
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"

# ---------------------------------------------------------------- 描画
OUT.mkdir(parents=True, exist_ok=True)
if PREVIEW:
    for b in BEATS["beats"]:
        fr = F(b["start"] + b["dur"] * 0.6)
        sc.frame_set(fr)
        sc.render.filepath = str(OUT / f"pv_{b['name']}.png")
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", b["name"], fr)
else:
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(OUT / "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", LAST)
