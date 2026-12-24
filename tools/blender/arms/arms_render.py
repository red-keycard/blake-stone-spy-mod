"""Renderizza le braccia GDQuest (CC-BY-NC-SA 4.0) in posa sulle armi della mod.

Uso: python3 arms_render.py job.json
job = {
  "res": [W, H], "pitch": rad, "hfov": deg, "pixel_aspect": 1.2,
  "right": [x, y, z],              # centro dell'impugnatura (cm, spazio occhio della mod)
  "left":  [x, y, z] | null,       # punto d'appoggio della mano sinistra (null = presa a due mani della pistola)
  "left_mode": "pistol" | "under" | "grip",
  "out": "/tmp/arms_xxx"           # scrive out.png (RGBA) e out_pos.npy (posizioni mondo in cm)
}
Spazio occhio della mod (x destra, y su, z avanti, cm) -> Blender (X = x, Y = z, Z = y, metri).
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
    """cm spazio mod -> metri Blender."""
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

# --- materiale: pelle, unghie, guanti (maschere nei colori dei vertici) + manica sull'avambraccio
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
# manica: tutto cio' che sta oltre il polso (distanza dalla mano lungo il braccio) -> tessuto della tuta
attr = nt.nodes.new('ShaderNodeAttribute')
attr.attribute_name = 'sleeve'
c = mix(attr.outputs['Fac'], c, SLEEVE)
nt.links.new(c, bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.75
arms.data.materials.clear()
arms.data.materials.append(m)

# attributo "sleeve" = peso dei gruppi di vertici dell'avambraccio/braccio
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

# --- posa: la presa della pistola dell'animazione Idle e' la base
rig.rotation_mode = 'XYZ'
rig.rotation_euler = (0, 0, math.pi)          # le braccia guardano verso +Y (avanti nella mod)
K = job.get('scale', 0.75)                    # la mod ha armi vicine all'occhio: braccia in scala
rig.scale = (K, K, K)
bpy.context.view_layer.update()


def bone_world(name, tail=False):
    pb = rig.pose.bones[name]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def palm_center(side):
    pts = [bone_world(f'DEF-palm.0{i}.{side}') for i in range(1, 5)]
    pts += [bone_world(f'DEF-f_{f}.01.{side}') for f in ('index', 'middle', 'ring', 'pinky')]
    return sum(pts, mathutils.Vector()) / len(pts)


# allinea la presa: l'indice destro (disteso lungo il carrello) diventa l'asse dell'arma (+Y)
fwd = bone_world('DEF-f_index.03.R', True) - bone_world('DEF-f_index.01.R')
yaw = math.atan2(fwd.x, fwd.y)
rig.rotation_euler = (0, 0, math.pi + yaw)
bpy.context.view_layer.update()
# dita della destra: pugno (coltello, granata) o mano aperta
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
# l'impugnatura sta tra i due palmi della presa a due mani (posa Idle)
grip = (palm_center('R') + palm_center('L')) / 2
target_r = B(job['right'])
rig.location += target_r + mathutils.Vector(job.get('right_offset', (0.0, 0.0, 0.0))) - grip
bpy.context.view_layer.update()
# rotazione dell'arma (rinculo, colpi di coltello): ruota tutto attorno all'impugnatura
if job.get('right_rot'):
    Rm = mathutils.Matrix(job['right_rot'])
    P = mathutils.Matrix(((1, 0, 0), (0, 0, 1), (0, 1, 0)))
    Rb = (P @ Rm @ P.transposed()).to_4x4()
    g4 = mathutils.Matrix.Translation(target_r)
    rig.matrix_world = g4 @ Rb @ g4.inverted() @ rig.matrix_world
    bpy.context.view_layer.update()

# mano sinistra sul paramano / impugnatura anteriore: IK sul braccio + orientamento della mano
left_mode = job.get('left_mode', 'pistol')
if job.get('left_hidden'):
    job['left'] = [-40.0, -60.0, 5.0]
    left_mode = 'under'
if job.get('left') is not None and left_mode != 'pistol':
    V = mathutils.Vector
    lp = B(job['left'])
    if left_mode == 'grip':
        # come la mano destra sulla pistola: palmo verso destra, dita attorno all'impugnatura
        X = V((1.0, 0.0, 0.0))
        Y = V((0.05, 0.97, -0.25))
        palm = lp + V((-0.03 * K, 0.0, 0.0))
    else:
        # sotto il paramano: palmo in su, dita verso destra-avanti che salgono sul fianco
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

# --- telecamera della mod
cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
cam.location = (0, 0, 0)
cam.rotation_euler = (math.pi / 2 - job['pitch'], 0, 0)    # guarda +Y, inclinata in basso
cam_d.sensor_fit = 'HORIZONTAL'
cam_d.angle = math.radians(job['hfov'])
cam_d.clip_start = 0.01
W, H = job['res']
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.pixel_aspect_x = 1.0
sc.render.pixel_aspect_y = job.get('pixel_aspect', 1.2)
sc.camera = cam

# luci coerenti con il renderer SDF: principale dall'alto a sinistra, controluce, cielo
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

# profondita' per la fusione con le armi: raggi identici a quelli del renderer SDF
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
        # direzione nello spazio occhio della mod (x, y, z) con inclinazione in basso
        dx, dy, dz = xx, yy, f
        dy, dz = dy * cp - dz * sp, dy * sp + dz * cp
        d = mathutils.Vector((dx, dz, dy)).normalized()
        hit = bvh.ray_cast(mathutils.Vector((0, 0, 0)), d, 5.0)
        if hit[0] is not None:
            depth[j, i] = hit[3] * 100.0
np.save(job['out'] + '_depth.npy', depth)
print('ARMS_OK')
