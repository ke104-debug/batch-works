"""動画007 ダマスカスのナイフ 7回の失敗版の映像。Blender 4.2 の Workbench で描画する。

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


# ================================================================ 場面 動画007
# 7回の失敗。失敗のたびに主人公の傷が増える。最後の絵は最初の絵とつながる。
TOP = 0.9
HERO = (1.05, -0.05, 0)
bpy.data.objects["bucket"].location = (3.6, 1.0, 0.3)
hero = bpy.data.objects["hero"]
head = bpy.data.objects["head"]


def at(name, word, extra=0.0):
    """ナレーションの中で word が話されるおよその時刻をフレームで返す。"""
    b = B[name]
    i = b["text"].find(word)
    i = 0 if i < 0 else i
    return F(b["start"] + b["dur"] * i / max(len(b["text"]), 1) + extra)


# ---------------------------------------------------------------- 冒頭と最後のナイフの接写
SX = 60.0
box("show_bg", (SX, 1.2, 1.5), (9.6, 0.1, 40), (0.16, 0.08, 0.05))
box("show_stand", (SX, 0.1, 0.9), (2.6, 0.6, 0.15), (0.12, 0.08, 0.06), bevel=0.03)
hero_knife = knife("knife_show", (SX, -0.1, 1.55), pattern=True)
hero_knife.scale = (1.5, 1.5, 1.5)
for i in range(60):
    o = box(f"showspark{i}", (0, 0, 0), (0.035, 0.035, 0.035), GOLD)
    x0 = SX + random.uniform(-1.4, 1.4)
    key(o, 1, loc=(x0, -0.4, 0.8 + random.uniform(0, 0.6)))
    key(o, LAST, loc=(x0 + random.uniform(-0.3, 0.3), -0.4, 2.8 + random.uniform(0, 0.8)))
f_end_show = F(BEATS["total"]) - int(0.7 * FPS)
key(hero_knife, 1, rot=(0, math.radians(-58), 0))
key(hero_knife, start("f1") - 1, rot=(0, math.radians(-52), 0))
key(hero_knife, f_end_show, rot=(0, math.radians(-64), 0))
key(hero_knife, LAST, rot=(0, math.radians(-58), 0))
HOOK_SHOW = F(0.9)

# ---------------------------------------------------------------- 主人公の傷 表情
bump = sphere("bump", (0, 0, 0), 0.11, (0.95, 0.45, 0.4), seg=10)
bump.parent = head
bump.location = (0.08, -0.05, 0.33)
powder = box("powder", (0, -0.221, 0.02), (0.48, 0.01, 0.4), (0.97, 0.97, 0.97), head)
soot = box("soot", (0, -0.221, 0.02), (0.48, 0.01, 0.4), (0.28, 0.24, 0.22), head)
mouth_o = box("mouth_o", (0, -0.235, -0.09), (0.12, 0.02, 0.1), (0.25, 0.05, 0.05), head)
eyeL_big = box("eyeL_big", (-0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), head)
eyeR_big = box("eyeR_big", (0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), head)
pupL = box("pupL", (-0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), head)
pupR = box("pupR", (0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), head)
smile = box("smile", (0, -0.235, -0.08), (0.18, 0.02, 0.05), (0.25, 0.05, 0.05), head)
shock = [mouth_o, eyeL_big, eyeR_big, pupL, pupR]
for o in shock + [smile]:
    o.hide_render = True
    o.keyframe_insert("hide_render", frame=1)


def shocked(f0, f1):
    for o in shock:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f1 + 1)


band = box("bandage", (0, 0, 0), (0.26, 0.3, 0.16), (0.97, 0.97, 0.95), bevel=0.02)
band.parent = hero
band.location = (0.15, -0.01, 0.1)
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


def flash_hero_pos(f0, f1, pos):
    """f0 から f1 の間だけ主人公を pos に置く。"""
    key(hero, f0 - 1, loc=HERO)
    key(hero, f0, loc=pos)
    key(hero, f1, loc=pos)
    key(hero, f1 + 1, loc=HERO)
    for fc in hero.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if int(kp.co.x) in (f0 - 1, f0, f1, f1 + 1):
                kp.interpolation = "CONSTANT"



# ---------------------------------------------------------------- 冒頭 一番ひどい場面から始める
CX = 70.0
COLD_END = start("f1") - 1
box("cold_bg", (CX, 1.2, 1.5), (9.6, 0.1, 40), (0.55, 0.12, 0.04))
box("cold_floor", (CX, 0, -0.05), (9.6, 6, 0.1), (0.3, 0.16, 0.1))
HIDDEN_DEFAULT = {"beard", "mous", "powder", "smile"}
SHOW_ON = {"bandage", "bump", "soot", "mouth_o", "eyeL_big", "eyeR_big", "pupL", "pupR"}
burnt_names = {o.name for o in burnt}


def dup_tree(o, parent):
    c = o.copy()
    c.animation_data_clear()
    sc.collection.objects.link(c)
    c.parent = parent
    name = o.name
    visible = name not in HIDDEN_DEFAULT
    if name in SHOW_ON or name in burnt_names:
        visible = True
    c.hide_render = True
    c.keyframe_insert("hide_render", frame=1)
    if visible:
        c.hide_render = False
        c.keyframe_insert("hide_render", frame=1)
        c.hide_render = True
        c.keyframe_insert("hide_render", frame=COLD_END + 1)
    for ch in o.children:
        dup_tree(ch, c)
    return c


cold = dup_tree(hero, None)
cold.location = (CX + 0.2, -0.05, 0)
cold.rotation_euler = (0, 0, math.radians(-12))
for ch in cold.children_recursive:
    base = ch.name.split(".")[0]
    if base == "head":
        ch.location = (0, 0, 1.68)
        ch.rotation_euler = (math.radians(-12), 0, 0)
    elif base == "armL":
        ch.location = (0.38, 0, 1.32)
        ch.rotation_euler = (0, math.radians(-160), math.radians(10))
    elif base == "armR":
        ch.location = (-0.38, 0, 1.32)
        ch.rotation_euler = (0, math.radians(115), 0)
key(cold, 1, loc=(CX + 0.2, -0.05, 0))
key(cold, 6, loc=(CX + 0.2, -0.05, 0.35))
key(cold, 12, loc=(CX + 0.2, -0.05, 0))
key(cold, 18, loc=(CX + 0.2, -0.05, 0.35))
key(cold, COLD_END, loc=(CX + 0.2, -0.05, 0))
for i in range(22):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.25, depth=1.0, location=(CX, 0, 0.5))
    c = bpy.context.object
    c.name = f"coldflame{i}"
    link(c, [(1.0, 0.45, 0.05), (1.0, 0.75, 0.1), (1.0, 0.3, 0.05)][i % 3])
    x = CX + random.uniform(-1.2, 1.4)
    yy = random.uniform(-0.2, 0.6)
    for f_ in range(1, COLD_END + 1, 4):
        key(c, f_, loc=(x + random.uniform(-0.05, 0.05), yy, 0.45), scale=(1, 1, random.uniform(0.7, 1.6)))
    show(c, 1, COLD_END)
for i in range(10):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.08, depth=0.35, location=(CX, 0, 0))
    c = bpy.context.object
    c.name = f"beardflame{i}"
    link(c, [(1.0, 0.75, 0.1), (1.0, 0.45, 0.05)][i % 2])
    off = Vector((random.uniform(-0.2, 0.2), -0.3, 1.55 + random.uniform(0, 0.15)))
    for f_ in range(1, COLD_END + 1, 3):
        z_ = 0.35 if (f_ // 6) % 2 else 0
        key(c, f_, loc=Vector((CX + 0.2, -0.05, z_)) + off, scale=(1, 1, random.uniform(0.6, 1.5)))
    show(c, 1, COLD_END)
for i in range(14):
    o = sphere(f"coldsmoke{i}", (0, 0, 0), 0.12, (0.35, 0.33, 0.33), seg=8)
    fs = 1 + i * 3
    b0 = Vector((CX + random.uniform(-1, 1), 0.2, 1.2))
    key(o, fs, loc=b0, scale=0.5)
    key(o, fs + 24, loc=b0 + Vector((random.uniform(-0.3, 0.3), 0, 1.6)), scale=1.6)
    show(o, fs, min(fs + 24, COLD_END))

# ---------------------------------------------------------------- f1 叩くと崩れて足に落ちる
f0, f1 = start("f1"), end("f1")
stack, stack_ps = plates("stack", (-0.05, 0, TOP), n=10, gap=0.012)
smash = at("f1", "smash")
swing(smash)
show(stack, f0, LAST)
impact = at("f1", "Onto", 0.35)
for i, p in enumerate(stack_ps):
    base = p.location.copy()
    key(p, smash, loc=base, rot=(0, 0, 0))
    key(p, smash + 4, loc=base + Vector((random.uniform(-0.15, 0.15), 0, 0.25 + i * 0.03)),
        rot=(0, random.uniform(-0.6, 0.6), random.uniform(-0.5, 0.5)))
    if i < 6:
        tgt = Vector((random.uniform(-0.9, 0.3), random.uniform(-0.5, 0.2), -TOP + 0.02 + i * 0.012))
        key(p, at("f1", "falls") + i, loc=tgt, rot=(random.uniform(-0.3, 0.3), 0, random.uniform(-1, 1)))
    else:
        key(p, impact - 6, loc=Vector((0.6, -0.25, 0.2)))
        key(p, impact, loc=Vector((1.3, -0.25, -TOP + 0.03 + (i - 6) * 0.035)), rot=(0, 0, random.uniform(-0.3, 0.3)))
sparks("sp_smash", (-0.05, -0.15, TOP + 0.2), smash, n=20)
for j in range(3):
    fj = impact + 2 + j * 8
    key(hero, fj, loc=HERO, rot=(0, 0, math.radians(120 * j)))
    key(hero, fj + 4, loc=(HERO[0] - 0.15 + 0.1 * j, HERO[1], 0.6), rot=(0, math.radians(-15), math.radians(120 * j + 60)))
    key(hero, fj + 8, loc=HERO, rot=(0, 0, math.radians(120 * (j + 1))))
key(hero, impact + 27, rot=(0, 0, math.radians(360)))
key(hero, impact + 28, rot=(0, 0, 0))
key(armL, impact, rot=(0, 0, 0))
key(armL, impact + 3, rot=(0, math.radians(-140), math.radians(20)))
key(armL, f1, rot=(0, math.radians(-140), math.radians(20)))
key(armL, f1 + 2, rot=(0, 0, 0))
stars("ouch", (HERO[0] + 0.15, -0.25, 0.25), impact, f1, n=6, radius=0.3, color=(1, 0.25, 0.2))
shocked(impact, f1)
show(band, f1 + 1, LAST)

# ---------------------------------------------------------------- f2 白熱 皮膜でハンマーが顔に跳ね返る
f0, f1 = start("f2"), end("f2")
heat_end = at("f2", "Fail") - 1
hot, _ = plates("hot", (-2.3, 0.0, 0.75), n=10, gap=0.012, colors=(WHITEHOT, (1.0, 0.75, 0.35)))
show(hot, f0, heat_end)
for i, dx in enumerate((-0.45, 0.0, 0.45)):
    a = arrow(f"heatarrow{i}", (-2.3 + dx, -0.7, 0.95), (-2.3 + dx * 1.3, -0.7, 1.75), (1.0, 0.45, 0.1), r=0.04)
    pop_arrow(a, f0 + 2 + i * 2, heat_end)
crust, crust_ps = plates("crust", (-0.05, 0, TOP), n=10, gap=0.03, colors=(HOT, (0.85, 0.35, 0.05)))
show(crust, heat_end + 1, end("weld"))
flakes = []
for i in range(14):
    b = box(f"scale{i}", (-0.05 + random.uniform(-0.32, 0.32), -0.14, TOP + random.uniform(0.02, 0.32)),
            (random.uniform(0.06, 0.14), 0.02, random.uniform(0.03, 0.06)), (0.12, 0.1, 0.1))
    fs = heat_end + 1 + i // 2
    key(b, fs, scale=0.01)
    key(b, fs + 3, scale=1.0)
    flakes.append(b)
fhit = at("f2", "hammer")
swing(fhit)
arm_hammer = [bpy.data.objects["hammer_handle"], bpy.data.objects["hammer_head"]]
hide(arm_hammer, fhit + 1, f1)
fh = empty("flyhammer", (-0.05, -0.05, TOP + 0.4))
box("fh_handle", (0, 0, 0.2), (0.05, 0.05, 0.4), (0.5, 0.33, 0.18), fh)
box("fh_head", (0, 0, 0), (0.28, 0.16, 0.14), (0.22, 0.22, 0.25), fh, bevel=0.02)
face_hit = at("f2", "face")
facepos = Vector(HERO) + Vector((0, -0.35, 1.72))
key(fh, fhit + 1, loc=(-0.05, -0.05, TOP + 0.35), rot=(0, 0, 0))
key(fh, face_hit, loc=facepos, rot=(0, math.radians(540), 0))
key(fh, face_hit + 10, loc=Vector(HERO) + Vector((0.5, -0.5, 0.07)), rot=(0, math.radians(700), math.radians(30)))
show(fh, fhit + 1, f1)
sparks("sp_bounce", (-0.05, -0.15, TOP + 0.35), fhit, n=10)
key(head, face_hit - 1, scale=(1, 1, 1), loc=(0, 0, 1.68), rot=(0, 0, 0))
key(head, face_hit + 2, scale=(1.15, 0.8, 1.0), loc=(0, 0.12, 1.66), rot=(math.radians(-15), 0, 0))
key(head, face_hit + 9, scale=(1, 1, 1), loc=(0, 0, 1.68), rot=(0, 0, 0))
key(hero, face_hit, loc=HERO, rot=(0, 0, 0))
key(hero, face_hit + 5, loc=(HERO[0], HERO[1] + 0.3, 0), rot=(math.radians(-82), 0, 0))
key(hero, f1 - 6, loc=(HERO[0], HERO[1] + 0.3, 0), rot=(math.radians(-82), 0, 0))
key(hero, f1, loc=HERO, rot=(0, 0, 0))
stars("dizzy", Vector(HERO) + Vector((0, 0, 2.15)), face_hit, f1, n=6, radius=0.38)
shocked(face_hit, f1)
show(bump, face_hit + 1, LAST)

# ---------------------------------------------------------------- f3 ホウ砂を吸い込んで真っ白
f0, f1 = start("f3"), end("f3")
bx = empty("borax", (-0.2, -0.1, 1.9))
box("borax_box", (0, 0, 0), (0.42, 0.26, 0.55), (0.95, 0.95, 0.98), bx, bevel=0.02)
box("borax_band", (0, -0.135, 0.05), (0.36, 0.01, 0.2), (0.15, 0.45, 0.9), bx)
t = text("borax_txt", "BORAX", (0, -0.15, 0.05), 0.11, (1, 1, 1))
t.parent = bx
t.location = (0, -0.15, 0.05)
key(bx, f0, loc=(0.4, -0.1, 2.4), rot=(0, 0, 0))
key(bx, f0 + 6, loc=(-0.15, -0.1, 1.75), rot=(0, math.radians(-115), 0))
key(bx, f1, loc=(-0.15, -0.1, 1.75), rot=(0, math.radians(-115), 0))
show(bx, f0, f1)
for i in range(26):
    o = box(f"grain{i}", (-0.35, -0.1, 1.55), (0.035, 0.035, 0.035), (1, 1, 1))
    fs = f0 + 7 + i // 2
    key(o, fs, loc=(-0.35 + random.uniform(-0.04, 0.04), -0.1, 1.55))
    key(o, fs + 8, loc=(-0.05 + random.uniform(-0.3, 0.3), random.uniform(-0.12, 0.05), TOP + 0.35))
    show(o, fs, fs + 8)
puff = at("f3", "breathe")
for i in range(16):
    o = sphere(f"cloud{i}", (0, 0, 0), 0.12, (0.97, 0.97, 0.97), seg=8)
    st = Vector((-0.1, -0.1, TOP + 0.4))
    en_ = Vector(HERO) + Vector((random.uniform(-0.4, 0.4), random.uniform(-0.6, -0.2), random.uniform(1.4, 2.1)))
    key(o, puff, loc=st, scale=0.3)
    key(o, puff + 7, loc=en_, scale=random.uniform(0.8, 1.3))
    key(o, puff + 22, loc=en_ + Vector((0, 0, 0.3)), scale=0.01)
    show(o, puff, puff + 22)
show(powder, puff + 6, at("f5", "beard"))
for k_ in range(2):
    fk = puff + 10 + k_ * 9
    key(head, fk, loc=(0, 0, 1.68), rot=(0, 0, 0))
    key(head, fk + 3, loc=(0, 0.06, 1.7), rot=(math.radians(18), 0, 0))
    key(head, fk + 6, loc=(0, -0.06, 1.64), rot=(math.radians(-22), 0, 0))
    key(head, fk + 9, loc=(0, 0, 1.68), rot=(0, 0, 0))
shocked(puff + 6, f1)
key(hero, puff + 9, loc=HERO)
key(hero, puff + 13, loc=(HERO[0] + 0.35, HERO[1] + 0.1, 0.25))
key(hero, puff + 18, loc=(HERO[0] + 0.3, HERO[1], 0))
key(hero, f1, loc=(HERO[0] + 0.3, HERO[1], 0))
key(hero, f1 + 1, loc=HERO)

# ---------------------------------------------------------------- weld 叩くたびにくっつく、5回折って320層
f0, f1 = start("weld"), end("weld")
fold_start = at("weld", "Fold")
melt = f0
for i, b in enumerate(flakes):
    side = -1 if b.location.x < -0.05 else 1
    key(b, melt, loc=b.location.copy(), scale=1.0)
    key(b, melt + 10, loc=b.location + Vector((side * 0.55, 0, -0.25)), scale=0.01)
    show(b, start("f2") + 1, melt + 10)
for sgn in (-1, 1):
    a = arrow(f"out{sgn}", (-0.05 + sgn * 0.42, -0.25, TOP + 0.2), (-0.05 + sgn * 0.95, -0.25, TOP + 0.05),
              (0.15, 0.15, 0.15), r=0.035)
    pop_arrow(a, melt, fold_start - 1)
hits = [f0 + 4, f0 + 12, f0 + 20]
for hi, fh_ in enumerate(hits):
    swing(fh_)
    sparks(f"sp_weld{hi}", (-0.05, -0.12, TOP + 0.3), fh_, n=14)
for i, p in enumerate(crust_ps):
    z0 = p.location.z
    key(p, f0, loc=(0, 0, z0))
    for hi, fh_ in enumerate(hits):
        g = 0.03 * (1 - (hi + 1) / 3)
        key(p, fh_, loc=(0, 0, i * (0.03 + g) + 0.015))
# 折り返し 断面が半分に切れて重なり、層が倍になる
FX = 10.0
box("fold_bg", (FX, 1.0, 1.5), (9.6, 0.1, 40), (0.13, 0.1, 0.09))


def layer_panel(name, n, wid, hgt):
    par = empty(name, (FX, 0, 0.6))
    mesh = bpy.data.meshes.new(name + "m")
    bm = bmesh.new()
    for i in range(n):
        z0 = i * hgt / n
        v = [bm.verts.new((-wid / 2, 0, z0)), bm.verts.new((wid / 2, 0, z0)),
             bm.verts.new((wid / 2, 0, z0 + hgt / n)), bm.verts.new((-wid / 2, 0, z0 + hgt / n))]
        f = bm.faces.new(v)
        f.material_index = i % 2
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name + "o", mesh)
    sc.collection.objects.link(o)
    o.parent = par
    o.data.materials.append(mat(STEEL_L))
    o.data.materials.append(mat(STEEL_D))
    box(name + "back", (0, 0.15, hgt / 2), (wid, 0.3, hgt), GRAY, par)
    return par


counts = [10, 20, 40, 80, 160, 320]
step = max((f1 - fold_start + 1) // 5, 8)
for ci in range(5):
    n = counts[ci]
    fs = fold_start + ci * step
    fe = fs + step - 1
    L_ = layer_panel(f"fl{n}", n, 1.2, 1.6)
    R_ = layer_panel(f"fr{n}", n, 1.2, 1.6)
    key(L_, fs, loc=(FX - 0.6, 0, 0.6), rot=(0, 0, 0))
    key(R_, fs, loc=(FX + 0.6, 0, 0.6))
    key(L_, fs + int(step * 0.35), loc=(FX - 0.7, 0, 2.3), rot=(0, math.radians(-180), 0))
    key(L_, fs + int(step * 0.7), loc=(FX + 0.6, 0, 2.2), rot=(0, math.radians(-360), 0))
    show([L_, R_], fs, fe)
    blade = box(f"chop{n}", (FX, -0.25, 1.4), (0.05, 0.02, 1.9), (1, 1, 1))
    show(blade, fs, fs + 2)
    sparks(f"sp_fold{n}", (FX + 0.6, -0.3, 2.2), fs + int(step * 0.7), n=10)
    t = text(f"cnt{n * 2}", f"{n * 2} LAYERS", (FX, -0.2, 3.1), 0.42, GOLD)
    key(t, fs + int(step * 0.7), scale=1.4)
    key(t, fs + int(step * 0.7) + 3, scale=1.0)
    show(t, fs + int(step * 0.7), fe if ci < 4 else f1)
final = layer_panel("final320", 320, 2.4, 1.6)
show(final, fold_start + 5 * step, f1)
key(final, fold_start + 5 * step, scale=(1.1, 1, 1.1))
key(final, fold_start + 5 * step + 3, scale=1.0)
f0w = fold_start

# ---------------------------------------------------------------- f4 リンゴを切ろうとして刃が曲がる
f0, f1 = start("f4"), end("f4")
apple = empty("apple", (-0.1, -0.05, TOP + 0.22))
sphere("apple_body", (0, 0, 0), 0.17, (0.85, 0.12, 0.1), seg=16).parent = apple
bpy.data.objects["apple_body"].location = (0, 0, 0)
box("apple_stem", (0, 0, 0.19), (0.03, 0.03, 0.08), (0.35, 0.22, 0.1), apple)
box("apple_leaf", (0.06, 0, 0.2), (0.1, 0.02, 0.05), (0.2, 0.7, 0.2), apple)
show(apple, f0, f1)
kb, mb = bendable_knife("knife_bend", (-0.1, -0.05, TOP + 0.75))
kb.rotation_euler = (0, math.radians(-90), 0)
slice_ = at("f4", "slice")
bendf = at("f4", "bends")
key(kb, f0, loc=(0.2, -0.05, TOP + 1.2), rot=(0, math.radians(-75), 0))
key(kb, slice_, loc=(-0.1, -0.05, TOP + 0.95), rot=(0, math.radians(-90), 0))
key(kb, bendf, loc=(-0.1, -0.05, TOP + 0.78), rot=(0, math.radians(-90), 0))
bend_key(mb, f0, 0)
bend_key(mb, slice_ + 2, 0)
bend_key(mb, bendf + 6, -32)
bend_key(mb, f1, -36)
show(kb, f0, f1)
key(apple, slice_ + 2, scale=(1, 1, 1))
key(apple, slice_ + 5, scale=(1.08, 1.08, 0.9))
key(apple, slice_ + 9, scale=(1, 1, 1))
q = text("qmark2", "?!", (1.05, -0.3, 2.5), 0.5, GOLD)
show(q, bendf, f1)
key(head, bendf, rot=(0, 0, 0))
key(head, bendf + 5, rot=(0, math.radians(18), 0))
key(head, f1, rot=(0, math.radians(18), 0))
key(head, f1 + 2, rot=(0, 0, 0))
shocked(bendf, f1)

# ---------------------------------------------------------------- f5 油の炎でひげが焦げる
f0, f1 = start("f5"), end("f5")
OILX = -1.25
tank = empty("oiltank", (OILX, 0, 0))
box("tank_body", (0, 0, 0.32), (0.75, 0.55, 0.64), (0.25, 0.25, 0.27), tank, bevel=0.03)
box("tank_oil", (0, 0, 0.645), (0.65, 0.45, 0.02), (0.55, 0.38, 0.08), tank)
show(tank, f0, f1)
OILHERO = (-0.45, -0.05, 0)
flash_hero_pos(f0, f1, OILHERO)
kh = knife("knife_hot", (OILX, -0.05, 1.5), pattern=False, base=(1.0, 0.35, 0.08))
kh.rotation_euler = (0, math.radians(90), 0)
dunk = at("f5", "dunk")
key(kh, f0, loc=(OILX, -0.05, 1.6))
key(kh, dunk, loc=(OILX, -0.05, 0.75))
show(kh, f0, dunk)
for i in range(16):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.26, depth=1.0, location=(OILX, 0, 0.9))
    c = bpy.context.object
    c.name = f"flame{i}"
    link(c, [(1.0, 0.45, 0.05), (1.0, 0.75, 0.1), (1.0, 0.3, 0.05)][i % 3])
    dx = random.uniform(-0.25, 0.25)
    key(c, dunk, loc=(OILX + dx, -0.05, 0.7), scale=(0.2, 0.2, 0.2), rot=(0, 0, 0))
    key(c, dunk + 5, loc=(OILX + dx + 0.3, -0.1, 1.3), scale=(1.3, 1.3, 1.7), rot=(0, math.radians(28), 0))
    key(c, dunk + 12, loc=(OILX + dx + 0.75, -0.2, 1.8), scale=(1.1, 1.1, 1.4), rot=(0, math.radians(38), 0))
    key(c, dunk + 26, loc=(OILX + dx + 0.5, -0.1, 1.4), scale=(0.01, 0.01, 0.01))
    show(c, dunk, dunk + 26)
scorch = at("f5", "beard")
hide([beard, mous], scorch, LAST)
show(burnt, scorch, LAST)
show(soot, scorch, LAST)
for i in range(12):
    o = sphere(f"smoke{i}", (0, 0, 0), 0.1, (0.4, 0.4, 0.42), seg=8)
    fs = scorch + i * 2
    base_ = Vector(OILHERO) + Vector((random.uniform(-0.15, 0.15), -0.3, 1.5))
    key(o, fs, loc=base_, scale=0.4)
    key(o, fs + 18, loc=base_ + Vector((random.uniform(-0.2, 0.2), 0, 1.0)), scale=1.5)
    show(o, fs, fs + 18)
for j in range(4):
    fj = scorch + j * 6
    key(hero, fj, loc=(OILHERO[0] + (0.0 if j % 2 == 0 else 0.7), OILHERO[1] - 0.1 * (j % 2), 0.0))
    key(hero, fj + 3, loc=(OILHERO[0] + 0.35, OILHERO[1] - 0.05, 0.2))
key(armR, scorch, rot=REST)
key(armR, scorch + 4, rot=(0, math.radians(150), 0))
key(armR, f1, rot=(0, math.radians(150), 0))
key(armR, f1 + 1, rot=REST)
key(armL, scorch, rot=(0, 0, 0))
key(armL, scorch + 4, rot=(0, math.radians(-150), 0))
key(armL, f1, rot=(0, math.radians(-150), 0))
key(armL, f1 + 1, rot=(0, 0, 0))
shocked(scorch, f1)

# ---------------------------------------------------------------- f6 硬すぎて落とすと割れる
f0, f1 = start("f6"), end("f6")
ks = knife("knife_hard", (0.45, -0.35, 1.15), pattern=False, base=(0.35, 0.36, 0.4))
drop = at("f6", "shatters")
key(ks, f0, loc=(0.45, -0.35, 1.15), rot=(0, 0, 0))
key(ks, drop - 7, loc=(0.45, -0.35, 1.15), rot=(0, 0, 0))
key(ks, drop, loc=(0.45, -0.35, 0.12), rot=(0, math.radians(-10), 0))
show(ks, f0, drop)
for i in range(22):
    o = box(f"shard{i}", (0.45, -0.35, 0.1), (random.uniform(0.05, 0.16), 0.03, random.uniform(0.04, 0.09)),
            (0.55, 0.56, 0.62))
    ang = random.uniform(0, math.pi)
    key(o, drop, loc=(0.45 + random.uniform(-0.4, 0.4), -0.35, 0.1), rot=(0, 0, 0))
    toward = i % 3 == 0
    key(o, drop + 6, loc=(0.45 + math.cos(ang) * 0.9, -0.5 - random.uniform(0, 0.6) - (1.2 if toward else 0),
                         0.1 + math.sin(ang) * 0.8), rot=(random.uniform(0, 6), random.uniform(0, 6), 0))
    key(o, drop + 14, loc=(0.45 + math.cos(ang) * 1.3 * (0.4 if toward else 1), -0.5 - random.uniform(0.2, 0.8) - (1.9 if toward else 0),
                          0.45 if toward else 0.03))
    show(o, drop, f1)
key(armL, f0 - 1, rot=(0, 0, 0))
key(armL, f0, rot=(0, math.radians(-70), 0))
key(armL, drop - 7, rot=(0, math.radians(-70), 0))
key(armL, drop - 3, rot=(0, 0, 0))
key(armL, drop + 2, rot=(0, math.radians(-165), math.radians(15)))
key(armR, drop + 2, rot=REST)
key(armR, drop + 5, rot=(0, math.radians(150), 0))
key(armR, f1, rot=(0, math.radians(150), 0))
key(armR, f1 + 1, rot=REST)
key(armL, f1, rot=(0, math.radians(-165), math.radians(15)))
key(armL, f1 + 1, rot=(0, 0, 0))
key(hero, drop, loc=HERO)
key(hero, drop + 5, loc=(HERO[0], HERO[1], -0.15))
key(hero, f1, loc=(HERO[0], HERO[1], -0.15))
key(hero, f1 + 1, loc=HERO)
shocked(drop, f1)

# ---------------------------------------------------------------- log オーブンで焼き、丸太を一刀両断
f0, f1 = start("log"), end("log")
oven = empty("oven", (2.35, 0.3, 0))
box("oven_body", (0, 0, 0.75), (0.95, 0.8, 0.9), (0.85, 0.85, 0.88), oven, bevel=0.04)
box("oven_window", (0, -0.41, 0.72), (0.6, 0.02, 0.4), (1.0, 0.55, 0.15), oven)
box("oven_panel", (0, -0.41, 1.1), (0.8, 0.02, 0.1), (0.2, 0.2, 0.22), oven)
for lx in (-0.38, 0.38):
    box(f"oven_leg{lx}", (lx, 0, 0.15), (0.08, 0.08, 0.3), (0.2, 0.2, 0.22), oven)
show(oven, f0, at("log", "and it") + 2)
clock = text("clock", "2 HRS", (2.35, -0.2, 1.55), 0.22, (0.15, 0.15, 0.15))
show(clock, f0 + 2, at("log", "and it"))
logo = empty("logs", (-0.1, -0.05, TOP + 0.25))
LOGC = (0.5, 0.32, 0.17)
lh1 = empty("logL", (0, 0, 0), logo)
lh2 = empty("logR", (0, 0, 0), logo)
cyl("log1", (-0.25, 0, 0), 0.22, 0.5, LOGC, rot=(0, math.radians(90), 0), parent=lh1)
cyl("log2", (0.25, 0, 0), 0.22, 0.5, LOGC, rot=(0, math.radians(90), 0), parent=lh2)
for side, hh in ((-1, lh1), (1, lh2)):
    cyl(f"ring{side}", (side * 0.005, -0.0, 0), 0.18, 0.012, (0.85, 0.68, 0.45), rot=(0, math.radians(90), 0), parent=hh)
cut = at("log", "splits")
show(logo, at("log", "and it"), f1)
key(lh1, cut, loc=(0, 0, 0), rot=(0, 0, 0))
key(lh2, cut, loc=(0, 0, 0), rot=(0, 0, 0))
key(lh1, cut + 8, loc=(-0.45, -0.05, -0.05), rot=(0, math.radians(25), 0))
key(lh2, cut + 8, loc=(0.45, -0.05, -0.05), rot=(0, math.radians(-25), 0))
kt = knife("knife_tough", (0, -0.15, TOP + 1.2), pattern=False)
kt.rotation_euler = (0, math.radians(-90), 0)
key(kt, cut - 6, loc=(0.0, -0.15, TOP + 1.25))
key(kt, cut, loc=(0.0, -0.15, TOP + 0.05))
key(kt, f1, loc=(0.0, -0.15, TOP + 0.05))
show(kt, at("log", "and it"), f1)
sparks("sp_log", (0.0, -0.2, TOP + 0.3), cut, n=12, color=(0.9, 0.75, 0.5))
th = text("thumb", "TOUGH!", (1.05, -0.3, 2.55), 0.35, (0.35, 0.95, 0.4))
show(th, cut + 4, f1)
show(smile, cut + 4, f1)

# ---------------------------------------------------------------- f7 地味な灰色 肩をすくめる
f0, f1 = start("f7"), end("f7")
kg = knife("knife_gray", (-0.1, -0.05, TOP + 0.2), pattern=False)
show(kg, f0, f1)
key(armL, f0, rot=(0, 0, 0))
key(armL, f0 + 5, rot=(0, math.radians(-60), math.radians(30)))
key(armL, f1, rot=(0, math.radians(-60), math.radians(30)))
key(armL, f1 + 2, rot=(0, 0, 0))
key(head, f0, rot=(0, 0, 0), loc=(0, 0, 1.68))
key(head, f0 + 5, rot=(0, math.radians(12), 0), loc=(0, 0, 1.62))
key(head, f1, rot=(0, math.radians(12), 0), loc=(0, 0, 1.62))
key(head, f1 + 2, rot=(0, 0, 0), loc=(0, 0, 1.68))
for i in range(3):
    zz = text(f"zz{i}", "z", (1.35 + i * 0.15, -0.3, 2.2 + i * 0.2), 0.2 + i * 0.06, (0.85, 0.85, 0.9))
    show(zz, f0 + 4 + i * 5, f1)

# ---------------------------------------------------------------- etch 酸に浸けて模様が浮かぶ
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
down = at("etch", "dip") + 6
up = at("etch", "there's")
key(kg2, f0, loc=(EX, -0.05, 2.0))
key(kg2, down, loc=(EX, -0.05, 0.95))
show(kg2, f0, down)
key(kp, up, loc=(EX, -0.05, 0.95))
key(kp, up + 8, loc=(EX, -0.05, 2.0))
key(kp, f1, loc=(EX, -0.05, 2.1), rot=(0, math.radians(-6), 0))
show(kp, up, f1)
for i in range(30):
    o = sphere(f"bub{i}", (EX, -0.31, 0.8), 0.04 + random.random() * 0.03, (0.8, 1.0, 0.7), seg=8)
    fs = down + random.randint(0, max(up - down - 10, 1))
    x = EX + random.uniform(-0.8, 0.8)
    key(o, fs, loc=(x, -0.31, 0.75))
    key(o, fs + 12, loc=(x + random.uniform(-0.1, 0.1), -0.31, 1.45))
    show(o, fs, fs + 12)
sparks("shine", (EX - 0.3, -0.3, 2.0), up + 8, n=16, color=(1, 1, 1), spread=0.9, size=0.04)

# ---------------------------------------------------------------- end 傷だらけで踊り、最後はナイフの接写へ
f0, f1 = start("end"), LAST
ke = knife("knife_end", (0.0, -0.1, 2.35), pattern=True)
key(ke, f0, scale=0.01)
key(ke, f0 + 5, scale=1.3)
key(ke, f0 + 9, scale=1.1)
key(ke, f_end_show, rot=(0, 0, math.radians(25)))
show(ke, f0, f_end_show - 1)
for j in range(5):
    fj = f0 + 4 + j * 10
    key(hero, fj, loc=HERO, rot=(0, 0, math.radians(90 * j)))
    key(hero, fj + 5, loc=(HERO[0], HERO[1], 0.45), rot=(0, 0, math.radians(90 * j + 45)))
    key(hero, fj + 10, loc=HERO, rot=(0, 0, math.radians(90 * (j + 1))))
key(armL, f0, rot=(0, 0, 0))
key(armL, f0 + 5, rot=(0, math.radians(-160), 0))
key(armR, f0, rot=REST)
key(armR, f0 + 5, rot=(0, math.radians(110), 0))
show(smile, f0, LAST)
for i in range(40):
    col = random.choice([(1, 0.3, 0.3), (0.3, 0.7, 1), GOLD, (0.4, 1, 0.5), (1, 0.5, 0.9)])
    o = box(f"conf{i}", (0, 0, 0), (0.07, 0.015, 0.05), col)
    x = random.uniform(-1.8, 2.0)
    fs = f0 + random.randint(0, 20)
    key(o, fs, loc=(x, random.uniform(-0.8, 0.3), 3.6), rot=(0, 0, 0))
    key(o, fs + 30, loc=(x + random.uniform(-0.4, 0.4), random.uniform(-0.8, 0.3), 0.4),
        rot=(random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
    show(o, fs, fs + 30)

# ---------------------------------------------------------------- 場面ごとの色と火の粉
MOOD = {
    "hook": (0.08, 0.06, 0.05), "f1": (0.34, 0.16, 0.14), "f2": (0.45, 0.2, 0.08), "f3": (0.2, 0.26, 0.34),
    "weld": (0.3, 0.2, 0.17), "f4": (0.3, 0.24, 0.16), "f5": (0.45, 0.14, 0.06), "f6": (0.22, 0.24, 0.3),
    "log": (0.36, 0.28, 0.16), "f7": (0.26, 0.26, 0.28), "etch": (0.14, 0.3, 0.16), "end": (0.42, 0.33, 0.12),
}
wall_m = mat((0.24, 0.17, 0.14))
for b in BEATS["beats"]:
    c = MOOD.get(b["name"], (0.3, 0.22, 0.18))
    world.color = c
    world.keyframe_insert("color", frame=start(b["name"]))
    wall_m.diffuse_color = (c[0] * 0.9 + 0.04, c[1] * 0.9 + 0.04, c[2] * 0.9 + 0.04, 1)
    wall_m.keyframe_insert("diffuse_color", frame=start(b["name"]))
for idb in (world, wall_m):
    for fc in idb.animation_data.action.fcurves:
        for kp_ in fc.keyframe_points:
            kp_.interpolation = "CONSTANT"
for i in range(36):
    o = box(f"ember{i}", (0, 0, 0), (0.025, 0.025, 0.025), (1.0, 0.6, 0.15))
    x0 = random.uniform(-3.0, 2.6)
    period = random.randint(60, 120)
    f = 1 - random.randint(0, period)
    while f < LAST:
        key(o, max(f, 1), loc=(x0, random.uniform(-0.9, 0.6), 0.3), scale=1.0)
        key(o, max(f + period - 1, 1), loc=(x0 + random.uniform(-0.4, 0.4), random.uniform(-0.9, 0.6), 3.4), scale=0.3)
        f += period
    for fc in o.animation_data.action.fcurves:
        for kp_ in fc.keyframe_points:
            kp_.interpolation = "LINEAR"

# ---------------------------------------------------------------- カメラ 寄りと引きを増やす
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


SHOW_CAM = ((SX + 0.1, -4.4, 1.6), (SX, 0, 1.55))
SHOW_CAM2 = ((SX - 0.05, -3.8, 1.58), (SX, 0, 1.55))
shot(1, COLD_END, (CX + 0.35, -2.9, 1.3), (CX + 0.2, 0, 1.55), (CX + 0.3, -2.2, 1.4), (CX + 0.2, 0, 1.65))
s_, e_ = start("f1"), end("f1")
shot(s_, impact - 1, (0.7, -4.2, 1.95), (0.35, 0, 1.25), (0.65, -3.9, 1.9), (0.35, 0, 1.25))
shot(impact, e_, (1.25, -2.9, 0.9), (1.2, 0, 0.45), (1.25, -2.6, 0.85), (1.2, 0, 0.45))
s_, e_ = start("f2"), end("f2")
shot(s_, heat_end, (-1.9, -3.6, 1.9), (-2.2, 0, 1.2), (-2.0, -3.2, 1.8), (-2.2, 0, 1.2))
shot(heat_end + 1, face_hit - 1, (0.5, -4.4, 2.2), (0.45, 0, 1.55), (0.5, -4.2, 2.2), (0.45, 0, 1.55))
shot(face_hit, e_, (1.1, -2.4, 1.9), (1.05, 0, 1.75), (1.1, -2.1, 1.9), (1.05, 0, 1.75))
s_, e_ = start("f3"), end("f3")
shot(s_, puff + 3, (0.45, -4.2, 2.1), (0.3, 0, 1.35), (0.4, -3.9, 2.05), (0.3, 0, 1.35))
shot(puff + 4, e_, (1.1, -2.3, 1.85), (1.05, 0, 1.72), (1.1, -2.0, 1.85), (1.05, 0, 1.72))
s_, e_ = start("weld"), end("weld")
shot(s_, fold_start - 1, (0.35, -3.6, 1.9), (0.1, 0, 1.2), (0.3, -3.3, 1.8), (0.1, 0, 1.2))
shot(fold_start, e_, (FX, -6.4, 1.9), (FX, 0, 1.8), (FX, -5.6, 1.9), (FX, 0, 1.8))
s_, e_ = start("f4"), end("f4")
shot(s_, bendf - 1, (0.3, -3.2, 1.7), (0.0, 0, 1.3), (0.25, -2.9, 1.65), (0.0, 0, 1.25))
shot(bendf, e_, (-0.05, -2.0, 1.4), (-0.1, 0, 1.2), (-0.05, -1.8, 1.38), (-0.1, 0, 1.2))
s_, e_ = start("f5"), end("f5")
shot(s_, scorch - 1, (-0.75, -3.9, 1.8), (-0.85, 0, 1.25), (-0.8, -3.6, 1.75), (-0.85, 0, 1.3))
shot(scorch, e_, (-0.05, -2.4, 1.85), (-0.05, 0, 1.75), (-0.05, -2.1, 1.85), (-0.05, 0, 1.75))
s_, e_ = start("f6"), end("f6")
shot(s_, drop - 1, (0.75, -4.0, 1.6), (0.7, 0, 1.0), (0.7, -3.7, 1.5), (0.65, 0, 0.9))
shot(drop, e_, (0.55, -2.8, 0.5), (0.5, 0, 0.3), (0.55, -2.5, 0.55), (0.5, 0, 0.35))
s_, e_ = start("log"), end("log")
shot(s_, at("log", "and it") - 1, (1.75, -4.6, 1.9), (1.55, 0, 1.2), (1.4, -4.2, 1.85), (1.25, 0, 1.2))
shot(at("log", "and it"), e_, (0.1, -2.9, 1.5), (0.0, 0, 1.15), (0.1, -2.6, 1.45), (0.0, 0, 1.12))
shot(start("f7"), end("f7"), (0.6, -4.4, 2.0), (0.35, 0, 1.35), (0.55, -4.1, 1.95), (0.35, 0, 1.4))
shot(start("etch"), end("etch"), (EX, -5.0, 1.8), (EX, 0, 1.45), (EX, -4.3, 1.9), (EX, 0, 1.6))
shot(start("end"), f_end_show - 1, (0.7, -5.0, 2.3), (0.5, 0, 1.75), (0.6, -4.4, 2.2), (0.5, 0, 1.8))
shot(f_end_show, LAST, SHOW_CAM2[0], SHOW_CAM2[1], SHOW_CAM[0], SHOW_CAM[1])

for fc in cam.animation_data.action.fcurves:
    pts = sorted(fc.keyframe_points, key=lambda k: k.co.x)
    for i, kp_ in enumerate(pts):
        kp_.interpolation = "LINEAR"
        nxt = pts[i + 1] if i + 1 < len(pts) else None
        if nxt is not None and int(nxt.co.x) in CUTS:
            kp_.interpolation = "CONSTANT"

for o in bpy.data.objects:
    if o.animation_data and o.animation_data.action and o is not cam and o is not hero:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == "hide_render" or "modifiers" in fc.data_path or o.name.startswith(("ember", "showspark")):
                continue
            for kp_ in fc.keyframe_points:
                kp_.interpolation = "BEZIER"
                kp_.easing = "AUTO"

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
        for frac in (0.3, 0.8):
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
