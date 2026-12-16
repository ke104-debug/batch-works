"""動画008 チョコレートのナイフ 6回の失敗。共通部品 kit_core と kit_final を使う。

使い方: blender -b -P ep_choco.py -- <beats.json> <出力フォルダ> [preview]
主人公はしゃべらない。反応は表情と動きと効果音で見せる。
"""
import math
from pathlib import Path

KIT = Path(__file__).resolve().parent
exec(open(KIT / "kit_core.py").read())

CHOC = (0.13, 0.055, 0.025)
CHOC_L = (0.24, 0.11, 0.05)
SLUDGE = (0.09, 0.05, 0.03)
BLOOM = (0.86, 0.82, 0.74)
WATER = (0.45, 0.75, 1.0)
BANANA = (1.0, 0.84, 0.18)
FRIDGE = (0.88, 0.9, 0.93)
TOP = 0.9

# ---------------------------------------------------------------- 台所にする 鍛冶の道具を隠す
for n in ("anvil", "anvil_base", "anvil_waist", "anvil_top", "anvil_horn", "forge", "forge_body", "forge_hole",
          "forge_glow", "chimney", "hammer_handle", "hammer_head"):
    o = bpy.data.objects[n]
    o.hide_render = True
table = box("table", (0, 0, TOP / 2), (1.9, 0.8, TOP), (0.55, 0.38, 0.2), bevel=0.02)
box("table_top", (0, 0, TOP - 0.02), (2.0, 0.9, 0.05), (0.85, 0.8, 0.72))
hero = bpy.data.objects["hero"]
armL = bpy.data.objects["armL"]
armR = bpy.data.objects["armR"]
HERO = (1.05, -0.05, 0)
ARM_DOWN = (0, 0, 0)
ARM_UP = (0, math.radians(-160), 0)
ARM_FWD = (0, math.radians(-95), 0)
R_REST = (0, math.radians(-15), 0)
R_HOLD = (0, math.radians(-5), 0)
R_UP = (0, math.radians(70), 0)
R_LOW = (0, math.radians(-22), 0)


def choco_knife(name, loc):
    k = knife(name, loc, base=CHOC)
    bpy.data.objects[name + "_guard"].data.materials[0] = mat(CHOC_L)
    bpy.data.objects[name + "_handle"].data.materials[0] = mat(CHOC_L)
    return k


def held_knife(name):
    """右手で柄を持つナイフ。刃は台の方へ伸びる。"""
    k = choco_knife(name, (0, 0, 0))
    k.parent = armR
    k.location = (-1.44, -0.06, 0)
    return k


def arm(o, f, rot):
    key(o, f, rot=rot)


# ---------------------------------------------------------------- 冒頭と最後の飾り台
SX = 60.0
box("show_bg", (SX, 1.2, 1.5), (9.6, 0.1, 40), (0.2, 0.1, 0.05))
box("show_stand", (SX, 0.1, 0.9), (2.6, 0.6, 0.15), (0.12, 0.08, 0.06), bevel=0.03)
show_k = choco_knife("knife_show", (SX, -0.1, 1.55))
show_k.scale = (1.5, 1.5, 1.5)
for i in range(50):
    o = box(f"showspark{i}", (0, 0, 0), (0.035, 0.035, 0.035), GOLD)
    x0 = SX + random.uniform(-1.4, 1.4)
    key(o, 1, loc=(x0, -0.4, 0.8 + random.uniform(0, 0.6)))
    key(o, LAST, loc=(x0 + random.uniform(-0.3, 0.3), -0.4, 2.8 + random.uniform(0, 0.8)))
f_end_show = LAST - int(0.7 * FPS)
key(show_k, 1, rot=(0, math.radians(-58), 0))
key(show_k, start("f1") - 1, rot=(0, math.radians(-50), 0))
key(show_k, f_end_show, rot=(0, math.radians(-64), 0))
key(show_k, LAST, rot=(0, math.radians(-58), 0))

# 主人公の基本の姿勢
key(hero, 1, loc=HERO)
arm(armL, 1, ARM_DOWN)
arm(armR, 1, (0, math.radians(-15), 0))

# ---------------------------------------------------------------- 失敗1 水が一滴入って固まる
s1, e1 = start("f1"), end("f1")
pot = empty("pot", (-0.15, 0, TOP))
cyl("pot_body", (0, 0, 0.17), 0.36, 0.34, (0.55, 0.56, 0.6), parent=pot, verts=24)
cyl("pot_handle", (0.5, 0, 0.3), 0.04, 0.35, (0.2, 0.2, 0.22), rot=(0, math.radians(90), 0), parent=pot)
choc_top = cyl("pot_choc", (0, 0, 0.33), 0.33, 0.03, CHOC, parent=pot, verts=24)
drop = sphere("drop", (-0.15, -0.02, 2.4), 0.07, WATER)
f_drop = at("f1", "one drop")
f_fail1 = at("f1", "seizes")
key(drop, f_drop, loc=(-0.15, -0.02, 2.4))
key(drop, f_drop + 9, loc=(-0.15, -0.02, TOP + 0.35))
show(drop, f_drop, f_drop + 9)
lumps = []
for i in range(9):
    a = i / 9 * 2 * math.pi
    r = 0.18 if i % 2 else 0.08
    lp = sphere(f"lump{i}", (0, 0, 0), random.uniform(0.07, 0.11), SLUDGE, seg=8)
    lp.parent = pot
    lp.location = (r * math.cos(a), r * math.sin(a), 0.36)
    key(lp, f_drop + 9, scale=0.01)
    key(lp, f_drop + 14, scale=1.25)
    key(lp, f_drop + 18, scale=1.0)
    show(lp, f_drop + 9, e1)
    lumps.append(lp)
# 主人公は木べらでかき混ぜる
spoon = box("spoon", (0, 0, 0), (0.05, 0.05, 0.6), (0.7, 0.5, 0.3))
spoon.parent = armR
spoon.location = (-0.64, 0, -0.3)
show(spoon, 1, e1)
arm(armR, 1, (0, math.radians(-40), 0))
for j in range(0, max(f_drop - 1, 1), 6):
    arm(armR, 1 + j, (0, math.radians(-40 + (8 if j % 12 else -8)), 0))
arm(armR, f_drop + 10, (0, math.radians(-40), 0))
arm(armR, f_drop + 16, (0, math.radians(-15), 0))
shocked(f_fail1, e1)
show(pot, 1, end("f2"))

# ---------------------------------------------------------------- 失敗2 型に流すが柔らかくて外れない
s2, e2 = start("f2"), end("f2")
key(pot, s2, rot=(0, 0, 0), loc=(-0.15, 0, TOP))
key(pot, s2 + 8, loc=(-0.45, 0, TOP + 0.45), rot=(0, math.radians(70), 0))
key(pot, s2 + 26, loc=(-0.45, 0, TOP + 0.45), rot=(0, math.radians(70), 0))
key(pot, s2 + 34, loc=(-0.15, 0, TOP), rot=(0, 0, 0))
key(pot, s2 + 35, loc=(-0.15, 0, -3))
stream = box("stream", (-0.35, -0.02, TOP + 0.25), (0.06, 0.06, 0.35), CHOC)
show(stream, s2 + 8, s2 + 26)
mold = empty("mold", (0.0, -0.05, TOP + 0.03))
box("mold_tray", (0, 0, 0), (1.6, 0.55, 0.06), (0.6, 0.62, 0.66), mold, bevel=0.01)
mk = choco_knife("knife_mold", (0, 0, 0.05))
mk.parent = mold
mk.location = (-0.05, 0, 0.05)
mk.rotation_euler = (math.radians(90), 0, 0)
key(mk, s2 + 8, scale=(1, 1, 0.01))
key(mk, s2 + 26, scale=(1, 1, 1))
f_fail2 = at("f2", "soft")
f_pull = at("f2", "won't")
key(mold, f_pull - 4, loc=(0.0, -0.05, TOP + 0.03), rot=(0, 0, 0))
for j in range(5):
    key(mold, f_pull + j * 3, loc=(0.0, -0.05, TOP + 0.25), rot=(0, math.radians(7 if j % 2 else -7), 0))
key(mold, e2, loc=(0.0, -0.05, TOP + 0.03), rot=(0, 0, 0))
show(mold, s2, e2)
arm(armR, f_pull - 4, R_REST)
arm(armR, f_pull, (0, math.radians(20), 0))
arm(armR, e2, (0, math.radians(20), 0))
arm(armR, e2 + 1, R_REST)
shocked(f_fail2, e2)

# ---------------------------------------------------------------- 失敗3 白い筋が出て崩れる
s3, e3 = start("f3"), end("f3")
k3 = choco_knife("knife_bloom", (0, -0.1, TOP + 0.75))
k3.rotation_euler = (0, math.radians(-60), 0)
f_streak = at("f3", "White")
f_crumble = at("f3", "crumbles")
streaks = []
for i in range(7):
    st_ = box(f"streak{i}", (-0.75 + i * 0.18, -0.03, -0.01 + 0.03 * math.sin(i)), (0.05, 0.01, 0.13), BLOOM, k3)
    st_.rotation_euler = (0, math.radians(25), 0)
    streaks.append(st_)
    show(st_, f_streak + i, f_crumble)
show(k3, s3, f_crumble)
for i in range(16):
    c = box(f"crumb{i}", (0, 0, 0), (0.09, 0.06, 0.08), CHOC)
    p0 = (random.uniform(-0.5, 0.4), -0.1, TOP + 0.4 + random.uniform(0, 0.8))
    key(c, f_crumble, loc=p0, rot=(0, 0, 0))
    key(c, f_crumble + 10, loc=(p0[0] + random.uniform(-0.4, 0.4), -0.15, TOP + 0.05),
        rot=(random.uniform(0, 3), random.uniform(0, 3), 0))
    show(c, f_crumble, e3)
shocked(f_crumble, e3)

# ---------------------------------------------------------------- 温度を整える 温度計が上がって下がって少し上がる
st, et = start("temper"), end("temper")
thermo = empty("thermo", (-0.75, -0.05, TOP))
cyl("thermo_glass", (0, 0, 0.6), 0.09, 1.2, (0.95, 0.95, 0.97), parent=thermo)
sphere_b = sphere("thermo_bulb", (0, 0, 0), 0.14, (0.95, 0.2, 0.15))
sphere_b.parent = thermo
sphere_b.location = (0, 0, 0.05)
bar = box("thermo_bar", (0, -0.11, 0.05), (0.07, 0.02, 1.0), (0.95, 0.2, 0.15), thermo)
f_melt, f_cool, f_warm = at("temper", "melt it"), at("temper", "cool"), at("temper", "warm")
for f_, h in ((st, 0.15), (f_melt + 6, 1.05), (f_cool + 6, 0.45), (f_warm + 6, 0.62)):
    key(bar, f_, scale=(1, 1, h), loc=(0, -0.11, 0.05 + h / 2))
show(thermo, st, et)
bowl = cyl("bowl", (0.1, 0, TOP + 0.12), 0.34, 0.24, (0.85, 0.85, 0.88), verts=24)
bowl_c = cyl("bowl_choc", (0.1, 0, TOP + 0.24), 0.31, 0.02, CHOC_L, verts=24)
show([bowl, bowl_c], st, f_warm + 10)
f_snap = at("temper", "snaps")
bar_l = box("bar_l", (0.05, -0.1, TOP + 0.75), (0.32, 0.08, 0.5), CHOC_L)
bar_r = box("bar_r", (0.37, -0.1, TOP + 0.75), (0.32, 0.08, 0.5), CHOC_L)
for b_ in (bar_l, bar_r):
    for g in range(3):
        box(f"{b_.name}_g{g}", (0, -0.045, -0.15 + g * 0.15), (0.26, 0.01, 0.02), CHOC, b_)
key(bar_l, f_snap, loc=(0.05, -0.1, TOP + 0.75), rot=(0, 0, 0))
key(bar_l, f_snap + 6, loc=(-0.05, -0.1, TOP + 0.75), rot=(0, math.radians(-18), 0))
key(bar_r, f_snap, loc=(0.37, -0.1, TOP + 0.75), rot=(0, 0, 0))
key(bar_r, f_snap + 6, loc=(0.47, -0.1, TOP + 0.75), rot=(0, math.radians(18), 0))
show([bar_l, bar_r], f_warm + 10, et)
stars("snapstars", (0.21, -0.2, TOP + 1.1), f_snap + 2, et, n=6, radius=0.35)
happy(f_snap, et)

# ---------------------------------------------------------------- 失敗4 手で持つと溶ける
s4, e4 = start("f4"), end("f4")
hk = held_knife("knife_hand")
show(hk, s4, end("f6"))
arm(armR, s4, R_REST)
arm(armR, s4 + 6, R_HOLD)
f_melt4 = at("f4", "melts")
for i in range(10):
    d_ = sphere(f"drip{i}", (0, 0, 0), 0.05, CHOC, seg=8)
    fs = f_melt4 + i * 2
    p0 = (0.0 + random.uniform(-0.15, 0.05), -0.12, 1.3)
    key(d_, fs, loc=p0, scale=0.4)
    key(d_, fs + 10, loc=(p0[0], -0.1, 0.05), scale=1.0)
    show(d_, fs, fs + 10)
key(hk, f_melt4, scale=(1, 1, 1))
key(hk, e4, scale=(0.85, 1, 0.8))
shocked(f_melt4, e4)
arm(armR, e4, R_HOLD)

# ---------------------------------------------------------------- 失敗5 刃を薄く研ぐと折れる
s5, e5 = start("f5"), end("f5")
stone = box("whetstone", (0.0, -0.05, TOP + 0.06), (0.9, 0.3, 0.12), (0.45, 0.5, 0.55), bevel=0.01)
show(stone, s5, end("win"))
key(hk, s5, scale=(1, 1, 1))
arm(armR, s5, R_LOW)
f_snap5 = at("f5", "snaps")
for j in range(0, max(f_snap5 - s5, 1), 6):
    arm(armR, s5 + j, (0, math.radians(-22 + (6 if j % 12 else -6)), 0))
arm(armR, f_snap5, R_LOW)
tip = choco_knife("knife_tip", (0, 0, 0))
for n in ("knife_tip_guard", "knife_tip_handle"):
    bpy.data.objects[n].hide_render = True
tip.scale = (0.5, 1, 1)
key(tip, f_snap5, loc=(-0.9, -0.1, TOP + 0.3), rot=(0, 0, 0))
key(tip, f_snap5 + 8, loc=(-1.2, -0.25, TOP + 0.9), rot=(0, math.radians(220), 0))
key(tip, f_snap5 + 16, loc=(-1.6, -0.3, 0.05), rot=(0, math.radians(400), 0))
show(tip, f_snap5, e5)
key(hk, f_snap5 - 1, scale=(1, 1, 1))
key(hk, f_snap5, scale=(0.55, 1, 1), interp="CONSTANT")
key(hk, e5, scale=(0.55, 1, 1))
stars("snap5stars", (-0.9, -0.2, TOP + 0.6), f_snap5 + 1, e5, n=5)
shocked(f_snap5, e5)
arm(armR, e5, R_LOW)

# ---------------------------------------------------------------- 失敗6 冷蔵庫から出すと水滴で白くなる
s6, e6 = start("f6"), end("f6")
fr = empty("fridge", (-1.9, 0.1, 0))
box("fridge_body", (0, 0, 0.95), (0.95, 0.8, 1.9), FRIDGE, fr, bevel=0.03)
door = empty("fridge_door", (0.475, -0.41, 0), fr)
box("door_panel", (-0.475, 0, 0.95), (0.95, 0.06, 1.88), (0.8, 0.83, 0.87), door, bevel=0.02)
box("door_handle", (-0.82, -0.06, 1.2), (0.05, 0.05, 0.4), (0.6, 0.62, 0.65), door)
box("fridge_inside", (0, -0.36, 0.95), (0.8, 0.05, 1.7), (0.7, 0.85, 1.0), fr)
show(fr, start("f6"), end("win"))
key(door, s6, rot=(0, 0, 0))
key(door, s6 + 8, rot=(0, 0, math.radians(-100)))
key(door, s6 + 30, rot=(0, 0, math.radians(-100)))
key(door, s6 + 38, rot=(0, 0, 0))
key(hk, s6, scale=(1, 1, 1))
f_water = at("f6", "water")
f_white = at("f6", "white")
arm(armR, s6, R_HOLD)
beads = []
for i in range(14):
    bd = sphere(f"bead{i}", (0, 0, 0), 0.035, WATER, seg=8)
    bd.parent = hk
    bd.location = (random.uniform(-0.8, 0.3), -0.03, random.uniform(-0.06, 0.08))
    key(bd, f_water + i, scale=0.01)
    key(bd, f_water + i + 4, scale=1.0)
    show(bd, f_water + i, e6)
haze = box("haze", (-0.2, -0.026, 0.0), (1.25, 0.005, 0.18), BLOOM, hk)
show(haze, f_white, e6)
shocked(f_white, e6)
arm(armR, e6, R_HOLD)

# ---------------------------------------------------------------- 成功 冷やして研いでバナナを切る
sw, ew = start("win"), end("win")
wk = held_knife("knife_win")
show(wk, sw, end("end"))
f_slice = at("win", "slices")
arm(armR, sw, R_LOW)
for j in range(0, max(f_slice - 10 - sw, 1), 6):
    arm(armR, sw + j, (0, math.radians(-22 + (6 if j % 12 else -6)), 0))
banana = empty("banana", (-0.75, -0.15, TOP + 0.09))
segs = []
for i, dx in enumerate((-0.17, 0.17)):
    seg_ = cyl(f"ban{i}", (dx, 0, 0), 0.085, 0.34, BANANA, rot=(0, math.radians(90), 0), parent=banana, verts=14)
    cyl(f"ban_tip{i}", (dx * 2.05, 0, 0.02), 0.03, 0.06, (0.35, 0.25, 0.1), rot=(0, math.radians(90), 0), parent=banana)
    segs.append(seg_)
show(banana, f_slice - 14, ew)
arm(armR, f_slice - 6, R_UP)
arm(armR, f_slice, (0, math.radians(-38), 0))
for i, s_ in enumerate(segs):
    dx = -0.12 if i == 0 else 0.12
    key(s_, f_slice, loc=tuple(s_.location))
    key(s_, f_slice + 6, loc=(s_.location[0] + dx, s_.location[1], s_.location[2]))
stars("winstars", (-0.75, -0.3, TOP + 0.6), f_slice + 2, ew, n=6, radius=0.4)
happy(f_slice, end("end"))
arm(armR, ew, (0, math.radians(-30), 0))

# ---------------------------------------------------------------- 最後 ナイフをかじる
se = start("end")
f_eat = at("end", "eat")
arm(armR, se, R_UP)
arm(armR, f_eat - 6, (0, math.radians(95), 0))
jump(hero, se + 4, h=0.3, n=2, base=HERO)
key(wk, f_eat - 1, scale=(1, 1, 1))
key(wk, f_eat, scale=(0.8, 1, 1), interp="CONSTANT")
for i in range(8):
    c = box(f"eatcrumb{i}", (0, 0, 0), (0.05, 0.05, 0.05), CHOC)
    p0 = (1.05 + random.uniform(-0.1, 0.1), -0.3, 1.75)
    key(c, f_eat, loc=p0)
    key(c, f_eat + 10, loc=(p0[0] + random.uniform(-0.4, 0.4), -0.35, 0.05))
    show(c, f_eat, f_eat + 10)

# ---------------------------------------------------------------- 場面の色とカメラ
MOOD = {
    "f1": (0.45, 0.6, 0.72), "f2": (0.7, 0.58, 0.4), "f3": (0.55, 0.56, 0.62), "temper": (0.42, 0.64, 0.56),
    "f4": (0.72, 0.48, 0.4), "f5": (0.52, 0.54, 0.62), "f6": (0.45, 0.62, 0.75), "win": (0.72, 0.64, 0.32),
    "end": (0.72, 0.58, 0.36),
}
EMBERS = False
DEBUG = ["knife_hand", "armR", "hero"]
LIGHT_XS = (0.0, SX)
WIDE = ((0.3, -4.4, 2.0), (0.2, 0, 1.3))
shot(1, f_drop + 4, (-0.1, -2.3, 1.95), (-0.12, 0, 1.15), (0.05, -2.7, 2.0), (0.1, 0, 1.25))
shot(f_drop + 5, e1, (-0.1, -2.0, 1.95), (-0.15, 0, 1.1), (-0.1, -1.8, 1.95), (-0.15, 0, 1.1))
shot(s2, f_pull - 1, (-0.1, -3.4, 2.1), (-0.1, 0, 1.1), (-0.05, -3.1, 2.0), (-0.05, 0, 1.1))
shot(f_pull, e2, (0.5, -2.7, 1.6), (0.4, 0, 1.2), (0.5, -2.5, 1.6), (0.4, 0, 1.25))
shot(s3, e3, (0.0, -2.6, 1.7), (-0.1, 0, 1.5), (0.0, -2.3, 1.6), (-0.1, 0, 1.4))
shot(st, f_snap - 1, (-0.3, -3.2, 1.8), (-0.3, 0, 1.4), (-0.3, -2.9, 1.75), (-0.3, 0, 1.4))
shot(f_snap, et, (0.2, -2.0, 1.7), (0.2, 0, 1.65), (0.2, -1.8, 1.7), (0.2, 0, 1.65))
shot(s4, e4, (0.1, -3.0, 1.6), (0.1, 0, 1.25), (0.0, -2.5, 1.55), (-0.1, 0, 1.25))
shot(s5, e5, (-0.1, -3.3, 1.8), (-0.2, 0, 1.15), (-0.2, -3.0, 1.7), (-0.3, 0, 1.15))
shot(s6, f_water - 1, (-0.9, -4.2, 1.9), (-0.7, 0, 1.2), (-0.6, -4.0, 1.9), (-0.3, 0, 1.2))
shot(f_water, e6, (-0.5, -2.3, 1.5), (-0.6, 0, 1.3), (-0.5, -2.0, 1.5), (-0.6, 0, 1.3))
shot(sw, f_slice - 1, (0.4, -3.6, 1.8), (0.3, 0, 1.2), (0.35, -3.2, 1.7), (0.25, 0, 1.15))
shot(f_slice, ew, (-0.6, -2.1, 1.4), (-0.7, 0, 1.0), (-0.6, -1.9, 1.4), (-0.7, 0, 1.0))
shot(se, f_end_show - 1, (0.5, -4.6, 2.2), (0.5, 0, 1.8), (0.5, -4.1, 2.1), (0.5, 0, 1.9))
shot(f_end_show, LAST, (SX - 0.05, -3.8, 1.58), (SX, 0, 1.55), (SX + 0.1, -4.4, 1.6), (SX, 0, 1.55))

exec(open(KIT / "kit_final.py").read())
