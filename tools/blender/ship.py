import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
job = json.loads(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, col, metal, rough, emit=None, strength=0.0, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col + (1,)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = emit + (1,); b.inputs['Emission Strength'].default_value = strength
    if transmission:
        b.inputs['Transmission Weight'].default_value = transmission
    try: b.inputs['Coat Weight'].default_value = 0.4
    except Exception: pass
    return m
HULL = mat('hull', (0.09, 0.10, 0.12), 0.85, 0.32)
_nt = HULL.node_tree; _br = _nt.nodes.new('ShaderNodeTexBrick'); _br.inputs['Scale'].default_value = 1.2
_br.inputs['Mortar Size'].default_value = 0.008; _br.inputs['Color1'].default_value = (1,1,1,1); _br.inputs['Color2'].default_value = (0.9,0.9,0.9,1)
_br.inputs['Mortar'].default_value = (0,0,0,1)
_tc = _nt.nodes.new('ShaderNodeTexCoord'); _nt.links.new(_tc.outputs['Object'], _br.inputs['Vector'])
_bp = _nt.nodes.new('ShaderNodeBump'); _bp.inputs['Strength'].default_value = 0.35; _bp.inputs['Distance'].default_value = 0.01
_nt.links.new(_br.outputs['Fac'], _bp.inputs['Height']); _nt.links.new(_bp.outputs['Normal'], _nt.nodes['Principled BSDF'].inputs['Normal'])
_mx = _nt.nodes.new('ShaderNodeMix'); _mx.data_type='RGBA'; _nt.links.new(_br.outputs['Fac'], _mx.inputs[0])
_mx.inputs[6].default_value=(0.03,0.03,0.035,1); _mx.inputs[7].default_value=(0.09,0.10,0.12,1)
_nt.links.new(_mx.outputs[2], _nt.nodes['Principled BSDF'].inputs['Base Color'])
DARK = mat('dark', (0.025, 0.027, 0.03), 0.7, 0.45)
ORNG = mat('orange', (0.85, 0.30, 0.04), 0.3, 0.35)
GLAS = mat('glass', (0.02, 0.05, 0.07), 0.0, 0.03, transmission=0.0)
GLOW = mat('glow', (0.3, 0.6, 1.0), 0.0, 0.5, (0.35, 0.65, 1.0), 5.0)
LITE = mat('lite', (1, 0.3, 0.2), 0, 0.5, (1.0, 0.25, 0.15), 30.0)
LITG = mat('liteg', (0.2, 1, 0.3), 0, 0.5, (0.2, 1.0, 0.35), 30.0)

def loft(name, sections, m, sub=2):
    """sections: list of (y, half_w, half_h, z_off, n_exp) superellisse"""
    bm = bmesh.new(); N = 32; rings = []
    for y, w, h, z, e in sections:
        ring = []
        for i in range(N):
            a = 2 * math.pi * i / N
            c, s = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(c) ** (2 / e), c); zz = h * math.copysign(abs(s) ** (2 / e), s)
            ring.append(bm.verts.new((x, y, z + zz)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(N):
            bm.faces.new((r0[i], r0[(i + 1) % N], r1[(i + 1) % N], r1[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.modifiers.new('s', 'SUBSURF').levels = sub; o.modifiers['s'].render_levels = sub
    o.data.materials.append(m); 
    for p in o.data.polygons: p.use_smooth = True
    return o

def poly_wing(name, pts, thick, m, mirror=True, z=0.0, dihedral=0.0):
    bm = bmesh.new()
    top = [bm.verts.new((x, y, z + thick / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, z - thick / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        bm.faces.new((top[i], bot[i], bot[(i + 1) % n], top[(i + 1) % n]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    b = o.modifiers.new('b', 'BEVEL'); b.width = 0.03; b.segments = 3
    if mirror:
        mm = o.modifiers.new('m', 'MIRROR'); mm.use_axis[0] = True
    o.rotation_euler = (0, dihedral, 0)
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o

# fusoliera: muso affilato -> abitacolo -> corpo -> motori (lunghezza ~ 9 m, asse +Y avanti)
loft('fuselage', [
    (4.6, 0.03, 0.02, 0.05, 2.0), (4.2, 0.22, 0.14, 0.04, 2.2), (3.4, 0.50, 0.30, 0.05, 2.4),
    (2.4, 0.78, 0.45, 0.08, 2.6), (1.0, 0.95, 0.55, 0.08, 2.8), (-1.0, 1.0, 0.55, 0.05, 3.0),
    (-2.8, 0.95, 0.50, 0.02, 3.0), (-3.6, 0.85, 0.42, 0.0, 3.0), (-3.8, 0.80, 0.38, 0.0, 3.0)], HULL)
# tettuccio
c = loft('canopy', [(3.3, 0.02, 0.02, 0.33, 2), (2.9, 0.30, 0.16, 0.42, 2), (2.0, 0.42, 0.26, 0.50, 2),
                    (1.0, 0.40, 0.24, 0.52, 2), (0.3, 0.25, 0.12, 0.50, 2), (0.0, 0.02, 0.02, 0.45, 2)], GLAS)
# cornice del tettuccio
loft('canopy_frame', [(1.55, 0.43, 0.27, 0.51, 2), (1.45, 0.43, 0.27, 0.51, 2)], DARK, 1)
# ali a freccia
poly_wing('wing', [(0.7, 1.2), (4.6, -1.6), (4.8, -2.4), (4.3, -2.6), (0.7, -2.2)], 0.12, HULL, z=-0.05, dihedral=0.0)
poly_wing('wing_stripe', [(3.2, -0.55), (4.65, -1.75), (4.72, -2.05), (3.0, -0.95)], 0.13, ORNG, z=-0.05)
# derive verticali inclinate
for sgn in (-1, 1):
    f = poly_wing(f'fin{sgn}', [(0, -1.6), (0, -3.7), (1.3 * sgn, -3.9), (1.35 * sgn, -3.3)], 0.08, HULL, mirror=False)
    f.rotation_euler = (0, -math.radians(70) * sgn, 0); f.location = (0.6 * sgn, 0, 0.3)
# gondole motori
for sgn in (-1, 1):
    o = loft(f'nacelle{sgn}', [(-0.4, 0.05, 0.05, 0, 2), (-0.6, 0.34, 0.30, 0, 2), (-1.5, 0.40, 0.36, 0, 2),
                                 (-3.9, 0.40, 0.36, 0, 2), (-4.15, 0.36, 0.32, 0, 2)], HULL)
    o.location = (1.25 * sgn, 0, -0.15)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.30, depth=0.12, location=(1.25 * sgn, -4.18, -0.15), rotation=(math.pi / 2, 0, 0), vertices=48)
    g = bpy.context.object; g.data.materials.append(GLOW)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.33, minor_radius=0.04, location=(1.25 * sgn, -4.16, -0.15), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(DARK)
    # prese d'aria
    loft(f'intake{sgn}', [(0.2, 0.02, 0.02, 0, 2), (-0.1, 0.22, 0.16, 0, 3), (-0.9, 0.22, 0.16, 0, 3)], DARK, 1).location = (0.95 * sgn, 0, 0.25)
# motore centrale
bpy.ops.mesh.primitive_cylinder_add(radius=0.34, depth=0.1, location=(0, -3.85, 0.0), rotation=(math.pi / 2, 0, 0), vertices=48)
bpy.context.object.data.materials.append(GLOW)
# striscia arancione sul dorso
loft('spine', [(1.0, 0.10, 0.05, 0.60, 2.5), (-2.8, 0.10, 0.05, 0.50, 2.5), (-3.5, 0.06, 0.03, 0.40, 2.5)], ORNG, 1)
# luci di navigazione
for sgn, m in ((-1, LITE), (1, LITG)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(4.75 * sgn, -2.3, -0.05)); bpy.context.object.data.materials.append(m)
# cannoni sotto le ali
for sgn in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=1.6, location=(2.2 * sgn, 0.5, -0.2), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(DARK)

# --- mondo e luci
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
bg.inputs[0].default_value = job.get('sky', (0.004, 0.005, 0.01, 1)); bg.inputs[1].default_value = 1.0
def sun(e, rot, col):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = col; l.angle = 0.02
    o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = rot
sun(4.0, (math.radians(50), math.radians(30), math.radians(-40)), (1.0, 0.93, 0.85))
sun(1.5, (math.radians(120), math.radians(-60), math.radians(160)), (0.4, 0.55, 1.0))
# camera
cd = bpy.data.cameras.new('c'); cd.lens = job.get('lens', 50); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam)
cam.location = Vector(job['cam']); t = Vector(job.get('target', (0, 0, 0)))
cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.samples = job.get('samples', 48); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = job['res']
sc.render.film_transparent = True; sc.view_settings.view_transform = 'AgX'
sc.render.filepath = job['out']; bpy.ops.render.render(write_still=True); print('SHIP_OK')
