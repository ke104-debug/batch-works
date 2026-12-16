import bpy, time
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.mesh.primitive_cube_add(size=2)
bpy.ops.object.camera_add(location=(6, -6, 5), rotation=(1.1, 0, 0.785))
sc.camera = bpy.context.object
for eng in ("BLENDER_WORKBENCH", "BLENDER_EEVEE_NEXT"):
    sc.render.engine = eng
    sc.render.resolution_x, sc.render.resolution_y = 540, 960
    sc.render.filepath = f"/tmp/smoke_{eng}.png"
    t = time.time()
    try:
        bpy.ops.render.render(write_still=True)
        print("RENDER_OK", eng, round(time.time() - t, 2))
    except Exception as e:
        print("RENDER_FAIL", eng, e)
