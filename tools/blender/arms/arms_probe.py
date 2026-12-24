import bpy, math, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/fpsarms/assets/fps_arms.glb')
rig = bpy.data.objects['Rig']; sc = bpy.context.scene
act = bpy.data.actions['Idle']; rig.animation_data_create(); rig.animation_data.action = act
if hasattr(act,'slots') and len(act.slots): rig.animation_data.action_slot = act.slots[0]
sc.frame_set(0)
rig.rotation_mode='XYZ'; rig.rotation_euler=(0,0,math.pi); bpy.context.view_layer.update()
W=lambda n,t=False: rig.matrix_world @ (rig.pose.bones[n].tail if t else rig.pose.bones[n].head)
def r(v): return tuple(round(x,3) for x in v)
for s in 'RL':
    pc = sum([W(f'DEF-palm.0{i}.{s}') for i in range(1,5)]+[W(f'DEF-f_{f}.01.{s}') for f in ('index','middle','ring','pinky')], mathutils.Vector())/8
    print(s,'palm',r(pc),'hand',r(W(f'DEF-hand.{s}')),'idx1',r(W(f'DEF-f_index.01.{s}')),'idx3t',r(W(f'DEF-f_index.03.{s}',True)),'pinky1',r(W(f'DEF-f_pinky.01.{s}')),'thumb3t',r(W(f'DEF-thumb.03.{s}',True)), 'shoulder', r(W(f'DEF-upper_arm.{s}')))
# arms of the animation: Fire and Idle frames for GunAnchor
for s in 'RL':
    m = (rig.matrix_world @ rig.pose.bones[f'DEF-hand.{s}'].matrix).to_3x3()
    print(s, 'X', r(m.col[0]), 'Y', r(m.col[1]), 'Z', r(m.col[2]))
