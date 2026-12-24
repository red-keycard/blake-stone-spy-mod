import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/fpsarms/assets/fps_arms.glb')
rig = bpy.data.objects['Rig']
for o in bpy.data.objects: print(o.name, o.parent.name if o.parent else '-', o.rotation_euler[:], o.matrix_world.to_translation()[:])
act = bpy.data.actions['Idle']
rig.animation_data_create(); rig.animation_data.action = act
for slot in getattr(act, 'slots', []): rig.animation_data.action_slot = slot
bpy.context.scene.frame_set(0)
for n in ('DEF-hand.R','DEF-hand.L','DEF-shoulder.R','DEF-f_index.03.R'):
    pb = rig.pose.bones[n]
    print(n, tuple(round(v,3) for v in (rig.matrix_world @ pb.head)))
