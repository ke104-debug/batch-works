"""Why In 60 の共通部品の後半。場面ごとの色、補間、EEVEE用の質感、描画。
エピソード側で MOOD と LIGHT_XS を決めてから exec する。EMBERS を False にすると火の粉を出さない。
"""
MOOD = globals().get("MOOD", {})
LIGHT_XS = globals().get("LIGHT_XS", (0.0, 10.0, 20.0))
EMBERS = globals().get("EMBERS", True)
EXTRA_GLOW = globals().get("EXTRA_GLOW", set())
EXTRA_METAL = globals().get("EXTRA_METAL", set())
wall_m = mat((0.24, 0.17, 0.14))
for b in BEATS["beats"]:
    if b["name"] not in MOOD:
        continue
    c = MOOD[b["name"]]
    world.color = c
    world.keyframe_insert("color", frame=max(start(b["name"]), 1))
    wall_m.diffuse_color = (c[0] * 0.9 + 0.04, c[1] * 0.9 + 0.04, c[2] * 0.9 + 0.04, 1)
    wall_m.keyframe_insert("diffuse_color", frame=max(start(b["name"]), 1))
for idb in (world, wall_m):
    if idb.animation_data and idb.animation_data.action:
        for fc in idb.animation_data.action.fcurves:
            for kp_ in fc.keyframe_points:
                kp_.interpolation = "CONSTANT"
if EMBERS:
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
GLOW = {tuple(round(c, 3) for c in g) for g in GLOW} | {tuple(round(c, 3) for c in g) for g in EXTRA_GLOW}
METAL = {tuple(round(c, 3) for c in g) for g in (STEEL_L, STEEL_D, GRAY, (0.3, 0.3, 0.33), (0.25, 0.25, 0.27),
         (0.2, 0.2, 0.22), (0.22, 0.22, 0.25), (0.35, 0.36, 0.4), (0.45, 0.46, 0.5), (0.55, 0.52, 0.5),
         (0.88, 0.9, 0.92), (0.1, 0.1, 0.12), (0.85, 0.85, 0.88), (0.75, 0.6, 0.2), (0.8, 0.6, 0.2))} | {tuple(round(c, 3) for c in g) for g in EXTRA_METAL}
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
    for X in LIGHT_XS:
        light(f"key{X}", "AREA", (X + 2.5, -4.0, 4.5), 380, (1.0, 0.93, 0.85), size=4,
              rot=(math.radians(50), 0, math.radians(30)))
        light(f"rim{X}", "AREA", (X - 2.5, 1.5, 3.5), 220, (0.55, 0.7, 1.0), size=3,
              rot=(math.radians(-60), 0, math.radians(-140)))
    if "forge" in bpy.data.objects and not bpy.data.objects["forge"].hide_render:
        light("forge_light", "POINT", (-2.3, -0.9, 0.9), 250, (1.0, 0.5, 0.15))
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
            for _n in globals().get("DEBUG", []):
                _o = bpy.data.objects.get(_n)
                if _o:
                    print("DBG", b["name"], fr, _n, tuple(round(v, 2) for v in _o.matrix_world.translation),
                          tuple(round(math.degrees(v)) for v in _o.matrix_world.to_euler()), "hidden" if _o.hide_render else "")
else:
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(OUT / "f_")
    bpy.ops.render.render(animation=True)
    print("ANIM_DONE", LAST)
