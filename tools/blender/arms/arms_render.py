"""Renders the GDQuest arms (CC-BY-NC-SA 4.0) posed on the mod weapons.

Usage: python3 arms_render.py job.json
job = {
  "res": [W, H], "pitch": rad, "hfov": deg, "pixel_aspect": 1.2,
  "right": [x, y, z],              # centre of the grip (cm, eye space of the mod)
  "left":  [x, y, z] | null,       # support point of the left hand (null = two-handed pistol hold)
  "left_mode": "pistol" | "under" | "grip",
  "out": "/tmp/arms_xxx"           # writes out.png (RGBA) and out_pos.npy (world positions in cm)
}
Eye space of the mod (x right, y up, z forward, cm) -> Blender (X = x, Y = z, Z = y, metres).
"""
import json
import math
import sys

import bpy
import mathutils
import numpy as np

job = json.load(open(sys.argv[-1]))
GLB = '/tmp/fpsarms/assets/fps_arms.glb'

SKIN = (0.55, 0.36, 0.25, 1.0)
SKIN_EXT = (0.65, 0.44, 0.32, 1.0)
NAILS = (0.62, 0.45, 0.38, 1.0)
GLOVE = tuple(job.get('glove', (0.10, 0.10, 0.11))) + (1.0,)
SLEEVE = tuple(job.get('sleeve', (0.05, 0.09, 0.16))) + (1.0,)


def B(p):
    """cm in mod space -> Blender metres."""
    x, y, z = p
    return mathutils.Vector((x / 100.0, z / 100.0, y / 100.0))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.data.objects['Icosphere'].hide_render = True
rig = bpy.data.objects['Rig']
arms = bpy.data.objects['arms']
sc = bpy.context.scene

act = bpy.data.actions['Idle']
rig.animation_data_create()
rig.animation_data.action = act
if hasattr(act, 'slots') and len(act.slots):
    rig.animation_data.action_slot = act.slots[0]
sc.frame_set(0)

# --- material: skin, nails, gloves (masks in the vertex colours) + sleeve on the forearm
m = bpy.data.materials.new('ArmsMat')
m.use_nodes = True
nt = m.node_tree
bs = nt.nodes['Principled BSDF']
ca = nt.nodes.new('ShaderNodeVertexColor')
ca.layer_name = 'Color'
sep = nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(ca.outputs['Color'], sep.inputs['Color'])


def mix(fac, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    nt.links.new(fac, n.inputs[0])
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[2]


c = mix(sep.outputs['Blue'], SKIN, SKIN_EXT)
c = mix(sep.outputs['Green'], c, NAILS)
c = mix(sep.outputs['Red'], c, GLOVE)
# sleeve: everything beyond the wrist (distance from the hand along the arm) -> suit fabric
attr = nt.nodes.new('ShaderNodeAttribute')
attr.attribute_name = 'sleeve'
c = mix(attr.outputs['Fac'], c, SLEEVE)
nt.links.new(c, bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.75
arms.data.materials.clear()
arms.data.materials.append(m)

# "sleeve" attribute = weight of the forearm/arm vertex groups
vg_names = [g.name for g in arms.vertex_groups]
sleeve_groups = {arms.vertex_groups[n].index for n in vg_names
                 if any(k in n for k in ('forearm', 'upper_arm', 'shoulder'))}
hand_groups = {arms.vertex_groups[n].index for n in vg_names if 'hand' in n}
mesh = arms.data
at = mesh.attributes.new('sleeve', 'FLOAT', 'POINT')
vals = []
for v in mesh.vertices:
    ws = sum(g.weight for g in v.groups if g.group in sleeve_groups)
    wh = sum(g.weight for g in v.groups if g.group in hand_groups)
    vals.append(1.0 if ws > 0.55 and wh < 0.25 else 0.0)
at.data.foreach_set('value', vals)

# --- pose: the pistol hold of the Idle animation is the base
rig.rotation_mode = 'XYZ'
rig.rotation_euler = (0, 0, math.pi)          # the arms look towards +Y (forward in the mod)
K = job.get('scale', 0.75)                    # the mod has weapons close to the eye: arms to scale
rig.scale = (K, K, K)
bpy.context.view_layer.update()


def bone_world(name, tail=False):
    pb = rig.pose.bones[name]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def palm_center(side):
    pts = [bone_world(f'DEF-palm.0{i}.{side}') for i in range(1, 5)]
    pts += [bone_world(f'DEF-f_{f}.01.{side}') for f in ('index', 'middle', 'ring', 'pinky')]
    return sum(pts, mathutils.Vector()) / len(pts)


# aligns the hold: the right index (stretched along the slide) becomes the weapon axis (+Y)
fwd = bone_world('DEF-f_index.03.R', True) - bone_world('DEF-f_index.01.R')
yaw = math.atan2(fwd.x, fwd.y)
rig.rotation_euler = (0, 0, math.pi + yaw)
bpy.context.view_layer.update()
# fingers of the right hand: fist (knife, grenade) or open hand
if job.get('right_fist'):
    for k in (1, 2, 3):
        src = rig.pose.bones[f'DEF-f_middle.0{k}.R']
        dst = rig.pose.bones[f'DEF-f_index.0{k}.R']
        dst.rotation_mode = src.rotation_mode
        dst.rotation_quaternion = src.rotation_quaternion.copy()
        dst.rotation_euler = src.rotation_euler.copy()
if job.get('right_open'):
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        for k in (1, 2, 3):
            b = rig.pose.bones[f'DEF-{"thumb" if f == "thumb" else "f_" + f}.0{k}.R']
            b.rotation_quaternion = (1, 0, 0, 0)
            b.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
# the grip is between the two palms of the two-handed hold (Idle pose)
grip = (palm_center('R') + palm_center('L')) / 2
target_r = B(job['right'])
rig.location += target_r + mathutils.Vector(job.get('right_offset', (0.0, 0.0, 0.0))) - grip
bpy.context.view_layer.update()
# weapon rotation (recoil, knife strokes): turns everything around the grip
if job.get('right_rot'):
    Rm = mathutils.Matrix(job['right_rot'])
    P = mathutils.Matrix(((1, 0, 0), (0, 0, 1), (0, 1, 0)))
    Rb = (P @ Rm @ P.transposed()).to_4x4()
    g4 = mathutils.Matrix.Translation(target_r)
    rig.matrix_world = g4 @ Rb @ g4.inverted() @ rig.matrix_world
    bpy.context.view_layer.update()

# left hand on the handguard / front grip: IK on the arm + orientation of the hand
left_mode = job.get('left_mode', 'pistol')
if job.get('left_hidden'):
    job['left'] = [-40.0, -60.0, 5.0]
    left_mode = 'under'
if job.get('left') is not None and left_mode != 'pistol':
    V = mathutils.Vector
    lp = B(job['left'])
    if left_mode == 'grip':
        # like the right hand on the pistol: palm to the right, fingers around the grip
        X = V((1.0, 0.0, 0.0))
        Y = V((0.05, 0.97, -0.25))
        palm = lp + V((-0.03 * K, 0.0, 0.0))
    else:
        # under the handguard: palm up, fingers right-forward rising on the side
        X = V(job.get('left_palm_axis', (0.0, 0.0, -1.0)))
        Y = V(job.get('left_fingers', (0.55, 0.8, 0.1)))
        palm = lp + V((-0.01 * K, 0.0, -0.022 * K))
    Y.normalize()
    Z = X.cross(Y).normalized()
    X = Y.cross(Z).normalized()
    mat = mathutils.Matrix((X, Y, Z)).transposed()
    wrist = palm - Y * (0.078 * K) - X * (0.004 * K)
    tgt = bpy.data.objects.new('lt', None)
    sc.collection.objects.link(tgt)
    tgt.location = wrist
    pole = bpy.data.objects.new('lp', None)
    sc.collection.objects.link(pole)
    pole.location = wrist + V((-0.4, -0.2, -0.5))
    pb = rig.pose.bones['DEF-forearm.L.001']
    ik = pb.constraints.new('IK')
    ik.target = tgt
    ik.pole_target = pole
    ik.pole_angle = math.radians(job.get('pole_angle', -90))
    ik.chain_count = 4
    ik.use_stretch = True
    for n in ('DEF-forearm.L.001', 'DEF-forearm.L', 'DEF-upper_arm.L.001', 'DEF-upper_arm.L'):
        rig.pose.bones[n].ik_stretch = 0.08
    rot = bpy.data.objects.new('lr', None)
    sc.collection.objects.link(rot)
    rot.rotation_mode = 'XYZ'
    rot.rotation_euler = mat.to_euler('XYZ')
    cr = rig.pose.bones['DEF-hand.L'].constraints.new('COPY_ROTATION')
    cr.target = rot
    bpy.context.view_layer.update()

# --- camera of the mod
cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
cam.location = (0, 0, 0)
cam.rotation_euler = (math.pi / 2 - job['pitch'], 0, 0)    # looks at +Y, tilted down
cam_d.sensor_fit = 'HORIZONTAL'
cam_d.angle = math.radians(job['hfov'])
cam_d.clip_start = 0.01
W, H = job['res']
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.pixel_aspect_x = 1.0
sc.render.pixel_aspect_y = job.get('pixel_aspect', 1.2)
sc.camera = cam

# lights consistent with the SDF renderer: key from the upper left, rim, sky
sun = bpy.data.lights.new('key', 'SUN')
sun.energy = 2.6
so = bpy.data.objects.new('key', sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(35), math.radians(-30), math.radians(20))
rim = bpy.data.lights.new('rim', 'SUN')
rim.energy = 1.0
ro = bpy.data.objects.new('rim', rim)
sc.collection.objects.link(ro)
ro.rotation_euler = (math.radians(110), math.radians(40), 0)
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.25, 0.28, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8

sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.render.filter_size = 0.01
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.filepath = job['out'] + '.png'
bpy.ops.render.render(write_still=True)

# depth for merging with the weapons: same rays as the SDF renderer
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
ev = arms.evaluated_get(dg)
me = ev.to_mesh()
mw = ev.matrix_world
verts = [mw @ v.co for v in me.vertices]
polys = [tuple(p.vertices) for p in me.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
f = (W / 2) / math.tan(math.radians(job['hfov']) / 2)
pa = job.get('pixel_aspect', 1.2)
cp, sp = math.cos(job['pitch']), math.sin(job['pitch'])
depth = np.full((H, W), np.inf, np.float32)
for j in range(H):
    yy = (H / 2 - (j + 0.5)) * pa
    for i in range(W):
        xx = (i + 0.5) - W / 2
        # direction in the eye space of the mod (x, y, z) tilted down
        dx, dy, dz = xx, yy, f
        dy, dz = dy * cp - dz * sp, dy * sp + dz * cp
        d = mathutils.Vector((dx, dz, dy)).normalized()
        hit = bvh.ray_cast(mathutils.Vector((0, 0, 0)), d, 5.0)
        if hit[0] is not None:
            depth[j, i] = hit[3] * 100.0
np.save(job['out'] + '_depth.npy', depth)
print('ARMS_OK')
