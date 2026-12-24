"""Armi in prima persona in alta definizione, con le mani di Blake in posa dito per dito.

Uso: python3 tools/blender/fpw.py ARMA[,ARMA...] [fotogramma,...] [--low] [--view side|front|top] [--out DIR]
  ARMA: pistol sfp rifle ion pdu shotgun rail knife crossbow grenade yoke  (oppure: all)
Scrive DIR/<arma>/<fotogramma>.png a schermo intero (RGBA); poi pack_weapons.py li ritaglia in hd/<arma>/.

Serve il modello delle braccia "FPS Arms" di GDQuest (CC BY-NC-SA 4.0, vedi CREDITS.txt):
  git clone https://github.com/gdquest-demos/godot-4-fps-arms /tmp/fpsarms
Le armi sono modellate qui sotto con forme semplici: sono originali del progetto.

Spazio: camera nell'origine, X destra, Y avanti, Z su, metri. Ogni arma ha un suo spazio locale:
origine = centro dell'impugnatura, +Y lungo la canna, +Z su.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector as V

GLB = os.environ.get('FPS_ARMS', '/tmp/fpsarms/assets/fps_arms.glb')
K = 0.80            # scala delle mani
HFOV = 74
REST_F = {'R': V((-1, 0, 0)), 'L': V((1, 0, 0))}
REST_P = V((0, 0, -1))      # verso del palmo
REST_H = V((0, -1, 0))      # lato dell'indice


def rad(d):
    return math.radians(d)


# ------------------------------------------------------------------ scena e materiali
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=GLB)
    bpy.data.objects.remove(bpy.data.objects['Icosphere'])


MATS = {}


def mat(name, col, metal=0.0, rough=0.5, emit=0.0, bump=0.0, bscale=300.0, coat=0.0):
    key = name
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = tuple(col) + (1,)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = tuple(col) + (1,)
        b.inputs['Emission Strength'].default_value = emit
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bscale
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.001
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
        # usura: rugosita' irregolare
        r = nt.nodes.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value = max(0.0, rough - 0.1)
        r.inputs['To Max'].default_value = min(1.0, rough + 0.12)
        nt.links.new(n.outputs[0], r.inputs['Value'])
        nt.links.new(r.outputs[0], b.inputs['Roughness'])
    MATS[key] = m
    return m


def M(n):
    """Tavolozza comune: poche tinte, cosi' tutte le armi sembrano dello stesso arsenale."""
    t = {
        'steel': ((0.42, 0.43, 0.46), 1.0, 0.24, 0, 0.1),
        'gun': ((0.075, 0.08, 0.092), 0.9, 0.34, 0, 0.12),
        'dark': ((0.03, 0.032, 0.037), 0.6, 0.45, 0, 0.15),
        'poly': ((0.035, 0.036, 0.04), 0.0, 0.58, 0, 0.5),
        'rubber': ((0.016, 0.016, 0.018), 0.0, 0.75, 0, 0.5),
        'teal': ((0.02, 0.17, 0.19), 0.55, 0.36, 0, 0.12),
        'sand': ((0.20, 0.17, 0.12), 0.1, 0.55, 0, 0.4),
        'carbon': ((0.028, 0.030, 0.036), 0.4, 0.28, 0, 0.3),
        'brass': ((0.62, 0.40, 0.12), 1.0, 0.25, 0, 0),
        'red': ((0.45, 0.02, 0.015), 0.0, 0.4, 0, 0),
        'orange': ((0.75, 0.22, 0.02), 0.1, 0.45, 0, 0),
        'white': ((0.85, 0.85, 0.8), 0.0, 0.4, 0.4, 0),
        'glow_c': ((0.03, 0.55, 0.85), 0, 0.4, 1.3, 0),
        'glow_c2': ((0.35, 0.95, 1.0), 0, 0.4, 12.0, 0),
        'glow_o': ((1.0, 0.24, 0.02), 0, 0.4, 1.2, 0),
        'glow_o2': ((1.0, 0.55, 0.15), 0, 0.4, 12.0, 0),
        'glow_r': ((1.0, 0.03, 0.02), 0, 0.4, 1.3, 0),
        'glow_g': ((0.10, 0.9, 0.18), 0, 0.4, 1.1, 0),
        'blade': ((0.62, 0.64, 0.68), 0.75, 0.27, 0, 0.05),
        'flash': ((1.0, 0.72, 0.35), 0, 1.0, 45.0, 0),
        'glass': ((0.05, 0.10, 0.16), 0.2, 0.08, 0, 0),
    }[n]
    return mat(n, t[0], t[1], t[2], t[3], t[4])


ROOT = None      # genitore dei pezzi in costruzione
TAG = {}         # gruppi mobili: nome -> lista di oggetti


def fin(o, name, m, bev, tag, smooth=True):
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(M(m) if isinstance(m, str) else m)
    if bev:
        md = o.modifiers.new('b', 'BEVEL')
        md.width = bev
        md.segments = 2
        md.limit_method = 'ANGLE'
        md.harden_normals = False
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
        try:
            with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o], selected_objects=[o]):
                bpy.ops.object.shade_auto_smooth(angle=rad(35))
        except Exception:
            pass
    o.parent = ROOT
    if tag:
        TAG.setdefault(tag, []).append(o)
    return o


def mesh_obj(verts, faces):
    me = bpy.data.meshes.new('m')
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new('m', me)
    bpy.context.scene.collection.objects.link(o)
    return o


def box(size, loc, m, bev=0.0012, rot=(0, 0, 0), tag=None):
    x, y, z = (s / 2 for s in size)
    vs = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    o = mesh_obj(vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o.location = loc
    o.rotation_euler = rot
    return fin(o, 'box', m, bev, tag)


def prof(pts, width, m, x=0.0, bev=0.0015, tag=None, taper=1.0):
    """Sagoma laterale (y, z) estrusa in larghezza: e' cosi' che un'arma prende la sua linea."""
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area < 0:
        pts = pts[::-1]
    n = len(pts)
    w = width / 2
    vs = [(x - w, y, z) for y, z in pts] + [(x + w * taper, y, z) for y, z in pts]
    fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    fs += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = mesh_obj(vs, fs)
    return fin(o, 'prof', m, bev, tag)


def cyl(r, y0, y1, m, x=0.0, z=0.0, r2=None, seg=40, bev=0.0008, tag=None, axis='Y'):
    r2 = r if r2 is None else r2
    vs = [(r * math.cos(2 * math.pi * i / seg), 0, r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    vs += [(r2 * math.cos(2 * math.pi * i / seg), y1 - y0, r2 * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    fs = [tuple(range(seg)), tuple(range(2 * seg - 1, seg - 1, -1))]
    fs += [(i, seg + i, seg + (i + 1) % seg, (i + 1) % seg) for i in range(seg)]
    o = mesh_obj(vs, fs)
    if axis == 'Y':
        o.location = (x, y0, z)
    elif axis == 'X':
        o.rotation_euler = (0, 0, -math.pi / 2)
        o.location = (y0, x, z)          # y0..y1 lungo X, x = quota Y
    else:
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (x, z, y0)          # y0..y1 lungo Z, z = quota Y
    return fin(o, 'cyl', m, bev, tag)


def tube(pts, r, m, tag=None, seg=12):
    """Filo o tubo che passa per una lista di punti."""
    cu = bpy.data.curves.new('c', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = seg // 4
    s = cu.splines.new('NURBS' if len(pts) > 2 else 'POLY')
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    if len(pts) > 2:
        s.use_endpoint_u = True
        s.order_u = 3
    o = bpy.data.objects.new('tube', cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(M(m))
    o.parent = ROOT
    if tag:
        TAG.setdefault(tag, []).append(o)
    return o


def ring(major, minor, loc, m, rot=(0, 0, 0), scale=(1, 1, 1), tag=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=14)
    o = bpy.context.object
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    return fin(o, 'ring', m, 0, tag)


def ball(r, loc, m, scale=(1, 1, 1), tag=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=40, ring_count=24)
    o = bpy.context.object
    o.location = loc
    o.scale = scale
    return fin(o, 'ball', m, 0, tag)


# ------------------------------------------------------------------ mani
def setup_arms():
    rig = bpy.data.objects['Rig']
    arms = bpy.data.objects['arms']
    if rig.animation_data:
        rig.animation_data_clear()
    rig.location = (0, 0, 0)
    rig.rotation_mode = 'QUATERNION'
    rig.rotation_quaternion = (1, 0, 0, 0)
    rig.scale = (1, 1, 1)
    me = arms.data
    # cuciture del modello: senza unirle la suddivisione apre dei buchi neri sul polso
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    inv = arms.matrix_world.inverted() @ rig.matrix_world
    bones = {b.name: b for b in rig.data.bones}
    wr = {s: inv @ bones[f'DEF-hand.{s}'].head_local for s in 'LR'}
    sleeve, edge = [], []
    for v in me.vertices:
        s = 'R' if v.co.x < 0 else 'L'
        d = abs(v.co.x) - abs(wr[s].x)          # < 0 = oltre il polso, verso il gomito
        sleeve.append(1.0 if d < -0.012 else 0.0)
        edge.append(1.0 if -0.045 < d < -0.012 else 0.0)
    for n, vals in (('sleeve', sleeve), ('edge', edge)):
        a = me.attributes.new(n, 'FLOAT', 'POINT')
        a.data.foreach_set('value', vals)
    m = bpy.data.materials.new('hands')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bs = N['Principled BSDF']
    ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    sep = N.new('ShaderNodeSeparateColor'); L.new(ca.outputs[0], sep.inputs[0])
    tc = N.new('ShaderNodeTexCoord')

    def mix(f, a, b, kind='RGBA'):
        n = N.new('ShaderNodeMix'); n.data_type = kind
        ia, ib, io = (6, 7, 2) if kind == 'RGBA' else (2, 3, 0)
        for i, v in ((0, f), (ia, a), (ib, b)):
            if hasattr(v, 'links'):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[io]

    def noise(scale, detail=4):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        L.new(tc.outputs['UV'] if False else tc.outputs['Object'], n.inputs['Vector'])
        return n.outputs[0]

    def attr(n):
        a = N.new('ShaderNodeAttribute'); a.attribute_name = n
        return a.outputs['Fac']

    skin_n = noise(60)
    skin = mix(skin_n, (0.44, 0.235, 0.15, 1), (0.66, 0.41, 0.29, 1))
    col = mix(sep.outputs['Green'], skin, (0.70, 0.47, 0.38, 1))              # unghie
    leather = mix(noise(35), (0.040, 0.041, 0.047, 1), (0.070, 0.071, 0.080, 1))
    col = mix(sep.outputs['Red'], col, leather)
    fabric = mix(noise(20), (0.020, 0.024, 0.034, 1), (0.045, 0.052, 0.070, 1))
    col = mix(attr('sleeve'), col, fabric)
    col = mix(attr('edge'), col, (0.055, 0.060, 0.075, 1))          # polsino
    L.new(col, bs.inputs['Base Color'])
    ro = mix(sep.outputs['Red'], 0.50, 0.66, 'FLOAT')
    ro = mix(attr('sleeve'), ro, 0.85, 'FLOAT')
    L.new(ro, bs.inputs['Roughness'])
    bs.inputs['Subsurface Weight'].default_value = 0.08
    bs.inputs['Subsurface Radius'].default_value = (0.01, 0.004, 0.002)
    # rilievo: grana della pelle, pieghe del tessuto
    h1 = noise(420, 3)
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 520; L.new(tc.outputs['Object'], vor.inputs['Vector'])
    h = mix(sep.outputs['Red'], h1, vor.outputs[0], 'FLOAT')
    b1 = N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value = 0.22; b1.inputs['Distance'].default_value = 0.0012
    L.new(h, b1.inputs['Height'])
    folds = N.new('ShaderNodeTexNoise'); folds.inputs['Scale'].default_value = 16; folds.inputs['Distortion'].default_value = 1.4
    L.new(tc.outputs['Object'], folds.inputs['Vector'])
    fm = N.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; L.new(folds.outputs[0], fm.inputs[0]); L.new(attr('sleeve'), fm.inputs[1])
    b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = 0.8; b2.inputs['Distance'].default_value = 0.012
    L.new(fm.outputs[0], b2.inputs['Height']); L.new(b1.outputs[0], b2.inputs['Normal'])
    L.new(b2.outputs[0], bs.inputs['Normal'])
    me.materials.clear(); me.materials.append(m)
    sm = arms.modifiers.new('sub', 'SUBSURF'); sm.levels = 2; sm.render_levels = 2
    for p in me.polygons:
        p.use_smooth = True
    for side in 'LR':
        vg = arms.vertex_groups.new(name='only_' + side)
        vg.add([v.index for v in me.vertices if (v.co.x > 0) == (side == 'L')], 1.0, 'REPLACE')
        mk = arms.modifiers.new('hide_' + side, 'MASK'); mk.vertex_group = 'only_' + side; mk.invert_vertex_group = True
        mk.show_render = False; mk.show_viewport = False
    return rig, arms


FINGERS = ('index', 'middle', 'ring', 'pinky')
CURL = {                                      # flessione (gradi) delle tre falangi
    'grip': {'index': (38, 62, 40), 'middle': (62, 84, 48), 'ring': (66, 84, 48), 'pinky': (68, 80, 46)},
    'trigger': {'index': (16, 44, 26), 'middle': (62, 86, 50), 'ring': (66, 86, 50), 'pinky': (68, 82, 48)},
    'ready': {'index': (6, 10, 8), 'middle': (62, 86, 50), 'ring': (66, 86, 50), 'pinky': (68, 82, 48)},
    'wrap': {'index': (44, 52, 30), 'middle': (50, 56, 32), 'ring': (54, 58, 32), 'pinky': (56, 56, 30)},
    'open': {'index': (14, 20, 12), 'middle': (20, 26, 16), 'ring': (26, 30, 18), 'pinky': (30, 32, 18)},
    'fist': {'index': (72, 92, 52), 'middle': (76, 92, 52), 'ring': (78, 92, 52), 'pinky': (80, 90, 50)},
    'pinch': {'index': (42, 50, 24), 'middle': (48, 54, 26), 'ring': (58, 66, 34), 'pinky': (62, 70, 36)},
    'ball': {'index': (34, 40, 28), 'middle': (36, 42, 30), 'ring': (40, 46, 32), 'pinky': (46, 50, 34)},
}
# direzioni delle tre falangi del pollice nella base della mano: (avanti, lato indice, palmo)
THUMB = {
    'button': ((0.30, 0.80, 0.52), (0.16, 0.80, 0.58), (0.05, 0.45, 0.90)),
    'grip': ((0.62, 0.30, 0.72), (0.80, -0.05, 0.60), (0.86, -0.18, 0.48)),
    'along': ((0.62, 0.46, 0.64), (0.90, 0.18, 0.40), (0.97, 0.05, 0.22)),
    'over': ((0.45, 0.30, 0.84), (0.60, -0.25, 0.76), (0.55, -0.50, 0.66)),
    'open': ((0.55, 0.62, 0.55), (0.70, 0.55, 0.45), (0.80, 0.48, 0.36)),
    'pinch': ((0.50, 0.25, 0.82), (0.72, 0.02, 0.70), (0.88, -0.02, 0.46)),
}


def minrot(a, b):
    return a.normalized().rotation_difference(b.normalized()).to_matrix().to_4x4()


def pose_hand(rig, side, spec, G):
    """spec: c = centro della presa, h = asse dell'oggetto verso l'indice, p = verso del palmo,
    r = raggio dell'oggetto, curl/thumb = nomi o valori, e = gomito (sempre nello spazio della camera),
    world = True se c/h/p sono nello spazio della camera e non dell'arma."""
    if spec.get('world'):
        A = Matrix.Identity(4)
    else:
        A = G
    R3 = A.to_3x3().normalized()
    c = A @ V(spec['c'])
    p = (R3 @ V(spec['p'])).normalized()
    h = (R3 @ V(spec['h'])).normalized()
    f = (p.cross(h) if side == 'R' else h.cross(p)).normalized()
    h = (f.cross(p) if side == 'R' else p.cross(f)).normalized()
    r = spec.get('r', 0.016)
    fwd = spec.get('fwd', 0.098)
    wrist = c - f * (fwd * K) - p * (0.017 * K + r)
    Bt = Matrix((f, h, p)).transposed().to_4x4()
    Br = Matrix((REST_F[side], REST_H, REST_P)).transposed().to_4x4()
    bones = rig.data.bones
    hb = bones[f'DEF-hand.{side}']
    D = Matrix.Translation(wrist) @ Matrix.Scale(K, 4) @ (Bt @ Br.inverted()) @ Matrix.Translation(-hb.head_local)
    out = {hb.name: D}
    flex_axis = REST_F[side].cross(REST_P)
    curl = spec.get('curl', 'grip')
    curl = dict(CURL[curl]) if isinstance(curl, str) else dict(curl)
    curl.update(spec.get('curl_fix', {}))
    spread = spec.get('spread', (2, 0, -2, -5))
    for i, fn in enumerate(FINGERS):
        pb = bones[f'DEF-palm.0{i + 1}.{side}']
        Dp = D
        if i >= 2:       # l'arco del palmo si chiude un po' verso il mignolo
            ax = flex_axis
            Dp = D @ Matrix.Translation(pb.head_local) @ Matrix.Rotation(rad((i - 1) * 5), 4, ax) @ Matrix.Translation(-pb.head_local)
        out[pb.name] = Dp
        cur = Dp
        for j in range(3):
            b = bones[f'DEF-f_{fn}.0{j + 1}.{side}']
            rot = Matrix.Rotation(rad(curl[fn][j]), 4, flex_axis)
            if j == 0:
                sg = 1 if side == 'R' else -1
                rot = Matrix.Rotation(rad(spread[i]) * sg, 4, REST_P) @ rot
            cur = cur @ Matrix.Translation(b.head_local) @ rot @ Matrix.Translation(-b.head_local)
            out[b.name] = cur
    th = spec.get('thumb', 'grip')
    th = THUMB[th] if isinstance(th, str) else th
    prev = D
    for j in range(3):
        b = bones[f'DEF-thumb.0{j + 1}.{side}']
        rest = (b.tail_local - b.head_local).normalized()
        tg = REST_F[side] * th[j][0] + REST_H * th[j][1] + REST_P * th[j][2]
        Rm = minrot(rest, tg)
        head_w = prev @ b.head_local
        lin = D.to_3x3().to_4x4() @ Rm
        cur = Matrix.Translation(head_w) @ lin @ Matrix.Translation(-b.head_local)
        out[b.name] = cur
        prev = cur
    # avambraccio: dal polso verso il gomito, senza torcere il polso
    e = V(spec.get('e', (0.25, -0.07, -0.335) if side == 'R' else (-0.25, -0.07, -0.335)))
    if spec.get('e_local'):
        e = A @ V(spec['e_local'])
    d = (wrist - e).normalized()
    Rh = D.to_3x3().to_4x4()
    fore = minrot(f, d) @ Rh
    w0 = hb.head_local
    Df = Matrix.Translation(wrist) @ fore @ Matrix.Translation(-w0)
    for n in (f'DEF-forearm.{side}', f'DEF-forearm.{side}.001'):
        if n in bones:
            out[n] = Df
    elbow_rest = bones[f'DEF-forearm.{side}'].head_local
    ew = Df @ elbow_rest
    back = V((0.1 if side == 'R' else -0.1, 0.9, 0.3)).normalized()
    Du = Matrix.Translation(ew) @ minrot(f, back) @ Rh @ Matrix.Translation(-elbow_rest)
    for n in (f'DEF-upper_arm.{side}', f'DEF-upper_arm.{side}.001', f'DEF-shoulder.{side}'):
        if n in bones:
            out[n] = Du
    inv = rig.matrix_world.inverted()

    def depth(b):
        return 0 if b.parent is None else 1 + depth(b.parent)

    for n in sorted(out, key=lambda q: depth(bones[q])):
        pb = rig.pose.bones[n]
        pb.matrix = inv @ out[n] @ rig.matrix_world @ bones[n].matrix_local
        bpy.context.view_layer.update()


# ------------------------------------------------------------------ modelli delle armi
def grip_shape(m='poly', w=0.029, tilt=0.30, top=0.030, bot=-0.066):
    prof([(-0.022, top), (0.020, top), (0.016, 0.006), (0.010, -0.03), (0.004, bot), (-0.034, bot + 0.004),
          (-0.036, bot + 0.016), (-0.029, -0.02), (-0.027, 0.008)], w, m, bev=0.006)


def trigger(y=0.030, z=0.024):
    ring(0.017, 0.0026, (0, y + 0.006, z), 'gun', rot=(0, math.pi / 2, 0), scale=(0.85, 1.2, 1))
    prof([(y - 0.002, z + 0.014), (y + 0.004, z + 0.014), (y + 0.006, z), (y + 0.001, z - 0.011), (y - 0.002, z - 0.010), (y + 0.001, z)],
         0.006, 'steel', bev=0.001, tag='trig')


def sights(y0, y1, z, wd=0.018):
    box((wd, 0.007, 0.006), (0, y0, z), 'gun', 0.0008, tag='slide')
    box((0.0045, 0.0078, 0.0045), (0, y0, z + 0.0018), 'rubber', 0, tag='slide')
    for s in (-1, 1):
        cyl(0.0011, y0 - 0.0045, y0 - 0.0030, 'white', x=s * 0.0052, z=z + 0.0005, seg=10, bev=0, tag='slide')
    prof([(y1 - 0.006, z - 0.002), (y1 + 0.005, z - 0.002), (y1 + 0.003, z + 0.004), (y1 - 0.001, z + 0.004)], 0.0038, 'gun', bev=0.0005, tag='slide')
    cyl(0.0011, y1 - 0.0050, y1 - 0.0030, 'white', z=z + 0.0018, seg=10, bev=0, tag='slide')


def magazine(w, l, h, m='gun', loc=(0, -0.008, -0.05), tilt=0.16, base='poly'):
    box((w, l, h), (loc[0], loc[1], loc[2]), m, 0.0015, rot=(tilt, 0, 0), tag='mag')
    bz = V((0, math.sin(tilt) * h / 2, -math.cos(tilt) * h / 2)) + V(loc)
    box((w + 0.006, l + 0.007, 0.010), bz, base, 0.002, rot=(tilt, 0, 0), tag='mag')


def model_pistol():
    z = 0.044
    prof([(-0.038, z), (0.128, z), (0.128, z + 0.020), (0.122, z + 0.026), (-0.030, z + 0.026), (-0.040, z + 0.018)], 0.0245, 'gun', bev=0.0028, tag='slide')
    for k in range(8):
        box((0.0256, 0.0012, 0.018), (0, -0.030 + k * 0.0034, z + 0.012), 'dark', 0, rot=(-0.15, 0, 0), tag='slide')
    box((0.0035, 0.030, 0.010), (0.0115, 0.055, z + 0.019), 'steel', 0.0008, tag='slide')
    prof([(-0.030, 0.026), (0.112, 0.036), (0.120, z), (-0.036, z), (-0.044, 0.036)], 0.0215, 'dark', bev=0.002)
    box((0.007, 0.010, 0.015), (0, -0.046, z + 0.008), 'steel', 0.002, rot=(-0.5, 0, 0), tag='slide')
    grip_shape()
    for s in (-1, 1):
        for k in range(6):
            box((0.001, 0.026, 0.0016), (s * 0.0150, -0.008 - k * 0.0016, 0.014 - k * 0.0105), 'dark', 0, rot=(0.12, 0, 0))
    trigger()
    sights(-0.028, 0.114, z + 0.029)
    magazine(0.019, 0.028, 0.092, loc=(0, -0.012, -0.020))
    cyl(0.0056, 0.120, 0.142, 'steel', z=z + 0.013)
    cyl(0.0150, 0.138, 0.300, 'dark', z=z + 0.013, seg=56, bev=0.0025)
    for k in range(4):
        cyl(0.0154, 0.146 + k * 0.0065, 0.149 + k * 0.0065, 'gun', z=z + 0.013, seg=56)
    cyl(0.0045, 0.296, 0.3015, 'rubber', z=z + 0.013, seg=24)
    return {'muzzle': (0, 0.312, z + 0.013), 'mag_axis': (0, 0.16, -1), 'slide': 0.024}


def model_sfp():
    z = 0.046
    prof([(-0.046, z), (0.168, z), (0.176, z + 0.012), (0.166, z + 0.034), (0.020, z + 0.036), (-0.040, z + 0.030)], 0.034, 'teal', bev=0.004, tag='slide')
    prof([(0.030, z + 0.028), (0.160, z + 0.028), (0.156, z + 0.040), (0.036, z + 0.042)], 0.016, 'gun', bev=0.002, tag='slide')
    for k in range(5):
        box((0.0352, 0.005, 0.018), (0, 0.075 + k * 0.017, z + 0.018), 'dark', 0.001, rot=(-0.35, 0, 0), tag='slide')
    for s in (-1, 1):
        box((0.0012, 0.075, 0.0035), (s * 0.0174, 0.015, z + 0.010), 'glow_r', 0, tag='slide')
        box((0.0025, 0.016, 0.020), (s * 0.017, -0.030, z + 0.016), 'dark', 0.001, tag='slide')
    prof([(-0.036, 0.026), (0.150, 0.034), (0.160, z + 0.002), (-0.044, z + 0.002)], 0.027, 'gun', bev=0.0025)
    grip_shape('rubber', 0.031)
    trigger()
    prof([(-0.044, z + 0.028), (-0.022, z + 0.030), (-0.026, z + 0.042), (-0.042, z + 0.042)], 0.020, 'gun', bev=0.001, tag='slide')
    sights(-0.034, 0.150, z + 0.044)
    magazine(0.022, 0.030, 0.092, loc=(0, -0.012, -0.022), base='teal')
    cyl(0.0085, 0.160, 0.186, 'steel', z=z + 0.016)
    cyl(0.0050, 0.183, 0.1875, 'rubber', z=z + 0.016, seg=24)
    return {'muzzle': (0, 0.196, z + 0.016), 'mag_axis': (0, 0.16, -1), 'slide': 0.026}


def rail_top(y0, y1, z, w=0.018):
    box((w, y1 - y0, 0.005), (0, (y0 + y1) / 2, z), 'gun', 0.0008)
    n = int((y1 - y0) / 0.010)
    for k in range(n):
        box((w + 0.003, 0.0052, 0.004), (0, y0 + 0.005 + k * 0.010, z + 0.004), 'gun', 0.0006)


def red_dot(y, z, k=0.72):
    S = lambda t: tuple(v * k for v in t)
    box(S((0.030, 0.040, 0.008)), (0, y, z), 'gun', 0.002)
    for s in (-1, 1):
        box(S((0.004, 0.030, 0.030)), (s * 0.0165 * k, y, z + 0.018 * k), 'gun', 0.0012)
    box(S((0.037, 0.030, 0.004)), (0, y, z + 0.034 * k), 'gun', 0.0012)
    box(S((0.029, 0.0012, 0.027)), (0, y + 0.008, z + 0.018 * k), 'glass', 0)
    ball(0.0012, (0, y + 0.006, z + 0.018 * k), 'glow_r')


def model_rifle():
    z = 0.050
    prof([(-0.150, z - 0.012), (-0.060, z - 0.018), (0.110, z - 0.022), (0.128, z + 0.002), (0.128, z + 0.028), (-0.120, z + 0.030), (-0.155, z + 0.018)], 0.040, 'gun', bev=0.004)
    prof([(-0.02, z + 0.004), (0.10, z - 0.002), (0.112, z + 0.022), (-0.10, z + 0.024)], 0.0445, 'teal', bev=0.003)
    prof([(0.120, z - 0.016), (0.300, z - 0.008), (0.306, z + 0.024), (0.122, z + 0.027)], 0.038, 'poly', bev=0.005)
    for s in (-1, 1):
        for k in range(5):
            box((0.002, 0.018, 0.007), (s * 0.0188, 0.150 + k * 0.030, z + 0.010), 'dark', 0.002)
    rail_top(-0.10, 0.295, z + 0.031)
    red_dot(0.045, z + 0.040)
    cyl(0.0085, 0.300, 0.400, 'steel', z=z + 0.010)
    cyl(0.0125, 0.385, 0.430, 'dark', z=z + 0.010, bev=0.002)
    for k in range(3):
        box((0.027, 0.004, 0.006), (0, 0.396 + k * 0.010, z + 0.010), 'rubber', 0)
    cyl(0.0050, 0.4275, 0.4310, 'rubber', z=z + 0.010, seg=20)
    box((0.004, 0.034, 0.012), (0.0215, 0.040, z + 0.015), 'steel', 0.001, tag='slide')
    box((0.012, 0.010, 0.008), (0.027, 0.066, z + 0.016), 'dark', 0.002, tag='slide')
    prof([(-0.150, z + 0.020), (-0.26, z + 0.012), (-0.27, z - 0.075), (-0.235, z - 0.080), (-0.17, z - 0.020), (-0.13, z - 0.016)], 0.030, 'poly', bev=0.005)
    grip_shape('rubber', 0.030)
    trigger()
    prof([(0.062, z - 0.020), (0.104, z - 0.020), (0.116, -0.055), (0.122, -0.088), (0.080, -0.094), (0.072, -0.060)], 0.024, 'dark', bev=0.003, tag='mag')
    prof([(0.079, -0.088), (0.124, -0.082), (0.126, -0.096), (0.079, -0.102)], 0.029, 'teal', bev=0.002, tag='mag')
    return {'muzzle': (0, 0.448, z + 0.010), 'mag_axis': (0, 0.12, -1), 'slide': 0.030, 'mag_c': (0, 0.094, -0.062),
            'fore': (0, 0.205, z + 0.004), 'fore_r': 0.024}


def model_ion():
    z = 0.052
    prof([(-0.130, z - 0.012), (0.030, z - 0.026), (0.150, z - 0.024), (0.176, z), (0.168, z + 0.036), (0.02, z + 0.044), (-0.125, z + 0.034)], 0.058, 'gun', bev=0.007)
    prof([(-0.06, z - 0.006), (0.13, z - 0.012), (0.142, z + 0.022), (-0.05, z + 0.030)], 0.063, 'teal', bev=0.004)
    prof([(-0.10, z + 0.034), (0.10, z + 0.040), (0.09, z + 0.056), (-0.07, z + 0.054)], 0.024, 'dark', bev=0.004)
    box((0.016, 0.050, 0.002), (0, 0.01, z + 0.0565), 'glow_c', 0.0004, tag='glow')
    for s in (-1, 1):
        cyl(0.0085, 0.150, 0.345, 'steel', x=s * 0.019, z=z + 0.008)
        for k in range(7):
            ring(0.0135, 0.0034, (s * 0.019, 0.185 + k * 0.021, z + 0.008), 'glow_c', rot=(math.pi / 2, 0, 0), tag='glow')
        cyl(0.0145, 0.335, 0.365, 'gun', x=s * 0.019, z=z + 0.008, bev=0.002)
        cyl(0.0060, 0.3635, 0.3662, 'glow_c', x=s * 0.019, z=z + 0.008, seg=20, tag='glow')
    box((0.052, 0.012, 0.012), (0, 0.336, z + 0.008), 'gun', 0.002)
    box((0.052, 0.014, 0.014), (0, 0.176, z + 0.008), 'gun', 0.002)
    prof([(0.150, z - 0.016), (0.300, z - 0.012), (0.300, z - 0.030), (0.160, z - 0.036)], 0.036, 'poly', bev=0.005)
    grip_shape('rubber', 0.031)
    trigger()
    cyl(0.017, 0.050, 0.116, 'gun', z=z - 0.036, tag='mag', bev=0.003)
    cyl(0.0175, 0.066, 0.100, 'glow_c', z=z - 0.036, tag='mag')
    cyl(0.0185, 0.044, 0.054, 'teal', z=z - 0.036, tag='mag', bev=0.002)
    return {'muzzle': (0, 0.380, z + 0.008), 'mag_axis': (0, -0.2, -1), 'slide': 0.0, 'mag_c': (0, 0.082, z - 0.044),
            'fore': (0, 0.225, z - 0.020), 'fore_r': 0.024, 'flash': 'glow_c2'}


def model_pdu():
    z = 0.066
    cyl(0.033, -0.150, 0.250, 'gun', z=z, seg=64, bev=0.004)
    cyl(0.036, -0.170, -0.135, 'dark', z=z, seg=64, bev=0.004)
    cyl(0.038, 0.235, 0.290, 'dark', z=z, seg=64, bev=0.006)
    cyl(0.029, 0.2885, 0.2915, 'rubber', z=z, seg=48)
    cyl(0.023, 0.2905, 0.2925, 'glow_o', z=z, seg=48, tag='glow')
    for y in (-0.06, 0.02, 0.10, 0.18):
        cyl(0.0350, y, y + 0.012, 'teal', z=z, seg=64, bev=0.001)
        cyl(0.0344, y + 0.016, y + 0.020, 'glow_o', z=z, seg=64, bev=0, tag='glow')
    prof([(-0.10, z + 0.030), (0.10, z + 0.030), (0.08, z + 0.044), (-0.06, z + 0.044)], 0.020, 'dark', bev=0.004)
    red_dot(0.04, z + 0.046)
    prof([(-0.05, 0.020), (0.120, 0.020), (0.130, z - 0.030), (-0.07, z - 0.030)], 0.034, 'poly', bev=0.004)
    grip_shape('rubber', 0.031)
    trigger()
    prof([(0.150, z - 0.038), (0.230, z - 0.038), (0.225, z - 0.062), (0.158, z - 0.062)], 0.034, 'poly', bev=0.006)
    cyl(0.021, 0.052, 0.112, 'gun', z=0.006, tag='mag', bev=0.003)
    cyl(0.0216, 0.066, 0.098, 'glow_o', z=0.006, tag='mag')
    return {'muzzle': (0, 0.310, z), 'mag_axis': (0, -0.1, -1), 'slide': 0.0, 'mag_c': (0, 0.082, 0.0),
            'fore': (0, 0.190, z - 0.050), 'fore_r': 0.024, 'flash': 'glow_o2'}


def model_shotgun():
    z = 0.050
    prof([(-0.130, z - 0.016), (0.100, z - 0.022), (0.112, z), (0.108, z + 0.026), (-0.110, z + 0.028), (-0.140, z + 0.012)], 0.040, 'gun', bev=0.005)
    cyl(0.0125, 0.100, 0.440, 'gun', z=z + 0.014, seg=48)
    cyl(0.0085, 0.438, 0.4415, 'rubber', z=z + 0.014, seg=24)
    cyl(0.0115, 0.100, 0.400, 'dark', z=z - 0.012, seg=40)
    cyl(0.0135, 0.395, 0.412, 'steel', z=z - 0.012, seg=40, bev=0.002)
    box((0.028, 0.010, 0.040), (0, 0.385, z + 0.001), 'gun', 0.002)
    prof([(0.170, z - 0.034), (0.292, z - 0.032), (0.300, z - 0.012), (0.292, z + 0.004), (0.170, z + 0.004), (0.162, z - 0.014)], 0.040, 'poly', bev=0.007, tag='pump')
    for k in range(7):
        box((0.0412, 0.004, 0.026), (0, 0.182 + k * 0.016, z - 0.016), 'rubber', 0.001, tag='pump')
    box((0.003, 0.052, 0.015), (0.0202, 0.020, z + 0.010), 'steel', 0.001, tag='slide')
    prof([(-0.130, z + 0.010), (-0.27, z - 0.012), (-0.28, z - 0.090), (-0.245, z - 0.092), (-0.17, z - 0.040), (-0.12, z - 0.020)], 0.032, 'poly', bev=0.006)
    grip_shape('rubber', 0.031)
    trigger()
    cyl(0.0024, 0.425, 0.432, 'brass', z=z + 0.030, seg=16)
    for k in range(12):
        box((0.008, 0.012, 0.002), (0, 0.13 + k * 0.024, z + 0.0275), 'gun', 0.0004)
    for k in range(4):      # cartucce di riserva sul lato
        cyl(0.0068, z - 0.020, z + 0.012, 'red', x=-0.0262, z=0.012 + k * 0.018, seg=24, axis='Z')
        cyl(0.0071, z + 0.008, z + 0.016, 'brass', x=-0.0262, z=0.012 + k * 0.018, seg=24, axis='Z')
    cyl(0.0088, 0, 0.044, 'red', tag='shell')
    cyl(0.0092, -0.010, 0.003, 'brass', tag='shell')
    return {'muzzle': (0, 0.458, z + 0.014), 'mag_axis': (0, 0, -1), 'slide': 0.0, 'mag_c': (0, 0.045, z - 0.030),
            'fore': (0, 0.232, z - 0.012), 'fore_r': 0.024, 'flash_k': 1.6}


def model_rail():
    z = 0.054
    prof([(-0.140, z - 0.014), (0.080, z - 0.028), (0.150, z - 0.020), (0.150, z + 0.030), (-0.130, z + 0.036)], 0.050, 'gun', bev=0.006)
    prof([(-0.09, z - 0.004), (0.12, z - 0.014), (0.13, z + 0.016), (-0.08, z + 0.024)], 0.055, 'sand', bev=0.004)
    for s in (-1, 1):
        prof([(0.140, z - 0.012), (0.470, z - 0.006), (0.480, z + 0.008), (0.470, z + 0.022), (0.140, z + 0.026)], 0.0095, 'steel', x=s * 0.0150, bev=0.0018)
        for k in range(6):
            box((0.004, 0.014, 0.046), (s * 0.0215, 0.175 + k * 0.050, z + 0.006), 'gun', 0.001)
    box((0.014, 0.315, 0.008), (0, 0.310, z + 0.006), 'glow_c', 0.001, tag='glow')
    for k in range(6):
        box((0.040, 0.014, 0.006), (0, 0.175 + k * 0.050, z + 0.027), 'gun', 0.001)
    cyl(0.0175, -0.030, 0.090, 'gun', z=z + 0.062, seg=40, bev=0.003)
    cyl(0.0205, 0.082, 0.112, 'dark', z=z + 0.062, seg=40, bev=0.003)
    cyl(0.0165, -0.0325, -0.0295, 'glass', z=z + 0.062, seg=40)
    for y in (0.0, 0.066):
        box((0.018, 0.012, 0.024), (0, y, z + 0.044), 'gun', 0.002)
    prof([(-0.130, z + 0.024), (-0.27, z + 0.018), (-0.28, z - 0.070), (-0.245, z - 0.074), (-0.17, z - 0.016)], 0.034, 'poly', bev=0.006)
    grip_shape('rubber', 0.031)
    trigger()
    prof([(0.160, z - 0.014), (0.270, z - 0.012), (0.262, z - 0.040), (0.172, z - 0.042)], 0.036, 'poly', bev=0.006)
    box((0.030, 0.050, 0.060), (0, 0.092, z - 0.044), 'gun', 0.003, tag='mag')
    box((0.032, 0.030, 0.026), (0, 0.092, z - 0.050), 'glow_c', 0.001, tag='mag')
    return {'muzzle': (0, 0.495, z + 0.006), 'mag_axis': (0, 0, -1), 'slide': 0.0, 'mag_c': (0, 0.092, z - 0.052),
            'fore': (0, 0.215, z - 0.026), 'fore_r': 0.024, 'flash': 'glow_c2'}


def model_rotary():
    """cannone rotante di Goldfire: sei canne, corpo nero e finiture d'ottone"""
    z = 0.050
    for k in range(6):
        a = k * math.pi / 3
        cyl(0.0088, 0.150, 0.455, 'steel', x=math.cos(a) * 0.0225, z=z + math.sin(a) * 0.0225, seg=24, bev=0.001, tag='barrels')
        cyl(0.0052, 0.4552, 0.4562, 'rubber', x=math.cos(a) * 0.0225, z=z + math.sin(a) * 0.0225, seg=16, bev=0, tag='barrels')
        cyl(0.0040, 0.165, 0.440, 'brass', x=math.cos(a + .5236) * 0.0300, z=z + math.sin(a + .5236) * 0.0300, seg=12, bev=0, tag='barrels')
    for y, r in ((0.245, 0.0345), (0.345, 0.0345), (0.430, 0.0350)):
        cyl(r, y, y + 0.014, 'gun', z=z, seg=48, bev=0.002, tag='barrels')
    cyl(0.043, 0.050, 0.160, 'gun', z=z, seg=64, bev=0.006)
    for y in (0.056, 0.146): cyl(0.0448, y, y + 0.009, 'brass', z=z, seg=64, bev=0.002)
    prof([(-0.170, z - 0.028), (0.060, z - 0.034), (0.060, z + 0.036), (-0.150, z + 0.034), (-0.176, z + 0.010)], 0.066, 'gun', bev=0.009)
    prof([(-0.135, z - 0.014), (0.045, z - 0.016), (0.045, z + 0.016), (-0.125, z + 0.018)], 0.072, 'dark', bev=0.004)
    for s in (-1, 1): prof([(-0.120, z - 0.003), (0.035, z - 0.004), (0.035, z + 0.004), (-0.115, z + 0.005)], 0.004, 'brass', x=s * 0.036, bev=0.001)
    prof([(-0.075, z + 0.034), (-0.060, z + 0.062), (0.050, z + 0.062), (0.066, z + 0.034), (0.052, z + 0.034), (0.040, z + 0.050), (-0.050, z + 0.050), (-0.062, z + 0.034)], 0.016, 'poly', bev=0.004)
    box((0.012, 0.030, 0.003), (0.016, -0.085, z + 0.0355), 'glow_o', 0.0006, tag='glow')
    grip_shape('rubber', 0.032)
    trigger()
    # tamburo del nastro
    cyl(0.036, 0.055, 0.110, 'gun', z=z - 0.066, seg=48, tag='mag', bev=0.005)
    cyl(0.0372, 0.070, 0.080, 'brass', z=z - 0.066, seg=48, tag='mag', bev=0.001)
    cyl(0.0372, 0.090, 0.095, 'glow_o', z=z - 0.066, seg=48, tag='mag', bev=0)
    prof([(0.115, z - 0.036), (0.215, z - 0.046), (0.210, z - 0.066), (0.122, z - 0.062)], 0.030, 'poly', bev=0.006)
    return {'muzzle': (0, 0.480, z), 'mag_axis': (0, -0.1, -1), 'slide': 0.0, 'mag_c': (0, 0.082, z - 0.076), 'fore': (0, 0.165, z - 0.054), 'fore_r': 0.024, 'flash_k': 1.5, 'spin_z': z}


def model_knife():
    # locale: +Z lungo la lama (impugnatura a martello), +Y verso il filo
    prof([(-0.014, -0.062), (0.012, -0.066), (0.016, -0.040), (0.012, -0.010), (0.015, 0.018), (0.013, 0.052), (-0.013, 0.052), (-0.016, 0.0)], 0.024, 'rubber', bev=0.007)
    for k in range(6):
        box((0.0255, 0.031, 0.004), (0, 0, -0.044 + k * 0.017), 'poly', 0.0015)
    prof([(-0.014, -0.074), (0.012, -0.078), (0.013, -0.062), (-0.015, -0.060)], 0.022, 'steel', bev=0.003)
    prof([(-0.022, 0.050), (0.030, 0.052), (0.028, 0.060), (-0.020, 0.060)], 0.026, 'gun', bev=0.002)
    # lama: dorso scuro, filo lucido
    n = 26
    vs, fs = [], []
    for i in range(n + 1):
        t = i / n
        zz = 0.060 + t * 0.175
        back = -0.013 + max(0, (t - 0.62) / 0.38) ** 1.3 * 0.022
        edge = 0.017 - max(0, (t - 0.72) / 0.28) ** 2.0 * 0.008
        mid = back + (edge - back) * 0.45
        th = 0.0026 * (1 - 0.75 * max(0, (t - 0.7) / 0.3))
        vs += [(-th, back, zz), (th, back, zz), (th, mid, zz), (0.0002, edge, zz), (-0.0002, edge, zz), (-th, mid, zz)]
    for i in range(n):
        a, b = i * 6, (i + 1) * 6
        for j in range(6):
            fs.append((a + j, a + (j + 1) % 6, b + (j + 1) % 6, b + j))
    fs += [(0, 1, 2, 3, 4, 5)[::-1], tuple(n * 6 + j for j in range(6))]
    o = mesh_obj(vs, fs)
    fin(o, 'blade', 'blade', 0, None)
    o.data.materials.append(M('dark'))
    for i, poly in enumerate(o.data.polygons):
        if i < n * 6 and i % 6 in (0,):
            poly.material_index = 1
    for k in range(7):
        box((0.0062, 0.0035, 0.0055), (0, -0.0125, 0.074 + k * 0.009), 'dark', 0.0005, rot=(0.5, 0, 0))
    return {'muzzle': None}


def model_crossbow():
    z = 0.050
    prof([(-0.120, z - 0.010), (0.060, z - 0.020), (0.260, z - 0.014), (0.275, z + 0.004), (0.250, z + 0.012), (-0.110, z + 0.016)], 0.032, 'carbon', bev=0.005)
    box((0.010, 0.330, 0.006), (0, 0.090, z + 0.016), 'gun', 0.001)
    box((0.0052, 0.330, 0.004), (0, 0.090, z + 0.0185), 'rubber', 0)
    for s in (-1, 1):
        box((0.0014, 0.150, 0.0030), (s * 0.0164, 0.130, z), 'glow_c', 0, tag='glow')
    prof([(0.235, z - 0.018), (0.300, z - 0.014), (0.300, z + 0.012), (0.235, z + 0.016)], 0.046, 'gun', bev=0.005)
    for s in (-1, 1):       # flettenti composti in carbonio, con pulegge
        a = V((s * 0.020, 0.272, z)); b = V((s * 0.100, 0.262, z)); c = V((s * 0.165, 0.205, z))
        for dz in (-0.007, 0.007):
            tube([a + V((0, 0, dz)), V((s * 0.060, 0.280, z + dz)), b + V((0, 0, dz)), c + V((0, 0, dz * 0.6))], 0.0050, 'carbon')
        cyl(0.017, z - 0.004, z + 0.004, 'gun', x=c.x, z=c.y, axis='Z', seg=40, bev=0.001)
        cyl(0.0185, z - 0.0014, z + 0.0014, 'glow_c', x=c.x, z=c.y, axis='Z', seg=40, bev=0, tag='glow')
        tube([(s * 0.181, 0.198, z + 0.010), (0, 0.030, z + 0.022)], 0.0013, 'glow_c', tag='cocked')
        tube([(s * 0.181, 0.198, z + 0.010), (0, 0.186, z + 0.022)], 0.0013, 'glow_c', tag='slack')
        tube([(s * 0.150, 0.215, z - 0.006), (s * 0.018, 0.225, z - 0.006)], 0.0010, 'steel')
    box((0.018, 0.022, 0.020), (0, 0.020, z + 0.024), 'gun', 0.002)
    cyl(0.0034, 0.030, 0.262, 'gun', z=z + 0.0245, seg=16, tag='bolt')
    cyl(0.0052, 0.262, 0.292, 'steel', z=z + 0.0245, r2=0.0004, seg=16, tag='bolt', bev=0)
    for a in (0, 120, 240):
        q = rad(a + 90)
        box((0.0008, 0.034, 0.011), (math.cos(q) * 0.007, 0.052, z + 0.0245 + math.sin(q) * 0.007), 'glow_c', 0, rot=(0, -q + math.pi / 2, 0), tag='bolt')
    red_dot(-0.045, z + 0.022)
    prof([(-0.115, z + 0.012), (-0.25, z + 0.006), (-0.26, z - 0.070), (-0.225, z - 0.074), (-0.15, z - 0.012)], 0.026, 'carbon', bev=0.005)
    grip_shape('rubber', 0.030)
    trigger()
    return {'muzzle': (0, 0.31, z + 0.024), 'mag_axis': (0, 0, -1), 'slide': 0.0, 'mag_c': (0, 0.10, z + 0.03),
            'fore': (0, 0.150, z - 0.008), 'fore_r': 0.020}


def model_grenade():
    ball(0.030, (0, 0, 0), 'gun', scale=(1, 1, 1.12))
    for k in range(3):
        ring(0.0296 - abs(k - 1) * 0.0022, 0.0022, (0, 0, (k - 1) * 0.013), 'dark')
    ring(0.0302, 0.0016, (0, 0, 0.0065), 'glow_c', tag='glow')
    cyl(0.013, 0.030, 0.046, 'steel', axis='Z', bev=0.002)
    cyl(0.009, 0.044, 0.056, 'gun', axis='Z', bev=0.002)
    prof([(0.004, 0.058), (0.020, 0.054), (0.034, 0.030), (0.037, -0.004), (0.033, -0.006), (0.029, 0.026), (0.016, 0.046), (0.004, 0.050)], 0.012, 'teal', bev=0.0015, tag='lever')
    ring(0.012, 0.0014, (-0.020, 0.0, 0.052), 'steel', rot=(math.pi / 2, 0, 0), tag='pin')
    cyl(0.0014, -0.010, 0.012, 'steel', axis='X', x=0.0, z=0.052, seg=10, bev=0, tag='pin')
    return {'muzzle': None}


def model_yoke():
    # cloche da astronave: piantone, corona aperta in alto, due impugnature con grilletto
    cyl(0.030, -0.03, 0.16, 'gun', z=-0.02, seg=48, bev=0.004)
    prof([(-0.034, -0.055), (0.010, -0.055), (0.014, 0.045), (-0.028, 0.055)], 0.100, 'gun', bev=0.010)
    prof([(-0.040, -0.030), (-0.030, -0.030), (-0.026, 0.032), (-0.036, 0.034)], 0.062, 'dark', bev=0.004)
    box((0.044, 0.002, 0.022), (0, -0.0385, 0.010), 'glow_c', 0.0004, rot=(-0.06, 0, 0))
    for k, c in enumerate(('glow_r', 'glow_o', 'glow_g')):
        cyl(0.0040, -0.0425, -0.0375, c, x=-0.016 + k * 0.016, z=-0.020, seg=20)
    for s in (-1, 1):
        tube([(s * 0.040, -0.010, -0.020), (s * 0.090, -0.012, -0.034), (s * 0.128, -0.016, -0.050), (s * 0.140, -0.018, -0.030)], 0.0125, 'gun')
        tube([(s * 0.040, -0.008, 0.030), (s * 0.085, -0.012, 0.052), (s * 0.120, -0.016, 0.058), (s * 0.138, -0.018, 0.045)], 0.0110, 'gun')
        cyl(0.0170, -0.052, 0.058, 'rubber', axis='Z', x=s * 0.140, z=-0.018, bev=0.005)
        for k in range(6):
            cyl(0.0176, -0.040 + k * 0.014, -0.035 + k * 0.014, 'poly', axis='Z', x=s * 0.140, z=-0.018, bev=0.001)
        cyl(0.0190, 0.054, 0.074, 'gun', axis='Z', x=s * 0.140, z=-0.018, bev=0.004)
        cyl(0.0070, 0.072, 0.080, 'glow_r' if s > 0 else 'glow_o', axis='Z', x=s * 0.140, z=-0.022, bev=0.001)
    return {'muzzle': None}


THUMB_REST = ((0.30, 0.94, 0.10), (0.78, 0.62, -0.05), (0.96, 0.22, -0.15))
THUMB_PRESS = ((0.32, 0.92, 0.10), (0.90, 0.42, -0.08), (0.93, -0.32, -0.15))

MODELS = {k[6:]: v for k, v in globals().items() if k.startswith('model_')}

# ------------------------------------------------------------------ prese e fotogrammi
# mano destra sull'impugnatura (spazio dell'arma)
R_GRIP = {'e': (0.33, 0.0, -0.34), 'c': (0.000, -0.010, -0.012), 'h': (0, 0.28, 1), 'p': (-0.93, 0.36, 0.0), 'r': 0.0145, 'curl': 'trigger', 'thumb': 'along'}
# sinistra che avvolge la destra (pistole)
L_CUP = {'c': (-0.004, 0.020, -0.022), 'h': (-0.25, 0.42, 0.88), 'p': (0.90, -0.10, 0.32), 'r': 0.030, 'curl': 'wrap', 'thumb': 'along',
         'e': (-0.30, 0.03, -0.30)}


def l_fore(info):
    c = info['fore']
    return {'c': c, 'h': (-0.42, 0.90, 0.0), 'p': (0.18, 0.0, 1.0), 'r': info['fore_r'], 'curl': 'wrap', 'thumb': 'open', 'e': (-0.30, 0.02, -0.34)}


def l_mag(info, drop):
    ax = V(info['mag_axis']).normalized()
    c = V(info.get('mag_c', (0, -0.004, -0.066))) + ax * drop
    return {'c': tuple(c), 'h': tuple(-ax), 'p': (0.98, 0.18, 0.0), 'r': 0.013, 'curl': 'pinch', 'thumb': 'pinch', 'e': (-0.24, 0.05, -0.42)}


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def gun_frames(kind):
    """Fotogrammi comuni alle armi con caricatore. gun = (x, y, z, imbardata, beccheggio, rollio)."""
    if kind == 'pistol':
        base = (0.036, 0.372, -0.134, 4.2, 3.6, -5.0)
        tilt = (0.045, 0.345, -0.062, 10.0, 24.0, 42.0)
    else:
        base = (0.034, 0.350, -0.158, 3.6, 2.2, -2.0)
        tilt = (0.050, 0.375, -0.085, 9.0, 18.0, 42.0)
    half = lerp(base, tilt, 0.5)
    kick = lambda dy, p, dz=0.0: (base[0], base[1] + dy, base[2] + dz, base[3], base[4] + p, base[5])
    a = 1.0 if kind == 'pistol' else 0.55
    F = {
        'idle': dict(gun=base),
        'idle2': dict(gun=lerp(base, (base[0], base[1], base[2] - 0.004, base[3] - 0.6, base[4] + 0.8, 1.5), 1), regrip=True),
        'fire1': dict(gun=kick(-0.010 * a, 3.5 * a, 0.002), slide=0.9, flash=0.8, squeeze=True),
        'fire2': dict(gun=kick(-0.018 * a, 5.5 * a, 0.005), slide=1.0, squeeze=True),
        'fire3': dict(gun=kick(-0.008 * a, 2.2 * a, 0.002), slide=0.3),
        'rl_half': dict(gun=half, left='leave'),
        'rl_tilt': dict(gun=tilt, left='mag', drop=0.0),
        'rl_out1': dict(gun=tilt, left='mag', drop=0.045),
        'rl_out2': dict(gun=tilt, left='mag', drop=0.115),
        'rl_empty': dict(gun=tilt, left='away', mag=False),
        'rl_in1': dict(gun=tilt, left='mag', drop=0.095),
        'rl_in2': dict(gun=tilt, left='mag', drop=0.040),
        'rl_in3': dict(gun=(tilt[0], tilt[1], tilt[2] + 0.006, tilt[3], tilt[4], tilt[5]), left='push', drop=0.0),
        'rl_rack': dict(gun=lerp(half, tilt, 0.4), left='rack', slide=1.0),
        'rl_back': dict(gun=lerp(base, half, 0.5), left='near'),
    }
    return F


def frames_for(w):
    if w in ('pistol', 'sfp'):
        return gun_frames('pistol')
    if w in ('rifle', 'ion', 'pdu', 'rail'):
        F = gun_frames('long')
        if w == 'rail':
            F['charge'] = dict(gun=(0.034, 0.347, -0.157, 3.6, 2.5, -2.0), glow=5, squeeze=True)
        return F
    if w == 'rotary':
        F = gun_frames('long')
        b = (0.040, 0.335, -0.170, 4.2, 3.0, -3.0)
        F['idle'] = dict(gun=b)
        F['idle2'] = dict(gun=(b[0], b[1], b[2] - 0.004, b[3] - 0.5, b[4] + 0.8, 0), regrip=True)
        for k, n in enumerate('abc'):
            F['spin_' + n] = dict(gun=(b[0], b[1], b[2] + 0.001, b[3], b[4] + 0.3, b[5]), spin=20 * k, squeeze=True)
            F['fire_' + n] = dict(gun=(b[0] + (k - 1) * 0.0015, b[1] - 0.008, b[2] + 0.003, b[3], b[4] + 1.2 + k * 0.3, b[5]), spin=20 * k + 6, flash=1.0 + 0.25 * k, squeeze=True)
        return {k: v for k, v in F.items() if k not in ('fire1', 'fire2', 'fire3', 'rl_rack')}
    if w == 'shotgun':
        b = (0.034, 0.350, -0.156, 3.6, 2.4, -2.0)
        t = (0.030, 0.345, -0.120, 13.0, 13.0, 38.0)
        return {
            'idle': dict(gun=b), 'idle2': dict(gun=(b[0], b[1], b[2] - 0.004, b[3] - 0.5, b[4] + 0.8, 0), regrip=True),
            'fire1': dict(gun=(b[0], b[1] - 0.012, b[2] + 0.004, b[3], b[4] + 4, b[5]), flash=1.3, squeeze=True),
            'fire2': dict(gun=(b[0], b[1] - 0.030, b[2] + 0.010, b[3], b[4] + 8, b[5]), squeeze=True),
            'pump1': dict(gun=(b[0], b[1] - 0.010, b[2] + 0.004, b[3] + 1, b[4] + 4, b[5] - 6), pump=0.5),
            'pump2': dict(gun=(b[0], b[1] - 0.006, b[2] + 0.002, b[3] + 1.5, b[4] + 3, b[5] - 8), pump=1.0, slide=1),
            'rl_half': dict(gun=lerp(b, t, 0.5), left='leave'),
            'rl_shell1': dict(gun=t, left='shell', drop=0.070), 'rl_shell2': dict(gun=t, left='shell', drop=0.025),
            'rl_shell3': dict(gun=(t[0], t[1], t[2] + 0.004, t[3], t[4], t[5]), left='shell', drop=0.0),
        }
    if w == 'crossbow':
        b = (0.026, 0.345, -0.152, 3.0, 3.0, 0.0)
        t = (0.015, 0.340, -0.135, 9.0, 12.0, -10.0)
        return {
            'idle': dict(gun=b, cocked=True), 'idle2': dict(gun=(b[0], b[1], b[2] - 0.004, b[3], b[4] + 0.8, 1), cocked=True, regrip=True),
            'fire1': dict(gun=(b[0], b[1] - 0.006, b[2], b[3], b[4] + 1.5, 0), cocked=False, squeeze=True),
            'fire2': dict(gun=(b[0], b[1] - 0.012, b[2] + 0.002, b[3], b[4] + 2.8, 0), cocked=False, squeeze=True),
            'rl_half': dict(gun=lerp(b, t, 0.5), cocked=False, left='leave'),
            'rl_pull1': dict(gun=t, cocked=False, left='string', pull=0.0), 'rl_pull2': dict(gun=t, cocked='string', left='string', pull=1.0),
            'rl_bolt1': dict(gun=t, cocked='string', left='bolt', pull=0.10), 'rl_bolt2': dict(gun=t, cocked=True, left='bolt', pull=0.0),
            'rl_back': dict(gun=lerp(b, t, 0.4), cocked=True, left='near'),
        }
    if w == 'knife':
        # gun qui e' l'impugnatura del coltello: x y z, imbardata, beccheggio (avanti), rollio
        mk = lambda x, y, z, yaw, pit, rol, e=(0.29, -0.02, -0.36): dict(gun=(x, y, z, yaw, pit, rol), elbow=e)
        return {
            'idle': mk(0.105, 0.37, -0.128, 56, -34, 0), 'idle2': dict(mk(0.105, 0.37, -0.132, 48, -28, 6), regrip=True),
            'wind': mk(0.215, 0.33, -0.075, 40, -8, -14, (0.36, 0.0, -0.33)),
            'slash1': mk(0.110, 0.42, -0.060, 66, -58, 6, (0.32, 0.0, -0.33)),
            'slash2': mk(-0.040, 0.44, -0.105, 80, -86, 14, (0.24, 0.0, -0.36)),
            'slash3': mk(-0.110, 0.38, -0.150, 92, -100, 20, (0.18, -0.02, -0.40)),
        }
    if w == 'grenade':
        return {
            'idle': dict(gun=(0.095, 0.35, -0.112, 78, -8, 14)), 'idle2': dict(gun=(0.095, 0.35, -0.115, 90, -4, 20), regrip=True),
            'pin1': dict(gun=(0.060, 0.35, -0.105, 60, -4, 4), left='pin', drop=0.0),
            'pin2': dict(gun=(0.066, 0.35, -0.104, 60, -4, 4), left='pin', drop=0.060),
            'throw1': dict(gun=(0.175, 0.28, -0.030, 0, 30, -10), elbow=(0.33, 0.04, -0.36), pin=False),
            'throw2': dict(gun=(0.030, 0.50, -0.055, 16, -60, 10), elbow=(0.28, 0.04, -0.34), obj=False, hand='open', pin=False),
            'throw3': dict(gun=(-0.010, 0.44, -0.150, 26, -78, 20), elbow=(0.24, 0.02, -0.38), obj=False, hand='open', pin=False),
        }
    if w == 'yoke':
        b = (0.0, 0.40, -0.150, 0, -14, 0)
        return {'idle': dict(gun=b), 'fire': dict(gun=b, fire=True)}
    raise SystemExit(w)


def gun_matrix(g):
    x, y, z, yaw, pit, rol = g
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(rad(yaw), 4, 'Z') @ Matrix.Rotation(rad(pit), 4, 'X') @
            Matrix.Rotation(rad(rol), 4, 'Y'))


def hide_side(arms, side, on):
    m = arms.modifiers['hide_' + side]
    m.show_render = on
    m.show_viewport = on


def setup_view(res, view):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cd)
    sc.collection.objects.link(cam)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cd.angle = rad(HFOV)
    cd.clip_start = 0.01
    if view:
        t = V((0.03, 0.42, -0.10))
        cam.location = t + {'side': V((-0.75, -0.1, 0.12)), 'front': V((0.25, 0.85, 0.2)), 'top': V((0, -0.05, 0.85)), 'right': V((0.75, -0.1, 0.12))}[view]
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cd.angle = rad(45)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res

    def light(kind, e, loc, rot, col, size=0.5):
        l = bpy.data.lights.new('l', kind)
        l.energy = e
        l.color = col
        if kind == 'AREA':
            l.size = size
        o = bpy.data.objects.new('l', l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = rot

    light('AREA', 9.0, (-0.55, 0.05, 0.75), (V((0.05, 0.4, -0.15)) - V((-0.55, 0.05, 0.75))).to_track_quat('-Z', 'Y').to_euler(), (1.0, 0.86, 0.70), 0.45)
    light('AREA', 7.0, (0.70, 0.95, 0.35), (V((0.05, 0.4, -0.12)) - V((0.70, 0.95, 0.35))).to_track_quat('-Z', 'Y').to_euler(), (0.55, 0.72, 1.0), 0.35)
    light('AREA', 2.0, (0.1, -0.35, 0.25), (V((0.05, 0.4, -0.15)) - V((0.1, -0.35, 0.25))).to_track_quat('-Z', 'Y').to_euler(), (0.9, 0.95, 1.0), 0.6)
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    # ambiente sfumato: da' riflessi al metallo
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    e = cr.color_ramp.elements
    e[0].position, e[0].color = 0.30, (0.015, 0.014, 0.018, 1)
    e[1].position, e[1].color = 0.95, (0.42, 0.46, 0.55, 1)
    q = cr.color_ramp.elements.new(0.62)
    q.color = (0.06, 0.06, 0.075, 1)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    nt.links.new(sx.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], cr.inputs[0])
    nt.links.new(cr.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.9


def render(weapon, only, low, view, outdir):
    global ROOT
    reset()
    MATS.clear()
    TAG.clear()
    rig, arms = setup_arms()
    sc = bpy.context.scene
    ROOT = bpy.data.objects.new('gun', None)
    sc.collection.objects.link(ROOT)
    info = MODELS[weapon]()
    res = (960, 540) if low else (1440, 810)     # coordinate riportate a 1080p da pack_weapons.py
    setup_view(res, view)
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 10 if low else 20
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.render.film_transparent = True
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    home = {o: (o.location.copy(), o.rotation_euler.copy()) for objs in TAG.values() for o in objs}
    fl = None
    if info['muzzle']:
        fl = ball(0.010, info['muzzle'], info.get('flash', 'flash'), scale=(1, 2.2, 1), tag='flash')
        fl2 = ball(0.005, V(info['muzzle']) + V((0, 0.03, 0)), 'glow_o2' if info.get('flash') is None else info['flash'], scale=(1, 3.0, 1), tag='flash')
        pl = bpy.data.lights.new('mf', 'POINT')
        pl.color = (1.0, 0.7, 0.4) if info.get('flash') != 'glow_c2' else (0.4, 0.85, 1.0)
        pl.shadow_soft_size = 0.02
        po = bpy.data.objects.new('mf', pl)
        sc.collection.objects.link(po)
        po.location = V(info['muzzle']) + V((0, 0.02, 0.02))
        po.parent = ROOT
    F = frames_for(weapon)
    os.makedirs(os.path.join(outdir, weapon), exist_ok=True)
    for name, fr in F.items():
        if only and name not in only:
            continue
        for o, (l, r) in home.items():
            o.location, o.rotation_euler = l.copy(), r.copy()
            o.hide_render = False
        G = gun_matrix(fr['gun'])
        ROOT.matrix_world = G
        flash = fr.get('flash', 0)
        for o in TAG.get('flash', []):
            o.hide_render = not flash
            k = flash * info.get('flash_k', 1.0)
            o.scale = (k, 2.2 * k, k)
        if fl:
            pl.energy = 5.0 * flash * info.get('flash_k', 1.0)
        for o in TAG.get('slide', []):
            o.location.y -= info.get('slide', 0) * fr.get('slide', 0)
        if 'spin_z' in info:        # canne che girano attorno al loro asse
            S = Matrix.Translation((0, 0, info['spin_z'])) @ Matrix.Rotation(rad(fr.get('spin', 0)), 4, 'Y') @ Matrix.Translation((0, 0, -info['spin_z']))
            for o in TAG['barrels']:
                l, r0 = home[o]
                m = S @ (Matrix.Translation(l) @ r0.to_matrix().to_4x4())
                o.location, o.rotation_euler = m.to_translation(), m.to_euler()
        for o in TAG.get('pump', []):
            o.location.y -= 0.070 * fr.get('pump', 0)
        if 'mag_axis' in info:
            ax = V(info['mag_axis']).normalized()
            for o in TAG.get('mag', []):
                o.hide_render = fr.get('mag') is False
                if fr.get('left') == 'mag':
                    o.location += ax * fr.get('drop', 0)
        for o in TAG.get('trig', []):
            if fr.get('squeeze'):
                o.location.y -= 0.005
        ck = fr.get('cocked', True)
        for o in TAG.get('cocked', []):
            o.hide_render = ck is False
        for o in TAG.get('slack', []):
            o.hide_render = ck is not False
        for o in TAG.get('bolt', []):
            o.hide_render = ck is not True and fr.get('left') != 'bolt'
            if fr.get('left') == 'bolt':
                o.location.y += fr.get('pull', 0) * 0.9
                o.location.z += fr.get('pull', 0) * 0.35
        for o in TAG.get('shell', []):
            o.hide_render = fr.get('left') != 'shell'
        if weapon == 'grenade':
            for o in bpy.data.objects:
                if o.parent is ROOT or o.parent == ROOT:
                    o.hide_render = fr.get('obj') is False
            for o in TAG['pin']:
                o.hide_render = o.hide_render or fr.get('pin') is False
                if fr.get('left') == 'pin':
                    o.location.x -= fr['drop']
        for m_ in ('glow_c',):
            if m_ in MATS:
                MATS[m_].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.3 * (fr.get('glow', 1) if not flash else 3)

        # --- mano destra
        two = True
        if weapon == 'knife':
            R = {'c': (0, 0, -0.004), 'h': (0, 0, 1), 'p': (-0.75, 0.66, 0), 'r': 0.013, 'curl': 'fist', 'thumb': 'over'}
            two = False
        elif weapon == 'grenade':
            R = {'c': (0, 0, 0), 'h': (0, 0, 1), 'p': (-0.62, 0.78, 0), 'r': 0.030, 'curl': 'ball', 'thumb': 'grip', 'fwd': 0.092}
            two = fr.get('left') == 'pin'
            if fr.get('hand'):
                R.update(curl=fr['hand'], thumb='open')
        elif weapon == 'yoke':
            R = {'c': (0.140, -0.018, 0.004), 'h': (0, 0.05, 1), 'p': (-0.45, 0.90, 0), 'r': 0.0165, 'curl': 'grip', 'thumb': THUMB_PRESS if fr.get('fire') else THUMB_REST, 'e': (0.27, -0.05, -0.36)}
        else:
            R = dict(R_GRIP)
        if fr.get('elbow'):
            R['e'] = fr['elbow']
        if fr.get('squeeze') or fr.get('fire'):
            R['curl_fix'] = {'index': (24, 56, 34)}
        if weapon not in ('knife', 'grenade', 'yoke') and not fr.get('squeeze') and str(name).startswith('rl_'):
            R['curl'] = 'ready'       # in ricarica il dito sta fuori dal grilletto
        if fr.get('regrip'):          # le dita si riassestano: la mano e' viva
            R['curl_fix'] = {'middle': (52, 72, 38), 'ring': (48, 66, 34), 'pinky': (40, 54, 28)}
            if weapon in ('knife', 'grenade'):
                R['curl_fix'] = {'index': (50, 66, 36), 'middle': (62, 78, 44)} if weapon == 'knife' else {'index': (22, 28, 18), 'middle': (28, 34, 22)}
        pose_hand(rig, 'R', R, G)

        # --- mano sinistra
        L = None
        lm = fr.get('left')
        if weapon == 'yoke':
            L = {'c': (-0.140, -0.018, 0.004), 'h': (0, 0.05, 1), 'p': (0.45, 0.90, 0), 'r': 0.0165, 'curl': 'grip', 'thumb': THUMB_PRESS if fr.get('fire') else THUMB_REST, 'e': (-0.27, -0.05, -0.36)}
            if fr.get('fire'):
                L['curl_fix'] = {'index': (24, 56, 34)}
        elif two:
            hold = l_fore(info) if 'fore' in info else dict(L_CUP)
            if lm is None:
                L = hold
                if fr.get('pump'):
                    c = V(L['c']); c.y -= 0.070 * fr['pump']; L['c'] = tuple(c)
                if fr.get('regrip'):
                    L['curl_fix'] = {'index': (30, 38, 22), 'middle': (40, 46, 26)}
            elif lm in ('near', 'leave'):
                L = dict(hold)
                c = V(L['c']) + (V((-0.030, -0.010, -0.035)) if lm == 'near' else V((-0.045, -0.030, -0.080)))
                L.update(c=tuple(c), curl='open', thumb='open')
            elif lm == 'mag':
                L = l_mag(info, fr.get('drop', 0))
            elif lm == 'push':
                ax = V(info['mag_axis']).normalized()
                c = V(info.get('mag_c', (0, -0.004, -0.066))) + ax * 0.045
                L = {'c': tuple(c), 'h': (-0.9, 0.3, 0.1), 'p': tuple(-ax), 'r': 0.008, 'curl': 'open', 'thumb': 'open', 'e': (-0.20, 0.06, -0.44)}
            elif lm == 'rack':
                sy = -0.030 if weapon in ('pistol', 'sfp') else 0.060
                L = {'c': (0.004, sy - info.get('slide', 0), 0.066 if weapon in ('pistol', 'sfp') else 0.070), 'h': (0.40, -0.90, 0.0), 'p': (0.10, 0, -1), 'r': 0.016,
                     'curl': 'wrap', 'thumb': 'grip', 'e': (-0.27, -0.02, -0.28)}
            elif lm == 'shell':
                ax = V((0, -0.35, -1)).normalized()
                c = V(info['mag_c']) + ax * fr['drop']
                for o in TAG['shell']:
                    o.location = c + V((0, 0.012, 0)) + home[o][0]
                L = {'c': tuple(c + V((0, -0.006, -0.006))), 'h': (0, 1, 0.2), 'p': (0.75, 0.0, 0.66), 'r': 0.009, 'curl': 'pinch', 'thumb': 'pinch', 'e': (-0.24, 0.05, -0.42)}
            elif lm == 'string':
                y = 0.180 + (0.036 - 0.180) * fr['pull']
                L = {'c': (-0.004, y + 0.012, 0.076), 'h': (0.42, -0.90, 0), 'p': (0.12, 0.15, -1), 'r': 0.010, 'curl': 'wrap', 'thumb': 'pinch', 'e': (-0.27, -0.03, -0.27)}
            elif lm == 'bolt':
                q = fr['pull']
                L = {'c': (-0.002, 0.090 + q * 0.9, 0.080 + q * 0.35), 'h': (0.55, -0.83, 0), 'p': (0.12, 0.05, -1), 'r': 0.008, 'curl': 'pinch', 'thumb': 'pinch', 'e': (-0.27, -0.03, -0.27)}
            elif lm == 'pin':
                L = {'c': tuple(G @ V((-0.022, 0, 0.056)) + V((-0.012 - fr['drop'], 0, 0.010 + fr['drop'] * 0.3))), 'world': True, 'h': (0.30, -0.90, 0.25), 'p': (0.15, -0.10, -1),
                     'r': 0.006, 'curl': 'pinch', 'thumb': 'pinch', 'e': (-0.25, -0.03, -0.30)}
            elif lm == 'away':
                L = None
        hide_side(arms, 'L', L is None)
        if L is not None:
            pose_hand(rig, 'L', L, G)
        bpy.context.view_layer.update()
        path = os.path.join(outdir, weapon, name + ('_' + view if view else '') + '.png')
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print('FATTO', path, flush=True)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    low = '--low' in sys.argv
    view = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == '--view'), None)
    out = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == '--out'), '/tmp/fpw')
    a = [x for x in a if x not in (view, out)]
    ws = list(MODELS) if a[0] == 'all' else a[0].split(',')
    for w in ws:
        render(w, a[1].split(',') if len(a) > 1 else None, low, view, out)
