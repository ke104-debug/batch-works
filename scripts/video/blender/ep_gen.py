"""汎用エピソード。beats.json と同じフォルダの scene.json を読んで描く。

使い方: blender -b -P ep_gen.py -- <beats.json> <出力フォルダ> [preview]
scene.json の形式:
  {"mood": {"f1": [r,g,b], ...}, "embers": false,
   "ground": [r,g,b],
   "beats": {"f1": {"add": [prop...], "temp": [prop...],
                    "events": [{"type": "topple", "prop": "名前", "at": 0.55}],
                    "face": "shocked",
                    "shot": [[x,y,z],[x,y,z]] }}}
prop: {"kind": "box"|"cyl"|"sphere"|"asset", "name": "...", "loc": [x,y,z],
       "size": [x,y,z] (box), "r": 半径, "depth": 高さ (cyl),
       "slug": "rock_07" (asset), "scale": 1.0, "rot": [x,y,z] 度,
       "color": [r,g,b]}
add はその場面から最後まで残り、temp はその場面だけ。events の at は場面内の割合。
"""
import json
import math
from pathlib import Path

KIT = Path(__file__).resolve().parent
exec(open(KIT / "kit_core.py").read())

VDIR = Path(ARGS[0]).resolve().parent
SCENE = json.load(open(VDIR / "scene.json"))

# --- Staging gate (SYSTEM.md sec.4): a RETURN scene is never rendered. ---
# Added 2026-12-15 because workflow files cannot be updated through the
# GitHub App (403 on .github/workflows), so the gate lives in the driver
# that every render workflow (blender-video / blender-real / blender-gpu)
# runs.  Set EP_GEN_SKIP_VALIDATE=1 only for deliberate manual debugging.
import os as _os
if _os.environ.get("EP_GEN_SKIP_VALIDATE") != "1":
    _vns: dict = {"__name__": "validate_scene"}
    exec(open(KIT.parent / "validate_scene.py").read(), _vns)
    _verdict = _vns["validate_scene"](SCENE)
    if not _verdict["passed"]:
        _msgs = "; ".join(f["message"] for f in _verdict["failures"])
        raise RuntimeError("VALIDATOR RETURN (描画しません): " + _msgs)
    print("VALIDATOR PASS")
ASSETS = KIT.parent / "assets"

FORGE = ("anvil", "anvil_base", "anvil_waist", "anvil_top", "anvil_horn", "forge",
         "forge_body", "forge_hole", "forge_glow", "chimney", "hammer_handle", "hammer_head")
for n in FORGE:
    if n in bpy.data.objects:
        bpy.data.objects[n].hide_render = True

box("ground", (0, 0, -0.06), (18, 12, 0.1), tuple(SCENE.get("ground", (0.45, 0.4, 0.33))))
hero = bpy.data.objects["hero"]

REG = {}


def build_prop(spec):
    kind = spec["kind"]
    loc = tuple(spec.get("loc", (0, 0, 0)))
    rot = tuple(math.radians(a) for a in spec.get("rot", (0, 0, 0)))
    name = spec.get("name", kind + str(len(REG)))
    if kind == "box":
        o = box(name, loc, tuple(spec["size"]), tuple(spec.get("color", (0.6, 0.6, 0.6))),
                bevel=spec.get("bevel", 0.01))
    elif kind == "cyl":
        o = cyl(name, loc, spec.get("r", 0.3), spec.get("depth", 0.6),
                tuple(spec.get("color", (0.6, 0.6, 0.6))), rot=rot)
    elif kind == "sphere":
        o = sphere(name, loc, spec.get("r", 0.3), tuple(spec.get("color", (0.6, 0.6, 0.6))))
    elif kind == "asset":
        slug = spec["slug"]
        path = ASSETS / "models" / slug / (slug + "_1k.gltf")
        root = empty(name, loc)
        root.rotation_euler = rot
        s = spec.get("scale", 1.0)
        root.scale = (s, s, s)
        bpy.context.view_layer.update()
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=str(path))
        except Exception as e:
            print("ASSET FAIL", slug, e)
            REG[name] = root
            return root
        mw = root.matrix_world.copy()
        for o in [x for x in bpy.data.objects if x not in before and x.parent is None]:
            w = o.matrix_world.copy()
            o.parent = root
            o.matrix_parent_inverse = mw.inverted() @ w
        o = root
    else:
        o = empty(name, loc)
    if kind != "asset" and rot != (0, 0, 0):
        o.rotation_euler = rot
    REG[name] = o
    return o


def beat_frames(name):
    return start(name), end(name)


for b in BEATS["beats"]:
    name = b["name"]
    spec = SCENE.get("beats", {}).get(name, {})
    f0, f1 = beat_frames(name)
    for ps in spec.get("add", []):
        o = build_prop(ps)
        show(o, f0, LAST)
    for ps in spec.get("temp", []):
        o = build_prop(ps)
        show(o, f0, f1)
    for ev in spec.get("events", []):
        o = REG.get(ev.get("prop", ""))
        if o is None:
            continue
        fe = int(f0 + (f1 - f0) * ev.get("at", 0.5))
        t = ev["type"]
        base = tuple(o.location)
        if t == "topple":
            key(o, fe, rot=tuple(o.rotation_euler))
            key(o, fe + 10, rot=(o.rotation_euler[0], o.rotation_euler[1],
                                 o.rotation_euler[2] + math.radians(78)))
            key(o, fe + 10, loc=(base[0] + 0.35, base[1], base[2]))
        elif t == "drop":
            key(o, fe - 12, loc=(base[0], base[1], base[2] + 2.0))
            key(o, fe, loc=base)
            sparks("sp_" + name, (base[0], base[1], base[2] + 0.25), fe, n=10)
        elif t == "shake":
            for j in range(3):
                key(o, fe + j * 4, loc=(base[0] + 0.05, base[1], base[2]))
                key(o, fe + j * 4 + 2, loc=(base[0] - 0.05, base[1], base[2]))
            key(o, fe + 12, loc=base)
        elif t == "rise":
            key(o, f0, loc=(base[0], base[1], base[2] - ev.get("by", 0.8)))
            key(o, f1, loc=base)
        elif t == "bob":
            key(o, f0, loc=base)
            key(o, (f0 + f1) // 2, loc=(base[0], base[1], base[2] + 0.12))
            key(o, f1, loc=base)
    face = spec.get("face")
    if face == "shocked":
        shocked(int(f0 + (f1 - f0) * 0.45), f1)
    elif face == "happy":
        happy(f0, f1)
        jump(hero, f0 + 6, h=0.28, n=2)
    sh = spec.get("shot")
    if sh:
        if len(sh) == 2:
            shot(f0, f1 - 1, tuple(sh[0]), tuple(sh[1]))
        else:
            shot(f0, f1 - 1, tuple(sh[0]), tuple(sh[1]), tuple(sh[2]), tuple(sh[3]))
    else:
        shot(f0, f1 - 1, (0.4, -4.6, 2.1), (0.1, 0, 1.15), (0.1, -4.0, 1.9), (0.0, 0, 1.1))

MOOD = {k: tuple(v) for k, v in SCENE.get("mood", {}).items()}
EMBERS = bool(SCENE.get("embers", False))
exec(open(KIT / "kit_final.py").read())
print("ANIM_DONE generic episode")
