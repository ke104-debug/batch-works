"""Why In 60 の共通部品。エピソードの台本から exec で読み込む。
作業場、主人公、ナイフ、矢印、星、火花、表情、カメラの関数をまとめる。
使い方: エピソード側で exec(open(KIT).read()) し、最後に kit_final.py を exec する。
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


def at(name, word, extra=0.0):
    """ナレーションの中で word が話されるおよその時刻をフレームで返す。"""
    b = B[name]
    i = b["text"].find(word)
    i = 0 if i < 0 else i
    return F(b["start"] + b["dur"] * i / max(len(b["text"]), 1) + extra)


# ---------------------------------------------------------------- 表情 驚き顔と笑顔
_head = bpy.data.objects["head"]
mouth_o = box("mouth_o", (0, -0.235, -0.09), (0.12, 0.02, 0.1), (0.25, 0.05, 0.05), _head)
eyeL_big = box("eyeL_big", (-0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), _head)
eyeR_big = box("eyeR_big", (0.11, -0.226, 0.1), (0.11, 0.02, 0.13), (1, 1, 1), _head)
pupL = box("pupL", (-0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), _head)
pupR = box("pupR", (0.11, -0.238, 0.09), (0.05, 0.02, 0.06), (0.05, 0.05, 0.05), _head)
smile = box("smile", (0, -0.235, -0.08), (0.18, 0.02, 0.05), (0.25, 0.05, 0.05), _head)
SHOCK = [mouth_o, eyeL_big, eyeR_big, pupL, pupR]
for _o in SHOCK + [smile]:
    _o.hide_render = True
    _o.keyframe_insert("hide_render", frame=1)


def _toggle(objs, f0, f1):
    for o in objs:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f1 + 1)


def shocked(f0, f1):
    _toggle(SHOCK, f0, f1)


def happy(f0, f1):
    _toggle([smile], f0, f1)


def jump(obj, f0, h=0.35, n=1, base=None):
    """その場で n 回跳ねる。"""
    base = tuple(obj.location) if base is None else base
    for j in range(n):
        s = f0 + j * 8
        key(obj, s, loc=base)
        key(obj, s + 4, loc=(base[0], base[1], base[2] + h))
        key(obj, s + 8, loc=base)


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
