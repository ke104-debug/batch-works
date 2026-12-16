"""動画006 ダマスカスのナイフ 失敗が主人公に起きる版の映像。Blender 4.2 の Workbench で描画する。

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
    n = int(n * 1.8)
    size = size * 1.3
    spread = spread * 1.25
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


# ================================================================ 場面 動画006
# 失敗はすべて主人公の身に起きる。理由は矢印で見せる。
TOP = 0.9
HERO = (1.05, -0.05, 0)
bpy.data.objects["bucket"].location = (3.6, 1.0, 0.3)


def hide(objs, f0, f1):
    """f0 から f1 までだけ見えなくする。それ以外は見える。"""
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    for o in objs:
        for c in [o] + list(o.children_recursive):
            c.hide_render = False
            c.keyframe_insert("hide_render", frame=1)
            c.hide_render = True
            c.keyframe_insert("hide_render", frame=f0)
            c.hide_render = False
            c.keyframe_insert("hide_render", frame=f1 + 1)


def arrow(name, p0, p1, color, r=0.05):
    """p0 から p1 へ向く矢印。親の空オブジェクトを返す。"""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    par = empty(name, p0)
    q = d.to_track_quat("Z", "Y")
    par.rotation_euler = q.to_euler()
    L = d.length
    cyl(name + "_s", (0, 0, L * 0.4), r, L * 0.8, color, parent=par, verts=10)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=r * 2.6, depth=L * 0.3, location=(0, 0, 0))
    c = bpy.context.object
    c.name = name + "_h"
    link(c, color)
    c.parent = par
    c.location = (0, 0, L * 0.85)
    return par


def pop_arrow(a, f0, f1, wobble=0.0):
    key(a, f0, scale=0.01)
    key(a, f0 + 4, scale=1.15)
    key(a, f0 + 7, scale=1.0)
    show(a, f0, f1)


def stars(name, center, f0, f1, n=5, radius=0.3, color=GOLD):
    par = empty(name, center)
    for i in range(n):
        a = i / n * 2 * math.pi
        b = box(f"{name}{i}", (radius * math.cos(a), radius * math.sin(a) * 0.4, 0.05 * math.sin(a * 2)),
                (0.09, 0.09, 0.09), color, par)
        b.rotation_euler = (0.6, 0.6, a)
    key(par, f0, rot=(0, 0, 0), scale=0.2)
    key(par, f0 + 4, scale=1.0)
    key(par, f1, rot=(0, 0, math.radians(540)))
    show(par, f0, f1)
    return par


# 1 hook: 叩くと一瞬でナイフ
f0, f1 = start("hook"), end("hook")
stack, _ = plates("stack", (-0.05, 0, TOP), n=10, gap=0.012)
fboom = f0 + int(2.55 * FPS)
show(stack, f0, fboom - 1)
swing(f0 + int(0.9 * FPS))
swing(f0 + int(1.8 * FPS))
swing(fboom)
k1 = knife("knife_hook", (-0.1, -0.05, TOP + 0.25), pattern=True)
key(k1, fboom, scale=0.01)
key(k1, fboom + 4, scale=1.25)
key(k1, fboom + 8, scale=1.0)
show(k1, fboom, f1)
sparks("sp_hook", (-0.05, -0.1, TOP + 0.2), fboom, n=22)
for i in range(8):
    o = sphere(f"poof{i}", (-0.1, -0.1, TOP + 0.25), 0.12, (0.95, 0.95, 0.95), seg=8)
    a = i / 8 * 2 * math.pi
    key(o, fboom, loc=(-0.1, -0.1, TOP + 0.25), scale=0.3)
    key(o, fboom + 9, loc=(-0.1 + math.cos(a) * 0.6, -0.15, TOP + 0.25 + math.sin(a) * 0.5), scale=1.2)
    key(o, fboom + 12, scale=0.01)
    show(o, fboom, fboom + 12)

# 2 foot: 板が崩れて足に落ちる 片足で跳ねる
f0, f1 = start("foot"), end("foot")
fp, fps_ = plates("footplates", (-0.1, 0, TOP + 0.1), n=10)
show(fp, f0, LAST)
impact = f0 + int(1.55 * FPS)
for i, p in enumerate(fps_):
    base = p.location.copy()
    key(p, f0 + 2, loc=base, rot=(0, 0, 0))
    if i < 6:
        tgt = Vector((random.uniform(-0.9, 0.3), random.uniform(-0.5, 0.2), -TOP - 0.1 + 0.02 + i * 0.012))
        key(p, f0 + 12 + i, loc=tgt, rot=(random.uniform(-0.3, 0.3), 0, random.uniform(-1, 1)))
    else:
        # 残りの4枚は主人公の足の上へ
        mid = Vector((0.8, -0.25, 0.4))
        tgt = Vector((1.3, -0.25, -TOP - 0.1 + 0.03 + (i - 6) * 0.035))
        key(p, impact - 8, loc=base + Vector((0.1, 0, 0.05)))
        key(p, impact - 3, loc=mid)
        key(p, impact, loc=tgt, rot=(0, 0, random.uniform(-0.3, 0.3)))
hero = bpy.data.objects["hero"]
legR = bpy.data.objects["legR"]
for j in range(3):
    fj = impact + 2 + j * 9
    key(hero, fj, loc=HERO, rot=(0, 0, 0))
    key(hero, fj + 4, loc=(HERO[0] - 0.1, HERO[1], 0.3), rot=(0, math.radians(-8), 0))
    key(hero, fj + 9, loc=HERO, rot=(0, 0, 0))
key(armL, impact, rot=(0, 0, 0))
key(armL, impact + 3, rot=(0, math.radians(-120), math.radians(20)))
key(armL, f1, rot=(0, math.radians(-120), math.radians(20)))
key(armL, f1 + 3, rot=(0, 0, 0))
stars("ouch", (HERO[0] + 0.15, -0.25, 0.25), impact, f1, n=5, radius=0.28, color=(1, 0.25, 0.2))
# 包帯 足に落ちてから最後まで
band = box("bandage", (HERO[0] + 0.15, -0.06, 0.1), (0.26, 0.3, 0.16), (0.97, 0.97, 0.95), bevel=0.02)
band.parent = hero
band.location = (0.15, -0.01, 0.1)
show(band, f1 + 1, LAST)

# 3 heat: 炉で白熱 熱の矢印
f0, f1 = start("heat"), end("heat")
hot, _ = plates("hot", (-2.3, 0.0, 0.75), n=10, gap=0.012, colors=(WHITEHOT, (1.0, 0.75, 0.35)))
show(hot, f0, f1)
for i, dx in enumerate((-0.45, 0.0, 0.45)):
    a = arrow(f"heatarrow{i}", (-2.3 + dx, -0.7, 0.95), (-2.3 + dx * 1.3, -0.7, 1.75), (1.0, 0.45, 0.1), r=0.04)
    pop_arrow(a, f0 + 3 + i * 3, f1)
    key(a, f0 + 3 + i * 3, loc=(-2.3 + dx, -0.7, 0.95))
    key(a, f1, loc=(-2.3 + dx, -0.7, 1.15))

# 4 bounce: 酸化皮膜でハンマーが弾かれて頭に落ちる
f0, f1 = start("bounce"), end("bounce")
crust, crust_ps = plates("crust", (-0.05, 0, TOP), n=10, gap=0.03, colors=(HOT, (0.85, 0.35, 0.05)))
show(crust, f0, f1)
flakes = []
for i in range(14):
    b = box(f"scale{i}", (-0.05 + random.uniform(-0.32, 0.32), -0.14, TOP + random.uniform(0.02, 0.32)),
            (random.uniform(0.06, 0.14), 0.02, random.uniform(0.03, 0.06)), (0.12, 0.1, 0.1))
    key(b, f0 + int(0.2 * FPS) + i, scale=0.01)
    key(b, f0 + int(0.2 * FPS) + i + 4, scale=1.0)
    show(b, f0 + int(0.2 * FPS) + i, f1)
    flakes.append(b)
fhit = f0 + int(1.9 * FPS)
swing(fhit)
arm_hammer = [bpy.data.objects["hammer_handle"], bpy.data.objects["hammer_head"]]
hide(arm_hammer, fhit + 1, f1)
fh = empty("flyhammer", (-0.05, -0.05, TOP + 0.4))
box("fh_handle", (0, 0, 0.2), (0.05, 0.05, 0.4), (0.5, 0.33, 0.18), fh)
box("fh_head", (0, 0, 0), (0.28, 0.16, 0.14), (0.22, 0.22, 0.25), fh, bevel=0.02)
headpos = Vector(HERO) + Vector((0, -0.05, 2.15))
key(fh, fhit + 1, loc=(-0.05, -0.05, TOP + 0.35), rot=(0, 0, 0))
key(fh, fhit + 8, loc=(0.5, -0.1, 3.0), rot=(0, math.radians(400), 0))
key(fh, fhit + 13, loc=headpos, rot=(0, math.radians(720), 0))
key(fh, fhit + 22, loc=Vector(HERO) + Vector((0.6, -0.4, 0.07)), rot=(0, math.radians(800), math.radians(30)))
show(fh, fhit + 1, f1)
sparks("sp_bounce", (-0.05, -0.15, TOP + 0.35), fhit, n=10)
head = bpy.data.objects["head"]
bonk = fhit + 13
key(head, bonk - 1, scale=(1, 1, 1), loc=(0, 0, 1.68))
key(head, bonk + 2, scale=(1.12, 1.12, 0.8), loc=(0, 0, 1.6))
key(head, bonk + 7, scale=(1, 1, 1), loc=(0, 0, 1.68))
stars("dizzy", Vector(HERO) + Vector((0, 0, 2.1)), bonk, f1, n=6, radius=0.38)

# 5 borax: ホウ砂をかけると皮膜が流れ出し、叩くたびにくっつく
f0, f1 = start("borax"), end("borax")
bil, bil_ps = plates("bil", (-0.05, 0, TOP), n=10, gap=0.03, colors=(HOT, (0.85, 0.35, 0.05)))
show(bil, f0, f1)
bx = empty("borax", (-0.2, -0.1, 1.9))
box("borax_box", (0, 0, 0), (0.42, 0.26, 0.55), (0.95, 0.95, 0.98), bx, bevel=0.02)
box("borax_band", (0, -0.135, 0.05), (0.36, 0.01, 0.2), (0.15, 0.45, 0.9), bx)
t = text("borax_txt", "BORAX", (0, -0.15, 0.05), 0.11, (1, 1, 1))
t.parent = bx
t.location = (0, -0.15, 0.05)
key(bx, f0, loc=(0.4, -0.1, 2.4), rot=(0, 0, 0))
key(bx, f0 + 8, loc=(-0.15, -0.1, 1.75), rot=(0, math.radians(-115), 0))
key(bx, f0 + 30, loc=(-0.15, -0.1, 1.75), rot=(0, math.radians(-115), 0))
key(bx, f0 + 38, loc=(-1.0, -0.1, 2.6), rot=(0, 0, 0))
show(bx, f0, f0 + 38)
for i in range(30):
    o = box(f"grain{i}", (-0.35, -0.1, 1.55), (0.035, 0.035, 0.035), (1, 1, 1))
    fs = f0 + 9 + i // 2
    key(o, fs, loc=(-0.35 + random.uniform(-0.04, 0.04), -0.1, 1.55))
    key(o, fs + 8, loc=(-0.05 + random.uniform(-0.3, 0.3), random.uniform(-0.12, 0.05), TOP + 0.35))
    show(o, fs, fs + 8)
# 皮膜が両側へ流れ出す 矢印付き
melt = f0 + 22
for i, b in enumerate(flakes):
    side = -1 if b.location.x < -0.05 else 1
    key(b, melt, loc=b.location.copy(), scale=1.0)
    key(b, melt + 14, loc=b.location + Vector((side * 0.55, 0, -0.25)), scale=0.01)
    show(b, f0, melt + 14)
for sgn in (-1, 1):
    a = arrow(f"out{sgn}", (-0.05 + sgn * 0.42, -0.25, TOP + 0.2), (-0.05 + sgn * 0.95, -0.25, TOP + 0.05),
              (0.15, 0.15, 0.15), r=0.035)
    pop_arrow(a, melt, melt + 24)
hits = [melt + 20, melt + 30, melt + 40]
for hi, fh_ in enumerate(hits):
    swing(fh_)
    sparks(f"sp_weld{hi}", (-0.05, -0.12, TOP + 0.3), fh_, n=12)
for i, p in enumerate(bil_ps):
    z0 = p.location.z
    key(p, melt, loc=(0, 0, z0))
    for hi, fh_ in enumerate(hits):
        g = 0.03 * (1 - (hi + 1) / 3)
        key(p, fh_, loc=(0, 0, i * (0.03 + g) + 0.015))

# 6 fold: 層が倍々で増える 断面図
f0, f1 = start("fold"), end("fold")
FX = 10.0
box("fold_bg", (FX, 1.0, 1.5), (9.6, 0.1, 40), (0.13, 0.1, 0.09))
counts = [10, 20, 40, 80, 160, 320]
step = int((f1 - f0 + 1) * 0.55) // len(counts)
for ci, n in enumerate(counts):
    parent = empty(f"bilf{n}", (FX, 0, 0.6))
    mesh = bpy.data.meshes.new(f"bilf{n}m")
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
    o = bpy.data.objects.new(f"bilf{n}o", mesh)
    sc.collection.objects.link(o)
    o.parent = parent
    o.data.materials.append(mat(STEEL_L))
    o.data.materials.append(mat(STEEL_D))
    box(f"bilf{n}back", (0, 0.15, hgt / 2), (wid, 0.3, hgt), GRAY, parent)
    fs, fe = f0 + ci * step, (f0 + (ci + 1) * step - 1) if ci < len(counts) - 1 else f1
    key(parent, fs, scale=(1.08, 1, 1.08))
    key(parent, fs + 3, scale=(1, 1, 1))
    show(parent, fs, fe)
    t = text(f"cnt{n}", f"{n} LAYERS", (FX, -0.2, 2.75), 0.42, GOLD)
    key(t, fs, scale=1.3)
    key(t, fs + 4, scale=1.0)
    show(t, fs, fe)


def bendable_knife(name, loc):
    """曲げられるナイフ。刃を細かい面で作り、BENDで曲げる。"""
    parent = empty(name, loc)
    pm = bpy.data.meshes.new(name + "_bm")
    bm = bmesh.new()
    nx, nz = 70, 8
    dx, dz = 1.4 / nx, 0.2 / nz
    for i in range(nx):
        for j in range(nz):
            x0, z0 = -0.9 + i * dx, -0.1 + j * dz
            if not inside(x0 + dx / 2, z0 + dz / 2):
                continue
            v = [bm.verts.new((x0, 0, z0)), bm.verts.new((x0 + dx, 0, z0)),
                 bm.verts.new((x0 + dx, 0, z0 + dz)), bm.verts.new((x0, 0, z0 + dz))]
            bm.faces.new(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(pm)
    bm.free()
    body = bpy.data.objects.new(name + "_body", pm)
    sc.collection.objects.link(body)
    body.parent = parent
    sol = body.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.04
    sol.offset = 0
    body.data.materials.append(mat(GRAY))
    box(name + "_guard", (0.53, 0, 0.0), (0.06, 0.08, 0.28), (0.8, 0.6, 0.2), parent)
    box(name + "_handle", (0.8, 0, -0.01), (0.5, 0.07, 0.13), (0.38, 0.2, 0.1), parent, bevel=0.02)
    m = body.modifiers.new("bend", "SIMPLE_DEFORM")
    m.deform_method = "BEND"
    m.deform_axis = "Y"
    m.angle = 0.0
    return parent, m


def bend_key(m, frame, deg):
    m.angle = math.radians(deg)
    m.id_data.keyframe_insert(f'modifiers["{m.name}"].angle', frame=frame)


# 7 bend: 焼き入れ前のナイフはスプーンのように曲がる
f0, f1 = start("bend"), end("bend")
kb, mb = bendable_knife("knife_bend", (-0.05, -0.05, TOP + 0.12))
show(kb, f0, f1)
press = f0 + int(0.9 * FPS)
bend_key(mb, f0, 0)
bend_key(mb, press, 0)
bend_key(mb, press + 10, -55)
bend_key(mb, f1, -60)
key(armR, f0, rot=REST)
key(armR, press, rot=(0, math.radians(-30), 0))
key(armR, press + 10, rot=(0, math.radians(-45), 0))
key(armR, f1, rot=(0, math.radians(-45), 0))
key(armR, f1 + 1, rot=REST)
a = arrow("pressarrow", (-0.45, -0.3, TOP + 0.85), (-0.45, -0.3, TOP + 0.35), (0.95, 0.25, 0.2), r=0.04)
pop_arrow(a, press - 4, f1)
q = text("qmark2", "?!", (1.05, -0.3, 2.5), 0.5, GOLD)
show(q, press + 8, f1)

# 8 oil: 油に入れると炎が上がり、ひげが焦げる
f0, f1 = start("oil"), end("oil")
OILX = -1.25
tank = empty("oiltank", (OILX, 0, 0))
box("tank_body", (0, 0, 0.32), (0.75, 0.55, 0.64), (0.25, 0.25, 0.27), tank, bevel=0.03)
box("tank_oil", (0, 0, 0.645), (0.65, 0.45, 0.02), (0.55, 0.38, 0.08), tank)
show(tank, f0, f1)
OILHERO = (-0.45, -0.05, 0)
key(hero, f0 - 1, loc=HERO)
key(hero, f0, loc=OILHERO)
key(hero, f1, loc=OILHERO)
key(hero, f1 + 1, loc=HERO)
for fc in hero.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        if int(kp.co.x) in (f0 - 1, f0, f1, f1 + 1):
            kp.interpolation = "CONSTANT"
kh = knife("knife_hot", (OILX, -0.05, 1.5), pattern=False, base=(1.0, 0.35, 0.08))
kh.rotation_euler = (0, math.radians(90), 0)
dunk = f0 + int(0.8 * FPS)
key(kh, f0, loc=(OILX, -0.05, 1.6))
key(kh, dunk, loc=(OILX, -0.05, 0.75))
show(kh, f0, dunk)
flames = []
for i in range(14):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.24, depth=0.9, location=(OILX, 0, 0.9))
    c = bpy.context.object
    c.name = f"flame{i}"
    link(c, [(1.0, 0.45, 0.05), (1.0, 0.75, 0.1), (1.0, 0.3, 0.05)][i % 3])
    dx = random.uniform(-0.25, 0.25)
    key(c, dunk, loc=(OILX + dx, -0.05, 0.7), scale=(0.2, 0.2, 0.2), rot=(0, 0, 0))
    key(c, dunk + 5, loc=(OILX + dx + 0.25, -0.05, 1.25), scale=(1.2, 1.2, 1.6), rot=(0, math.radians(25), 0))
    key(c, dunk + 12, loc=(OILX + dx + 0.6, -0.1, 1.75), scale=(1.0, 1.0, 1.3), rot=(0, math.radians(35), 0))
    key(c, dunk + 26, loc=(OILX + dx + 0.5, -0.05, 1.4), scale=(0.01, 0.01, 0.01))
    show(c, dunk, dunk + 26)
# 焦げたひげ 炎が当たってから最後まで
beard = bpy.data.objects["beard"]
mous = bpy.data.objects["mous"]
burnt = []
for src in (beard, mous):
    cp = src.copy()
    cp.data = src.data.copy()
    cp.data.materials.clear()
    cp.data.materials.append(mat((0.06, 0.05, 0.05)))
    sc.collection.objects.link(cp)
    cp.parent = head
    cp.location = src.location + Vector((0, -0.005, 0))
    burnt.append(cp)
scorch = dunk + 9
hide([beard, mous], scorch, LAST)
show(burnt, scorch, LAST)
for i in range(10):
    o = sphere(f"smoke{i}", (0, 0, 0), 0.09, (0.45, 0.45, 0.47), seg=8)
    fs = scorch + i * 2
    base_ = Vector(OILHERO) + Vector((random.uniform(-0.15, 0.15), -0.3, 1.5))
    key(o, fs, loc=base_, scale=0.4)
    key(o, fs + 18, loc=base_ + Vector((random.uniform(-0.2, 0.2), 0, 0.9)), scale=1.4)
    show(o, fs, min(fs + 18, f1 + 20))
key(head, scorch, loc=(0, 0, 1.68))
key(head, scorch + 3, loc=(0, 0.04, 1.75))
key(head, scorch + 9, loc=(0, 0, 1.68))

# 9 shatter: 硬すぎて落とすとガラスのように割れる
f0, f1 = start("shatter"), end("shatter")
ks = knife("knife_hard", (0.45, -0.35, 1.15), pattern=False, base=(0.35, 0.36, 0.4))
drop = f0 + int(1.9 * FPS)
key(ks, f0, loc=(0.45, -0.35, 1.15), rot=(0, 0, 0))
key(ks, drop - 8, loc=(0.45, -0.35, 1.15), rot=(0, 0, 0))
key(ks, drop, loc=(0.45, -0.35, 0.12), rot=(0, math.radians(-10), 0))
show(ks, f0, drop)
for i in range(12):
    o = box(f"shard{i}", (0.45, -0.35, 0.1), (random.uniform(0.05, 0.16), 0.03, random.uniform(0.04, 0.09)),
            (0.45, 0.46, 0.5))
    ang = random.uniform(0, math.pi)
    key(o, drop, loc=(0.45 + random.uniform(-0.4, 0.4), -0.35, 0.1), rot=(0, 0, 0))
    key(o, drop + 6, loc=(0.45 + math.cos(ang) * 0.6, -0.35 - random.uniform(0, 0.4), 0.1 + math.sin(ang) * 0.5),
        rot=(random.uniform(0, 6), random.uniform(0, 6), 0))
    key(o, drop + 14, loc=(0.45 + math.cos(ang) * 0.9, -0.35 - random.uniform(0.2, 0.6), 0.03))
    show(o, drop, f1)
key(armL, f0 - 1, rot=(0, 0, 0))
key(armL, f0, rot=(0, math.radians(-70), 0))
key(armL, drop - 8, rot=(0, math.radians(-70), 0))
key(armL, drop - 4, rot=(0, 0, 0))
key(head, drop + 2, loc=(0, 0, 1.68))
key(head, drop + 6, loc=(0, -0.05, 1.6))
key(head, f1, loc=(0, -0.05, 1.6))
key(head, f1 + 2, loc=(0, 0, 1.68))

# 10 temper: もう1本作ってオーブンで焼く 曲げても戻る
f0, f1 = start("temper"), end("temper")
oven = empty("oven", (2.35, 0.3, 0))
box("oven_body", (0, 0, 0.75), (0.95, 0.8, 0.9), (0.85, 0.85, 0.88), oven, bevel=0.04)
box("oven_window", (0, -0.41, 0.72), (0.6, 0.02, 0.4), (1.0, 0.55, 0.15), oven)
box("oven_panel", (0, -0.41, 1.1), (0.8, 0.02, 0.1), (0.2, 0.2, 0.22), oven)
for lx in (-0.38, 0.38):
    box(f"oven_leg{lx}", (lx, 0, 0.15), (0.08, 0.08, 0.3), (0.2, 0.2, 0.22), oven)
show(oven, f0, f1)
clock = text("clock", "2 HRS", (2.35, -0.2, 1.55), 0.22, (0.15, 0.15, 0.15))
show(clock, f0 + 4, f1)
ding = f0 + int(1.4 * FPS)
kt, mt = bendable_knife("knife_temper", (2.35, -0.3, 0.72))
key(kt, ding, loc=(2.35, -0.3, 0.72), scale=0.6)
key(kt, ding + 8, loc=(0.0, -0.1, TOP + 0.12), scale=1.0)
show(kt, ding, f1)
flex = ding + 14
bend_key(mt, flex, 0)
bend_key(mt, flex + 5, -22)
bend_key(mt, flex + 10, 8)
bend_key(mt, flex + 14, -4)
bend_key(mt, flex + 18, 0)
th = text("thumb", "OK!", (1.05, -0.3, 2.5), 0.4, (0.35, 0.95, 0.4))
show(th, flex + 16, f1)

# 11 etch: 酸に浸けて模様が浮かぶ
f0, f1 = start("etch"), end("etch")
EX = 20.0
box("etch_bg", (EX, 1.2, 1.5), (9.6, 0.1, 40), (0.12, 0.14, 0.12))
box("etch_table", (EX, 0, 0.35), (2.6, 1.2, 0.7), (0.4, 0.27, 0.16), bevel=0.03)
box("acid", (EX, 0, 1.05), (1.9, 0.6, 0.7), (0.35, 0.85, 0.25), bevel=0.02)
box("acid_top", (EX, 0, 1.41), (1.9, 0.6, 0.02), (0.55, 0.95, 0.4))
for sx in (-1, 1):
    box(f"glass{sx}", (EX + sx * 0.97, 0, 1.1), (0.05, 0.65, 0.8), (0.75, 0.9, 0.85))
kg2 = knife("knife_etch_gray", (EX, -0.05, 1.9), pattern=False)
kp = knife("knife_etch_pat", (EX, -0.05, 1.0), pattern=True)
for k in (kg2, kp):
    k.scale = (1.3, 1.3, 1.3)
down, up = f0 + int(0.42 * (f1 - f0)), f0 + int(0.72 * (f1 - f0))
key(kg2, f0, loc=(EX, -0.05, 2.0))
key(kg2, down - 10, loc=(EX, -0.05, 2.0))
key(kg2, down, loc=(EX, -0.05, 0.95))
show(kg2, f0, down)
key(kp, up, loc=(EX, -0.05, 0.95))
key(kp, up + 10, loc=(EX, -0.05, 2.0))
key(kp, f1, loc=(EX, -0.05, 2.05), rot=(0, math.radians(-5), 0))
show(kp, up, f1)
for i in range(26):
    o = sphere(f"bub{i}", (EX, -0.31, 0.8), 0.04 + random.random() * 0.03, (0.8, 1.0, 0.7), seg=8)
    fs = down + random.randint(0, max(up - down - 10, 1))
    x = EX + random.uniform(-0.8, 0.8)
    key(o, fs, loc=(x, -0.31, 0.75))
    key(o, fs + 12, loc=(x + random.uniform(-0.1, 0.1), -0.31, 1.45))
    show(o, fs, fs + 12)
sparks("shine", (EX - 0.3, -0.3, 2.0), up + 10, n=14, color=(1, 1, 1), spread=0.9, size=0.04)

# 12 fact: 失われた製法とカーボンナノチューブ
f0, f1 = start("fact"), end("fact")
split = f0 + int(0.52 * (f1 - f0))
TX = 30.0
box("tw_bg", (TX, 1.2, 1.5), (9.6, 0.1, 40), (0.18, 0.12, 0.2))
box("tw_stand", (TX, 0, 0.45), (2.4, 0.8, 0.9), (0.3, 0.18, 0.12), bevel=0.04)
sab = empty("sabre", (TX, -0.1, 1.55))
for i in range(24):
    tt = i / 23
    x = -1.0 + 2.0 * tt
    z = 0.35 * (1 - (2 * tt - 1) ** 2) * 0.6
    ang = math.atan2(-0.42 * (2 * tt - 1), 1)
    seg = box(f"sab{i}", (x, 0, z), (0.1, 0.04, 0.14 * (1 - 0.6 * tt) + 0.04), (0.55, 0.52, 0.5), sab)
    seg.rotation_euler = (0, -ang, 0)
box("sab_hilt", (1.12, 0, -0.03), (0.32, 0.08, 0.1), (0.75, 0.6, 0.2), sab)
key(sab, f0, rot=(0, 0, math.radians(-8)))
key(sab, split, rot=(0, 0, math.radians(8)))
show(sab, f0, split)
scroll = empty("scroll", (TX + 0.9, -0.3, 2.6))
box("scroll_paper", (0, 0, 0), (0.9, 0.03, 0.65), (0.93, 0.85, 0.62), scroll)
for zz in (0.33, -0.33):
    cyl(f"rod{zz}", (0, 0, zz), 0.04, 1.0, (0.45, 0.28, 0.15), rot=(0, math.radians(90), 0), parent=scroll)
for li in range(4):
    box(f"line{li}", (0, -0.02, 0.18 - li * 0.12), (0.6, 0.01, 0.03), (0.35, 0.25, 0.2), scroll)
fade = f0 + int(0.6 * (split - f0))
key(scroll, f0, scale=1, rot=(0, 0, 0))
key(scroll, fade, scale=1, rot=(0, math.radians(10), 0))
key(scroll, fade + 10, scale=0.01, rot=(0, math.radians(200), 0))
show(scroll, f0, fade + 10)
sparks("ash", (TX + 0.9, -0.3, 2.6), fade + 6, n=16, color=(0.4, 0.38, 0.36), spread=0.8, size=0.05)
NX = 40.0
box("nano_bg", (NX, 1.2, 1.5), (9.6, 0.1, 40), (0.03, 0.03, 0.05))
ring = cyl("scope_ring", (NX, 0.9, 1.55), 1.55, 0.1, (0.85, 0.85, 0.9), rot=(math.radians(90), 0, 0), verts=64)
disc = cyl("scope_disc", (NX, 0.8, 1.55), 1.45, 0.12, (0.08, 0.12, 0.2), rot=(math.radians(90), 0, 0), verts=64)
tube = empty("tube", (NX, 0, 1.55))
R, rings, per = 0.42, 13, 12
for r in range(rings):
    for kk in range(per):
        a_ = (kk + 0.5 * (r % 2)) / per * 2 * math.pi
        o = sphere(f"c{r}_{kk}", (0, 0, 0), 0.07, (0.25, 0.85, 1.0) if r % 2 else (0.15, 0.6, 0.95), seg=8)
        o.parent = tube
        o.location = (-1.2 + r * 0.2, R * math.cos(a_), R * math.sin(a_))
key(tube, split + 1, rot=(0, 0, math.radians(-25)), scale=0.3)
key(tube, split + 11, scale=1.0)
key(tube, f1, rot=(math.radians(300), 0, math.radians(-25)))
show([tube, ring, disc], split + 1, f1)

# 13 end: 焦げたひげと包帯のまま、ナイフを掲げて踊る
f0, f1 = start("end"), LAST
ke = knife("knife_end", (0.0, -0.1, 2.35), pattern=True)
key(ke, f0, scale=0.01)
key(ke, f0 + 5, scale=1.3)
key(ke, f0 + 9, scale=1.1)
key(ke, f1, rot=(0, 0, math.radians(25)))
show(ke, f0, f1)
for j in range(4):
    fj = f0 + 4 + j * 10
    key(hero, fj, loc=HERO)
    key(hero, fj + 5, loc=(HERO[0], HERO[1], 0.25))
    key(hero, fj + 10, loc=HERO)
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


# ---------------------------------------------------------------- 演出の追加 表情、背景の色、火の粉
# 驚いた口と大きな目。失敗の場面だけ出す
mouth_o = box("mouth_o", (0, -0.235, -0.09), (0.12, 0.02, 0.1), (0.25, 0.05, 0.05), head)
eyeL_big = box("eyeL_big", (-0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), head)
eyeR_big = box("eyeR_big", (0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), head)
pupL = box("pupL", (-0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), head)
pupR = box("pupR", (0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), head)
shock = [mouth_o, eyeL_big, eyeR_big, pupL, pupR]
for o in shock:
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=1)
SHOCK = [
    (start("foot") + int(1.5 * FPS), end("foot")),
    (start("bounce") + int(1.9 * FPS) + 12, end("bounce")),
    (start("bend") + int(0.9 * FPS) + 6, end("bend")),
    (start("oil") + int(0.8 * FPS) + 6, end("oil")),
    (start("shatter") + int(1.9 * FPS), end("shatter")),
    (start("etch"), start("etch") + int(0.35 * (end("etch") - start("etch")))),
]
for a_, b_ in SHOCK:
    for o in shock:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=a_)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=b_ + 1)
# 喜んだ口 最後の場面
smile = box("smile", (0, -0.235, -0.08), (0.18, 0.02, 0.05), (0.25, 0.05, 0.05), head)
show(smile, start("end"), LAST)

# 場面ごとの背景の色 world.color を切り替える
MOOD = {
    "hook": (0.32, 0.22, 0.17), "foot": (0.34, 0.16, 0.14), "heat": (0.45, 0.2, 0.08),
    "bounce": (0.3, 0.2, 0.17), "borax": (0.2, 0.26, 0.34), "fold": (0.18, 0.16, 0.24),
    "bend": (0.3, 0.24, 0.16), "oil": (0.45, 0.14, 0.06), "shatter": (0.22, 0.24, 0.3),
    "temper": (0.36, 0.28, 0.16), "etch": (0.14, 0.3, 0.16), "fact": (0.22, 0.12, 0.3),
    "end": (0.42, 0.33, 0.12),
}
for b in BEATS["beats"]:
    world.color = MOOD.get(b["name"], (0.3, 0.22, 0.18))
    world.keyframe_insert("color", frame=start(b["name"]))
for fc in world.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"
# 作業場の壁も場面の色に寄せる
wall_m = mat((0.24, 0.17, 0.14))
for b in BEATS["beats"]:
    c = MOOD.get(b["name"], (0.3, 0.22, 0.18))
    wall_m.diffuse_color = (c[0] * 0.9 + 0.04, c[1] * 0.9 + 0.04, c[2] * 0.9 + 0.04, 1)
    wall_m.keyframe_insert("diffuse_color", frame=start(b["name"]))
for fc in wall_m.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "CONSTANT"

# 作業場に漂う火の粉 常に少しずつ上がる
for i in range(36):
    o = box(f"ember{i}", (0, 0, 0), (0.025, 0.025, 0.025), (1.0, 0.6, 0.15))
    x0 = random.uniform(-3.0, 2.6)
    period = random.randint(60, 120)
    off = random.randint(0, period)
    f = 1 - off
    while f < LAST:
        key(o, max(f, 1), loc=(x0, random.uniform(-0.9, 0.6), 0.3), scale=1.0)
        key(o, max(f + period - 1, 1), loc=(x0 + random.uniform(-0.4, 0.4), random.uniform(-0.9, 0.6), 3.4), scale=0.3)
        f += period
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- カメラ
bpy.ops.object.camera_add()
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 32
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 36
CUTS = []


def look(frame, pos, target):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)


def shot(f0, f1, p0, t0, p1=None, t1=None):
    look(f0, p0, t0)
    look(f1, p1 or p0, t1 or t0)
    CUTS.append(f0)


S = start
shot(S("hook"), end("hook"), (0.75, -4.4, 1.95), (0.4, 0, 1.3), (0.6, -3.9, 1.85), (0.35, 0, 1.3))
shot(S("foot"), end("foot"), (0.85, -4.3, 1.55), (0.6, 0, 0.85), (0.95, -3.7, 1.35), (0.8, 0, 0.75))
shot(S("heat"), end("heat"), (-1.9, -3.6, 1.9), (-2.2, 0, 1.2), (-2.0, -3.2, 1.8), (-2.2, 0, 1.2))
shot(S("bounce"), end("bounce"), (0.55, -4.4, 2.2), (0.45, 0, 1.55), (0.6, -4.1, 2.2), (0.5, 0, 1.6))
shot(S("borax"), end("borax"), (0.55, -4.3, 2.05), (0.35, 0, 1.35), (0.5, -3.9, 1.95), (0.3, 0, 1.3))
shot(S("fold"), end("fold"), (FX, -6.2, 1.75), (FX, 0, 1.6), (FX, -5.8, 1.75), (FX, 0, 1.6))
shot(S("bend"), end("bend"), (0.3, -3.3, 1.7), (0.15, 0, 1.15), (0.25, -3.0, 1.65), (0.1, 0, 1.12))
shot(S("oil"), end("oil"), (-0.75, -3.9, 1.8), (-0.85, 0, 1.25), (-0.8, -3.5, 1.75), (-0.85, 0, 1.3))
shot(S("shatter"), end("shatter"), (0.75, -4.0, 1.45), (0.7, 0, 0.8), (0.7, -3.6, 1.2), (0.6, 0, 0.5))
shot(S("temper"), end("temper"), (1.75, -4.6, 1.9), (1.55, 0, 1.2), (1.35, -4.2, 1.85), (1.2, 0, 1.2))
shot(S("etch"), end("etch"), (EX, -5.0, 1.8), (EX, 0, 1.45), (EX, -4.3, 1.9), (EX, 0, 1.6))
fs_, fe_ = S("fact"), end("fact")
split = fs_ + int(0.52 * (fe_ - fs_))
shot(fs_, split, (TX, -5.2, 1.9), (TX, 0, 1.75), (TX + 0.2, -4.6, 1.95), (TX + 0.2, 0, 1.8))
shot(split + 1, fe_, (NX, -5.4, 1.55), (NX, 0, 1.55), (NX, -4.6, 1.55), (NX, 0, 1.55))
shot(S("end"), LAST, (0.7, -5.0, 2.3), (0.5, 0, 1.75), (0.6, -4.4, 2.2), (0.5, 0, 1.8))

for fc in cam.animation_data.action.fcurves:
    pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
    for i, kp in enumerate(pts):
        kp.interpolation = "LINEAR"
        nxt = pts[i + 1] if i + 1 < len(pts) else None
        if nxt is not None and int(nxt.co.x) in CUTS:
            kp.interpolation = "CONSTANT"

for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action and o is not cam and o is not hero:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == "hide_render" or "modifiers" in fc.data_path or o.name.startswith("ember"):
                continue
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"


# ---------------------------------------------------------------- 見た目の強化 EEVEE
STYLE_FILE = Path("scripts/video/blender/STYLE")
STYLE = STYLE_FILE.read_text().strip() if STYLE_FILE.exists() else "workbench"
GLOW = {HOT, WHITEHOT, GOLD, (1.0, 0.45, 0.05), (1.0, 0.75, 0.1), (1.0, 0.3, 0.05), (1.0, 0.45, 0.1),
        (1.0, 0.55, 0.15), (1.0, 0.85, 0.3), (1.0, 0.45, 0.05), (1.0, 0.35, 0.08), (0.85, 0.35, 0.05),
        (1.0, 0.75, 0.35), (0.8, 1.0, 0.7)}
GLOW = {tuple(round(c, 3) for c in g) for g in GLOW}
METAL = {tuple(round(c, 3) for c in g) for g in (STEEL_L, STEEL_D, GRAY, (0.3, 0.3, 0.33), (0.25, 0.25, 0.27),
         (0.2, 0.2, 0.22), (0.22, 0.22, 0.25), (0.35, 0.36, 0.4), (0.45, 0.46, 0.5), (0.55, 0.52, 0.5),
         (0.88, 0.9, 0.92), (0.1, 0.1, 0.12), (0.85, 0.85, 0.88), (0.75, 0.6, 0.2), (0.8, 0.6, 0.2))}
WOOD = {tuple(round(c, 3) for c in g) for g in ((0.42, 0.28, 0.17), (0.24, 0.17, 0.14), (0.19, 0.13, 0.1),
        (0.55, 0.38, 0.2), (0.4, 0.27, 0.16), (0.3, 0.18, 0.12))}
BRICK = {tuple(round(c, 3) for c in g) for g in ((0.55, 0.2, 0.12), (0.4, 0.15, 0.1))}


def upgrade(m, key_):
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    col = m.diffuse_color
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = 0.55
    if key_ in GLOW:
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 6.0 if key_ != tuple(round(c, 3) for c in GOLD) else 9.0
    elif key_ in METAL:
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.32
    elif key_ in WOOD or key_ in BRICK:
        tex = nt.nodes.new("ShaderNodeTexWave" if key_ in WOOD else "ShaderNodeTexBrick")
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 0.55
        mix.inputs["Color1"].default_value = col
        if key_ in WOOD:
            tex.inputs["Scale"].default_value = 3.0
            tex.inputs["Distortion"].default_value = 6.0
            tex.inputs["Detail"].default_value = 3.0
            nt.links.new(tex.outputs["Color"], mix.inputs["Color2"])
        else:
            tex.inputs["Scale"].default_value = 4.0
            tex.inputs["Color1"].default_value = (1, 1, 1, 1)
            tex.inputs["Color2"].default_value = (0.75, 0.75, 0.75, 1)
            tex.inputs["Mortar"].default_value = (0.35, 0.35, 0.35, 1)
            nt.links.new(tex.outputs["Color"], mix.inputs["Color2"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.8
    elif key_ == tuple(round(c, 3) for c in SKIN):
        bsdf.inputs["Subsurface Weight"].default_value = 0.15
        bsdf.inputs["Roughness"].default_value = 0.6


if STYLE == "eevee":
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    ee = sc.eevee
    ee.taa_render_samples = 16
    ee.use_shadows = True
    ee.shadow_ray_count = 1
    ee.shadow_step_count = 4
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = -0.7
    for key_, m in MATS.items():
        upgrade(m, key_)
    # 世界の光 暖かい暗めの色
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.12, 0.08, 0.06, 1)
    bg.inputs["Strength"].default_value = 0.25

    def light(name, kind, loc, energy, color, size=1.0, rot=(0, 0, 0)):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        ld.color = color
        if kind == "AREA":
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = rot
        return lo

    # 各場所に主光と縁の光を置く
    for X in (0.0, 10.0, 20.0, 30.0, 40.0):
        light(f"key{X}", "AREA", (X + 2.5, -4.0, 4.5), 380, (1.0, 0.93, 0.85), size=4,
              rot=(math.radians(50), 0, math.radians(30)))
        light(f"rim{X}", "AREA", (X - 2.5, 1.5, 3.5), 220, (0.55, 0.7, 1.0), size=3,
              rot=(math.radians(-60), 0, math.radians(-140)))
    light("forge_light", "POINT", (-2.3, -0.9, 0.9), 250, (1.0, 0.5, 0.15))
    light("anvil_glow", "POINT", (0.0, -0.6, 1.4), 60, (1.0, 0.6, 0.3))
    # 光のにじみ
    sc.use_nodes = True
    tree = sc.node_tree
    rl = tree.nodes.get("Render Layers")
    comp = tree.nodes.get("Composite")
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = 0.9
    glare.size = 7
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    tree.links.new(glare.outputs["Image"], comp.inputs["Image"])
    # Workbench用の設定は使わない

# ---------------------------------------------------------------- 描画
OUT.mkdir(parents=True, exist_ok=True)
if PREVIEW:
    only = Path("scripts/video/blender/PREVIEW_BEATS")
    only = only.read_text().split() if only.exists() else None
    for b in BEATS["beats"]:
        if only and b["name"] not in only:
            continue
        for frac in ((0.35, 0.8) if b["name"] in ("foot", "bounce", "oil", "fact", "borax") else (0.65,)):
            fr = F(b["start"] + b["dur"] * frac)
            sc.frame_set(fr)
            sc.render.filepath = str(OUT / f"pv_{b['name']}_{int(frac * 100)}.png")
            import time as _t
            _t0 = _t.time()
            bpy.ops.render.render(write_still=True)
            print("PREVIEW", b["name"], fr, "sec", round(_t.time() - _t0, 1))
else:
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(OUT / "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", LAST)
