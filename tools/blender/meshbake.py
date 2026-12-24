"""Dai modelli Blender ai modelli 3D del gioco: una mesh di triangoli e una texture gia' illuminata.

1. gather()   unisce gli oggetti della scena in una mesh sola (triangoli + materiale + pezzo)
2. unwrap()   distende le facce sulla texture
3. light()    Cycles calcola solo la luce (ombre e rimbalzi), poi la si ripulisce
4. paint()    il colore si dipinge punto per punto conoscendo posizione, direzione e materiale
Il risultato (npz + png) lo monta nella mappa tools/artgen/meshkit.py.
Unita': 1 = una casella. X est, Y nord (avanti), Z su.
"""
import math
import os

import bpy
import cv2
import numpy as np

import fpw

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, '..', '..', 'mod', 'bstone_mod'))
DATA = os.path.join(HERE, 'meshes')
SRC = {}                      # nome materiale -> (colore, emissione)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fpw.MATS.clear()
    SRC.clear()


def M(name, col=None, emit=0.0):
    """materiale: colore di base (usato per i rimbalzi della luce) ed eventuale emissione"""
    if name not in SRC:
        assert col is not None, name
        SRC[name] = (tuple(col), emit)
    return fpw.mat(name, SRC[name][0], 0.0, 0.9, SRC[name][1])


def poly(verts, faces, m, smooth=False):
    """mesh diretta; le facce sono antiorarie viste da fuori"""
    me = bpy.data.meshes.new('p')
    me.from_pydata([tuple(v) for v in verts], [], faces)
    o = bpy.data.objects.new('p', me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(M(m))
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o


def face_to(pts, m, to):
    """faccia piana girata verso la direzione `to`"""
    p = np.array(pts, float)
    n = np.zeros(3)
    for i in range(1, len(p) - 1):
        n += np.cross(p[i] - p[0], p[i + 1] - p[0])
    return poly(pts if n @ np.array(to, float) >= 0 else pts[::-1], [tuple(range(len(pts)))], m)


def loft(rings, m, smooth=True, cap0=False, cap1=False, closed=True, inward=False):
    """superficie tra anelli di punti con lo stesso numero di vertici, girata verso fuori (o verso dentro)"""
    n = len(rings[0])
    v = np.array([p for r in rings for p in r], float)
    f = []
    cen = [np.array(r, float).mean(0) for r in rings]
    for i in range(len(rings) - 1):
        for k in range(n if closed else n - 1):
            a, b = i * n + k, i * n + (k + 1) % n
            q = (a, b, b + n, a + n)
            nn = np.cross(v[q[2]] - v[q[0]], v[q[3]] - v[q[1]])
            out = nn @ (v[list(q)].mean(0) - (cen[i] + cen[i + 1]) / 2)
            f.append(q if (out >= 0) != inward else q[::-1])
    o = poly(v, f, m, smooth)
    if smooth:
        fpw.fin(o, 'loft', M(m), 0, None)
    ax = cen[-1] - cen[0]
    if cap0:
        face_to(list(rings[0]), m, ax if inward else -ax)
    if cap1:
        face_to(list(rings[-1]), m, -ax if inward else ax)
    return o


def gather(part_of=None):
    """tutti gli oggetti -> vertici (T,3,3), normali d'angolo (T,3,3), materiale (T), nomi"""
    dg = bpy.context.evaluated_depsgraph_get()
    P, Nn, I, names = [], [], [], []
    for o in list(bpy.context.scene.objects):
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = np.array(o.matrix_world)
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t)
        tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tl)
        cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn)
        nm = np.linalg.inv(mw[:3, :3])
        cn = cn.reshape(-1, 3) @ nm
        cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-9
        mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mi)
        slots = [s.material.name for s in o.material_slots] or ['?']
        for s in slots:
            if s not in names:
                names.append(s)
        P.append(v[t].reshape(-1, 3, 3)); Nn.append(cn[tl].reshape(-1, 3, 3))
        I.append(np.array([names.index(slots[min(k, len(slots) - 1)]) for k in mi], np.int32))
        ev.to_mesh_clear()
    P, Nn, I = np.concatenate(P), np.concatenate(Nn), np.concatenate(I)
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    ok = area > 1e-7
    return P[ok].astype(np.float32), Nn[ok].astype(np.float32), I[ok], names


def unwrap(P, I, names, size, angle=50, margin=3):
    """mesh unica con le facce distese; restituisce l'oggetto e le uv (T,3,2)"""
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH':
            bpy.data.objects.remove(o)
    # vertici uniti: le isole restano intere
    key = np.round(P.reshape(-1, 3), 4)
    uq, inv = np.unique(key, axis=0, return_inverse=True)
    tri = inv.reshape(-1, 3)
    me = bpy.data.meshes.new('tutto')
    me.from_pydata(uq.tolist(), [], tri.tolist())
    o = bpy.data.objects.new('tutto', me)
    bpy.context.scene.collection.objects.link(o)
    for n in names:
        me.materials.append(bpy.data.materials[n])
    assert len(me.polygons) == len(P), 'facce perse'
    me.polygons.foreach_set('material_index', I)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin / size, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 3, 2)
    # se avanza spazio si ingrandisce tutto
    k = uv.reshape(-1, 2).max(0)
    return o, uv, k


def light(o, size, samples=48, bounces=3):
    """solo la luce che arriva sulla superficie (senza il colore)"""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.max_bounces = bounces
    sc.cycles.diffuse_bounces = bounces
    img = bpy.data.images.new('luce', size, size, float_buffer=True, alpha=False)
    for m in o.data.materials:
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; nt.nodes.active = n
    b = sc.render.bake
    b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False
    b.margin = 4
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4)
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[::-1, :, :3].copy()          # riga 0 = alto


def prune(P, Nn, I, names, keep=None):
    """toglie i triangoli che nessuno puo' vedere: quelli a cui non arriva nemmeno un filo di luce"""
    o, uv, _ = unwrap(P, I, names, 1024, margin=2)
    for m in o.data.materials: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.0
    for ob in bpy.context.scene.objects: ob.select_set(ob == o)
    bpy.context.view_layer.objects.active = o
    li = light(o, 1024, 24, 4).mean(2)
    ok = np.zeros(len(P), bool)
    n = 9; w = np.array([[i + .33, j + .33, n - i - j + .34] for i in range(n + 1) for j in range(n + 1 - i)]) / (n + 1)
    for k in w:
        q = np.einsum('k,tkc->tc', k, uv); ok |= li[np.clip(((1 - q[:, 1]) * 1024).astype(int), 0, 1023), np.clip((q[:, 0] * 1024).astype(int), 0, 1023)] > .003
    # le facce grandi restano comunque: possono spuntare da dietro un pannello in un punto non controllato
    ok |= np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2 > .12
    if keep is not None: ok &= keep
    print(f'  potati {int((~ok).sum())} triangoli su {len(ok)}')
    for m in o.data.materials:
        for n in [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']: m.node_tree.nodes.remove(n)
    return P[ok], Nn[ok], I[ok], ok


def raster(P, Nn, I, uv, size):
    """per ogni punto della texture: posizione, normale, materiale (-1 = vuoto)"""
    pos = np.zeros((size, size, 3), np.float32); nor = np.zeros((size, size, 3), np.float32); mid = np.full((size, size), -1, np.int32)
    px = uv.copy(); px[..., 0] *= size; px[..., 1] = (1 - px[..., 1]) * size
    for t in range(len(P)):
        a, b, c = px[t]
        x0, x1 = int(max(0, np.floor(px[t][:, 0].min() - 1))), int(min(size - 1, np.ceil(px[t][:, 0].max() + 1)))
        y0, y1 = int(max(0, np.floor(px[t][:, 1].min() - 1))), int(min(size - 1, np.ceil(px[t][:, 1].max() + 1)))
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        l0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
        l1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
        l2 = 1 - l0 - l1
        # mezzo pixel di tolleranza ai bordi
        h = np.sqrt(abs(den)) if abs(den) > 1 else 1.0
        e = min(.5, .7 / h)
        k = (l0 >= -e) & (l1 >= -e) & (l2 >= -e)
        inside = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        sub = mid[y0:y1 + 1, x0:x1 + 1]
        k &= inside | (sub < 0)
        if not k.any():
            continue
        w = np.stack([l0[k], l1[k], l2[k]], 1).astype(np.float32)
        pos[y0:y1 + 1, x0:x1 + 1][k] = w @ P[t]
        nor[y0:y1 + 1, x0:x1 + 1][k] = w @ Nn[t]
        sub[k] = I[t]
    nor /= np.linalg.norm(nor, axis=2, keepdims=True) + 1e-9
    return pos, nor, mid


def fill_edges(rgb, mask, n=6):
    """allarga il colore oltre il bordo delle isole, cosi' le versioni ridotte non sbavano"""
    rgb = rgb.copy(); mask = mask.copy()
    ker = np.ones((3, 3), np.float32)
    for _ in range(n):
        w = cv2.filter2D(mask.astype(np.float32), -1, ker)
        s = cv2.filter2D(rgb * mask[..., None], -1, ker)
        new = (~mask) & (w > 0)
        rgb[new] = s[new] / w[new][:, None]
        mask |= new
    rgb[~mask] = rgb[mask].mean(0)
    return rgb


def clean_light(li, mask, k=2.2):
    """toglie la grana lasciando i bordi delle ombre"""
    li = fill_edges(li.astype(np.float32), mask, 4)
    d = np.sqrt(np.clip(li, 0, 16))
    d = cv2.bilateralFilter(d, 7, .16, k)
    d = cv2.bilateralFilter(d, 5, .10, k)
    return d * d


def tone(x):
    """da luce lineare a immagine, morbida sulle alte luci"""
    x = np.clip(x, 0, None)
    x = x * (1 + x / 6.0) / (1 + x)
    return np.clip(x * 1.55, 0, 1) ** (1 / 2.2)


def save_png(name, rgb):
    """niente trasparenza: 8 bit"""
    a = np.clip(rgb * 255 + .5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(MOD, 'hd', name + '.png'), a[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print('  hd/' + name + '.png', os.path.getsize(os.path.join(MOD, 'hd', name + '.png')) // 1024, 'KB', a.shape)


def hash2(a, b, seed=0):
    h = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
    return h - np.floor(h)


def noise(pos, scale, seed=0):
    """rumore morbido 3D (somma di tre tagli 2D, basta per lo sporco)"""
    rng = np.random.default_rng(seed)
    g = rng.random((64, 64)).astype(np.float32)
    out = 0
    for a, b in ((0, 1), (1, 2), (2, 0)):
        u = (pos[..., a] * scale + pos[..., 3 - a - b] * scale * .37) % 64
        v = (pos[..., b] * scale) % 64
        out = out + cv2.remap(np.pad(g, ((0, 1), (0, 1)), 'wrap'), u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC)
    return out / 3


def lines(c, step, off=0.0, w=.012):
    """1 sulla riga, 0 fuori: fughe tra i pannelli"""
    d = np.abs((c - off + step / 2) % step - step / 2)
    return np.clip(1 - d / w, 0, 1)
