"""Story pictures (introduction, dossier, ending) and weapon profiles for the manual and the selector.

Usage: python3 tools/blender/story_art.py [name,...] [--draft]
Names: city institute lab fortress dossier arsenal villa dawn   icons (weapon profiles)
Writes mod/bstone_mod/hd/story_<name>.png and hd/icon_<weapon>.png. All original to the project.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector as V  # noqa: E402

import fpw  # noqa: E402
import menu_art as ma  # noqa: E402
import props as pr  # noqa: E402
from props import B, C, P, S, T, Xc, Yc, Z, R  # noqa: E402

rad = math.radians
TMP = os.path.join(HERE, '..', '..', 'build', 'story')
SIZE = (1600, 900)
DRAFT = '--draft' in sys.argv


# ------------------------------------------------------------------ shared tools
def begin(sky=(.004, .007, .016), k=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fpw.MATS.clear(); fpw.TAG.clear(); ma.MATS.clear()
    sc = bpy.context.scene
    root()
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1); w.node_tree.nodes['Background'].inputs[1].default_value = k
    return sc


def root(loc=(0, 0, 0), rz=0.0, s=1.0):
    r = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(r)
    r.location = loc; r.rotation_euler = (0, 0, rz); r.scale = (s, s, s); fpw.ROOT = r; return r


def put(f, loc=(0, 0, 0), rz=0.0, s=1.0, *a):
    """a model from props.py at a point of the scene"""
    r = root(loc, rz, s); before = set(bpy.data.objects); f(*a)
    for o in set(bpy.data.objects) - before:
        if o.type == 'META': o.parent = r; o.name = f'mb{len(bpy.data.objects)}_{random.random()}'
    root(); return r


def light(kind, e, loc, to=None, col=(1, 1, 1), size=1.0, angle=45, blend=.6):
    l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col
    if kind == 'AREA': l.size = size
    elif kind == 'SPOT': l.spot_size = rad(angle); l.spot_blend = blend; l.shadow_soft_size = size
    elif kind == 'SUN': l.angle = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = loc
    if to is not None: o.rotation_euler = (V(to) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def image_mat(name, rgb, emit=0.0, rough=.5, metal=0.0, base=1.0):
    """material with a picture drawn here (H,W,3 in 0..1)"""
    h, w = rgb.shape[:2]; im = bpy.data.images.new(name, w, h, float_buffer=False)
    a = np.ones((h, w, 4), np.float32); a[..., :3] = rgb[::-1]; im.pixels.foreach_set(a.ravel()); im.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    if base: nt.links.new(t.outputs[0], b.inputs['Base Color'])
    if emit: nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def face(p, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new('f'); me.from_pydata([tuple(q) for q in p], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set('uv', np.array(uv, np.float32).ravel()); me.materials.append(m if not isinstance(m, str) else P(m))
    o = bpy.data.objects.new('f', me); bpy.context.scene.collection.objects.link(o); return o


def tower(x, y, w, d, h, m, tile=9.0, off=(0, 0), top='black'):
    """building: four faces with windows + roof"""
    c = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]; L = math.dist(a, b); u0, v0 = off[0] + i * .37, off[1]
        face([(*a, 0), (*b, 0), (*b, h), (*a, h)], m, ((u0, v0), (u0 + L / tile, v0), (u0 + L / tile, v0 + h / tile), (u0, v0 + h / tile)))
    face([(*c[0], h), (*c[1], h), (*c[2], h), (*c[3], h)], top)


def windows(name, seed, n=(24, 32), lit=.35, warm=.6, emit=2.2, wall=(.012, .015, .022), strip=False):
    r = np.random.default_rng(seed); k = 16; a = np.ones((n[1] * k, n[0] * k, 3), np.float32) * np.array(wall)
    for j in range(n[1]):
        on_row = strip and r.random() < .5
        for i in range(n[0]):
            if r.random() < lit or on_row:
                c = np.array((1.0, .66, .30)) if r.random() < warm else np.array((.45, .75, 1.0))
                a[j * k + 4:j * k + 13, i * k + (1 if strip else 3):i * k + (15 if strip else 13)] = c * r.uniform(.25, 1.0)
            else: a[j * k + 4:j * k + 13, i * k + 3:i * k + 13] = np.array((.02, .03, .05))
    return image_mat(name, a, emit, .25, .0)


def water(size, y, z=0.0, col=(.004, .009, .016), scale=1.2, strength=.35, rough=.06):
    m = bpy.data.materials.new('water'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .9
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale * .35, scale, 1)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = 5; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = .25
    L = nt.links.new; L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs[0]); L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return face([(-size, y - size, z), (size, y - size, z), (size, y + size, z), (-size, y + size, z)], m)


def shoot(name, cam, to, fov, spp=40, shift=(0, 0), dof=None, dens=.0, fog=(.03, .05, .10), **g):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o
    c.clip_start = .02; c.clip_end = 900; c.angle = rad(fov); c.shift_x, c.shift_y = shift; o.location = cam; o.rotation_euler = (V(to) - V(cam)).to_track_quat('-Z', 'Y').to_euler()
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof[0]; c.dof.aperture_fstop = dof[1]
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 14 if DRAFT else spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24; sc.cycles.sample_clamp_indirect = 4
    sc.render.resolution_x, sc.render.resolution_y = (640, 360) if DRAFT else SIZE; sc.view_settings.view_transform = 'Raw'
    os.makedirs(TMP, exist_ok=True); sc.render.image_settings.file_format = 'OPEN_EXR'; vl = sc.view_layers[0]; vl.use_pass_z = True
    sc.render.filepath = f'{TMP}/{name}.exr'; bpy.ops.render.render(write_still=True)

    def load(p):
        im = bpy.data.images.load(p); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()
    a = load(f'{TMP}/{name}.exr'); z = np.zeros(a.shape[:2], np.float32)
    if dens:
        m = bpy.data.materials.new('z'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); cd = nt.nodes.new('ShaderNodeCameraData'); e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(cd.outputs['View Z Depth'], e.inputs[1]); nt.links.new(e.outputs[0], u.inputs[0]); vl.material_override = m; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (999, 999, 999, 1)
        for q in bpy.data.objects:
            if q.type == 'LIGHT': q.hide_render = True
        sc.render.filepath = f'{TMP}/{name}_z.exr'; bpy.ops.render.render(write_still=True); z = load(f'{TMP}/{name}_z.exr')[..., 0]
    g.setdefault('contrast', 1.12); return ma.grade(a, np.clip(z, 0, 400), fog=fog, dens=dens, **g), z


def save(name, a, size=SIZE, bits=6):
    a = cv2.resize(np.clip(a, 0, 1).astype(np.float32), size, interpolation=cv2.INTER_AREA)
    n = np.random.default_rng(1).normal(0, .0045, a.shape[:2])[..., None]; q = (1 << bits) - 1
    a = np.round(np.clip(a + n, 0, 1) * q) / q
    p = os.path.join(ma.HD, name + '.png'); cv2.imwrite(p, (a[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(name, os.path.getsize(p) // 1024, 'KB', flush=True)


def moon(a, x, y, r, col=(.86, .93, 1.0), mask=None):
    """moon with halo, drawn after the render (only where there is sky)"""
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot(xx - x * w, yy - y * h) / (r * h)
    rng = np.random.default_rng(4); tx = cv2.GaussianBlur(cv2.resize(rng.random((24, 40)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), 3)
    disk = np.clip((1 - d) * r * h / 1.5, 0, 1) * (.72 + .28 * tx); gl = np.exp(-d * .9) * .30 + np.exp(-d * .25) * .10
    k = (disk + gl)[..., None] * (1 if mask is None else mask[..., None]); return a + k * np.array(col) * (1 - a)


def stars(a, mask, n=900, seed=2):
    h, w = a.shape[:2]; s = np.zeros((h, w), np.float32); r = np.random.default_rng(seed)
    s[r.integers(0, h, n), r.integers(0, w, n)] = r.random(n) ** 3
    return a + (cv2.GaussianBlur(s, (0, 0), .7 * w / 1600) * 2.4 * mask)[..., None]


def rain(a, n=1500, seed=3, k=.10):
    h, w = a.shape[:2]; s = np.zeros((h, w), np.float32); r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, L = r.random() * w, r.random() * h, r.uniform(.02, .06) * h; cv2.line(s, (int(x), int(y)), (int(x - L * .16), int(y + L)), float(r.uniform(.2, 1)), 1, cv2.LINE_AA)
    return a + (cv2.GaussianBlur(s, (0, 0), .6) * k)[..., None] * np.array((.7, .85, 1))


# ------------------------------------------------------------------ 1. London, 2140
def city():
    begin((.006, .010, .022)); rng = random.Random(7)
    ms = [windows(f'w{i}', i, lit=l, warm=w, emit=e, strip=s) for i, (l, w, e, s) in enumerate(((.30, .75, 1.6, False), (.22, .4, 1.5, False), (.45, .15, 1.5, True), (.18, .8, 1.3, False)))]
    water(400, 100, 0, strength=.5, scale=.55, rough=.10)
    for row, (y, hmin, hmax, n) in enumerate(((46, 5, 13, 20), (66, 10, 26, 18), (95, 18, 52, 20), (140, 30, 86, 22))):
        for i in range(n):
            x = (i - n / 2 + rng.uniform(.1, .9)) * (170 + row * 60) / n
            if row < 2 and -14 < x < 3: continue
            tower(x, y + rng.uniform(-5, 5), rng.uniform(5, 9) + row, rng.uniform(5, 9), rng.uniform(hmin, hmax), ms[rng.randrange(4)], 11 + row * 2, (rng.random(), rng.random()))
    face([(-200, 40, .02), (200, 40, .02), (200, 41, 1.1), (-200, 41, 1.1)], 'stone')
    for x in range(-60, 62, 6): S(.16, x, 39.8, 2.4, C('lamp_', 1, .62, .25, 0, .5, 26)); Z(.05, .8, 2.3, 'black', x, 39.8)
    # clock tower
    st = C('tstone', .30, .24, .16, 0, .8); q = root((-5.5, 47, 0)); B(4.2, 4.2, 25, 0, 0, 0, st, .05)
    for z in (6, 11, 16, 20.4, 25): B(4.7, 4.7, .5, 0, 0, z, st, .02)
    for sx in (-1.55, -.5, .55, 1.6): B(.22, .3, 19, sx, -2.15, 1, st, .02)
    B(4.6, 4.6, 4.8, 0, 0, 25.4, st, .05); Yc(1.95, -2.42, -2.28, C('dial', 1, .86, .55, 0, .5, 3.2), 0, 27.8); R(2.0, .14, 0, -2.42, 27.8, 'gold', (math.pi / 2, 0, 0)); B(.14, .06, 1.6, 0, -2.5, 27.8, 'black', 0); B(1.15, .06, .14, .55, -2.5, 27.75, 'black', 0)
    for a in range(12): S(.09, math.cos(a * math.pi / 6) * 1.62, -2.45, 27.8 + math.sin(a * math.pi / 6) * 1.62, 'black')
    fpw.cyl(3.1, 30.2, 36.6, P('dsteel'), r2=.9, axis='Z', seg=4, bev=0).rotation_euler = (0, 0, math.pi / 4); B(1.5, 1.5, 1.6, 0, 0, 36.4, C('lantern', 1, .7, .3, 0, .5, 3), .02); fpw.cyl(1.1, 38, 42, P('dsteel'), r2=.02, axis='Z', seg=4, bev=0).rotation_euler = (0, 0, math.pi / 4); q.rotation_euler = (0, 0, rad(-16))
    light('SPOT', 26000, (-16, 24, 1), (-5.5, 47, 20), (1, .66, .30), .5, 46); light('SPOT', 9000, (6, 26, 1), (-5.5, 47, 24), (1, .6, .3), .5, 40)
    root()
    # flying cars
    for x, y, z, s in ((9, 34, 17, 1), (13.5, 38, 18.4, .8), (19, 44, 20, .9), (-20, 40, 22, 1), (-27, 48, 23.5, 1), (30, 60, 30, 1.2)):
        B(1.4 * s, .7, .34, x, y, z, 'dsteel', .1); S(.13, x - .75 * s, y - .3, z + .16, C('hl', .8, .93, 1, 0, .5, 60)); S(.09, x + .75 * s, y - .3, z + .16, C('tl', 1, .05, .03, 0, .5, 40))
    light('SUN', .10, (0, 0, 50), (30, 60, 0), (.5, .65, 1), .1)
    a, z = shoot('city', (4.0, -22, 3.4), (1.5, 47, 14.0), 56, dens=.0075, fog=(.075, .085, .14), bloom=1.0, gain=1.25, sat=1.15, vig=.35)
    save('story_city', rain(a))


# ------------------------------------------------------------------ 2. S.T.A.R. Institute
def star(r, z, y, m, x=0.0, t=.25):
    p = [((r if i % 2 == 0 else r * .40) * math.sin(i * math.pi / 5), (r if i % 2 == 0 else r * .40) * math.cos(i * math.pi / 5)) for i in range(10)]
    vs = [(q[0], -t / 2, q[1]) for q in p] + [(q[0], t / 2, q[1]) for q in p] + [(0, -t, 0), (0, t, 0)]; fs = [(i, (i + 1) % 10, 20) for i in range(10)] + [((i + 1) % 10 + 10, i + 10, 21) for i in range(10)] + [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)]
    o = fpw.fin(fpw.mesh_obj(vs, fs), 'star', m, 0, None, False); o.location = (x, y, z); return o


def institute():
    begin((.010, .014, .030)); gl = windows('g', 5, (30, 30), .16, .35, .8, (.02, .05, .07)); gl2 = windows('g2', 9, (30, 40), .16, .5, .9)
    m = bpy.data.materials.new('wet'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.022, .024, .03, 1); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .35; n.inputs['Detail'].default_value = 6
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .42; mr.inputs['From Max'].default_value = .60; mr.inputs['To Min'].default_value = .05; mr.inputs['To Max'].default_value = .42
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n.inputs[0]); nt.links.new(n.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness']); face([(-90, -30, 0), (90, -30, 0), (90, 90, 0), (-90, 90, 0)], m)
    tower(0, 32, 20, 12, 44, gl, 16); tower(-17, 36, 12, 12, 28, gl, 16, (.3, .2)); tower(17, 36, 12, 12, 28, gl, 16, (.6, .1))
    for x in (-10.1, 10.1): B(.7, .7, 46, x, 26, 0, 'gold', .05)
    for x, y, h in ((-42, 40, 24), (-34, 58, 38), (38, 44, 26), (47, 60, 44), (-56, 60, 30), (62, 50, 24), (-24, 70, 50), (27, 75, 56)): tower(x, y, 11, 11, h, gl2, 14, (x * .1, h * .07))
    star(3.4, 16.6, 25.4, C('sg', 1.0, .55, .10, .4, .3, 1.5), t=1.2); light('POINT', 1300, (0, 21, 16.6), None, (1, .7, .3), 1)
    # entrance
    mb = P('marble'); B(16, 5, .25, 0, 22.5, 0, mb, .02); B(14.5, 4, .25, 0, 23, .25, mb, .02); B(13, 3.4, .25, 0, 23.4, .5, mb, .02); B(14, 5, .9, 0, 23.4, 6.4, mb, .05); B(14.2, .2, .28, 0, 20.85, 6.7, C('sl', 1, .62, .2, 0, .5, 7), 0)
    for x in (-6, -3.6, 3.6, 6): Z(.42, .7, 6.4, 'marble', x, 21.8); light('SPOT', 260, (x, 20.9, .8), (x, 21.6, 6), (1, .75, .45), .1, 50)
    face([(-3, 25.8, .75), (3, 25.8, .75), (3, 25.8, 5.4), (-3, 25.8, 5.4)], C('door', 1, .74, .38, 0, .5, 3.4)); B(.16, .2, 4.8, 0, 25.7, .7, 'gold', 0)
    for x in (-3, 3, -1.5, 1.5): B(.12, .2, 4.7, x, 25.7, .7, 'gold', 0)
    B(3.0, 26, .03, 0, 11, .0, 'red', 0); B(3.0, 5.5, .03, 0, 22.4, .74, 'red', 0)
    for y in range(2, 21, 3):
        for x in (-1.95, 1.95): Z(.06, 0, 1.1, 'gold', x, y); S(.11, x, y, 1.14, 'gold')
    for y in range(2, 18, 3):
        for x in (-1.95, 1.95): T([(x, y, 1.0), (x, y + 1.5, .72), (x, y + 3, 1.0)], .045, 'red')
    # guests and cars
    for i, (x, y) in enumerate(((-.7, 15.5), (.1, 15.9), (.8, 19.6), (-3.1, 12.0), (3.5, 9.0), (3.0, 9.6), (-3.8, 18.2))):
        d = C('coat' + str(i), *((.012, .013, .02), (.25, .02, .03), (.02, .02, .03))[i % 3], 0, .6); Z(.20, 0, .95, 'black', x, y); r = root((x, y, 0)); fpw.cyl(.30, .75, 1.52, d, r2=.17, axis='Z'); S(.115, 0, 0, 1.70, C('skin', .35, .18, .11, 0, .6)); root()
    for f, x, y, rz in ((pr.car_gray, -8.4, 7.5, .32), (pr.car_red, 8.6, 6.0, math.pi - .3), (pr.car_blue, 13.5, 12.5, math.pi - .2), (pr.van, -14, 13, .2)): put(f, (x, y, 0), rz, 4.6)
    for x in (-6, 6):
        for y in (4, 12): Z(.07, 0, 4.4, 'black', x, y); S(.24, x, y, 4.55, C('lamp_', 1, .70, .36, 0, .5, 12)); light('POINT', 260, (x, y, 4.2), None, (1, .72, .4), .25)
    light('SUN', .12, (0, -20, 60), (20, 30, 0), (.5, .65, 1), .1)
    a, z = shoot('institute', (-3.4, -13, 1.5), (.4, 26, 12.4), 70, dens=.010, fog=(.05, .06, .11), bloom=.8, gain=1.15, sat=1.1, vig=.35)
    save('story_institute', rain(a, 1100, 8, .07))


# ------------------------------------------------------------------ 3. laboratory
def lab():
    begin((.002, .004, .006)); fl = C('lfloor', .02, .024, .028, .2, .12, 0, .25, 3); wl = C('lwall', .05, .06, .07, .3, .45, 0, .2, 6)
    B(9, 40, .1, 0, 16, -.1, fl, 0); B(.3, 40, 5, -4.3, 16, 0, wl, 0); B(.3, 40, 5, 4.3, 16, 0, wl, 0); B(9, 40, .2, 0, 16, 4.4, wl, 0)
    for y in range(0, 36, 3): B(8.6, .22, .3, 0, y, 4.1, 'dsteel', .02); B(.3, .3, 4.4, -4.1, y + 1.5, 0, 'dsteel', .03); B(.3, .3, 4.4, 4.1, y + 1.5, 0, 'dsteel', .03)
    for y in range(1, 36, 3): B(.9, 1.4, .05, 0, y + .5, 4.32, C('lt', .7, .95, 1, 0, .5, 1.6 if y % 2 else .5), 0)
    for x in (-3.9, -3.7, 3.8): Yc(.07, -4, 36, 'steel', x, 3.7); Yc(.05, -4, 36, 'rust', x + .1, 3.45)
    gm = bpy.data.materials.new('tank'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.45, .95, .55, 1); gs = nt.nodes.new('ShaderNodeBsdfGlossy'); gs.inputs['Roughness'].default_value = .05
    mx = nt.nodes.new('ShaderNodeMixShader'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .25; em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (.12, 1, .30, 1); em.inputs[1].default_value = .10; ad = nt.nodes.new('ShaderNodeAddShader')
    L = nt.links.new; L(lw.outputs[1], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gs.outputs[0], mx.inputs[2]); L(mx.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], o.inputs[0])
    beasts = [pr.beast_w1, pr.beast_throw1, pr.beast_w3, pr.beast_pain]
    for i, y in enumerate((1.6, 5.2, 8.8, 12.4, 16, 19.6, 23.2)):
        for s in (-1, 1):
            x = 2.55 * s; Z(.98, 0, .42, 'dsteel', x, y); Z(.90, .42, .50, 'glow_g', x, y); Z(.98, 3.05, 3.5, 'dsteel', x, y); Z(.88, 2.98, 3.06, 'glow_g', x, y); Z(.30, 3.5, 4.4, 'steel', x, y)
            fpw.cyl(.84, .5, 3.0, gm, x=x, z=y, axis='Z', bev=0, seg=48)
            broken = i == 1 and s == 1
            q = o_ = fpw.cyl(.80, .55, 2.95, C('back', .10, .85, .28, 0, .5, .85), x=x, z=y + .06, axis='Z', bev=0, seg=48); o_.scale = (1, 1, 1)
            bk = face([(x - .62, y + .50, .55), (x + .62, y + .50, .55), (x + .62, y + .50, 2.95), (x - .62, y + .50, 2.95)], C('back', .10, .85, .28, 0, .5, .85)); bpy.data.objects.remove(o_)
            if y < 14: put(beasts[(i * 2 + (s > 0)) % 4], (x, y + .1, .62), (.5 if s < 0 else -.5), 2.05)
            light('POINT', 5, (x, y - .2, .75), None, (.25, 1, .40), .4); light('POINT', 12, (x, y + .4, 2.7), None, (.25, 1, .40), .4)
            B(.5, .3, 1.0, x - .95 * s, y - 1.5, 0, 'dsteel', .03); face([(x - .95 * s - .2, y - 1.66, .72), (x - .95 * s + .2, y - 1.66, .72), (x - .95 * s + .2, y - 1.60, .98), (x - .95 * s - .2, y - 1.60, .98)], C('scr', .2, .8, 1, 0, .5, 1.4))
    B(5, .3, 4.3, 0, 33, 0, 'dsteel', .02); star(1.1, 2.4, 32.7, C('sg', 1, .55, .1, .4, .3, 4), t=.2); light('POINT', 160, (0, 30, 2.6), None, (1, .65, .3), .5)
    light('AREA', 60, (0, -3, 3.6), (0, 6, 0), (.5, .75, 1), 2)
    a, z = shoot('lab', (.55, -4.2, 1.35), (-.35, 10, 1.75), 66, spp=56, dens=.030, fog=(.02, .06, .05), bloom=.55, gain=1.2, sat=1.05, vig=.45)
    save('story_lab', a)


# ------------------------------------------------------------------ 4. the Floating Fortress
def fortress():
    begin((0, 0, 0))
    h = C('fhull', .20, .17, .14, .5, .5, 0, .3, 1.2); h2 = C('fh2', .10, .095, .09, .6, .5); win = windows('fw', 3, (48, 12), .5, .8, 3.2, (.10, .085, .07)); root()
    q = root((0, 60, 2))
    Z(15, -1.6, 1.2, 'fhull' if False else h, bev=.3); Z(17.5, -.5, .5, h2, bev=.1); Z(10.5, 1.2, 4.2, h, r2=9.2, bev=.2); Z(7, 4.2, 8.4, h, r2=5.6, bev=.2); Z(3.4, 8.4, 15, h, r2=2.6, bev=.1); Z(.35, 15, 23, 'steel'); Z(12, -4.2, -1.6, h, r2=14, bev=.2); Z(7, -8, -4.2, h2, r2=12, bev=.2); Z(3, -14, -8, h, r2=6, bev=.2); Z(.8, -20, -14, 'dsteel')
    for r, z in ((15.03, -.9), (10.2, 2.2), (6.5, 5.6), (3.1, 11), (12.7, -3.2)):
        n = int(r * 7)
        for i in range(n):
            if random.Random(i * 7 + int(r)).random() < .62: a = i * 2 * math.pi / n; o = B(.18, .10, .24, math.cos(a) * r, math.sin(a) * r, z, C('wn', 1, .74, .38, 0, .5, 9), 0); o.rotation_euler = (0, 0, a + math.pi / 2)
    for i in range(6):
        a = i * math.pi / 3 + .35; x, y = math.cos(a), math.sin(a); Xc(.9, 15, 25, h2).rotation_euler = (0, 0, a); g = root((x * 26, 60 + y * 26, 2)); Z(3.1, -2, 2, h, bev=.2); Z(2.3, 2, 3.4, h2, r2=1.7, bev=.1); Z(.12, 3.4, 7, 'steel'); S(.32, 0, 0, 7.1, C('rl', 1, .04, .03, 0, .5, 30)); Z(3.14, -.3, .1, C('rg', 1, .5, .12, 0, .5, 2.2), bev=0); fpw.ROOT = q
    for z in (23.1, -20.2): S(.4, 0, 0, z, C('rl', 1, .04, .03, 0, .5, 30))
    B(5.4, 2.2, 2.6, 0, -14.6, -1.5, h2, .1); face([(-2.2, 44.2, .9), (2.2, 44.2, .9), (2.2, 44.2, 2.9), (-2.2, 44.2, 2.9)], C('bay', .35, .8, 1, 0, .5, 7)); q.rotation_euler = (rad(-6), 0, 0)
    ma.ship((9.0, 17.5, -4.2), pad=False, rz=rad(26)); ma.ship((-15, 34, -7.5), pad=False, rz=rad(-20))
    light('SUN', 4.2, (60, -20, 40), (0, 60, 0), (1, .84, .66), .01); light('SUN', .5, (-60, 0, -20), (0, 60, 0), (.35, .55, 1), .1)
    a, z = shoot('fortress', (3.2, -8, -2.6), (1.2, 60, 2.2), 52, dens=1e-6, bloom=.8, gain=1.12, sat=1.1, vig=.35)
    h_, w_ = a.shape[:2]; m = cv2.GaussianBlur((z > 390).astype(np.float32), (0, 0), .8); yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32); cx, cy, r_ = .16 * w_, 1.42 * h_, 1.02 * h_; d = np.hypot(xx - cx, yy - cy) / r_
    n = np.zeros((h_, w_), np.float32); rg = np.random.default_rng(12)
    for k, c in ((5, .45), (11, .28), (26, .17), (60, .10), (150, .06)): n += cv2.resize(rg.random((k, k * 2)).astype(np.float32), (w_, h_), interpolation=cv2.INTER_CUBIC) * c
    lit = np.clip(((xx - cx) * .75 - (yy - cy) * .35) / r_ + .30, 0, 1) ** 1.2; land = np.clip((n - .50) * 9, 0, 1)[..., None]; cloud = (np.clip((n[::-1, ::-1] - .53) * 7, 0, 1) * .8)[..., None]
    surf = np.array((.03, .13, .34)) * (1 - land) + np.array((.16, .17, .10)) * land; surf = (surf * (1 - cloud) + cloud * .75) * lit[..., None]; rim = np.exp(-((1 - d) / .05) ** 2)[..., None] * np.array((.25, .55, 1.0)) * lit[..., None]
    pl = (np.clip((1 - d) * r_ / 1.5, 0, 1))[..., None] * (surf + rim * .7); atm = (np.exp(-np.clip(d - 1, 0, 9) / .025) * (d > .9985))[..., None] * np.array((.22, .50, 1.0)) * lit[..., None] * .9
    neb = np.clip(n - .45, 0, 1)[..., None] * np.array((.10, .06, .18)); a = a * (1 - m[..., None]) + (pl + atm + neb * (d > 1)[..., None]) * m[..., None]; save('story_fortress', stars(a, m * (d > 1.01)))


# ------------------------------------------------------------------ 5. the dossier on the desk
def paper(name, w, h, seed, title='', photo=False, stamp=''):
    from PIL import Image, ImageDraw, ImageFont
    r = random.Random(seed); im = Image.new('RGB', (w, h), (226, 214, 184)); d = ImageDraw.Draw(im); F = lambda p, s: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/{p}.ttf', s)
    y = int(h * .07)
    if title: d.text((w * .08, y), title, fill=(30, 28, 26), font=F('DejaVuSansMono-Bold', int(h * .042))); y += int(h * .085); d.line((w * .08, y, w * .92, y), fill=(60, 55, 50), width=3); y += int(h * .03)
    if photo:
        x0, x1, y1 = int(w * .56), int(w * .92), y + int(h * .34); d.rectangle((x0, y, x1, y1), fill=(150, 152, 150)); cx = (x0 + x1) // 2; q = (x1 - x0) / 10; d.ellipse((cx - q * 1.7, y + q * 1.6, cx + q * 1.7, y + q * 5.8), fill=(24, 25, 28)); d.pieslice((cx - q * 4, y + q * 6.2, cx + q * 4, y + q * 15), 180, 360, fill=(24, 25, 28)); d.rectangle((x0, y1, x1, y1 + 8), fill=(226, 214, 184)); d.rectangle((x0, y, x1, y1), outline=(245, 240, 225), width=8)
    f = F('DejaVuSansMono', int(h * .0235)); yy = y
    while yy < h * .93:
        x = w * .08; lim = w * (.52 if photo and yy < y + h * .36 else .92)
        while x < lim - 20:
            L = r.randint(2, 9) * w * .0165; L = min(L, lim - x)
            if r.random() < .13: d.rectangle((x, yy, x + L, yy + h * .021), fill=(12, 12, 14))
            else: d.text((x, yy), ''.join(r.choice('abcdefghilmnoprstuv') for _ in range(max(1, int(L / (h * .0142))))), fill=(66, 60, 54), font=f)
            x += L + w * .02
        yy += h * .036
        if r.random() < .14: yy += h * .03
    if stamp:
        t = Image.new('RGBA', (w, h), (0, 0, 0, 0)); e = ImageDraw.Draw(t); e.text((w / 2, h / 2), stamp, fill=(176, 24, 20, 215), font=F('DejaVuSans-Bold', int(h * .085)), anchor='mm'); b = e.textbbox((w / 2, h / 2), stamp, font=F('DejaVuSans-Bold', int(h * .085)), anchor='mm'); e.rectangle((b[0] - 22, b[1] - 18, b[2] + 22, b[3] + 18), outline=(176, 24, 20, 215), width=9); im.paste(t.rotate(14), (0, int(h * .12)), t.rotate(14))
    a = np.asarray(im, np.float32) / 255; n = cv2.resize(np.random.default_rng(seed).normal(0, .010, (h // 12, w // 12)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); return image_mat(name, np.clip(a + n[..., None], 0, 1) ** 2.2, 0, .8)


def torn(m, w, h, cells, spread, seed, lift=.0):
    """sheet torn into 6 pieces with irregular edges"""
    r = random.Random(seed); nx, ny = cells; g = {}
    def edge(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in g:
            p, q = np.array(k[0], float), np.array(k[1], float); n = 14; t = np.linspace(0, 1, n)[:, None]; e = p + (q - p) * t; bord = (k[0][0] == k[1][0] and k[0][0] in (0, nx)) or (k[0][1] == k[1][1] and k[0][1] in (0, ny))
            if not bord: nr = np.array((-(q - p)[1], (q - p)[0])); e[1:-1] += np.array([[r.uniform(-.055, .055)] for _ in range(n - 2)]) * nr
            g[k] = e
        return g[k] if (a, b) == k else g[k][::-1]
    res = []
    for i in range(nx):
        for j in range(ny):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; pts = np.concatenate([edge(c[k], c[(k + 1) % 4])[:-1] for k in range(4)]); uv = pts / np.array((nx, ny)); xy = (uv - .5) * np.array((w, h)); mid = xy.mean(0)
            me = bpy.data.meshes.new('t'); n = len(xy); vs = [(*(q - mid), .0) for q in xy]; me.from_pydata(vs, [], [tuple(range(n))]); me.uv_layers.new().data.foreach_set('uv', uv.astype(np.float32).ravel()); me.materials.append(m)
            o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .002; o.rotation_euler = (r.uniform(-.02, .02), r.uniform(-.02, .02), r.uniform(-.13, .13)); o.location = (*(mid * (1 + spread) + np.array((r.uniform(-.02, .02), r.uniform(-.02, .02)))), .012 + lift + .003 * len(res)); res.append(o)
    return res


def desk_scene():
    begin((.006, .009, .016)); w = C('desk', .16, .062, .024, 0, .28, 0, .35, 5); B(6, 4, .1, 0, 0, -.1, w, 0); B(1.9, 1.32, .006, 0, .02, 0, C('blot', .012, .035, .028, 0, .75), .003)


def dossier():
    desk_scene(); fo = C('folder', .46, .30, .14, 0, .75, 0, .3, 20); B(.95, .70, .006, -.05, .06, .006, fo, .002, (0, 0, .05)); face([(-1.05, -.33, .014), (-.55, -.31, .03), (-.57, .41, .03), (-1.08, .39, .014)], fo)
    for o in torn(paper('pg', 1500, 1100, 3, 'S.T.A.R. / GOLDFIRE, P.', True, 'CLASSIFIED'), .86, .63, (3, 2), .16, 5, .004): o.location.x += -.03; o.location.y += .05
    face([(.52, -.42, .010), (.93, -.34, .010), (.82, .20, .010), (.41, .12, .010)], paper('pg2', 900, 1180, 11, 'FIELD REPORT'))
    fpw.ROOT = root((.60, -.13, .034), rad(118), 1.9); fpw.model_pistol(); fpw.ROOT.rotation_euler = (0, rad(90), rad(118)); root()
    # cup, pen, lamp
    Z(.085, .0, .15, 'black', -.70, -.42); Z(.074, .148, .1505, C('cof', .03, .012, .005, 0, .1), -.70, -.42, bev=0); R(.052, .013, -.79, -.42, .08, 'black', (math.pi / 2, 0, 0)); T([(.10, -.50, .012), (.42, -.44, .012)], .010, 'gold')
    light('SPOT', 105, (-.62, .95, 1.55), (-.05, 0, 0), (1, .70, .38), .06, 74, .5); light('AREA', 9, (1.6, 1.2, 1.2), (.2, 0, 0), (.35, .55, 1), .8); light('AREA', 2, (0, -1.5, 1.4), (0, 0, 0), (.6, .75, 1), .6)
    a, z = shoot('dossier', (.10, -.95, 1.22), (.02, .0, 0), 50, spp=60, dof=(1.42, 5.6), bloom=.25, gain=1.2, vig=.55, contrast=1.05)
    save('story_dossier', a)


# ------------------------------------------------------------------ 6. the equipment
LAY = [('rifle', -.30, .235, 6, 1.0), ('shotgun', -.30, .06, 4, 1.0), ('rail', -.32, -.125, 3, 1.0), ('pistol', .36, .26, -12, 1.25), ('sfp', .36, .05, -8, 1.25), ('knife', .78, .10, 80, 1.2), ('crossbow', .40, -.25, -4, 1.0), ('grenade', .76, -.07, 0, 1.2), ('grenade', .88, -.05, 40, 1.2)]


def lay_weapon(k, x, y, a, s):
    r = root((0, 0, 0), 0, 1); before = set(bpy.data.objects); fpw.TAG.clear(); fpw.MODELS[k](); new = [o for o in set(bpy.data.objects) - before]
    for t in ('flash', 'slack', 'shell'):
        for o in fpw.TAG.get(t, []): o.hide_render = True; new = [q for q in new if q is not o]
    bpy.context.view_layer.update(); r.scale = (s, s, s)
    r.rotation_euler = (0, 0, 0) if k == 'grenade' else ((rad(90), 0, rad(a)) if k == 'knife' else (rad(90) if k == 'crossbow' and False else 0, rad(90) if k != 'crossbow' else 0, rad(a + 90)))
    bpy.context.view_layer.update(); P_ = np.array([tuple(o.matrix_world @ V(c)) for o in new if o.type == 'MESH' for c in o.bound_box]); lo, hi = P_.min(0), P_.max(0)
    r.location = (x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, .012 - lo[2]); return new


def arsenal():
    begin((.006, .009, .016)); B(6, 4, .1, 0, 0, -.1, C('tbl', .035, .04, .048, .7, .35, 0, .3, 6), 0); B(2.1, .86, .02, .18, .03, -.012, C('foam', .012, .013, .015, 0, .95, 0, .8, 60), .01)
    for x in (-.90, 1.26): B(.02, .90, .05, x, .03, -.012, 'steel', .006)
    for y in (-.42, .48): B(2.18, .02, .05, .18, y, -.012, 'steel', .006)
    for q in LAY: lay_weapon(*q)
    root(); light('AREA', 15, (-.9, .8, 1.1), (0, 0, 0), (1, .84, .62), .5); light('AREA', 11, (1.5, .5, .8), (.3, 0, 0), (.35, .62, 1), .4); light('AREA', 5, (.2, -1.1, .9), (.2, 0, 0), (.8, .9, 1), .5)
    a, z = shoot('arsenal', (.14, -.98, 1.12), (.17, -.02, 0), 60, spp=60, bloom=.3, gain=1.35, vig=.55, contrast=1.08)
    save('story_arsenal', a)


# ------------------------------------------------------------------ 7. Villa Goldfire, night and dawn
def villa_scene(dawn):
    begin((.10, .055, .045) if dawn else (.008, .013, .030)); water(500, 100, 0, (.012, .014, .02) if dawn else (.003, .008, .016), .8, .55, .08)
    rk = C('rock', .10, .09, .08, 0, .95, 0, 1, 1.5); wl = C('vwall', .62, .55, .44, 0, .8); rf = C('roof', .22, .08, .045, 0, .8); lit = C('vl', 1, .62, .24, 0, .5, 9)
    rt = bpy.data.textures.new('rt', 'VORONOI'); rt.noise_scale = 1.9; rng = random.Random(4)
    for i in range(190):
        a, d = rng.random() * 6.28, rng.random() ** .6; x, y = 8 + math.cos(a) * d * 25, 74 + math.sin(a) * d * 13; h = 8.4 * (1 - d ** 2.2) + rng.uniform(-.6, .6)
        if h > .1: o = S(rng.uniform(2.5, 5), x, y, h - 3.2, rk, (1.15, 1, .85)); o.rotation_euler = (rng.random() * 3, rng.random() * 3, 0); md = o.modifiers.new('d', 'DISPLACE'); md.texture = rt; md.strength = 1.5; md.texture_coords = 'GLOBAL'
    q = root((8, 72, 7.4)); B(26, 14, 2.0, 0, 0, -1.6, 'stone', .1); B(15, 7, 5.4, 0, 0, 0, wl, .05); B(7, 6, 4, -10.5, .2, 0, wl, .05); B(7, 6, 4, 10.5, .2, 0, wl, .05); B(4.6, 4.6, 9.4, 4.4, 2, 0, wl, .05)
    for w, d, x, y, z in ((16, 8, 0, 0, 5.4), (7.6, 6.6, -10.5, .2, 4), (7.6, 6.6, 10.5, .2, 4), (5.4, 5.4, 4.4, 2, 9.4)): fpw.cyl(.72, 0, 1.7 if w > 10 else 1.3, rf, r2=.12 if w > 10 else .02, axis='Z', seg=4, bev=0).matrix_basis = __import__('mathutils').Matrix.Translation((x, y, z)) @ __import__('mathutils').Matrix.Diagonal((w, d, 1, 1)) @ __import__('mathutils').Matrix.Rotation(math.pi / 4, 4, 'Z')
    for x in (-6, -3.6, -1.2, 1.2, 3.6, 6):
        for z in (.5, 3.1):
            if dawn and rng.random() < .5: continue
            B(1.0, .1, 1.7, x, -3.52, z, lit, 0)
    for x in (-12.4, -10.5, -8.6, 8.6, 10.5, 12.4): B(1.0, .1, 1.8, x, -2.82, .7, lit if not dawn or x > 9 else 'glass', 0)
    for x in (3.4, 5.4): B(.7, .1, 1.3, x, -.32, 7.3, lit, 0)
    for x in np.arange(-6.6, 6.7, 1.65): Z(.18, 0, 2.6, 'marble', x, -5.0)
    B(14, 2.2, .3, 0, -4.4, 2.6, 'marble', .02); star(1.0, 6.9, -3.9, C('sg', 1, .6, .15, .4, .3, 3), t=.2)
    for x in (-12, -9, 9, 12.5, -15, 15.5): fpw.cyl(.62, -.8, rng.uniform(4, 6), P('leaf'), r2=.05, axis='Z', x=x, z=-6 + rng.uniform(-.8, .8), seg=14)
    for x in np.arange(-12, 12.1, 3): S(.16, x, -7.0, .7, lit); light('POINT', 60, (8 + x, 64.6, 8.4), None, (1, .65, .3), .2)
    light('AREA', 900, (8, 58, 9), (8, 72, 11), (1, .62, .30), 8); root()
    for i in range(16): B(1.6, 1.2, .5, 3.6 + math.sin(i * .55) * 1.6, 56.5 + i * .55, i * .48, 'stone', .03)
    B(1.5, 9, .22, 3.4, 52, .55, 'dwood', .02); [Z(.1, -1, .6, 'dwood', 3.4 + s * .65, y) for y in (48, 50.5, 53, 55.5) for s in (-1, 1)]; S(.17, 3.4, 47.7, 1.5, lit); light('POINT', 90, (3.4, 47.6, 1.9), None, (1, .65, .3), .2)
    return q


def person(col=(.012, .013, .017), hair=(.05, .03, .02)):
    fpw.meta('u', C('suit', *col, 0, .6), []) if hasattr(fpw, 'meta') else None
    pr.meta('body', C('suit', *col, 0, .6), [(0, 0, .30, (.13, .10, .18)), (0, 0, .52, (.17, .11, .12)), ((-.19, 0, .56), (-.22, -.12, .34), (.055, .045)), ((.19, 0, .56), (.23, -.10, .34), (.055, .045))], .02); S(.082, 0, 0, .74, C('skin', .38, .20, .13, 0, .6)); S(.086, 0, .018, .765, C('hair', *hair, 0, .7)); 


def villa():
    villa_scene(False); put(pr.motorboat, (-.9, 12.5, -.12), rad(83), 3.0); put(person, (-.92, 12.0, .42), rad(180), 1.0)
    light('SUN', .55, (-30, 160, 60), (0, 0, 0), (.55, .70, 1), .02); light('AREA', 26, (-3.5, 9, 3), (-.9, 12.5, .3), (.5, .7, 1), 1.5).visible_glossy = False; light('POINT', 16, (-.7, 13.9, .9), None, (1, .3, .2), .1)
    a, z = shoot('villa', (-2.6, 2.6, 2.5), (3.6, 60, 5.2), 48, dens=.0030, fog=(.05, .07, .14), bloom=.8, gain=1.35, sat=1.1, vig=.35)
    m = ((z > 390) * 1.0).astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), .8); a = stars(a, m); save('story_villa', np.clip(moon(a, .20, .17, .055, mask=m), 0, 1))


def dawn():
    q = villa_scene(True)
    FL = ((9, 69, 12.6, 2.6), (6.2, 69, 12.6, 1.8), (12.4, 72, 16.6, 3.2), (18.5, 69, 11.2, 2.2), (3.5, 68.4, 9.6, 1.2))
    light('POINT', 9000, (10, 66, 17), None, (1, .42, .12), 2); put(pr.motorboat, (-1.0, 13.0, -.10), rad(-68), 3.0); put(person, (-1.05, 13.4, .42), rad(10), 1.0)
    light('SUN', 2.2, (-110, 160, 16), (0, 0, 0), (1, .55, .30), .03); light('AREA', 60, (-5, 8, 3), (-1, 13, .5), (1, .72, .5), 2).visible_glossy = False
    a, z = shoot('dawn', (-3.4, 2.4, 2.5), (3.4, 60, 6.0), 48, dens=.0042, fog=(.30, .17, .13), bloom=.7, gain=1.15, sat=1.12, vig=.35)
    h, w = a.shape[:2]; m = cv2.GaussianBlur((z > 390).astype(np.float32), (0, 0), .8); yy, xx = np.mgrid[0:1:h * 1j, 0:1:w * 1j]
    t = np.clip(yy / .62, 0, 1)[..., None]; sky = np.array((.20, .24, .40)) * (1 - t) + np.array((1.0, .55, .28)) * t ** 1.4 + np.exp(-(((xx - .06) / .32) ** 2 + ((yy - .60) / .22) ** 2))[..., None] * np.array((.5, .32, .12))
    n = np.zeros((h, w), np.float32); r = np.random.default_rng(6)          # low clouds and smoke
    for k, c in ((4, .5), (9, .3), (22, .2)): n += cv2.resize(r.random((k, k * 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * c
    sky = sky * (.80 + .45 * n[..., None]); a = a * (1 - m[..., None]) + sky * m[..., None]
    s = np.zeros((h, w), np.float32)
    for i in range(26): t_ = i / 25; cv2.circle(s, (int((.61 + .16 * t_ + .012 * math.sin(i * 1.9)) * w), int((.20 - .26 * t_ ** .8) * h)), int((.018 + .055 * t_) * h), float(.78 - .5 * t_), -1, cv2.LINE_AA)
    s = cv2.GaussianBlur(s, (0, 0), h * .014) * (.55 + .8 * n); a = a * (1 - s[..., None] * .85) + np.array((.10, .07, .07)) * s[..., None] * .85
    from bpy_extras.object_utils import world_to_camera_view as wc
    sc = bpy.context.scene; f = np.zeros((h, w), np.float32); r2 = np.random.default_rng(3); tb = cv2.resize(r2.random((60, 90)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    for X, Y, Z_, H_ in FL:                        # flames: tongues of light with wavy edges
        c0, c1 = wc(sc, sc.camera, V((X, Y, Z_))), wc(sc, sc.camera, V((X, Y, Z_ + H_))); px, y0_, y1_ = c0.x, 1 - c0.y, 1 - c1.y; tt = (y0_ - yy) / (y0_ - y1_); wd = (y0_ - y1_) * h / w * .50
        f = np.maximum(f, np.clip(1.25 - np.abs(xx - px + (tb - .5) * .012) / (wd * np.clip(1.15 - tt, .02, 9) ** .9) - np.clip(tt - .55, 0, 9) * 1.5 * tb * 2, 0, 1) * (tt > -.12))
    f = cv2.GaussianBlur(f, (0, 0), h / 420); a = a * (1 - f[..., None] * .9) + f[..., None] * np.array((1.25, .55, .14)) + np.clip(f - .55, 0, 1)[..., None] * np.array((.3, .8, .7)) + cv2.GaussianBlur(f, (0, 0), h * .03)[..., None] * np.array((.8, .30, .06))
    save('story_dawn', np.clip(a, 0, 1))


# ------------------------------------------------------------------ weapon profiles
def icons():
    for k in ('pistol', 'sfp', 'rifle', 'ion', 'pdu', 'knife', 'crossbow', 'grenade', 'shotgun', 'rail', 'rotary'):
        sc = begin((.35, .38, .45), .55); new = lay_weapon(k, 0, 0, 0, 1.0); r = fpw.ROOT; r.location = (0, 0, 0); r.rotation_euler = (0, 0, 0) if k != 'knife' else (rad(-90), 0, 0); bpy.context.view_layer.update()
        if k == 'crossbow': r.rotation_euler = (rad(14), 0, rad(-28)); bpy.context.view_layer.update()
        P_ = np.array([tuple(o.matrix_world @ v.co) for o in new if o.type == 'MESH' for v in o.data.vertices]); lo, hi = P_.min(0), P_.max(0); c = (lo + hi) / 2
        cd = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cd); sc.collection.objects.link(o); sc.camera = o; cd.type = 'ORTHO'; o.location = (c[0] + 3, c[1], c[2]); o.rotation_euler = (math.pi / 2, 0, math.pi / 2); cd.clip_end = 20
        cd.ortho_scale = max((hi[1] - lo[1]) * 1.05, (hi[2] - lo[2]) * 2.1)
        light('AREA', 60, (2.0, c[1] - .8, c[2] + 1.6), c, (1, .92, .8), 1.0); light('AREA', 26, (1.6, c[1] + 1.4, c[2] + .2), c, (.6, .78, 1), .8); light('AREA', 22, (-1.0, c[1], c[2] + 1.6), c, (.8, .9, 1), .6)
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = 512, 256; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
        p = os.path.join(ma.HD, f'icon_{k}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        a = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; a[..., :3] = np.clip(a[..., :3] * 1.55, 0, 1) ** .82; a = np.round(a * 63) / 63; cv2.imwrite(p, (a * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print('icon', k, flush=True)


if __name__ == '__main__':
    w = [x for x in sys.argv[1:] if not x.startswith('--')]
    for n in (w[0].split(',') if w else ['city', 'institute', 'lab', 'fortress', 'dossier', 'arsenal', 'villa', 'dawn', 'icons']): globals()[n]()
