"""Arredi dei piani classici ridisegnati (modelli originali del progetto, sprite 64x64).

Uso: python3 tools/blender/classic_props.py [nome,nome...|all] [--sheet FILE.png]
Scrive mod/bstone_mod/sprites/classic/sprite_<id>.vsp: il motore li usa al posto dello sprite con lo stesso id.
Cambia solo il disegno. BOX e' l'ingombro (x0, y0, x1, y1) nei 64x64 pixel e non si tocca: visuale, ripari e altezza
restano quelli del 1993. Non si ridisegnano oggetti da raccogliere, cadaveri, nemici e capsule con dentro un alieno.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import fpw  # noqa: E402
import props  # noqa: E402
from props import B, C, P, R, S, T, Xc, Yc, Z  # noqa: E402
from fpw import prof, rad  # noqa: E402

BOX = {2: (20, 31, 45, 64), 3: (9, 33, 57, 64), 4: (24, 10, 48, 62), 5: (1, 20, 63, 64), 6: (16, 0, 49, 64), 9: (13, 6, 51, 64), 11: (21, 31, 44, 64), 12: (15, 26, 52, 64), 13: (18, 29, 42, 63), 14: (9, 37, 56, 63), 15: (19, 0, 46, 13), 16: (20, 31, 49, 64), 17: (16, 25, 42, 64), 18: (27, 47, 43, 64),
       19: (6, 30, 60, 63), 20: (2, 37, 63, 64), 21: (6, 0, 56, 9), 22: (23, 1, 41, 10), 24: (11, 33, 55, 63), 26: (10, 1, 54, 64), 38: (1, 20, 59, 63), 39: (20, 31, 49, 64), 40: (1, 32, 60, 64), 48: (12, 0, 53, 8), 53: (26, 0, 42, 64), 54: (18, 0, 50, 64), 55: (17, 0, 45, 64), 56: (19, 0, 49, 12),
       57: (16, 0, 46, 8), 58: (12, 42, 52, 63), 59: (13, 42, 53, 63), 60: (13, 42, 53, 63), 62: (15, 0, 46, 19), 63: (22, 34, 45, 63), 65: (7, 37, 53, 63), 66: (24, 33, 47, 62), 67: (21, 42, 44, 62), 72: (15, 0, 47, 64), 73: (13, 0, 43, 64), 74: (17, 8, 49, 64), 75: (17, 0, 49, 64), 76: (16, 38, 48, 64)}


def _legs(xs, ys, h, m='dsteel', r=.012):
    [Z(r, 0, h, m, x, y) for x in xs for y in ys]


def _shell_chair(x, a, m='blue'):
    """sedia a guscio su stelo, girata di a gradi"""
    o0 = set(bpy.data.objects)
    Z(.09, 0, .015, 'dsteel'); Z(.014, .01, .24, 'steel'); prof([(-.12, .25), (.11, .235), (.15, .50), (.125, .505), (.085, .28), (-.12, .275)], .25, P(m), bev=.012); B(.20, .16, .02, 0, -.02, .27, 'black', .008)
    import mathutils
    M = mathutils.Matrix.Translation((x, 0, 0)) @ mathutils.Matrix.Rotation(rad(a), 4, 'Z')
    for o in set(bpy.data.objects) - o0:
        o.matrix_world = M @ o.matrix_world


def specimen_drum():      # contenitore di campioni biologici
    Z(.205, 0, .42, C('slime', .16, .55, .05, .1, .22, .22)); [Z(.212, z, z + .035, 'dsteel') for z in (0, .19, .40)]; Z(.17, .435, .46, 'steel'); [Z(.012, .02, .42, 'yellow', math.cos(a) * .212, math.sin(a) * .212) for a in (-2.6, -1.0, -.4)]
    B(.15, .01, .10, -.02, -.215, .08, 'yellow', .002); B(.05, .012, .05, -.02, -.222, .105, 'black', .001, (0, .78, 0)); [S(q, x, -.19, z, C('slime2', .45, .95, .20, 0, .3, .5)) for q, x, z in ((.030, .07, .30), (.020, -.06, .33), (.016, .02, .27), (.022, .11, .10))]
def lunch_table():
    _shell_chair(-.33, 58); _shell_chair(.33, -58); Z(.12, 0, .02, 'dsteel'); Z(.035, .02, .36, 'steel'); Z(.30, .365, .395, 'white'); Z(.305, .36, .375, 'teal'); Z(.030, .395, .46, 'red', .08, -.10); B(.12, .08, .012, -.09, -.12, .396, 'teal', .003); Z(.026, .396, .44, 'white', -.02, .06)
def floor_lamp_():
    Z(.10, 0, .025, 'dsteel'); Z(.012, .02, .70, 'gold'); Z(.165, .68, .84, C('shade', .95, .62, .30, 0, .6, .75), r2=.085); R(.165, .006, 0, 0, .682, 'gold'); S(.018, 0, 0, .86, 'gold'); T([(.05, 0, .69), (.055, 0, .58)], .003, 'gold')
def lab_bench():
    B(.92, .40, .40, 0, 0, .03, 'steel', .008); B(.90, .38, .03, 0, 0, 0, 'black', .002); B(.98, .44, .03, 0, 0, .43, 'black', .006)
    for x in (-.30, 0): B(.27, .012, .33, x, -.205, .06, 'teal', .006); B(.10, .02, .014, x, -.218, .34, 'white', .003)
    [B(.24, .012, .095, .31, -.205, .06 + k * .115, 'teal', .004) for k in range(3)]; [B(.09, .02, .012, .31, -.218, .11 + k * .115, 'white', .003) for k in range(3)]
    B(.30, .22, .012, .18, 0, .456, 'dsteel', .004); T([(.18, .13, .46), (.18, .13, .64), (.18, .06, .69), (.18, -.02, .64)], .012, 'steel'); B(.14, .10, .14, -.32, .04, .46, 'white', .01); B(.10, .01, .06, -.32, -.015, .50, 'glow_g', .002); Z(.028, .46, .55, 'glow_o', -.14, -.04, r2=.012); Z(.022, .46, .54, 'glow_c', -.07, .02)
def _column(core, trim, glow=None, rings=(0, .12, .82, .94)):
    Z(.20, 0, 1.0, core)
    for z in rings: Z(.235, z, z + .06, trim); Z(.222, z + .06, z + .075, 'dsteel')
    if glow: [B(.030, .012, .62, x, y, .195, glow, .003, (0, 0, a)) for x, y, a in ((-.09, -.182, -.45), (.09, -.182, .45))]; [B(.05, .012, .66, x, y, .175, 'black', .003, (0, 0, a)) for x, y, a in ((-.09, -.178, -.45), (.09, -.178, .45))]
def pillar_tech(): _column('teal', 'steel', 'glow_c')
def pillar_gray(): _column('hull', 'dsteel', 'glow_g')
def pillar_slim(): Z(.10, 0, 1.0, 'hull'); [Z(.135, z, z + .05, 'dsteel') for z in (0, .10, .85, .95)]
def _drumcol(core, band):
    Z(.23, 0, 1.0, core); [B(.012, .012, 1.0, math.cos(a) * .232, math.sin(a) * .232, 0, 'black', .001) for a in (-2.35, -1.57, -.80)]; Z(.25, .40, .58, band); Z(.255, .385, .405, 'dsteel'); Z(.255, .575, .595, 'dsteel'); Z(.245, 0, .05, 'dsteel'); Z(.245, .95, 1.0, 'steel'); B(.16, .012, .07, 0, -.255, .455, 'glow_c', .003)
def pillar_band_gray(): _drumcol('hull', 'blue')
def pillar_band_copper(): _drumcol(C('copper', .80, .30, .06, .15, .32), 'steel')
def pillar_panel():
    prof([(-.18, 0), (.18, 0), (.18, 1.0), (-.18, 1.0)], .36, C('copper2', .55, .25, .10, .5, .4), bev=.03)
    for k in range(6): B(.12, .02, .10, -.08, -.185, .06 + k * .155, 'white' if k % 3 else 'glow_o', .006); B(.12, .02, .10, .08, -.185, .06 + k * .155, 'dsteel', .006)
def ficus():
    Z(.16, 0, .17, 'white', r2=.20); Z(.205, .15, .18, 'white'); Z(.185, .175, .185, 'dwood'); T([(0, 0, .17), (.02, 0, .34), (-.03, 0, .52)], .018, 'dwood'); T([(.03, 0, .17), (-.03, .01, .36), (.05, 0, .56)], .014, 'dwood')
    rn = random.Random(3)
    for k in range(80):
        a = rn.uniform(0, 6.28); z = rn.uniform(.36, .96); r = .28 * math.sin(math.pi * (z - .28) / .80) * rn.uniform(.45, 1); S(rn.uniform(.032, .055), math.cos(a) * r, math.sin(a) * r * .7, z, 'leaf' if k % 3 else 'green', (1.25, .8, .7))
def water_fountain():
    B(.20, .16, .30, 0, .04, 0, 'steel', .02); prof([(-.17, .30), (.13, .30), (.13, .44), (-.17, .40)], .34, P('steel'), bev=.02); B(.24, .20, .012, 0, -.02, .425, 'dsteel', .004, (.13, 0, 0)); T([(0, .06, .43), (0, .05, .50), (0, -.01, .50)], .012, 'white'); B(.10, .012, .04, 0, -.19, .33, 'glow_c', .003); B(.12, .012, .16, 0, -.045, .08, 'dsteel', .003)
def _leafplant(n, spread, up, pot):
    Z(.10, 0, .20, pot, r2=.13); Z(.135, .185, .215, pot); Z(.115, .21, .216, 'dwood'); rn = random.Random(n)
    for k in range(n):
        a = k * 2.4 + rn.uniform(-.2, .2); r = spread * rn.uniform(.75, 1); h = up * rn.uniform(.75, 1.05); p = [(0, 0, .2), (math.cos(a) * r * .45, math.sin(a) * r * .35, .2 + h), (math.cos(a) * r, math.sin(a) * r * .6, .2 + h * .62)]
        T(p, .010, 'green')
        for t in np.linspace(.25, 1, 7):
            q = [(1 - t) ** 2 * p[0][i] + 2 * t * (1 - t) * p[1][i] + t * t * p[2][i] for i in range(3)]; S(.040 * math.sin(math.pi * min(1, t * .8 + .15)), *q, 'leaf' if k % 2 else 'green', (1.3, .8, .35))
def plant_broad(): _leafplant(9, .28, .34, 'concrete')
def plant_fern(): _leafplant(15, .42, .36, 'dsteel')
def vase():
    pts = [(0, .10), (.03, .12), (.12, .175), (.24, .195), (.36, .16), (.46, .10), (.50, .085), (.54, .105)]
    for (z0, r0), (z1, r1) in zip(pts, pts[1:]): Z(r0, z0, z1, C('china', .82, .84, .88, 0, .15), r2=r1, bev=0)
    [R(r, .010, 0, 0, z, 'blue') for r, z in ((.178, .13), (.197, .24), (.105, .46))]; [S(.030, math.cos(a) * .185, math.sin(a) * .185, .185, 'blue', (1, 1, 1.5)) for a in (-2.5, -1.9, -1.25, -.6)]; R(.10, .012, 0, 0, .535, 'gold')
def side_table():
    Z(.15, 0, .02, 'dsteel'); Z(.05, .02, .37, 'steel', r2=.03); Z(.34, .37, .40, 'glass'); R(.34, .012, 0, 0, .385, 'steel'); B(.13, .09, .012, -.10, -.06, .402, 'white', .001, (0, 0, .3)); Z(.03, .402, .47, 'white', .12, 0)
def round_table():
    Z(.17, 0, .025, 'dsteel'); Z(.045, .02, .37, 'teal', r2=.06); Z(.36, .37, .405, 'wood'); R(.36, .013, 0, 0, .388, 'steel')
def lamp_dome():
    Z(.008, .93, 1.0, 'dsteel'); Z(.19, .86, .94, 'dsteel', r2=.05); S(.09, 0, 0, .865, 'lamp', (1.5, 1.5, .5))
def lamp_disc(): Z(.40, .955, .985, 'steel'); Z(.34, .94, .957, 'lamp'); [B(.012, .012, .02, x, -.36 + abs(x) * .3, .935, 'dsteel', .001) for x in (-.24, 0, .24)]
def lamp_ring(): Z(.30, .95, .985, 'dsteel'); Z(.25, .935, .952, 'lamp'); Z(.09, .925, .94, 'steel')
def lamp_tiered(): Z(.05, .95, 1.0, 'dsteel'); Z(.23, .92, .955, 'white', r2=.16); Z(.17, .885, .925, 'lamp', r2=.22); S(.06, 0, 0, .885, 'lamp')
def lamp_flush(): Z(.23, .95, .99, 'white', r2=.27); S(.16, 0, 0, .95, 'lamp', (1.1, 1.1, .4)); R(.20, .010, 0, 0, .945, 'steel')
def lamp_surgery():
    Z(.02, .86, 1.0, 'steel'); B(.10, .06, .04, 0, 0, .93, 'dsteel', .01); Z(.24, .74, .83, 'white', r2=.10); Z(.22, .725, .745, 'dsteel'); [S(.035, math.cos(a) * .14, math.sin(a) * .14, .725, 'lamp') for a in np.arange(0, 6.2, 1.05)]; S(.04, 0, 0, .72, 'lamp'); T([(.20, 0, .76), (.27, 0, .74)], .012, 'dsteel')
def exit_sign(): B(.30, .05, .13, 0, 0, .84, 'dsteel', .01); B(.27, .012, .10, 0, -.03, .855, 'glow_g', .003); T([(-.1, 0, .97), (-.1, 0, 1.0)], .006, 'dsteel'); T([(.1, 0, .97), (.1, 0, 1.0)], .006, 'dsteel')
def _swivel(m, trim):
    [B(.19, .03, .022, math.cos(a * 1.257) * .09, math.sin(a * 1.257) * .09, .02, trim, .005, (0, 0, a * 1.257)) for a in range(5)]; [S(.022, math.cos(a * 1.257) * .18, math.sin(a * 1.257) * .18, .02, 'black') for a in range(5)]; Z(.018, .03, .25, 'steel')
    B(.32, .30, .06, 0, 0, .25, m, .025); B(.28, .05, .26, 0, .16, .37, m, .025, (-.14, 0, 0)); B(.05, .03, .12, 0, .15, .28, trim, .005); [B(.035, .22, .025, x, .01, .39, 'black', .008) for x in (-.18, .18)]; [B(.02, .03, .11, x, .06, .29, trim, .003) for x in (-.18, .18)]; props._turn(-42)
def chair_tan(): _swivel(C('tan', .62, .33, .13, 0, .45), 'dsteel')
def chair_white(): _swivel('white', 'dsteel')
def chair_shell(): _shell_chair(0, -52, 'blue')
def stool(): Z(.13, 0, .02, 'dsteel'); Z(.022, .02, .32, 'steel'); R(.09, .008, 0, 0, .13, 'steel'); Z(.15, .32, .375, 'blue'); R(.15, .010, 0, 0, .335, 'steel')
def kitchen_bin(): Z(.17, .02, .42, 'steel', r2=.18); Z(.185, 0, .03, 'black'); Z(.19, .42, .46, 'dsteel'); S(.185, 0, 0, .46, 'steel', (1, 1, .75)); B(.17, .05, .10, 0, -.155, .47, 'black', .012); B(.12, .012, .05, 0, -.178, .26, 'white', .002); B(.10, .10, .02, 0, -.20, .02, 'dsteel', .005)
def office_bin(): [B(.010, .010, .20, math.cos(a) * .095, math.sin(a) * .095, .01, 'dsteel', .001) for a in np.arange(0, 6.2, .42)]; [R(r, .007, 0, 0, z, 'dsteel') for r, z in ((.092, .015), (.096, .10), (.10, .21))]; [S(.04, x, y, z, 'white') for x, y, z in ((-.03, 0, .19), (.035, .01, .20), (0, -.03, .15))]
def gurney():
    _legs((-.36, .36), (-.12, .12), .32, 'steel'); B(.76, .02, .02, 0, -.12, .14, 'steel', .003); B(.76, .02, .02, 0, .12, .14, 'steel', .003); [S(.032, x, y, .03, 'black') for x in (-.36, .36) for y in (-.12, .12)]
    B(.92, .32, .03, 0, 0, .32, 'steel', .008); B(.88, .29, .07, 0, 0, .345, 'white', .03); B(.17, .24, .05, -.33, 0, .405, 'teal', .022); [B(.03, .31, .075, x, 0, .345, 'dsteel', .004) for x in (-.06, .20)]; B(.60, .012, .012, 0, -.165, .45, 'steel', .003); [Z(.008, .34, .455, 'steel', x, -.165) for x in (-.29, 0, .29)]
def waste_tub():
    Z(.20, 0, .40, 'dsteel', r2=.26); R(.262, .016, 0, 0, .40, 'steel'); [T([(s * .25, 0, .33), (s * .31, 0, .34), (s * .27, 0, .38)], .010, 'steel') for s in (-1, 1)]; B(.17, .012, .14, 0, -.245, .15, 'yellow', .002, (.15, 0, 0)); [S(.028, math.cos(a) * .035, -.262, .225 + math.sin(a) * .035, 'black', (1, .3, 1)) for a in (1.57, 3.67, 5.76)]; Z(.235, .37, .385, 'red'); S(.05, -.08, -.05, .39, 'white', (1.4, 1, .6))
def statue():         # scultura astratta: atomo su piedistallo di marmo
    Z(.27, 0, .06, 'marble'); Z(.23, .06, .10, 'marble'); B(.30, .30, .20, 0, 0, .10, 'marble', .012); Z(.19, .30, .33, 'marble'); B(.16, .012, .06, 0, -.155, .17, 'gold', .003)
    b = 'gold'; Z(.03, .33, .50, b, r2=.018); S(.085, 0, 0, .68, b)
    for a, bb in ((0, 1.25), (1.05, 1.25), (-1.05, 1.25)):
        R(.28, .012, 0, 0, .68, b, rot=(bb, a, 0)); S(.035, .28 * math.cos(a), 0, .68 - .28 * math.sin(a), 'teal')
def office_desk():
    B(.94, .44, .03, 0, 0, .40, 'dwood', .008); B(.28, .38, .38, -.31, 0, .02, 'wood', .008); B(.28, .38, .38, .31, 0, .02, 'wood', .008); B(.40, .03, .30, 0, .12, .10, 'wood', .004); [B(.23, .012, .10, x, -.195, .05 + k * .118, 'dwood', .005) for x in (-.31, .31) for k in range(3)]; [B(.08, .02, .014, x, -.21, .095 + k * .118, 'gold', .003) for x in (-.31, .31) for k in range(3)]
    B(.24, .03, .17, -.16, .06, .47, 'black', .008); B(.21, .008, .14, -.16, .04, .485, 'glow_c', .002); B(.05, .05, .05, -.16, .08, .43, 'dsteel', .005); B(.22, .09, .014, -.16, -.10, .432, 'dsteel', .003); Z(.05, .43, .445, 'dsteel', .30, .06); T([(.30, .06, .44), (.22, .06, .60), (.12, .02, .68)], .009, 'steel'); Z(.055, .645, .69, 'dsteel', .10, .01, r2=.025); S(.028, .10, .01, .645, 'lamp'); B(.13, .16, .012, .16, -.08, .432, 'white', .001, (0, 0, .25)); Z(.024, .43, .49, 'red', .38, -.10)
def security_desk():
    B(.92, .36, .34, 0, 0, .03, 'dwood', .01); B(.88, .33, .03, 0, 0, 0, 'black', .002); B(.98, .44, .035, 0, 0, .37, 'black', .008); B(.90, .012, .05, 0, -.185, .315, 'steel', .003); B(.62, .02, .13, 0, -.19, .14, 'blue', .008); B(.56, .01, .012, 0, -.203, .158, 'glow_c', .001); B(.56, .01, .012, 0, -.203, .242, 'glow_c', .001)
    [B(.18, .03, .13, x, .06, .42, 'black', .006) for x in (-.27, -.06)]; [B(.155, .008, .10, x, .042, .435, 'glow_g', .002) for x in (-.27, -.06)]; B(.10, .10, .03, .24, -.04, .405, 'red', .008); T([(.19, -.04, .45), (.24, -.04, .465), (.29, -.04, .45)], .014, 'red')
def crate_plain(): _crate('card', 'dwood')
def crate_strap(): _crate('wood', 'dsteel', 'red')
def crate_metal(): _crate('teal', 'steel', 'glow_c')
def _crate(m, trim, tag=None):
    B(.66, .46, .33, 0, 0, .01, m, .01)
    for z in (0, .305): B(.70, .50, .045, 0, 0, z, trim, .006)
    [B(.045, .012, .27, x, -.236, .04, trim, .003) for x in (-.32, 0, .32)]; [B(.012, .045, .27, .336, y, .04, trim, .003) for y in (-.2, .2)]
    B(.022, .010, .13, -.17, -.236, .08, 'white', .001); [B(.022, .010, .075, -.17 + s * .026, -.236, .150, 'white', .001, (0, s * -.75, 0)) for s in (-1, 1)]; B(.17, .010, .11, .16, -.236, .12, tag or 'white', .002); [B(.11, .008, .012, .16, -.243, .145 + k * .026, 'black', .001) for k in range(3)]; props._turn(-20)
def office_sink():
    B(.40, .34, .42, 0, 0, .02, 'white', .008); [B(.18, .012, .30, x, -.175, .06, 'teal', .005) for x in (-.095, .095)]; [B(.012, .02, .08, x, -.186, .20, 'steel', .003) for x in (-.02, .02)]; B(.46, .40, .03, 0, 0, .44, 'steel', .008); B(.28, .22, .012, 0, -.03, .463, 'dsteel', .004); T([(.12, .13, .46), (.12, .13, .55), (.06, .06, .57), (.05, .02, .54)], .013, 'steel')
def tank_open():
    Z(.21, 0, .64, 'teal'); [Z(.235, z, z + .05, 'steel') for z in (0, .36, .62)]; Z(.215, .41, .62, 'dsteel'); [B(.03, .012, .16, math.cos(a) * .216, math.sin(a) * .216, .43, 'glow_g', .002, (0, 0, a + 1.57)) for a in (-2.6, -2.15, -1.57, -1.0, -.55)]; S(.21, 0, 0, .67, C('goo', .25, .60, .05, 0, .3, .35), (1, 1, .85)); B(.10, .012, .10, 0, -.215, .14, 'yellow', .002)
def _cage(h, warn):
    Z(.17, .03, h - .03, 'dsteel'); [Z(.016, .02, h - .02, 'teal', math.cos(a) * .215, math.sin(a) * .215) for a in np.arange(0, 6.2, .42)]; [Z(.24, z, z + .045, 'steel') for z in ([0, h - .045] if h < .5 else [0, .46, h - .045])]
    B(.12, .02, .12, 0, -.235, warn, 'yellow', .002, (0, .785, 0)); B(.02, .012, .07, 0, -.25, warn + .03, 'black', .001); B(.02, .012, .016, 0, -.25, warn + .008, 'black', .001)
def reactor_cage(): _cage(.98, .70); B(.09, .02, .16, 0, -.235, .22, 'black', .004); B(.06, .012, .05, 0, -.248, .30, 'glow_r', .002)
def reactor_low(): _cage(.40, .14); Z(.15, .37, .385, 'glow_c')


NAMES = {2: specimen_drum, 3: lunch_table, 4: floor_lamp_, 5: lab_bench, 6: pillar_tech, 9: ficus, 11: water_fountain, 12: plant_broad, 13: vase, 14: side_table, 15: lamp_dome, 16: chair_tan, 17: kitchen_bin, 18: office_bin, 19: plant_fern,
         20: gurney, 21: lamp_disc, 22: exit_sign, 24: waste_tub, 26: statue, 38: office_desk, 39: chair_white, 40: security_desk, 48: lamp_ring, 53: pillar_slim, 54: pillar_band_gray, 55: pillar_panel, 56: lamp_tiered, 57: lamp_flush,
         58: crate_plain, 59: crate_strap, 60: crate_metal, 62: lamp_surgery, 63: office_sink, 65: round_table, 66: chair_shell, 67: stool, 72: pillar_band_copper, 73: pillar_gray, 74: tank_open, 75: reactor_cage, 76: reactor_low}


def render(i):
    """rende il modello e lo adatta all'ingombro originale"""
    from sdf2 import quantize
    sc = props.scene(512); sc.cycles.samples = 24; NAMES[i]()
    p = f'/tmp/classic/{i}.png'; os.makedirs('/tmp/classic', exist_ok=True); sc.render.filepath = p
    cam = sc.camera; cam.data.ortho_scale = 1.25                    # margine: niente tagli prima dell'adattamento
    if BOX[i][3] <= 19:                                             # lampade a soffitto: si guardano da sotto
        q = rad(11); cam.rotation_euler = (math.pi / 2 + q, 0, 0); cam.location = (0, -4 * math.cos(q), .85 - 4 * math.sin(q))
    bpy.ops.render.render(write_still=True)
    im = Image.open(p).convert('RGBA'); a = np.asarray(im)[..., 3] > 40; ys, xs = np.where(a); im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    x0, y0, x1, y1 = BOX[i]; n = 8; pre = np.asarray(im, float) / 255; pre[..., :3] *= pre[..., 3:]
    im = Image.fromarray((pre * 255).astype(np.uint8), 'RGBA').resize(((x1 - x0) * n, (y1 - y0) * n), Image.LANCZOS)
    big = np.zeros((64 * n, 64 * n, 4)); big[y0 * n:y1 * n, x0 * n:x1 * n] = np.asarray(im, float) / 255
    al = big[..., 3].reshape(64, n, 64, n).mean((1, 3)); rgb = big[..., :3].reshape(64, n, 64, n, 3).mean((1, 3)) / np.maximum(al, 1e-3)[..., None]
    rgb = np.clip((rgb - .02) * 1.12, 0, 1); lum = rgb.mean(-1, keepdims=True); rgb = np.clip(lum + (rgb - lum) * 1.25, 0, 1)
    idx = quantize(rgb, al, dither=2.0)
    ys, xs = np.where(idx > 0)                                      # il contorno scuro non deve allargare l'ingombro
    m = np.zeros((64, 64), bool); m[y0:y1, x0:x1] = True; idx = np.where(m, idx, 0)
    for word, x, y, c in {40: [('SECURITY', 15, 49, (255, 255, 255))], 22: [('EXIT', 24, 3, (255, 255, 255))]}.get(i, []):
        pixel_text(idx, word, x, y, c)
    return idx


FONT = {'S': ('111', '100', '111', '001', '111'), 'E': ('111', '100', '110', '100', '111'), 'C': ('111', '100', '100', '100', '111'), 'U': ('101', '101', '101', '101', '111'), 'R': ('110', '101', '110', '101', '101'),
        'I': ('111', '010', '010', '010', '111'), 'T': ('111', '010', '010', '010', '010'), 'Y': ('101', '101', '010', '010', '010'), 'X': ('101', '101', '010', '101', '101')}


def pixel_text(idx, word, x, y, c):
    """scritte a 3x5 pixel: a questa misura il testo reso in 3D non si legge"""
    from sdf2 import quantize
    v = int(quantize(np.full((1, 1, 3), 0.) + np.array(c) / 255, np.ones((1, 1)), dither=0)[0, 0])
    for k, ch in enumerate(word):
        for j, row in enumerate(FONT[ch]):
            for q, bit in enumerate(row):
                if bit == '1':
                    idx[y + j, x + k * 4 + q] = v


if __name__ == '__main__':
    from gen_metro_ambient import save_sprite
    D = os.path.join(props.MOD, 'sprites')
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    sheet = sys.argv[sys.argv.index('--sheet') + 1] if '--sheet' in sys.argv else None
    a = [x for x in a if x != sheet]
    want = None if not a or a[0] == 'all' else a[0].split(',')
    pal = np.array(__import__('sdf2').palette()); pal = (pal * 255 if pal.max() <= 1 else pal).astype(np.uint8); tiles = []
    for i, f in NAMES.items():
        if want and f.__name__ not in want and str(i) not in want:
            continue
        idx = render(i); save_sprite(i, idx); os.makedirs(f'{D}/classic', exist_ok=True); os.replace(f'{D}/sprite_{i}.vsp', f'{D}/classic/sprite_{i}.vsp')
        tiles.append((f'{i} {f.__name__}', Image.fromarray(np.dstack([pal[idx], (idx > 0) * 255]).astype(np.uint8), 'RGBA').resize((128, 128), 0))); print('ARREDO', i, f.__name__, flush=True)
    if sheet:
        from PIL import ImageDraw
        W = 11; sh = Image.new('RGB', (W * 132, ((len(tiles) + W - 1) // W) * 146), (92, 92, 100)); d = ImageDraw.Draw(sh)
        for k, (n, im) in enumerate(tiles): sh.paste(im, (k % W * 132, k // W * 146), im); d.text((k % W * 132, k // W * 146 + 130), n, fill=(255, 255, 0))
        sh.save(sheet)
