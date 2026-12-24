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
attr2 = nt.nodes.new('ShaderNodeAttribute')
attr2.attribute_name = 'cuff'
c = mix(attr2.outputs['Fac'], c, tuple(job.get('cuff', (0.75, 0.25, 0.03))) + (1.0,))
nt.links.new(c, bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.75
arms.data.materials.clear()
arms.data.materials.append(m)

# attributo "sleeve" = peso dei gruppi di vertici dell'avambraccio/braccio
vg_names = [g.name for g in arms.vertex_groups]
sleeve_groups = {arms.vertex_groups[n].index for n in vg_names
                 if any(k in n for k in ('forearm', 'upper_arm', 'shoulder'))}
hand_groups = {arms.vertex_groups[n].index for n in vg_names if any(k in n for k in ('hand', 'palm', 'f_', 'thumb'))}
mesh = arms.data
at = mesh.attributes.new('sleeve', 'FLOAT', 'POINT')
vals = []
for v in mesh.vertices:
    ws = sum(g.weight for g in v.groups if g.group in sleeve_groups)
    wh = sum(g.weight for g in v.groups if g.group in hand_groups)
    vals.append(1.0 if ws > 0.3 and wh < 0.5 else 0.0)
at.data.foreach_set('value', vals)
# polsino: fascia della manica vicina al polso
rest = {b.name: b for b in rig.data.bones}
wr = {sd: arms.matrix_world.inverted() @ rig.matrix_world @ rest[f'DEF-hand.{sd}'].head_local for sd in 'LR'}
cuff_vals = []
for v, sl in zip(mesh.vertices, vals):
    d = min((v.co - wr[sd]).length for sd in 'LR')
    cuff_vals.append(1.0 if sl > 0.5 and d < job.get('cuff_len', 0.06) else 0.0)
at2 = mesh.attributes.new('cuff', 'FLOAT', 'POINT'); at2.data.foreach_set('value', cuff_vals)
# gruppo del braccio sinistro (per nasconderlo durante la ricarica)
lg = arms.vertex_groups.new(name='mod_left')
left_ids = [g.index for g in arms.vertex_groups if g.name.endswith('.L') or '.L.' in g.name]
for v in mesh.vertices:
    wl = sum(g.weight for g in v.groups if g.group in left_ids)
    if wl > 0.5:
        lg.add([v.index], 1.0, 'REPLACE')
if job.get('left_hidden'):
    mk = arms.modifiers.new('mask', 'MASK'); mk.vertex_group = 'mod_left'; mk.invert_vertex_group = True


sm = arms.modifiers.new('sub', 'SUBSURF'); sm.levels = 2; sm.render_levels = 2
V = mathutils.Vector
rig.rotation_mode = 'XYZ'
rig.rotation_euler = (0, 0, math.pi)
K = job.get('scale', 1.0)
rig.scale = (K, K, K)
bpy.context.view_layer.update()

def bone_world(name, tail=False):
    pb = rig.pose.bones[name]
    return rig.matrix_world @ (pb.tail if tail else pb.head)

def palm_center(side):
    pts = [bone_world(f'DEF-palm.0{i}.{side}') for i in range(1, 5)]
    pts += [bone_world(f'DEF-f_{f}.01.{side}') for f in ('index', 'middle', 'ring', 'pinky')]
    return sum(pts, V()) / len(pts)

fwd = bone_world('DEF-f_index.03.R', True) - bone_world('DEF-f_index.01.R')
yaw = math.atan2(fwd.x, fwd.y)
rig.rotation_euler = (0, 0, math.pi + yaw)
bpy.context.view_layer.update()

# posizione: impugnatura davanti all'occhio, in basso a destra
grip = (palm_center('R') + palm_center('L')) / 2
T = V(job['grip'])
rig.location += T - grip
bpy.context.view_layer.update()
# rotazione del gruppo attorno all'impugnatura per puntare la canna al centro dello schermo
yaw2, pitch2, roll2 = job.get('aim', (0, 0, 0))
Rg = (mathutils.Matrix.Rotation(yaw2, 4, 'Z') @ mathutils.Matrix.Rotation(pitch2, 4, 'X') @ mathutils.Matrix.Rotation(roll2, 4, 'Y'))
g4 = mathutils.Matrix.Translation(T)
rig.matrix_world = g4 @ Rg @ g4.inverted() @ rig.matrix_world
bpy.context.view_layer.update()

# assi dell'arma ricavati dalla mano destra
i1 = bone_world('DEF-f_index.01.R'); i3 = bone_world('DEF-f_index.03.R', True)
fw = (i3 - i1).normalized()
print('FWD', tuple(round(c,3) for c in fw), 'GRIP', tuple(round(c,3) for c in T))

# ---------------- pistola (Walther PPK-style + silenziatore), unita' in metri
def mat(name, col, metal, rough, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col + (1,)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    return m

M_SLIDE = mat('slide', (0.045, 0.047, 0.055), 1.0, 0.28, 0.3)
M_FRAME = mat('frame', (0.035, 0.036, 0.04), 1.0, 0.38)
M_GRIP = mat('grip', (0.018, 0.016, 0.015), 0.0, 0.62)
M_SUP = mat('sup', (0.03, 0.03, 0.032), 0.6, 0.5)
M_STEEL = mat('steel', (0.5, 0.5, 0.52), 1.0, 0.22)
M_DOT = mat('dot', (0.9, 0.9, 0.85), 0.0, 0.4)

gun = bpy.data.objects.new('gun', None); sc.collection.objects.link(gun)
parts = []
def box(name, size, loc, m, bev=0.0015, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bev:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 3; md.limit_method = 'ANGLE'
    o.data.materials.append(m); o.parent = gun
    bpy.ops.object.shade_smooth(); parts.append(o); return o
def cyl(name, r, depth, loc, m, rot=(math.pi/2, 0, 0), verts=40, bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object; o.name = name
    if bev:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 3; md.limit_method = 'ANGLE'
    o.data.materials.append(m); o.parent = gun
    bpy.ops.object.shade_smooth(); parts.append(o); return o

# sistema locale: origine = centro impugnatura, +Y avanti lungo la canna, +Z su
S = job.get('gscale', 1.0)
sb = 0.040   # quota del fondo del carrello sopra il centro dell'impugnatura
L = 0.165
SL = []
def slide_part(o):
    SL.append(o); return o
slide_part(box('slide', (0.024, L, 0.026), (0, 0.045, sb + 0.013 + 0.006), M_SLIDE, 0.003))
box('frame', (0.022, 0.13, 0.012), (0, 0.05, sb), M_FRAME, 0.0025)
# zigrinatura posteriore del carrello
for k in range(9):
    slide_part(box(f'serr{k}', (0.0255, 0.0012, 0.02), (0, -0.025 + k * 0.0032, sb + 0.019), M_FRAME, 0))
# finestra di espulsione
slide_part(box('port', (0.0035, 0.03, 0.009), (0.011, 0.06, sb + 0.024), M_STEEL, 0.0008))
# mire
slide_part(box('rsight', (0.016, 0.006, 0.006), (0, -0.028, sb + 0.034), M_FRAME, 0.001))
slide_part(box('rnotch', (0.004, 0.0065, 0.0045), (0, -0.028, sb + 0.0365), M_GRIP, 0))
slide_part(box('fsight', (0.0035, 0.007, 0.006), (0, 0.122, sb + 0.034), M_FRAME, 0.0008))
slide_part(cyl('fdot', 0.0011, 0.002, (0, 0.1185, sb + 0.0355), M_DOT, verts=12))
slide_part(cyl('rdot1', 0.0009, 0.002, (0.0045, -0.0315, sb + 0.035), M_DOT, verts=12))
slide_part(cyl('rdot2', 0.0009, 0.002, (-0.0045, -0.0315, sb + 0.035), M_DOT, verts=12))
# cane
box('hammer', (0.008, 0.012, 0.016), (0, -0.04, sb + 0.012), M_STEEL, 0.002, rot=(-0.5, 0, 0))
# impugnatura inclinata
gi = box('grip', (0.028, 0.034, 0.088), (0, -0.006, -0.002), M_GRIP, 0.006, rot=(0.20, 0, 0))
# zigrinatura sulle guancette
for gx in (-1, 1):
    for k in range(7):
        box(f'chk{gx}{k}', (0.0015, 0.024, 0.0018), (gx * 0.0145, -0.005 - k * 0.0018 * 0.2, 0.026 - k * 0.0095), M_FRAME, 0, rot=(0.20, 0, 0))
# ponticello e grilletto
bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.0028, location=(0, 0.034, sb - 0.012), rotation=(0, math.pi/2, 0))
tg = bpy.context.object; tg.scale = (1, 1.25, 0.85); tg.data.materials.append(M_FRAME); tg.parent = gun; bpy.ops.object.shade_smooth(); parts.append(tg)
box('trigger', (0.005, 0.005, 0.016), (0, 0.03, sb - 0.012), M_STEEL, 0.002, rot=(0.35, 0, 0))
# caricatore (fondello)
MAG = []
MAG.append(box('magbase', (0.024, 0.032, 0.006), (0, -0.016, -0.046), M_FRAME, 0.002, rot=(0.20, 0, 0)))
MAG.append(box('magbody', (0.019, 0.027, 0.082), (0, -0.008, -0.004), M_STEEL, 0.0015, rot=(0.20, 0, 0)))
MAG.append(box('magtop', (0.012, 0.02, 0.004), (0, 0.0, 0.037), M_STEEL, 0.001, rot=(0.20, 0, 0)))
mag_state = job.get('mag', 'in')   # in | drop | none
mag_drop = job.get('mag_drop', 0.0)
gax = V((0, math.sin(0.20), -math.cos(0.20)))   # asse dell'impugnatura verso il basso
for o in MAG:
    if mag_state == 'none':
        o.hide_render = True
    else:
        o.location += gax * mag_drop + V(job.get('mag_off', (0, 0, 0)))
        o.rotation_euler.x += job.get('mag_rot', 0.0)
if mag_state != 'none':
    mag_state = mag_state
# canna e silenziatore
cyl('barrel', 0.0055, 0.01, (0, 0.13, sb + 0.012), M_STEEL)
sup_len = 0.15
cyl('sup', 0.0145, sup_len, (0, 0.135 + sup_len/2, sb + 0.012), M_SUP, verts=64, bev=0.0025)
for k in range(3):
    cyl(f'ring{k}', 0.0149, 0.004, (0, 0.142 + k * 0.006, sb + 0.012), M_FRAME, verts=64)
cyl('supcap', 0.0135, 0.004, (0, 0.135 + sup_len + 0.001, sb + 0.012), M_FRAME, verts=64, bev=0.001)
cyl('bore', 0.004, 0.006, (0, 0.135 + sup_len + 0.003, sb + 0.012), M_GRIP, verts=24)

for o in SL:
    o.location.y -= job.get('slide_back', 0.0)
if job.get('flash', 0.0) > 0:
    fl = job['flash']
    M_FL = mat('flash', (1, 0.8, 0.5), 0.0, 1.0)
    bf = M_FL.node_tree.nodes['Principled BSDF']
    bf.inputs['Emission Color'].default_value = (1.0, 0.75, 0.4, 1); bf.inputs['Emission Strength'].default_value = 40.0 * fl
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012 * fl, location=(0, 0.135 + sup_len + 0.012, sb + 0.012))
    fo = bpy.context.object; fo.scale = (1, 1.8, 1); fo.data.materials.append(M_FL); fo.parent = gun
    pl = bpy.data.lights.new('mf', 'POINT'); pl.energy = 6.0 * fl; pl.color = (1.0, 0.7, 0.4); pl.shadow_soft_size = 0.02
    po = bpy.data.objects.new('mf', pl); sc.collection.objects.link(po); po.location = (0, 0.135 + sup_len + 0.03, sb + 0.012); po.parent = gun
gun.scale = (S, S, S)
# orienta la pistola: +Y lungo l'indice destro (asse del carrello), centro sull'impugnatura
up = V((0, 0, 1)); xa = fw.cross(up).normalized(); za = xa.cross(fw).normalized()
R = mathutils.Matrix((xa, fw, za)).transposed().to_4x4()
gun.matrix_world = mathutils.Matrix.Translation(T + V(job.get('gun_off', (0, 0, 0)))) @ R @ mathutils.Matrix.Rotation(job.get('gun_pitch', 0.0), 4, 'X') @ mathutils.Matrix.Diagonal((S, S, S, 1))

# ---------------- camera, luci
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
cam.location = (0, 0, 0); cam.rotation_euler = (math.pi / 2, 0, 0)
if job.get('side'):
    cam.location = T + V(job['side']); d = T - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam_d.sensor_fit = 'HORIZONTAL'; cam_d.angle = math.radians(job['hfov']); cam_d.clip_start = 0.01
W, H = job['res']; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.camera = cam
def sun(n, e, rot, col):
    l = bpy.data.lights.new(n, 'SUN'); l.energy = e; l.color = col
    o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.rotation_euler = rot
sun('key', job.get('key', 1.5), (math.radians(40), math.radians(-35), math.radians(25)), (1.0, 0.82, 0.62))   # lampione caldo
sun('rim', 1.6, (math.radians(115), math.radians(45), 0), (0.55, 0.65, 1.0))                # controluce freddo
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.17, 0.11, 0.12, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = job.get('amb', 0.45)
sc.render.engine = 'CYCLES'; sc.cycles.samples = job.get('samples', 32); sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
sc.render.filepath = job['out']
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
tip = gun.matrix_world @ V((0, 0.135 + sup_len + 0.005, sb + 0.012))
p = world_to_camera_view(sc, cam, tip)
print('MUZZLE', p.x * W, (1 - p.y) * H)
bpy.ops.render.render(write_still=True)
print('PREVIEW_OK')
