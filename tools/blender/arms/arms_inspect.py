import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/fpsarms/assets/fps_arms.glb')
for o in bpy.data.objects:
    print(o.name, o.type, tuple(round(v,3) for v in o.dimensions), tuple(round(v,3) for v in o.location))
    if o.type == 'ARMATURE':
        for b in o.data.bones:
            print('  ', b.name, tuple(round(v,3) for v in b.head_local), b.parent.name if b.parent else '-')
for m in bpy.data.materials: print('MAT', m.name)
for a in bpy.data.actions: print('ACT', a.name, a.frame_range[:])
