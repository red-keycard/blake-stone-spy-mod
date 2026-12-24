import bpy, math, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/fpsarms/assets/fps_arms.glb')
bpy.data.objects['Icosphere'].hide_render = True
rig = bpy.data.objects['Rig']
act = bpy.data.actions['Idle']
rig.animation_data_create(); rig.animation_data.action = act
if hasattr(act, 'slots') and len(act.slots): rig.animation_data.action_slot = act.slots[0]
sc = bpy.context.scene
sc.frame_set(0)
# materiale con maschere da colore vertice
m = bpy.data.materials.new('ArmsMat'); m.use_nodes = True
nt = m.node_tree; bs = nt.nodes['Principled BSDF']
ca = nt.nodes.new('ShaderNodeVertexColor')
sep = nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(ca.outputs['Color'], sep.inputs['Color'])
mix1 = nt.nodes.new('ShaderNodeMix'); mix1.data_type = 'RGBA'
mix1.inputs[6].default_value = (0.62, 0.42, 0.30, 1); mix1.inputs[7].default_value = (0.70, 0.48, 0.36, 1)
nt.links.new(sep.outputs['Blue'], mix1.inputs[0])
mix2 = nt.nodes.new('ShaderNodeMix'); mix2.data_type = 'RGBA'
mix2.inputs[7].default_value = (0.20, 0.20, 0.22, 1)
nt.links.new(mix1.outputs[2], mix2.inputs[6]); nt.links.new(sep.outputs['Red'], mix2.inputs[0])
nt.links.new(mix2.outputs[2], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.7
arms = bpy.data.objects['arms']; arms.data.materials.clear(); arms.data.materials.append(m)
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
cam.location = (0, 0.35, 0.25); cam.rotation_euler = (math.radians(90), 0, math.radians(180))
cam_d.sensor_fit = 'VERTICAL'; cam_d.angle = math.radians(35)
sc.camera = cam
l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.0; lo = bpy.data.objects.new('sun', l); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(50), math.radians(-20), math.radians(150))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.3,0.3,0.35,1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 480, 300
sc.render.filepath = '/tmp/arms_idle.png'
bpy.ops.render.render(write_still=True)
