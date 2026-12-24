"""Armi in prima persona v2: inquadratura da tiratore, canna verso il centro dello schermo,
mani guantate e avambracci con manica.

Tutte le coordinate sono nello spazio occhio (cm): x destra, y su, z avanti.
L'asse delle armi e' x = 0, parallelo allo sguardo: la canna converge al centro.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import math
import os
import sys

import numpy as np

sys.argv = ['x', paths.GFX, paths.VGAPAL]
import gen_models as gm
from sdf2 import G, quantize, save_bsm, render_view, hand, look_at_matrix, project, VIEW_W, VIEW_H
from sdf_render import rot_x, rot_y, rot_z, sd_round_box, sd_capsule, sd_cyl_z, sd_tapered_capsule

POLY = (46, 48, 54)
POLY_L = (70, 72, 80)
METAL = (92, 96, 106)
METAL_L = (150, 154, 164)
STEEL = (175, 180, 190)
TEAL, TEAL_D = (20, 150, 150), (6, 96, 98)
ORANGE, RED = (210, 120, 40), (190, 40, 36)
CYAN, WHITE_HOT, YELLOW = (90, 235, 255), (255, 255, 230), (255, 220, 90)


def box(b, r):
    return lambda p: sd_round_box(p, b, r)


def cyl(r, z0, z1):
    return lambda p: sd_cyl_z(p, r, z0, z1)


def sphere(r):
    return lambda p: np.linalg.norm(p, axis=-1) - r


def S(fn, color, spec=0.3, shine=24, pos=(0, 0, 0), rot=None, **kw):
    return G(fn, color, spec, shine, pos, rot, **kw)


def MAG(s, shape):
    """Parte del caricatore: esclusa dagli sprite "senza caricatore" per l'animazione di ricarica."""
    shape.mag = True
    s.append(shape)
    return shape


def flash(s, pts, size, core=WHITE_HOT, glow=YELLOW):
    for (x, y, z) in pts:
        s.append(S(sphere(size), core, emissive=True, pos=(x, y, z)))
        for k in range(8):
            a = k * math.pi / 4 + 0.3
            L = size * (2.2 if k % 2 else 1.5)
            s.append(S(lambda p, a=a, L=L: sd_capsule(p, (0, 0, 0), (math.cos(a) * L, math.sin(a) * L, 0.4 * L), size * 0.3),
                       glow, emissive=True, pos=(x, y, z)))


# --- mani standard -------------------------------------------------------------------
USE_BLENDER_ARMS = True


def marker(s, kind, pos, **info):
    m = S(lambda p: np.full(len(p), 1e9), (0, 0, 0), pos=pos)
    m.marker = kind
    m.info = info
    s.append(m)


def right_grip(s, gx, gy, gz, **info):
    if USE_BLENDER_ARMS:
        marker(s, 'right', (gx, gy, gz), **info)
        return
    _right_grip_sdf(s, gx, gy, gz)


def _right_grip_sdf(s, gx, gy, gz):
    """Mano destra sull'impugnatura a pistola: palmo a destra, dita attorno al davanti."""
    M = look_at_matrix((-0.1, 0.12, 1.0), (1.0, 0.1, -0.25))
    hand(s, 'rh', M, (gx + 2.5, gy, gz - 1.6), curl=1.1, thumb='wrap',
         forearm_world=(0.35, -0.55, -1.0), forearm_len=45)


def left_support(s, x, y_bottom, z, curl=0.95):
    if USE_BLENDER_ARMS:
        marker(s, 'left', (x, y_bottom, z), mode='under')
        return
    _left_support_sdf(s, x, y_bottom, z, curl)


def _left_support_sdf(s, x, y_bottom, z, curl=0.95):
    """Mano sinistra sotto il paramano (y_bottom = fondo del paramano): palmo in su,
    dita che salgono sul fianco destro, pollice lungo il fianco sinistro."""
    M = look_at_matrix((1.0, 0.1, 0.3), (0.0, -1.0, 0.05))
    hand(s, 'lh', M, (x - 2.0, y_bottom - 1.6, z), curl=curl, thumb='straight', left=True,
         forearm_world=(-0.42, -0.8, -0.45), forearm_len=50)


def pistol_support(s, gx, gy, gz):
    if USE_BLENDER_ARMS:
        marker(s, 'left', (gx, gy, gz), mode='pistol')
        return
    _pistol_support_sdf(s, gx, gy, gz)


def _pistol_support_sdf(s, gx, gy, gz):
    """Mano sinistra che avvolge la destra sull'impugnatura (presa a due mani)."""
    M = look_at_matrix((0.15, 0.1, 1.0), (-1.0, 0.15, -0.3))
    hand(s, 'lh', M, (gx - 2.7, gy - 1.2, gz - 0.6), curl=1.15, thumb='straight', left=True,
         forearm_world=(-0.4, -0.55, -1.0), forearm_len=45)


def left_foregrip(s, x, y, z):
    if USE_BLENDER_ARMS:
        marker(s, 'left', (x, y, z), mode='grip')
        return
    _left_foregrip_sdf(s, x, y, z)


def _left_foregrip_sdf(s, x, y, z):
    """Mano sinistra su un'impugnatura anteriore verticale."""
    M = look_at_matrix((0.12, 0.15, 1.0), (-1.0, 0.1, -0.2))
    hand(s, 'lh', M, (x - 2.5, y, z - 1.6), curl=1.1, thumb='straight', left=True,
         forearm_world=(-0.45, -0.6, -0.9), forearm_len=50)


# --- armi ------------------------------------------------------------------------------
Y0 = -9.0   # altezza dell'asse delle armi lunghe sotto l'occhio


def rifle(fire=0.0):
    s, y = [], Y0
    # castello superiore e inferiore
    s.append(S(box((2.4, 1.8, 9.5), 0.5), TEAL_D, 0.35, 30, pos=(0, y + 0.6, 31)))
    s.append(S(box((2.2, 1.6, 8.5), 0.4), POLY, 0.25, 20, pos=(0, y - 2.4, 31)))
    s.append(S(box((2.45, 0.35, 8.0), 0.1), ORANGE, 0.4, 20, pos=(0, y - 0.95, 31)))
    s.append(S(box((0.4, 0.9, 2.2), 0.1), METAL_L, 0.6, 40, pos=(2.45, y + 0.5, 30)))  # finestra di espulsione
    # paramano ventilato
    s.append(S(box((2.1, 2.1, 8.5), 0.6), METAL, 0.45, 30, pos=(0, y + 0.0, 48)))
    for k in range(5):
        for sd in (-1, 1):
            s.append(S(box((0.6, 0.6, 0.7), 0.1), METAL, pos=(sd * 2.1, y + 0.3, 43 + k * 2.6), subtract=True))
        s.append(S(box((0.7, 0.6, 0.7), 0.1), METAL, pos=(0, y + 2.1, 43 + k * 2.6), subtract=True))
    s.append(S(cyl(0.75, 55, 66), STEEL, 0.7, 60, pos=(0, y + 0.2, 0)))                 # canna
    s.append(S(cyl(1.3, 63, 68), METAL_L, 0.6, 40, pos=(0, y + 0.2, 0)))                # spegnifiamma
    for k in range(4):
        s.append(S(box((0.25, 1.6, 0.8), 0.05), METAL, pos=(0, y + 0.2, 64 + k * 1.1), rot=rot_z(k * 0.8), subtract=True))
    s.append(S(cyl(0.65, 66, 68.2), (14, 14, 18), 0.1, pos=(0, y + 0.2, 0)))
    s.append(S(box((0.9, 0.35, 14.0), 0.05), POLY, 0.3, pos=(0, y + 2.6, 36)))          # binario
    for k in range(9):
        s.append(S(box((1.0, 0.2, 0.35), 0.05), POLY, pos=(0, y + 2.95, 25 + k * 2.6)))
    s.append(S(box((1.4, 1.1, 1.8), 0.35), POLY, 0.3, pos=(0, y + 3.9, 29)))            # mirino olografico
    s.append(S(box((1.05, 0.75, 0.12), 0.05), (80, 140, 170), 0.9, 80, pos=(0, y + 4.1, 27.3)))
    s.append(S(sphere(0.2), (255, 50, 40), emissive=True, pos=(0, y + 4.1, 27.2)))
    s.append(S(box((0.35, 1.0, 0.4), 0.1), METAL, pos=(0, y + 3.3, 56)))                # mirino anteriore
    MAG(s, S(box((1.4, 4.2, 2.1), 0.3), POLY, 0.2, pos=(0, y - 6.5, 37), rot=rot_x(0.25)))   # caricatore
    MAG(s, S(box((0.3, 3.0, 0.3), 0.05), CYAN, emissive=True, pos=(1.45, y - 6.3, 37), rot=rot_x(0.25)))
    s.append(S(box((1.3, 3.6, 1.9), 0.6), POLY, 0.15, pos=(0, y - 6.2, 25.0), rot=rot_x(-0.3)))  # impugnatura
    right_grip(s, 0, y - 5.2, 25.0)
    left_support(s, 0, y - 2.1, 42)
    if fire:
        flash(s, [(0, y + 0.2, 69.5)], 2.8 * fire)
    return s


# ------------------------------------------------------------------------------------
# Modelli delle altre armi: riuso la geometria gia' approvata (senza le vecchie mani)
# ------------------------------------------------------------------------------------
def _load_old():
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_guns.py')).read()
    head = src[:src.index('ONLY0 = False')]
    head = head.replace("import gen_models as gm", "import gen_models as gm_old")
    head = head.replace("gm.", "gm_old.")
    shop = src[src.index('def shotgun_scene'):src.index('def single(')]
    ns = {}
    exec(head + shop, ns)
    old_pm = ns['gm_old']
    ns['_skip'] = {tuple(old_pm.GLOVE), tuple(old_pm.GLOVE_D)}
    return ns


OLD = _load_old()
OLD_PM = sys.modules['gen_models']


K_OLD = 1.35


def P(x, y, z, dy=0.0, dz=0.0):
    """Punto del vecchio modello -> spazio occhio (scala e traslazione di old_gun)."""
    return (K_OLD * x, Y0 + dy + K_OLD * y, 22.0 + dz + K_OLD * z)


def old_gun(fn_name, *args, dy=0.0, dz=0.0):
    """Arma dal vecchio generatore: tolte le mani, ingrandita e portata sull'asse delle armi."""
    shapes = OLD[fn_name](*args)
    keep = []
    for sh in shapes:
        c = tuple(int(round(v * 255)) for v in sh.color)
        if c in OLD['_skip']:
            continue
        f0 = sh.fn
        sh.fn = lambda p, f0=f0: f0(p / K_OLD) * K_OLD
        sh.pos = sh.pos * K_OLD + np.array([0.0, Y0 + dy, 22.0 + dz])
        keep.append(sh)
    return keep


def sfp(fire=0.0):
    s = old_gun('sfp_scene', fire, dy=1.0, dz=2.0)
    gx, gy, gz = P(0, -5.6, 1.2, 1.0, 2.0)
    MAG(s, S(box((1.1, 3.6, 1.5), 0.25), (48, 50, 58), 0.4, 24, pos=(gx, gy - 1.6, gz)))
    MAG(s, S(box((1.35, 0.35, 1.75), 0.1), (90, 94, 104), 0.5, 30, pos=(gx, gy - 5.2, gz)))
    right_grip(s, gx, gy, gz)
    pistol_support(s, gx, gy, gz)
    return s


def ion(fire=0.0):
    """Dual Neutron Disruptor: due canne affiancate con bobine luminose."""
    s, y = [], Y0
    s.append(S(box((3.0, 1.9, 8.0), 0.6), TEAL_D, 0.35, 30, pos=(0, y - 0.2, 29)))         # corpo
    s.append(S(box((3.05, 0.35, 7.0), 0.1), (40, 40, 48), 0.4, 20, pos=(0, y + 1.0, 29)))
    s.append(S(box((1.3, 1.0, 3.0), 0.3), POLY, 0.3, pos=(0, y + 2.2, 26)))               # modulo energia
    s.append(S(sphere(0.3), (60, 255, 120), emissive=True, pos=(0, y + 2.6, 24.6)))
    s.append(S(box((2.6, 1.6, 7.0), 0.5), POLY_L, 0.3, 20, pos=(0, y - 2.0, 44)))         # paramano
    for sd in (-1, 1):
        x = sd * 1.7
        s.append(S(cyl(1.05, 33, 62), METAL, 0.55, 40, pos=(x, y + 0.6, 0)))
        s.append(S(cyl(0.6, 61.5, 62.4), (20, 30, 40), 0.3, pos=(x, y + 0.6, 0)))
        for k in range(6):
            z = 37 + k * 4.0
            s.append(S(cyl(1.5, z, z + 1.4), CYAN, emissive=True, pos=(x, y + 0.6, 0)))
            s.append(S(cyl(1.6, z + 1.4, z + 2.0), METAL_L, 0.5, 30, pos=(x, y + 0.6, 0)))
    s.append(S(box((1.3, 3.4, 1.8), 0.6), POLY, 0.15, pos=(0, y - 5.4, 25.0), rot=rot_x(-0.3)))
    MAG(s, S(box((1.5, 3.4, 1.7), 0.35), (40, 44, 52), 0.35, 24, pos=(0, y - 5.0, 33)))        # cella di energia
    MAG(s, S(box((1.55, 2.2, 0.25), 0.05), CYAN, emissive=True, pos=(0, y - 5.4, 31.6)))
    right_grip(s, 0, y - 4.6, 25.0)
    left_support(s, 0, y - 3.6, 44)
    if fire:
        flash(s, [(-1.7, y + 0.6, 63.5), (1.7, y + 0.6, 63.5)], 2.0 * fire, WHITE_HOT, CYAN)
    return s


def pdu(fire=0.0):
    """Plasma Discharge Unit: lanciarazzi al plasma con ugello posteriore e ottica."""
    s, y = [], Y0 - 3.0
    s.append(S(cyl(3.1, 30, 70), TEAL_D, 0.4, 30, pos=(0, y, 0)))                       # tubo
    s.append(S(cyl(2.4, 29, 71), (14, 14, 18), 0.2, pos=(0, y, 0)))
    s.append(S(cyl(3.5, 66, 71), METAL_L, 0.6, 40, pos=(0, y, 0)))                       # bocca
    for z in (40.0, 52.0):
        s.append(S(cyl(3.3, z, z + 1.5), RED, 0.4, 20, pos=(0, y, 0)))
    for k in range(8):                                                                   # alette dell'ugello
        a = k * math.pi / 4
        s.append(S(box((0.25, 0.9, 2.2), 0.05), METAL, 0.5, pos=(math.cos(a) * 3.3, y + math.sin(a) * 3.3, 31),
                   rot=rot_z(a + math.pi / 2)))
    s.append(S(lambda p: sd_cyl_z(p, 3.4, 27.5, 30.0) if True else 0, METAL_L, 0.6, 40, pos=(0, y, 0)))
    s.append(S(cyl(2.6, 27.0, 30.5), (12, 12, 16), 0.2, pos=(0, y, 0)))
    s.append(S(cyl(1.6, 29.0, 29.6), (255, 110, 50), emissive=True, pos=(0, y, 0)))      # plasma nel fondo
    s.append(S(cyl(0.8, 28.6, 29.0), (255, 220, 140), emissive=True, pos=(0, y, 0)))
    # maniglia superiore e ottica
    s.append(S(box((0.7, 0.8, 6.0), 0.3), POLY, 0.3, pos=(0, y + 4.4, 47)))
    for z in (42.0, 52.0):
        s.append(S(box((0.6, 1.2, 0.8), 0.2), POLY, 0.3, pos=(0, y + 3.4, z)))
    s.append(S(box((1.0, 1.1, 3.0), 0.3), POLY, 0.3, pos=(-3.9, y + 2.2, 38)))
    s.append(S(cyl(0.7, 34.8, 35.1), (80, 140, 180), 0.9, 80, pos=(-3.9, y + 2.2, 0)))
    s.append(S(box((0.2, 0.2, 2.0), 0.05), (255, 60, 40), emissive=True, pos=(3.15, y + 0.5, 46)))
    s.append(S(box((1.3, 3.4, 1.8), 0.6), POLY, 0.15, pos=(0, y - 5.6, 36.0), rot=rot_x(-0.3)))
    MAG(s, S(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.3, -2.6, 2.6), (60, 64, 74), 0.5, 30, pos=(0, y - 5.4, 42.0)))  # bombola di plasma
    MAG(s, S(lambda p: sd_cyl_z(p @ rot_x(math.pi / 2).T, 1.35, -0.7, 0.7), (255, 120, 40), emissive=True, pos=(0, y - 6.0, 42.0)))
    right_grip(s, 0, y - 4.8, 36.0)
    add_foregrip(s, y - 2.8, 50.0)
    if fire:
        flash(s, [(0, y, 72.5)], 3.6 * fire, (255, 240, 200), (255, 120, 40))
        s.append(S(sphere(3.0 * fire), (255, 160, 90), emissive=True, pos=(0, y, 26.0)))
    return s


def shotgun(fire=0.0, pump=0.0):
    """Pulse Shotgun: doppia canna con sfiati arancioni e pompa."""
    s, y = [], Y0
    s.append(S(box((2.4, 1.6, 7.5), 0.5), (70, 74, 84), 0.4, 30, pos=(0, y - 0.8, 28)))     # castello basso
    s.append(S(box((2.45, 0.3, 6.5), 0.1), ORANGE, 0.5, 30, pos=(0, y - 0.2, 28)))
    s.append(S(box((1.4, 0.6, 2.5), 0.25), POLY, 0.3, pos=(0, y + 1.0, 30)))             # culatta
    for sd in (-1, 1):
        x = sd * 1.15
        s.append(S(cyl(1.05, 31, 62), METAL, 0.55, 40, pos=(x, y + 1.0, 0)))
        s.append(S(cyl(0.68, 61.5, 62.3), (16, 16, 20), 0.2, pos=(x, y + 1.0, 0)))
        for z in (40.0, 46.0, 52.0, 58.0):
            s.append(S(box((0.3, 0.4, 1.2), 0.05), (255, 140, 40), emissive=True, pos=(sd * 2.2, y + 1.0, z)))
    s.append(S(box((0.4, 0.3, 14.0), 0.05), POLY, 0.3, pos=(0, y + 2.2, 47)))           # bindella
    s.append(S(sphere(0.4), (255, 200, 80), emissive=True, pos=(0, y + 2.6, 60)))       # mirino a fibra
    s.append(S(box((2.3, 1.6, 4.5), 0.6), POLY, 0.2, pos=(0, y - 2.0, 45.0 - pump)))    # pompa
    for k in range(5):
        s.append(S(box((2.4, 1.7, 0.18), 0.05), POLY_L, 0.2, pos=(0, y - 2.0, 42.0 + k * 1.5 - pump)))
    s.append(S(box((1.3, 3.4, 1.8), 0.6), POLY, 0.15, pos=(0, y - 5.4, 24.0), rot=rot_x(-0.3)))
    right_grip(s, 0, y - 4.6, 24.0)
    left_support(s, 0, y - 3.6, 45.0 - pump)
    if fire:
        flash(s, [(-1.15, y + 1.0, 63.5), (1.15, y + 1.0, 63.5)], 2.4 * fire, WHITE_HOT, (255, 140, 40))
    return s


def rail(fire=0.0, charge=0.0):
    """Rail Rifle: due binari d'acciaio con nucleo luminoso e cannocchiale."""
    s, y = [], Y0
    glow = tuple(int(40 + (v - 40) * (0.4 + 0.6 * charge)) for v in CYAN)
    s.append(S(box((2.2, 2.2, 8.0), 0.5), (50, 54, 64), 0.4, 30, pos=(0, y - 0.2, 28)))
    s.append(S(box((2.25, 0.3, 6.0), 0.1), glow, emissive=True, pos=(0, y - 1.0, 28)))
    for sd in (-1, 1):
        s.append(S(box((0.45, 0.7, 14.0), 0.12), STEEL, 0.7, 50, pos=(sd * 1.5, y + 0.6, 49)))
    s.append(S(cyl(0.55, 35, 64), glow, emissive=True, pos=(0, y + 0.6, 0)))
    for z in (38.0, 44.0, 50.0, 56.0, 62.0):
        s.append(S(box((2.1, 0.35, 0.4), 0.05), METAL_L, 0.5, pos=(0, y + 0.6, z)))
    s.append(S(cyl(1.2, 22, 33), POLY, 0.3, pos=(0, y + 3.6, 0)))                      # cannocchiale
    s.append(S(cyl(1.35, 21.5, 23), POLY_L, 0.3, pos=(0, y + 3.6, 0)))
    s.append(S(cyl(0.9, 21.3, 21.5), (60, 130, 170), 0.9, 80, pos=(0, y + 3.6, 0)))
    s.append(S(box((0.5, 0.9, 0.6), 0.1), POLY, pos=(0, y + 2.2, 25)))
    s.append(S(box((0.5, 0.9, 0.6), 0.1), POLY, pos=(0, y + 2.2, 31)))
    s.append(S(box((2.0, 1.5, 6.0), 0.5), POLY_L, 0.25, pos=(0, y - 1.6, 42)))           # paramano sotto i binari
    MAG(s, S(box((1.4, 3.4, 1.6), 0.35), (40, 44, 52), 0.35, 24, pos=(0, y - 4.8, 31.5)))     # cella del raggio
    MAG(s, S(box((1.45, 2.2, 0.22), 0.05), glow, emissive=True, pos=(0, y - 5.2, 30.2)))
    s.append(S(box((1.3, 3.4, 1.8), 0.6), POLY, 0.15, pos=(0, y - 5.4, 24.0), rot=rot_x(-0.3)))
    right_grip(s, 0, y - 4.6, 24.0)
    left_support(s, 0, y - 3.1, 42)
    if fire:
        flash(s, [(0, y + 0.6, 65.5)], 2.0 * fire, WHITE_HOT, CYAN)
    return s


PIST_Y, PIST_Z = Y0 + 5.0, 26.0


def pistol(fire=0.0, slide=0.0):
    s = []
    for sh in OLD_PM.pistol_scene(slide):
        c = tuple(int(round(v * 255)) for v in sh.color)
        if c in (tuple(OLD_PM.GLOVE), tuple(OLD_PM.GLOVE_D)):
            continue
        sh.pos = sh.pos + np.array([0.0, PIST_Y, PIST_Z])
        s.append(sh)
    right_grip(s, 0, PIST_Y - 6.0, PIST_Z + 1.0)
    pistol_support(s, 0, PIST_Y - 6.0, PIST_Z + 1.0)
    if fire:
        flash(s, [(0, PIST_Y - 0.25, PIST_Z + 34.0)], 0.8 * fire, WHITE_HOT, YELLOW)
    return s


def add_foregrip(s, y_top, z, h=3.4):
    """Impugnatura anteriore verticale sotto il paramano."""
    s.append(S(box((0.9, h / 2 + 0.4, 1.1), 0.45), POLY, 0.15, pos=(0, y_top - h / 2, z), rot=rot_x(-0.12)))
    for k in range(3):
        s.append(S(box((0.95, 0.12, 1.15), 0.05), POLY_L, 0.2, pos=(0, y_top - 0.9 - k * 0.9, z), rot=rot_x(-0.12)))
    left_foregrip(s, 0, y_top - h / 2 - 0.2, z)


OUT_DIR = paths.GFX
CAM_PITCH, CAM_FOV, CAM_DY, CAM_DZ = 0.30, 60.0, -9.0, 0.0
FRAME_W, FRAME_H = 200, 110


def shoot(shapes, name, kick=0.0, back=0.0, dy=0.0, dx=0.0, roll=0.0):
    """Applica rinculo/abbassamento, renderizza e salva lo sprite (asse dell'arma al centro)."""
    R = rot_x(-kick) @ rot_z(roll)
    piv = np.array([0, Y0 - 4, 24.0])
    off = np.array([dx, CAM_DY + dy, CAM_DZ - back])
    for sh in shapes:
        sh.pos = (sh.pos - piv) @ R.T + piv + off
        sh.rot = R @ sh.rot
    rgb, a, base = render_with_arms(shapes, name)
    cols = np.nonzero((a >= 0.45).any(axis=0))[0]
    rows = np.nonzero((a >= 0.45).any(axis=1))[0]
    c = FRAME_W // 2
    half = max(c - cols.min(), cols.max() + 1 - c) + 1
    x0, x1 = max(0, c - half), min(FRAME_W, c + half)
    y0 = max(0, rows.min() - 1)
    save_bsm(quantize(rgb[y0:, x0:x1], a[y0:, x0:x1], base=base[y0:, x0:x1]), os.path.join(OUT_DIR, name))
    print(name, x1 - x0, FRAME_H - y0, flush=True)


SS = 3
ARMS_JOB = {'pistol': {'right_offset': (0.008, 0.0, 0.0)}}


def render_with_arms(shapes, name):
    import json
    import subprocess
    marks = [sh for sh in shapes if hasattr(sh, 'marker')]
    geo = [sh for sh in shapes if not hasattr(sh, 'marker')]
    W, H = FRAME_W * SS, FRAME_H * SS
    col, hit, t, base = render_view(geo, 0, 0, FRAME_W, FRAME_H, ss=SS, pitch=CAM_PITCH, vw=FRAME_W, vh=FRAME_H,
                                    hfov=CAM_FOV, raw=True)
    alpha = hit.astype(float)
    if marks:
        right = [m for m in marks if m.marker == 'right']
        left = [m for m in marks if m.marker == 'left']
        job = dict(res=[W, H], pitch=CAM_PITCH, hfov=CAM_FOV, pixel_aspect=1.2,
                   right=[float(v) for v in right[0].pos], out=f'/tmp/arms_{name}')
        if not np.allclose(right[0].rot, np.eye(3)):
            job['right_rot'] = right[0].rot.tolist()
        job.update(right[0].info)
        if left:
            job['left'] = [float(v) for v in left[0].pos]
            job['left_mode'] = left[0].info.get('mode', 'under')
        job.update(ARMS_JOB.get(job.get('left_mode', 'pistol'), {}))
        job.update(ARMS_JOB.get(name.rsplit('_', 1)[0], {}))
        jp = f'/tmp/arms_{name}.json'
        json.dump(job, open(jp, 'w'))
        r = subprocess.run(['python3', os.path.join(paths.REPO, 'tools/blender/arms/arms_render.py'), jp], capture_output=True, text=True,
                           cwd=os.path.join(paths.REPO, 'tools/blender/arms'))
        if 'ARMS_OK' not in r.stdout:
            raise RuntimeError(r.stdout[-2000:] + r.stderr[-2000:])
        from PIL import Image
        im = np.asarray(Image.open(job['out'] + '.png').convert('RGBA'), float) / 255.0
        ad = np.load(job['out'] + '_depth.npy')
        arm_a = im[..., 3]
        use_arm = (arm_a > 0.5) & (ad < t)
        col = np.where(use_arm[..., None], im[..., :3], col)
        base = np.where(use_arm[..., None], np.array([0.6, 0.45, 0.3]) * 0 + im[..., :3], base)
        alpha = np.maximum(alpha, (arm_a > 0.5).astype(float))
    # riduzione al formato finale
    h, w = FRAME_H, FRAME_W
    c4 = col.reshape(h, SS, w, SS, 3)
    a4 = alpha.reshape(h, SS, w, SS)
    a = a4.mean(axis=(1, 3))
    rgb = (c4 * a4[..., None]).sum(axis=(1, 3)) / np.maximum(a4.sum(axis=(1, 3)), 1e-9)[..., None]
    bc = base.reshape(h, SS, w, SS, 3)[:, SS // 2, :, SS // 2]
    return np.clip(rgb, 0, 1), a, bc


FIRE_PLAN = [(0.0, 0.0, 0.0), (0.01, 0.4, 0.0), (0.045, 2.2, 1.0), (0.02, 1.0, 0.0), (0.006, 0.25, 0.0)]


def frames(name, scene_fn):
    for i, (kick, back, fire) in enumerate(FIRE_PLAN):
        shoot(scene_fn(fire), f'{name}_{i}', kick, back)


def gen_all(which):
    if 'rifle' in which:
        frames('rifle', rifle)
    if 'ion' in which:
        frames('ion', ion)
    if 'pdu' in which:
        frames('pdu', pdu)
    if 'sfp' in which:
        frames('sfp', sfp)
    if 'pistol' in which:
        plan = [(0.0, 0.0, 0.0), (1.2, 0.03, 1.0), (0.6, 0.02, 0.5), (0.2, 0.008, 0.0), (0.0, 0.0, 0.0)]
        for i, (slide, kick, fire) in enumerate(plan):
            shoot(pistol(fire, slide), f'pistol_{i}', kick, slide * 0.5)
    if 'shotgun' in which:
        shoot(shotgun(0.0), 'shotgun_0')
        shoot(shotgun(1.0), 'shotgun_1', 0.05, 2.4)
        shoot(shotgun(0.0, 4.0), 'shotgun_2')
    if 'rail' in which:
        shoot(rail(0.0, 0.0), 'rail_0')
        shoot(rail(0.0, 1.0), 'rail_1')
        shoot(rail(1.0, 1.0), 'rail_2', 0.04, 2.0)


if __name__ == '__main__':
    import time
    from PIL import Image
    which = os.environ.get('GUNS', 'rifle').split(',')
    if not os.environ.get('PREVIEW'):
        gen_all(which)
    if os.environ.get('PREVIEW'):
        P = float(os.environ.get('PITCH', 0.22)); F = float(os.environ.get('FOV', 50))
        for nm in which:
            t0 = time.time()
            sh_ = globals()[nm](float(os.environ.get('FIRE', 0)))
            for q in sh_:
                q.pos = q.pos + np.array([0, float(os.environ.get('DY', 0)), float(os.environ.get('DZ', 0))])
            rgb, a = render_view(sh_, 0, 0, 200, 100, ss=3,
                                 pitch=P, vw=200, vh=100, hfov=F)
            img = np.zeros((100, 200, 3)) + np.array([0.35, 0.33, 0.38])
            img = rgb * a[..., None] + img * (1 - a[..., None])
            img[:, 100] = [1, 0, 0]
            Image.fromarray((img * 255).astype(np.uint8)).resize((800, 400), Image.NEAREST).save(f'/tmp/pv_{nm}.png')
            print(nm, time.time() - t0)
