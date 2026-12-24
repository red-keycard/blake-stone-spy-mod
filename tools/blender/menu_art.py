"""Immagini del menu: sfondo (la Kestrel nell'hangar di notte, con la sagoma di Blake) e le sei missioni.

Uso: python3 tools/blender/menu_art.py [nome,...] [--draft]     nomi: bg m2 m4
Usa i modelli gia' illuminati di kestrel.py e hangar.py. m1 m3 m5 m6 vengono da foto dei livelli della mod
(tools/artgen/gen_menu.py). Tutto originale del progetto.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector as V  # noqa: E402

import meshbake as mb  # noqa: E402

HD = os.path.join(mb.MOD, 'hd')
OUT = os.path.join(HERE, '..', '..', 'build', 'menu')
KIT = np.load(os.path.join(mb.DATA, 'hangar.npz')); SHIP = np.load(os.path.join(mb.DATA, 'ship.npz'))
MATS = {}


def mat(tex, gain=1.0):
    k = (tex, gain)
    if k not in MATS:
        m = bpy.data.materials.new(tex); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); m.use_backface_culling = True
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(HD, tex + '.png')); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = gain
        o = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); g = nt.nodes.new('ShaderNodeNewGeometry')
        L = nt.links.new; L(t.outputs[0], e.inputs[0]); L(g.outputs['Backfacing'], mx.inputs[0]); L(e.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); MATS[k] = m
    return MATS[k]


def add(P, uv, tex, loc=(0, 0, 0), rz=0.0, gain=1.0):
    me = bpy.data.meshes.new('m'); me.from_pydata(P.reshape(-1, 3).tolist(), [], np.arange(len(P) * 3).reshape(-1, 3).tolist())
    me.uv_layers.new().data.foreach_set('uv', np.ascontiguousarray(uv, np.float32).reshape(-1)); me.materials.append(mat(tex, gain))
    o = bpy.data.objects.new('m', me); o.location = loc; o.rotation_euler = (0, 0, rz); bpy.context.scene.collection.objects.link(o); return o


def kit(n, loc, rz=0.0, tex='mesh_hangar_a'):
    return add(KIT['P_' + n], KIT['uv_' + n], tex, loc, rz)


def quad(p, tex, uv=((0, 0), (1, 0), (1, 1), (0, 1)), gain=1.0):
    p = np.array(p, float); t = np.array(uv, float); k = [[0, 1, 2], [0, 2, 3]]; return add(p[k], t[k], tex, gain=gain)


def ship(loc=(0, 0, 0), pad=True, rz=0.0):
    for q, t in (('out', 'mesh_ship_out'), ('in', 'mesh_ship_in'), ('pad', 'mesh_ship_pad')):
        if q != 'pad' or pad: add(SHIP['P_' + q], SHIP['uv_' + q], t, loc, rz)


def hall(x0, x1, y0, y1, gate=None, sky='a'):
    """sala: x0..x1, y0 sud, y1 nord"""
    for i, x in enumerate(range(x0, x1)):
        n = 'wC' if i % 4 == 0 else ('wA', 'wB', 'wN')[i % 3]
        if gate and gate[0] <= x < gate[1]: kit('lintel', (x, y1, 0))
        else: kit(n, (x, y1, 0))
    for i, y in enumerate(range(y0, y1)):
        n = 'wC' if i % 4 == 0 else ('wA', 'wB', 'wA')[i % 3]
        kit(n, (x1, y + 1, 0), -math.pi / 2); kit(n, (x0, y, 0), math.pi / 2)
    for x in range(x0, x1, 4):
        for y in range(y0 + 4, y1 + 1, 4): kit('ceil', (x, y, 0))
    for x in range(x0, x1):
        for y in range(y0, y1 + 2): quad([(x, y, 0), (x + 1, y, 0), (x + 1, y + 1, 0), (x, y + 1, 0)], 'fl_deck')
    if gate: quad([(gate[0] - 12, y1 + 7, -2.2), (gate[1] + 12, y1 + 7, -2.2), (gate[1] + 12, y1 + 7, 10.5), (gate[0] - 12, y1 + 7, 10.5)], 'mesh_sky_' + sky, gain=1.6)


def dark(name='sagoma', rim=(.10, .42, .62), k=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    w = nt.nodes.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .25; r = nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .62; r.inputs[2].default_value = 1.0
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rim, 1); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY_ADD'; mu.inputs[1].default_value = k; mu.inputs[2].default_value = .012
    o = nt.nodes.new('ShaderNodeOutputMaterial'); L = nt.links.new; L(w.outputs['Facing'], r.inputs[0]); L(r.outputs[0], mu.inputs[0]); L(mu.outputs[0], e.inputs[1]); L(e.outputs[0], o.inputs[0]); return m


def agent(x, y, rz=0.0, h=.94):
    """sagoma di spalle in soprabito, pistola abbassata nella destra. Forme originali"""
    mb_ = bpy.data.metaballs.new('b'); mb_.resolution = mb_.render_resolution = .010; mb_.threshold = .30
    o = bpy.data.objects.new('b', mb_); bpy.context.scene.collection.objects.link(o); m = dark(); mb_.materials.append(m); s = h / 1.86

    def cap(p, q, r0, r1=None):
        r1 = r1 or r0; p, q = V(p), V(q); n = max(4, int((q - p).length / (min(r0, r1) * .42)))
        for i in range(n + 1):
            t = i / n; e = mb_.elements.new(); e.co = p.lerp(q, t) * s; e.radius = (r0 + (r1 - r0) * t) * s * 1.42
    # gambe: peso sulla sinistra, destra un po' aperta
    cap((-.09, 0, .90), (-.10, .0, .50), .082, .060); cap((-.10, 0, .50), (-.105, -.02, .10), .058, .040); cap((-.105, -.05, .045), (-.115, .13, .035), .046, .036)
    cap((.09, 0, .90), (.145, .05, .50), .082, .060); cap((.145, .05, .50), (.19, .02, .10), .058, .040); cap((.19, -.01, .045), (.235, .15, .035), .046, .036)
    # torace, spalle, collo, testa e capelli
    cap((0, 0, .98), (0, .01, 1.20), .118, .112); cap((0, .01, 1.20), (0, .01, 1.40), .125, .140); cap((-.10, .01, 1.43), (.10, .01, 1.43), .095)
    cap((-.19, .01, 1.435), (-.12, .01, 1.455), .066, .070); cap((.19, .01, 1.435), (.12, .01, 1.455), .066, .070)
    cap((0, .0, 1.50), (0, .01, 1.58), .050); cap((0, .02, 1.66), (0, .035, 1.74), .070, .077); cap((0, -.005, 1.70), (0, -.01, 1.78), .062, .058)
    # braccia: sinistra morbida, destra con la pistola
    cap((-.225, .01, 1.42), (-.275, -.03, 1.16), .058, .047); cap((-.275, -.03, 1.16), (-.265, .05, .93), .044, .034); cap((-.265, .05, .90), (-.258, .07, .82), .036, .028)
    cap((.225, .01, 1.42), (.285, -.01, 1.16), .058, .047); cap((.285, -.01, 1.16), (.300, .11, .95), .044, .034); cap((.300, .12, .92), (.300, .15, .86), .036, .030)
    o.location = (x, y, .02); o.rotation_euler = (0, 0, rz)
    # soprabito: cono aperto dalla vita al ginocchio, con uno spacco dietro e il bavero alto
    rings = []
    for z, wx, wy, sh in ((1.44, .205, .125, 0), (1.28, .195, .130, 0), (1.06, .160, .115, 0), (.94, .175, .125, .0), (.72, .215, .160, .02), (.50, .262, .205, .035)):
        rings.append([((wx + .012 * math.sin(t * 7) * (1.1 - z)) * math.cos(t) + sh, wy * math.sin(t) - sh * .6, z) for t in np.linspace(-math.pi / 2 + .10 * (z < .95), 1.5 * math.pi - .10 * (z < .95), 40)])
    v = [tuple(c * s for c in p) for r in rings for p in r]; f = [(i * 40 + k, i * 40 + k + 1, (i + 1) * 40 + k + 1, (i + 1) * 40 + k) for i in range(5) for k in range(39)]
    me = bpy.data.meshes.new('coat'); me.from_pydata(v, [], f); me.polygons.foreach_set('use_smooth', [True] * len(f)); c = bpy.data.objects.new('coat', me); bpy.context.scene.collection.objects.link(c); me.materials.append(m); c.location = o.location; c.rotation_euler = o.rotation_euler
    bpy.ops.mesh.primitive_torus_add(major_radius=.085 * s, minor_radius=.026 * s); t = bpy.context.object; t.location = V((0, .0, 1.53)) * s; t.scale = (1, .9, 1.7); t.parent = o; t.data.materials.append(m)
    for sz, q in (((.030, .19, .042), (.300, .235, .862)), ((.026, .045, .10), (.300, .160, .815)), ((.034, .15, .034), (.300, .395, .866))):
        bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object; b.scale = [k * s for k in sz]; b.location = V(q) * s; b.parent = o; b.data.materials.append(m)


def shoot(name, cam, to, fov, res, samples):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 1; sc.cycles.transparent_max_bounces = 48; sc.view_settings.view_transform = 'Raw'
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o; c.clip_start = .02; c.clip_end = 200; c.angle = math.radians(fov)
    o.location = cam; o.rotation_euler = (V(to) - V(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x, sc.render.resolution_y = res
    # profondita' per la foschia: una seconda ripresa con un materiale che la scrive
    os.makedirs(OUT, exist_ok=True); sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'
    os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
    sc.render.filepath = f'{OUT}/{name}.exr'; bpy.ops.render.render(write_still=True)
    z = bpy.data.materials.new('z'); z.use_nodes = True; nt = z.node_tree; nt.nodes.clear(); cd = nt.nodes.new('ShaderNodeCameraData'); e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); g = nt.nodes.new('ShaderNodeNewGeometry')
    L = nt.links.new; L(cd.outputs['View Z Depth'], e.inputs[1]); L(g.outputs['Backfacing'], mx.inputs[0]); L(e.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], u.inputs[0])
    vl = sc.view_layers[0]; vl.material_override = z; sc.cycles.samples = 1; sc.cycles.pixel_filter_type = 'BOX'; sc.render.filepath = f'{OUT}/{name}_z.exr'; bpy.ops.render.render(write_still=True); vl.material_override = None

    def load(p):
        im = bpy.data.images.load(p); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()
    return load(f'{OUT}/{name}.exr'), load(f'{OUT}/{name}_z.exr')[..., 0]


def grade(a, z, fog=(.030, .055, .105), dens=.030, bloom=.55, gain=1.0, sat=1.05, sky_from=None, contrast=1.25, vig=0.0):
    """foschia fredda, alone sulle luci, contrasto da cinema"""
    a = np.clip(a, 0, 4) ** (1 / 2.2)                 # il render e' lineare
    k = 1 - np.exp(-np.clip(z, 0, 60) * dens); k = np.where(z > (sky_from or 1e9), k * .25, k)[..., None]
    a = a * (1 - k) + np.array(fog) * k * 1.6
    h, w = a.shape[:2]; br = np.clip(a - .62, 0, 2)
    small = cv2.resize(br, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    gl = sum(cv2.GaussianBlur(small, (0, 0), s * w / 1920) * q for s, q in ((4, .5), (14, .5), (40, .7)))
    a = a + cv2.resize(gl, (w, h), interpolation=cv2.INTER_CUBIC) * bloom
    a = a * gain; l = a.mean(2, keepdims=True); a = l + (a - l) * sat
    a = np.clip(a, 0, None); a = a ** contrast
    # ombre blu, luci calde
    t = np.clip(l * 1.6, 0, 1); a = a * (np.array((.86, .96, 1.16)) * (1 - t) + np.array((1.06, 1.0, .92)) * t)
    if vig:
        yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; a = a * (1 - vig * np.clip((xx - .25) ** 2 * .55 + yy ** 2 * .75, 0, 1))[..., None]
    return np.clip(a / (1 + a * .18) * 1.12, 0, 1)


def save(name, a, size):
    a = cv2.resize(np.clip(a, 0, 1).astype(np.float32), size, interpolation=cv2.INTER_AREA); n = np.random.default_rng(1).normal(0, .0035, a.shape[:2])[..., None]
    p = os.path.join(HD, name + '.png'); cv2.imwrite(p, (np.clip(a + n, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(name, os.path.getsize(p) // 1024, 'KB', flush=True)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()


def bg(d):
    fresh(); hall(-18, 18, -7, 17, (-6, 4)); ship()
    kit('cont1', (-15, 8, 0)); kit('cont2', (-15, 8, .96)); kit('cont2', (-12, 13, 0)); kit('tank', (-16, 13, 0)); kit('cont2', (8, -4, 0))
    agent(-3.75, -4.35, rz=math.radians(-34))
    a, z = shoot('bg', (-6.3, -6.75, .50), (-3.0, 2.6, 1.02), 72, (960, 540) if d else (1920, 1080), 6 if d else 24)
    save('menu_bg', grade(a, z, sky_from=23, contrast=1.62, gain=1.08, vig=.55, bloom=.8, sat=1.15), (1920, 1080))


def m2(d):
    fresh(); ship(pad=False)
    quad([(190, -50, -78), (-62, -50, -78), (-62, -50, 46), (190, -50, 46)], 'mesh_sky_b', gain=.8)
    a, z = shoot('m2', (-8.8, 18.5, 3.6), (.3, 6.6, .7), 56, (400, 250) if d else (800, 500), 6 if d else 24)
    save('menu_m2', grade(a, z, dens=0, gain=1.05), (640, 400))


def m4(d):
    fresh(); hall(-10, 10, -6, 18, (-4, 4))
    for x, y, k, h in ((-8, 3, 1, 3), (-8, 5, 2, 2), (-6, 8, 1, 3), (-8, 11, 2, 3), (4, 2, 2, 2), (5, 5, 1, 3), (4, 8, 2, 3), (6, 11, 1, 2), (3, 13, 1, 1), (-4, 14, 2, 1)):
        for i in range(h): kit(f'cont{(k + i) % 2 + 1}', (x, y, i * .96))
    a, z = shoot('m4', (-1.6, -4.6, .7), (.5, 9, 1.0), 72, (400, 250) if d else (800, 500), 6 if d else 24)
    save('menu_m4', grade(a, z, sky_from=24, contrast=1.25, gain=1.45), (640, 400))


if __name__ == '__main__':
    w = [x for x in sys.argv[1:] if not x.startswith('--')]
    for n in (w[0].split(',') if w else ['bg', 'm2', 'm4']): globals()[n]('--draft' in sys.argv)
