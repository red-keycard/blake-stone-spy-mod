"""Arredi, veicoli e creature della mod: modelli Blender resi in sprite 64x64 con la palette del gioco.

Uso: python3 tools/blender/props.py [nome,nome...|all] [--sheet FILE.png]
Scrive mod/bstone_mod/sprites/sprite_<id>.vsp. Codice mappa degli arredi = 600 + (id - 900).
Tutti i modelli sono originali del progetto (forme semplici disegnate qui sotto).
Unita': 1 = una casella. X destra, Y lontano da chi guarda, Z su; il pavimento e' z = 0.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'artgen'))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector as V  # noqa: E402
from PIL import Image  # noqa: E402

import fpw  # noqa: E402
from fpw import box, cyl, prof, tube, ring, ball, mat, rad  # noqa: E402

MOD = os.path.abspath(os.path.join(HERE, '..', '..', 'mod', 'bstone_mod'))


def C(name, r, g, b, metal=0.0, rough=0.55, emit=0.0, bump=0.0, bs=40.0):
    return mat(name, (r, g, b), metal, rough, emit, bump, bs)


def P(n):
    if not isinstance(n, str):
        return n                  # e' gia' un materiale
    t = dict(
        wood=(0.30, 0.13, 0.05, 0, .45, 0, .3, 25), dwood=(0.13, 0.055, 0.025, 0, .4, 0, .3, 25), steel=(0.45, 0.47, 0.50, .9, .32), dsteel=(0.12, 0.13, 0.15, .8, .4),
        teal=(0.02, 0.32, 0.34, .3, .4), rust=(0.30, 0.11, 0.04, .3, .8, 0, .8, 30), yellow=(0.80, 0.42, 0.02, 0, .4), black=(0.02, 0.02, 0.022, 0, .6), white=(0.75, 0.75, 0.72, 0, .5),
        marble=(0.72, 0.69, 0.64, 0, .25, 0, .1, 8), gold=(0.75, 0.45, 0.10, 1, .28), red=(0.42, 0.02, 0.02, 0, .5), leather=(0.22, 0.05, 0.025, 0, .4, 0, .4, 60), green=(0.03, 0.16, 0.03, 0, .8, 0, 1, 40),
        leaf=(0.05, 0.24, 0.04, 0, .8, 0, 1, 30), stone=(0.32, 0.31, 0.29, 0, .85, 0, .6, 25), blue=(0.03, 0.09, 0.34, 0, .45), glass=(0.06, 0.16, 0.24, .4, .1), rubber=(0.025, 0.025, 0.028, 0, .8),
        lamp=(1.0, 0.72, 0.30, 0, .5, 1.1), glow_c=(0.05, 0.75, 1.0, 0, .5, .9), glow_g=(0.08, 1.0, 0.15, 0, .5, .9), glow_r=(1.0, 0.03, 0.02, 0, .5, .9), glow_o=(1.0, 0.35, 0.03, 0, .5, .9), glow_v=(0.35, 0.95, 0.04, 0, .5, .9),
        card=(0.42, 0.27, 0.13, 0, .8), concrete=(0.36, 0.35, 0.33, 0, .9, 0, .5, 30), panel=(0.01, 0.02, 0.09, .5, .15), foil=(0.75, 0.46, 0.10, 1, .3, 0, 1, 30), hull=(0.62, 0.64, 0.68, .3, .45), water=(0.10, 0.35, 0.55, .2, .1))
    return C('p_' + n, *t[n])


def B(sx, sy, sz, x, y, z, m, bev=0.01, rot=(0, 0, 0)):
    """scatola appoggiata: z e' la quota della base"""
    return box((sx, sy, sz), (x, y, z + sz / 2), P(m) if isinstance(m, str) else m, bev, rot)


def Z(r, z0, z1, m, x=0.0, y=0.0, r2=None, bev=0.006):
    return cyl(r, z0, z1, P(m), x=x, z=y, r2=r2, axis='Z', bev=bev, seg=36)


def Xc(r, x0, x1, m, y=0.0, z=0.0, bev=0.006):
    return cyl(r, x0, x1, P(m), x=y, z=z, axis='X', bev=bev, seg=32)


def Yc(r, y0, y1, m, x=0.0, z=0.0, bev=0.006, r2=None):
    return cyl(r, y0, y1, P(m), x=x, z=z, bev=bev, seg=32, r2=r2)


def S(r, x, y, z, m, sc=(1, 1, 1)):
    return ball(r, (x, y, z), P(m), sc)


def R(maj, mi, x, y, z, m, rot=(0, 0, 0)):
    return ring(maj, mi, (x, y, z), P(m), rot=rot)


def T(pts, r, m):
    o = tube(pts, r, 'gun')
    o.data.materials.clear()
    o.data.materials.append(P(m))
    return o


def meta(name, m, els, res=0.018):
    """creature e forme organiche: elenco di (x, y, z, raggio) o (x, y, z, (rx, ry, rz)) o capsule (p, q, r)"""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = 0.35
    o = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(o)
    mb.materials.append(P(m) if isinstance(m, str) else m)
    k = 1.38
    for e in els:
        if len(e) == 3:       # capsula: serie di sfere, cosi' si puo' assottigliare
            p, q, r = V(e[0]), V(e[1]), e[2]
            r0, r1 = r if isinstance(r, tuple) else (r, r)
            n = max(3, int((q - p).length / (min(r0, r1) * 0.7)))
            for i in range(n + 1):
                t = i / n
                b = mb.elements.new(type='BALL')
                b.co = p.lerp(q, t)
                b.radius = (r0 + (r1 - r0) * t) * k
        else:
            r = e[3]
            if isinstance(r, tuple):
                b = mb.elements.new(type='ELLIPSOID')
                b.co = e[:3]
                mx = max(r)
                b.radius = mx * k
                b.size_x, b.size_y, b.size_z = (max(0.05, c / mx) for c in r)
            else:
                b = mb.elements.new(type='BALL')
                b.co = e[:3]
                b.radius = r * k
    return o


# ------------------------------------------------------------------ stazione della metro
def desk():
    B(.92, .42, .035, 0, 0, .34, 'wood'); B(.24, .36, .32, -.31, 0, .02, 'dsteel'); B(.05, .36, .34, .42, 0, 0, 'dsteel')
    for k in range(3): B(.19, .01, .085, -.31, -.185, .05 + k * .1, 'steel', .004); B(.06, .012, .012, -.31, -.2, .09 + k * .1, 'gold', .002)
    B(.22, .03, .16, .12, .02, .40, 'dsteel'); B(.19, .01, .13, .12, 0, .415, 'glow_g', .002); B(.2, .1, .015, .12, -.1, .375, 'black', .004)
    B(.13, .17, .01, -.18, -.05, .375, 'white', .001, (0, 0, .3)); Z(.02, .375, .43, 'red', -.36, -.08)
def office_chair():
    for a in range(5): B(.17, .025, .02, math.cos(a * 1.257) * .08, math.sin(a * 1.257) * .08, .02, 'dsteel', .004, (0, 0, a * 1.257))
    Z(.018, .03, .24, 'steel'); B(.30, .28, .05, 0, 0, .24, 'teal', .02); B(.27, .04, .28, 0, .15, .33, 'teal', .02, (-.12, 0, 0)); B(.03, .2, .02, -.17, 0, .37, 'black'); B(.03, .2, .02, .17, 0, .37, 'black')
def locker():
    for k in range(3):
        x = -.25 + k * .25
        B(.235, .26, .80, x, 0, .02, 'teal', .008)
        for j in range(4): B(.13, .01, .012, x, -.133, .66 + j * .025, 'black', 0)
        B(.02, .02, .06, x + .08, -.14, .40, 'steel', .003)
    B(.16, .01, .5, .25, -.10, .15, 'black', 0); B(.2, .012, .74, .13, -.22, .05, 'teal', .004, (0, 0, 1.1))
def bench():
    for k in range(4): B(.92, .055, .022, 0, -.12 + k * .075, .22, 'wood', .006)
    for k in range(3): B(.92, .022, .055, 0, .17, .29 + k * .075, 'wood', .006)
    for x in (-.36, .36): B(.035, .30, .22, x, 0, 0, 'dsteel'); B(.035, .03, .30, x, .19, .22, 'dsteel')
def ticket_machine():
    B(.52, .30, .84, 0, 0, 0, 'blue', .02); B(.42, .02, .20, 0, -.15, .56, 'black', .006); B(.36, .012, .14, 0, -.165, .59, 'glow_o', .002)
    for i in range(3):
        for j in range(3): B(.045, .015, .035, .05 + i * .06, -.158, .37 + j * .05, 'steel', .004)
    B(.10, .02, .03, -.14, -.158, .45, 'black'); B(.16, .02, .08, -.12, -.158, .22, 'black'); B(.44, .02, .05, 0, -.155, .77, 'yellow', .004)
def turnstile():
    for x in (-.36, .36): B(.16, .42, .42, x, 0, 0, 'steel', .02); B(.10, .02, .06, x, -.215, .33, 'glow_r' if x < 0 else 'glow_g', .004); B(.17, .43, .03, x, 0, .42, 'dsteel', .01)
    for a in (0, 2.09, 4.19): T([(-.27, -.05, .33), (-.27 + .30 * abs(math.cos(a * .5)) + .1, -.05 + .1 * math.sin(a), .33 + .13 * math.sin(a + .4))], .016, 'steel')
def rubble():
    rn = random.Random(3)
    for _ in range(26):
        s = rn.uniform(.05, .15); r = rn.random(); a = rn.uniform(0, 6.28)
        B(s, s * rn.uniform(.6, 1), s * rn.uniform(.5, .9), math.cos(a) * r * .38, math.sin(a) * r * .2, max(0, .10 * (1 - r)) * rn.random(), rn.choice(['concrete', 'stone', 'concrete', 'rust']), .008, (rn.random(), rn.random(), rn.random() * 3))
    T([(-.2, 0, .05), (-.05, 0, .2), (.1, -.05, .28)], .008, 'rust'); T([(.1, 0, .05), (.2, 0, .16), (.22, .02, .3)], .008, 'rust')
def oil_drum():
    Z(.17, 0, .46, 'rust')
    for z in (.02, .16, .30, .44): R(.172, .009, 0, 0, z, 'dsteel')
    B(.15, .01, .15, 0, -.170, .17, 'yellow', 0, (0, .78, 0)); Z(.03, .455, .475, 'dsteel', .07, -.05)
def station_clock():
    T([(-.12, 0, 1.0), (-.12, 0, .86)], .010, 'dsteel'); T([(.12, 0, 1.0), (.12, 0, .86)], .010, 'dsteel')
    B(.40, .09, .22, 0, 0, .66, 'dsteel', .02); Yc(.085, -.06, -.04, 'white', -.08, .77); B(.012, .008, .06, -.08, -.066, .77, 'black', 0); B(.05, .008, .010, -.06, -.066, .765, 'black', 0)
    B(.15, .01, .05, .09, -.05, .80, 'glow_o', 0); B(.15, .01, .05, .09, -.05, .72, 'glow_g', 0)
def _signal(c1, c2):
    Z(.022, 0, .62, 'dsteel'); Z(.08, 0, .03, 'concrete'); B(.16, .10, .32, 0, -.02, .56, 'black', .02)
    Yc(.05, -.10, -.075, c1, 0, .80); Yc(.05, -.10, -.075, c2, 0, .65); B(.13, .08, .012, 0, -.10, .855, 'black', .002); B(.13, .08, .012, 0, -.10, .705, 'black', .002)
def signal_red(): _signal('glow_r', 'dsteel')
def signal_green(): _signal('dsteel', 'glow_g')
def _forklift():
    B(.34, .56, .20, 0, .10, .10, 'yellow', .03); B(.32, .18, .16, 0, .32, .26, 'yellow', .04); B(.26, .16, .05, 0, .12, .30, 'black', .02); B(.26, .05, .16, 0, .22, .33, 'black', .02)
    for x in (-.15, .15):
        T([(x, -.12, .28), (x, -.08, .74)], .012, 'black'); T([(x, .34, .38), (x, .28, .74)], .012, 'black')
        Xc(.095, x * 1.2 - .035, x * 1.2 + .035, 'rubber', -.10, .095); Xc(.08, x * 1.2 - .03, x * 1.2 + .03, 'rubber', .32, .08); Xc(.045, x * 1.2 - .04, x * 1.2 + .04, 'steel', -.10, .095)
        B(.03, .04, .82, x * .75, -.24, .03, 'dsteel', .004); B(.05, .32, .018, x * .7, -.42, .06, 'steel', .003)
    B(.34, .42, .02, 0, .10, .74, 'yellow', .01); B(.30, .02, .10, 0, -.26, .08, 'dsteel', .004); R(.05, .009, 0, -.02, .40, 'black', (.9, 0, 0)); S(.022, 0, .10, .785, 'glow_o')
    B(.04, .01, .04, -.12, -.19, .24, 'lamp', 0); B(.04, .01, .04, .12, -.19, .24, 'lamp', 0)
def _turn(a):
    for o in list(bpy.context.scene.objects):
        if o.type in ('MESH', 'CURVE', 'META') and o.parent is fpw.ROOT: pass
    fpw.ROOT.rotation_euler = (0, 0, rad(a))
def forklift(): _forklift(); _turn(-58)
def fork_front(): _forklift(); _turn(0)
def fork_back(): _forklift(); _turn(180)
def fork_left(): _forklift(); _turn(-90)
def fork_right(): _forklift(); _turn(90)
def pallet():
    for k in range(5): B(.86, .09, .02, 0, -.2 + k * .1, .07, 'card', .003)
    for x in (-.36, 0, .36): B(.08, .48, .07, x, 0, 0, 'card', .003)
    for (x, z, s, m) in ((-.21, .09, .36, 'card'), (.19, .09, .40, 'wood'), (-.06, .46, .34, 'card')):
        B(s, .38, .36, x, 0, z, m, .008); B(s + .004, .384, .03, x, 0, z + .16, 'yellow', 0)
def crane_hook():
    T([(-.03, 0, 1.0), (-.03, 0, .52)], .008, 'dsteel'); T([(.03, 0, 1.0), (.03, 0, .52)], .008, 'dsteel'); B(.14, .08, .13, 0, 0, .42, 'yellow', .02)
    T([(0, 0, .42), (0, 0, .34), (.05, 0, .29), (.06, 0, .23), (0, 0, .18), (-.06, 0, .22), (-.05, 0, .26)], .020, 'steel')
# ------------------------------------------------------------------ cargo
def pipe_valve():
    for x, h in ((-.24, .92), (.22, .92)): Z(.065, 0, h, 'steel', x); Z(.085, .10, .13, 'dsteel', x); Z(.085, .70, .73, 'dsteel', x)
    Xc(.05, -.24, .22, 'rust', 0, .42); Yc(.018, -.2, 0, 'dsteel', 0, .42); R(.11, .016, 0, -.2, .42, 'red', (math.pi / 2, 0, 0))
    for a in range(3): B(.21, .014, .014, 0, -.2, .413, 'red', 0, (0, a * 1.047, 0))
    Yc(.05, -.11, -.08, 'white', -.24, .55); B(.006, .006, .04, -.235, -.115, .55, 'black', 0)
def reactor():
    Z(.33, 0, .10, 'dsteel'); Z(.33, .84, .96, 'dsteel'); Z(.20, .10, .84, 'glow_c')
    for a in range(8): Z(.026, .08, .86, 'steel', math.cos(a * .785 + .2) * .27, math.sin(a * .785 + .2) * .27)
    for z in (.28, .47, .66): R(.235, .022, 0, 0, z, 'dsteel')
def bunk():
    for x in (-.45, .45):
        for y in (-.17, .17): Z(.016, 0, .84, 'steel', x, y)
    for z in (.16, .54): B(.90, .36, .03, 0, 0, z, 'dsteel', .004); B(.86, .33, .06, 0, 0, z + .03, 'blue' if z < .3 else 'teal', .02); B(.17, .24, .05, -.33, 0, z + .09, 'white', .02)
def cargo_net():
    B(.62, .5, .5, -.12, 0, 0, 'teal', .012); B(.36, .42, .40, .26, -.05, 0, 'card', .01); B(.40, .40, .26, -.10, 0, .5, 'yellow', .01)
    for k in range(6): T([(-.44 + k * .16, -.27, 0), (-.40 + k * .15, -.27, .5), (-.32 + k * .11, -.21, .77)], .007, 'black')
    for z in (.12, .28, .44, .60): T([(-.44, -.27, z), (0, -.285, z - .02), (.44, -.27, z)], .007, 'black')
def bridge_console():
    prof([(-.24, 0), (.16, 0), (.16, .62), (.02, .62), (-.24, .36)], .94, P('dsteel'), bev=.012)
    for k in range(3): B(.26, .012, .17, -.30 + k * .30, -.118, .43, 'glow_c' if k != 1 else 'glow_g', .002, (-.80, 0, 0))
    rn = random.Random(5)
    for i in range(12): B(.035, .012, .022, -.38 + i * .069, -.212, .385, rn.choice(['glow_r', 'glow_o', 'glow_g', 'white']), .002, (-.80, 0, 0))
    B(.90, .02, .05, 0, -.245, .06, 'yellow', .002); B(.92, .02, .03, 0, -.245, .33, 'steel', .002)
def captain_chair():
    Z(.16, 0, .04, 'dsteel'); Z(.05, .04, .20, 'steel'); B(.36, .34, .09, 0, 0, .20, 'leather', .03); B(.34, .07, .42, 0, .17, .27, 'leather', .03, (-.12, 0, 0)); B(.18, .08, .12, 0, .22, .69, 'leather', .03)
    for x in (-.21, .21): B(.07, .28, .05, x, -.02, .36, 'dsteel', .01); B(.05, .06, .02, x, -.12, .41, 'glow_c', .002)
# ------------------------------------------------------------------ scafo esterno
def o2_tank():
    for x in (-.075, .075): Z(.065, .03, .30, 'white', x); S(.065, x, 0, .30, 'white', (1, 1, .8)); Z(.067, .14, .19, 'glow_c', x); Z(.018, .34, .40, 'steel', x)
    Xc(.012, -.075, .075, 'steel', 0, .39); B(.20, .16, .03, 0, 0, 0, 'dsteel')
def _repeater(on):
    B(.44, .34, .10, 0, 0, 0, 'dsteel', .02); Z(.05, .10, .72, 'hull'); B(.26, .16, .26, 0, -.02, .22, 'hull', .02); B(.18, .012, .10, 0, -.105, .34, 'glow_r' if on else 'black', .002); B(.05, .02, .05, 0, -.11, .25, 'yellow', .006)
    for a in (-1, 1): T([(0, 0, .60), (a * .16, 0, .74), (a * .18, 0, .90)], .012, 'steel')
    for z in (.62, .70): R(.09, .012, 0, 0, z, 'glow_r' if on else 'dsteel')
    S(.045, 0, 0, .78, 'glow_r' if on else 'dsteel')
def repeater_on(): _repeater(True)
def repeater_off(): _repeater(False)
def dish():
    B(.34, .3, .08, 0, 0, 0, 'dsteel', .02); Z(.045, .08, .40, 'hull')
    o = cyl(.05, 0, .16, P('hull'), r2=.36, seg=48, bev=.004); o.location = (0, .05, .56); o.rotation_euler = (rad(38), 0, math.pi)
    T([(0, 0, .56), (0, -.24, .78)], .012, 'steel'); S(.03, 0, -.24, .78, 'glow_r')
def solar():
    Z(.035, 0, .46, 'hull'); B(.24, .2, .05, 0, 0, 0, 'dsteel', .01)
    b = B(.96, .02, .52, 0, 0, .34, 'hull', .006, (-.45, 0, 0))
    for i in range(6):
        for j in range(3): B(.14, .014, .145, -.375 + i * .15, -.02 + (j - 1) * .073, .53 + (j - 1) * .150, 'panel', .002, (-.45, 0, 0))
def thruster():
    B(.60, .40, .34, 0, .05, 0, 'hull', .04); Yc(.13, -.30, -.10, 'dsteel', 0, .19, r2=.08); Yc(.09, -.305, -.29, 'glow_c', 0, .19)
    for x in (-.24, .24): Z(.05, .34, .50, 'foil', x, .05); S(.05, x, .05, .50, 'foil')
# ------------------------------------------------------------------ Villa Goldfire
def armchair():
    B(.52, .42, .16, 0, 0, .06, 'leather', .04); B(.50, .12, .40, 0, .17, .20, 'leather', .05, (-.1, 0, 0)); B(.36, .32, .08, 0, -.05, .21, 'red', .03)
    for x in (-.25, .25): B(.12, .40, .22, x, -.02, .14, 'leather', .05); Z(.02, 0, .06, 'gold', x, -.17)
def statue():
    B(.40, .34, .10, 0, 0, 0, 'marble', .01); B(.32, .28, .16, 0, 0, .10, 'marble', .01)
    m = P('marble')
    meta('st', m, [((-.05, 0, .28), (-.06, 0, .46), .040), ((.05, 0, .28), (.05, 0, .46), .040), (0, 0, .52, (.10, .07, .09)), (0, 0, .63, (.115, .075, .10)), ((-.11, 0, .68), (-.17, -.02, .55), .032), ((-.17, -.02, .55), (-.08, -.08, .52), .028),
                    ((.11, 0, .68), (.19, 0, .78), .032), ((.19, 0, .78), (.14, -.02, .92), .026), ((0, 0, .70), (0, 0, .76), .032), (0, 0, .81, (.05, .055, .065))], .014)
    S(.05, .13, -.02, .95, 'gold')
def piano():
    prof([(-.18, .22), (.24, .22), (.24, .36), (-.18, .36)], .92, P('black'), bev=.02)
    B(.90, .02, .46, 0, .22, .36, 'black', .01, (.35, 0, 0)); B(.80, .12, .02, 0, -.21, .27, 'white', .002)
    for k in range(17): B(.022, .07, .014, -.37 + k * .046, -.19, .285, 'black', 0) if k % 7 not in (2, 6) else None
    for x in (-.38, .38): Z(.03, 0, .22, 'black', x, -.05); Z(.035, .0, .03, 'gold', x, -.05)
    B(.26, .012, .16, 0, .0, .37, 'white', .002, (-.25, 0, 0)); T([(.0, .1, .36), (.0, .1, .62)], .01, 'gold')
def dining():
    B(.98, .46, .035, 0, 0, .32, 'dwood', .01); B(.99, .20, .008, 0, -.14, .353, 'white', .002); B(.98, .01, .10, 0, -.235, .255, 'white', .002)
    for x in (-.38, .38): Z(.035, 0, .32, 'dwood', x, 0)
    for x in (-.3, .3): Z(.055, .36, .368, 'white', x, -.12); Z(.012, .36, .44, 'glass', x + .1, -.08); S(.028, x + .1, -.08, .45, 'glass')
    Z(.03, .36, .39, 'gold')
    for x in (-.07, 0, .07): T([(0, 0, .39), (x, 0, .44)], .008, 'gold'); Z(.010, .44, .53, 'white', x); S(.013, x, 0, .55, 'lamp', (1, 1, 1.6))
def topiary():
    Z(.14, 0, .18, 'stone', r2=.18); Z(.025, .18, .34, 'dwood')
    for z, r in ((.44, .20), (.66, .145), (.82, .09)): S(r, 0, 0, z, 'leaf')
def fountain():
    Z(.46, 0, .13, 'stone', bev=.02); Z(.40, .125, .135, 'water'); Z(.07, .13, .42, 'stone'); Z(.05, .42, .47, 'stone', r2=.23); Z(.20, .468, .474, 'water'); Z(.035, .47, .64, 'stone'); S(.05, 0, 0, .66, 'stone')
    for a in range(8):
        c, s = math.cos(a * .785 + .3), math.sin(a * .785 + .3)
        T([(0, 0, .70), (c * .08, s * .08, .78), (c * .16, s * .16, .62), (c * .17, s * .17, .48)], .007, 'white'); T([(c * .22, s * .22, .47), (c * .28, s * .28, .34), (c * .30, s * .30, .14)], .008, 'white')
def column():
    B(.36, .36, .06, 0, 0, 0, 'marble', .01); Z(.15, .06, .10, 'marble'); Z(.115, .10, .88, 'marble', r2=.10)
    for a in range(14): Z(.012, .11, .87, 'marble', math.cos(a * .449) * .108, math.sin(a * .449) * .108)
    Z(.12, .87, .92, 'gold'); B(.34, .34, .08, 0, 0, .92, 'marble', .01)
def chandelier():
    T([(0, 0, 1.0), (0, 0, .84)], .010, 'gold'); S(.05, 0, 0, .82, 'gold')
    for a in range(8):
        c, s = math.cos(a * .785), math.sin(a * .785)
        T([(0, 0, .80), (c * .14, s * .14, .72), (c * .25, s * .25, .78)], .010, 'gold'); Z(.012, .78, .84, 'white', c * .25, s * .25); S(.022, c * .25, s * .25, .87, 'lamp', (1, 1, 1.5)); S(.016, c * .20, s * .20, .70, 'water')
    S(.03, 0, 0, .68, 'water')
def barrel():
    n = 6
    for k in range(n):
        z0, z1 = k / n * .5, (k + 1) / n * .5
        f = lambda z: .165 + .035 * math.sin(math.pi * z / .5)
        Z(f(z0), z0, z1, 'wood', r2=f(z1), bev=0)
    for z in (.06, .17, .33, .44): R(.166 + .036 * math.sin(math.pi * z / .5), .010, 0, 0, z, 'dsteel')
    Yc(.02, -.24, -.18, 'dwood', 0, .25)
def floor_lamp():
    Z(.10, 0, .025, 'gold'); Z(.013, .02, .68, 'gold'); Z(.15, .64, .84, 'lamp', r2=.085, bev=0)
def armor():
    B(.34, .30, .07, 0, 0, 0, 'dwood', .01); s = P('steel')
    meta('ar', s, [((-.055, 0, .10), (-.06, -.01, .40), (.034, .046)), ((.055, 0, .10), (.06, -.01, .40), (.034, .046)), (0, 0, .46, (.10, .075, .06)), (0, -.01, .60, (.115, .085, .11)), (-.13, 0, .68, .052), (.13, 0, .68, .052), ((-.15, 0, .64), (-.16, -.05, .44), (.036, .030)), ((.15, 0, .64), (.17, -.06, .46), (.036, .030)), (0, 0, .82, (.058, .065, .075))], .014)
    B(.09, .02, .012, 0, -.066, .825, 'black', 0); T([(.18, -.09, .08), (.18, -.09, .98)], .010, 'dwood'); prof([(-.095, .84), (-.085, .84), (-.085, .98), (-.095, .98)], .11, P('steel'), x=.22, bev=.002); T([(0, 0, .90), (0, .04, .97), (0, .10, .95)], .022, 'red')
def globe():
    B(.62, .40, .035, 0, 0, .33, 'dwood', .01); B(.18, .34, .32, -.2, 0, .01, 'dwood', .01); B(.18, .34, .32, .2, 0, .01, 'dwood', .01)
    for x in (-.2, .2):
        for z in (.06, .17): B(.13, .01, .08, x, -.175, z, 'wood', .004); S(.010, x, -.19, z + .04, 'gold')
    S(.10, .17, 0, .50, 'blue'); R(.115, .007, .17, 0, .50, 'gold', (0, .4, 0)); Z(.04, .365, .39, 'gold', .17); Z(.05, .365, .375, 'gold', -.14, -.02); Z(.010, .37, .50, 'gold', -.14, -.02); B(.17, .08, .045, -.14, -.05, .50, 'green', .02); B(.12, .09, .012, -.02, -.10, .365, 'white', .001, (0, 0, .3))
def motorboat():
    vs, fs = [], []
    n = 14
    for i in range(n + 1):
        t = i / n; w = .20 * (1 - max(0, (t - .45) / .55) ** 2.2); x = -.46 + t * .92; h = .20 + .07 * t ** 2
        vs += [(x, -w, h), (x, -w * .75, .06 + .04 * t), (x, 0, .0 + .10 * t ** 3), (x, w * .75, .06 + .04 * t), (x, w, h)]
    for i in range(n):
        for j in range(4): a = i * 5 + j; fs.append((a, a + 1, a + 6, a + 5))
        fs.append((i * 5 + 4, i * 5, i * 5 + 5, i * 5 + 9))
    fs.append((0, 4, 3, 2, 1))
    fpw.fin(fpw.mesh_obj(vs, fs), 'boat', P('dwood'), 0, None)
    B(.34, .26, .06, -.18, 0, .21, 'white', .02); B(.10, .24, .11, -.24, 0, .25, 'leather', .03); prof([(-.12, 0), (.12, 0), (.10, .10), (-.10, .10)], .012, P('glass'), x=.06, bev=.002).location = (0, 0, .25)
    T([(-.46, -.20, .215), (0, -.205, .235), (.30, -.13, .26), (.46, 0, .275)], .010, 'gold'); S(.02, .40, -.02, .29, 'glow_r')
def ac_unit():
    B(.84, .50, .46, 0, 0, .04, 'steel', .02); B(.88, .54, .04, 0, 0, 0, 'dsteel', .01); Z(.17, .50, .54, 'black', -.18); Z(.17, .50, .54, 'black', .20)
    for k in range(9): B(.76, .012, .018, 0, -.255, .10 + k * .038, 'dsteel', 0)
    for x in (-.18, .20): R(.17, .012, x, 0, .54, 'dsteel')
def serum():
    B(.60, .34, .035, 0, 0, .34, 'steel', .008)
    for x in (-.26, .26): Z(.018, 0, .34, 'dsteel', x, -.1); Z(.018, 0, .34, 'dsteel', x, .1)
    Z(.075, .375, .44, 'glow_v', 0, 0, .03); Z(.022, .44, .52, 'glass'); Z(.03, .375, .46, 'glow_v', -.17); Z(.03, .375, .50, 'glow_r', .17); Z(.02, .375, .54, 'glow_c', .23, .05); T([(0, 0, .52), (.08, 0, .58), (.17, 0, .50)], .006, 'glass')
def garden_lamp():
    Z(.07, 0, .06, 'black'); Z(.022, .06, .66, 'black'); S(.035, 0, 0, .40, 'black'); B(.14, .14, .18, 0, 0, .68, 'lamp', .01); B(.18, .18, .03, 0, 0, .86, 'black', .01); S(.025, 0, 0, .91, 'black')
def wine_rack():
    B(.90, .26, .86, 0, .04, 0, 'dwood', .01)
    for i in range(6):
        for j in range(6): Yc(.050, -.115, -.08, 'black', -.36 + i * .144, .09 + j * .138); Yc(.026, -.16, -.09, 'green' if (i * 7 + j * 3) % 5 else 'red', -.36 + i * .144, .09 + j * .138)
# ------------------------------------------------------------------ creature
def _dog(ph, bite=0.0, lie=0.0, sit=False):
    """dobermann: ph = fase della corsa, bite = salto con fauci aperte, lie = caduta di fianco"""
    s = math.sin(ph); c = math.cos(ph)
    up = .10 * bite + .025 * abs(s) - .16 * lie
    fur = C('fur', .045, .032, .026, 0, .5, 0, .5, 60); tan = C('tan', .34, .15, .05, 0, .6)
    hz = .44 + up; hy = -.26 - .10 * bite
    els = [(0, .06, .34 + up, (.105, .20, .115)), (0, -.13, .37 + up, (.115, .12, .135)), ((0, -.16, .42 + up), (0, hy + .04, hz + .06), .070), (0, hy, hz + .09, (.070, .075, .066))]
    k = 1 - lie
    for sx, p1, p2 in ((-.075, s, c), (.075, -s, -c)):
        fz = max(0, p1) * .13 * k; bz = max(0, p2) * .10 * k
        els += [((sx, -.14, .30 + up), (sx * 1.15, -.15 - .07 * p1 * k, .17 + fz + up * .5), (.040, .030)), ((sx, .20, .30 + up), (sx * 1.2, .24 + .06 * p2 * k, .17 + bz + up * .5), (.048, .030))]
    meta('dogA', fur, els, .012)
    t2 = []
    for sx, p1, p2 in ((-.075, s, c), (.075, -s, -c)):
        fz = max(0, p1) * .13 * k; bz = max(0, p2) * .10 * k
        t2 += [((sx * 1.15, -.15 - .07 * p1 * k, .17 + fz + up * .5), (sx * 1.15, -.20 - .08 * p1 * k, .025 + fz + up * bite), (.027, .024)), ((sx * 1.2, .24 + .06 * p2 * k, .17 + bz + up * .5), (sx * 1.2, .22, .025 + bz), (.027, .024))]
    t2 += [((0, hy - .05, hz + .065), (0, hy - .15, hz + .045), (.040, .030)), (0, -.235, .32 + up, (.055, .03, .06))]
    meta('dogB', tan, t2, .012)
    if bite: meta('jaw', tan, [((0, hy - .04, hz + .02), (0, hy - .13, hz - .045), (.030, .024))], .012); B(.05, .06, .03, 0, hy - .11, hz + .0, 'red', .01); [B(.008, .008, .022, x, hy - .165, hz + .012, 'white', 0) for x in (-.02, .02)]
    S(.017, 0, hy - .172, hz + .062, 'black')
    for sx in (-1, 1):
        S(.013, sx * .032, hy - .062, hz + .112, 'glow_o'); o = cyl(.026, 0, .10, C('fur', 0, 0, 0), r2=.002, seg=10, bev=0); o.rotation_euler = (rad(90), 0, 0); o.location = (sx * .045, hy + .01, hz + .13)
    R(.068, .013, 0, -.19 - .06 * bite, .445 + up, 'steel', (.9, 0, 0))
    if lie: fpw.ROOT.rotation_euler = (0, rad(75 * lie), rad(25)); fpw.ROOT.location = (-.10 * lie, 0, .10 * lie)
    else: fpw.ROOT.rotation_euler = (0, 0, rad(16))
def dog_run1(): _dog(0.2)
def dog_run2(): _dog(1.77)
def dog_run3(): _dog(3.34)
def dog_run4(): _dog(4.91)
def dog_bite1(): _dog(.8, .6)
def dog_bite2(): _dog(.8, 1.25)
def dog_die1(): _dog(1.2, .25, .35)
def dog_die2(): _dog(1.2, 0, .7)
def dog_dead(): _dog(1.2, 0, 1.0)
def dog_idle(): _dog(math.pi * .5 + .01)
def _drone(gl=1.0, flash=False, brk=0):
    z = .58 - .16 * brk
    S(.15, 0, 0, z, 'hull', (1, 1, .72)); R(.165, .024, 0, 0, z, 'dsteel'); Yc(.060, -.165, -.10, 'black', 0, z + .01); S(.036, 0, -.155, z + .01, 'glow_r')
    for s in (-1, 1):
        T([(s * .15, 0, z), (s * .27, 0, z + .03)], .018, 'dsteel'); Z(.075, z - .03, z + .07, 'hull', s * .32, 0, .055); Z(.055, z - .05, z - .028, 'glow_c', s * .32)
        Yc(.020, -.24, -.05, 'dsteel', s * .10, z - .09)
        if flash: S(.05, s * .10, -.27, z - .09, 'glow_o'); S(.025, s * .10, -.31, z - .09, 'lamp')
    T([(.05, .02, z + .09), (.08, .02, z + .23)], .006, 'dsteel'); S(.012, .08, .02, z + .24, 'glow_r')
    if brk: rn = random.Random(brk); [S(rn.uniform(.05, .12), rn.uniform(-.25, .25), -.1, z + rn.uniform(-.15, .2), rn.choice(['glow_o', 'lamp', 'black'])) for _ in range(7 * brk)]
def drone1(): _drone()
def drone2(): _drone(); fpw.ROOT.rotation_euler = (0, rad(7), 0); fpw.ROOT.location = (0, 0, .02)
def drone_shoot(): _drone(1, True)
def drone_die1(): _drone(brk=1)
def drone_die2(): _drone(brk=2)
def _rat(ph, left):
    f = C('rat', .15, .12, .10, 0, .8, 0, .8, 90); s = math.sin(ph) * .03
    meta('rat', f, [(0, 0, .065, (.095, .05, .052)), (-.03, 0, .072, (.07, .055, .058)), ((.08, 0, .07), (.15, 0, .055), (.036, .017))], .008)
    T([(-.10, 0, .05), (-.18, 0, .03), (-.24, 0, .06 + s), (-.30, 0, .04)], .007, C and 'card'); S(.017, .085, -.028, .105, 'card'); S(.007, .115, -.032, .075, 'glow_r'); S(.007, .165, 0, .055, 'black')
    for x, k in ((-.05, 1), (.05, -1)): T([(x, -.035, .04), (x + s * k, -.04, .005)], .010, 'card')
    fpw.ROOT.rotation_euler = (0, 0, math.pi if left else 0)
def rat_r1(): _rat(1.57, False)
def rat_r2(): _rat(-1.57, False)
def rat_l1(): _rat(1.57, True)
def rat_l2(): _rat(-1.57, True)
def _beast(ph=0.0, arm='walk', hurt=0.0, melt=0.0):
    """Goldfire dopo il siero: completo blu strappato, pelle verdastra, capelli bianchi, artigli"""
    s = math.sin(ph) if arm == 'walk' else 0
    q = 1 - melt * .75
    sk = C('bskin', .085, .125, .035, 0, .42, 0, 1.0, 38); su = C('bsuit', .014, .026, .085, 0, .75, 0, .6, 60); hr = C('bhair', .50, .50, .50, 0, .8, 0, 1, 80)
    w = 1 + melt * .7; Zz = lambda z: z * q
    lean = -.05 * hurt
    E1 = [(0, 0, Zz(.36), (.17 * w, .13, .11 * q)), ((-.11, 0, Zz(.32)), (-.15, -.06 * s, Zz(.12)), (.085, .062)), ((.11, 0, Zz(.32)), (.15, .06 * s, Zz(.12)), (.085, .062)), (0, .02, Zz(.50), (.19 * w, .13, .12 * q))]
    # giacca strappata: resta sulle spalle, sul dorso e sull'alto delle braccia
    if melt < .5:
        up = arm != 'walk'
        E1 += [(-.235, .03, Zz(.735), .112), (.235, .03, Zz(.735), .112), (-.15, .05, Zz(.70), .12), (.15, .05, Zz(.70), .12), (0, .08, Zz(.68), (.20, .09, .15)), (-.17, -.045, Zz(.56), (.07, .08, .13)), (.17, -.045, Zz(.56), (.07, .08, .13)),
               ((-.29, 0, Zz(.70)), (-.335, -.02, Zz(.76 if up else .60)), .088), ((.29, 0, Zz(.70)), (.335, -.02, Zz(.76 if up and arm == 'up' else .60)), .088)]
    meta('bsuit', su, E1, .013)
    U = lambda x, y, z: (x + lean * z, y, Zz(z))
    E2 = [(*U(0, -.01, .64), (.245 * w, .155, .15 * q)), (*U(-.11, -.09, .66), (.11, .07, .08)), (*U(.11, -.09, .66), (.11, .07, .08)), (*U(-.24, 0, .72), .105), (*U(.24, 0, .72), .105), (*U(0, -.05, .82), (.095, .09, .10 * q)), (*U(0, -.10, .775), (.075, .05, .045)),
          ((-.15, -.06 * s, Zz(.12)), (-.16, -.10 - .06 * s, .03), (.055, .062)), ((.15, .06 * s, Zz(.12)), (.16, -.10 + .06 * s, .03), (.055, .062))]
    A = {'walk': (((-.29, 0, .68), (-.35, -.05 + .05 * s, .48), (-.33, -.14 + .08 * s, .30)), ((.29, 0, .68), (.35, -.05 - .05 * s, .48), (.33, -.14 - .08 * s, .30))),
         'up': (((-.29, 0, .72), (-.40, -.04, .84), (-.34, -.12, .97)), ((.29, 0, .72), (.40, -.04, .84), (.34, -.12, .97))),
         'throw': (((-.29, 0, .70), (-.38, -.02, .52), (-.30, -.10, .36)), ((.27, -.05, .70), (.22, -.24, .70), (.12, -.36, .66)))}[arm if arm != 'walk' else 'walk']
    hands = []
    for a, b, c_ in A:
        a, b, c_ = U(*a), U(*b), U(*c_)
        E2 += [(a, b, (.085, .070)), (b, c_, (.074, .058)), (*c_, .072)]
        hands.append(c_)
    meta('bskin', sk, E2, .013)
    h = U(0, -.05, .84)
    if melt < .5:
        meta('bhair', hr, [(h[0] - .08, .0, h[2] + .03, .045), (h[0] + .08, .0, h[2] + .03, .045), (h[0], .03, h[2] + .07, (.085, .06, .04)), (h[0] - .06, .02, h[2] + .09, .035), (h[0] + .05, .02, h[2] + .10, .035)], .012)
    for sx in (-1, 1):
        S(.017, h[0] + sx * .036, -.137, h[2] + .005, 'glow_r'); B(.05, .02, .014, h[0] + sx * .036, -.135, h[2] + .02, hr if False else 'black', .003, (0, sx * .35, 0))
        prof([(-.185, .52), (-.175, .70), (-.15, .74), (-.14, .50)], .022, P('white'), x=sx * .035, bev=.004) if melt == 0 else None
        o = cyl(.020, 0, .09, P('stone'), r2=.002, seg=8, bev=0); o.location = (h[0] + sx * .055, -.05, h[2] + .075); o.rotation_euler = (rad(60), rad(sx * 28), 0)
    B(.085, .03, .035 + .03 * (arm != 'walk'), h[0], -.142, h[2] - .085, 'black', .01)
    for k in range(5): B(.010, .010, .022, h[0] - .034 + k * .017, -.16, h[2] - .068, 'white', 0)
    if melt == 0: prof([(-.175, .56), (-.165, .70), (-.150, .70), (-.150, .54)], .035, P('red'), x=.01, bev=.003)
    for hd in hands:
        for k in range(4):
            o = cyl(.014, 0, .11, P('white'), r2=.001, seg=8, bev=0); o.location = (hd[0] - .045 + k * .03, hd[1] - .045, hd[2] - (.045 if arm != 'up' else -.04)); o.rotation_euler = (rad(125 if arm != 'up' else 215), 0, 0)
    if arm == 'throw': S(.075, hands[1][0], hands[1][1] - .09, hands[1][2] + .01, 'glow_v')
    if hurt: [S(.03, x, -.18, z, 'red') for x, z in ((-.08, .62), (.10, .70), (.02, .52))]
def beast_w1(): _beast(0.0)
def beast_w2(): _beast(1.57)
def beast_w3(): _beast(3.14)
def beast_w4(): _beast(4.71)
def beast_throw1(): _beast(0, 'up')
def beast_throw2(): _beast(0, 'throw')
def beast_pain(): _beast(.8, 'up', 1.0)
def beast_die1(): _beast(.8, 'up', 1, .3)
def beast_die2(): _beast(.8, 'walk', 1, .62)
def beast_dead(): _beast(.8, 'walk', 1, .88); S(.3, 0, -.1, 0, 'glow_v', (1.2, .6, .06))
def acid1(): S(.085, 0, 0, .5, 'glow_v'); [S(.03, math.cos(a) * .11, 0, .5 + math.sin(a) * .11, 'glow_v') for a in (0.3, 2.2, 4.4)]
def acid2(): S(.075, 0, 0, .5, 'glow_v'); [S(.035, math.cos(a) * .10, 0, .5 + math.sin(a) * .10, 'glow_v') for a in (1.3, 3.2, 5.4)]


# ------------------------------------------------------------------ strada (livello 0): stessi id degli sprite vecchi, ridisegnati
def _car(body, kind='sedan'):
    m = {'red': C('car_r', .42, .015, .012, .35, .22), 'blue': C('car_b', .015, .055, .30, .35, .22), 'gray': C('car_g', .22, .24, .27, .5, .24), 'police': C('car_p', .02, .022, .03, .35, .2), 'van': C('car_v', .50, .47, .40, .1, .35)}[body]
    if kind == 'van':
        prof_pts = [(-.44, .07), (.46, .07), (.46, .60), (-.18, .60), (-.32, .36), (-.45, .30)]
    else:
        prof_pts = [(-.47, .08), (.47, .08), (.47, .23), (.42, .27), (.24, .275), (.12, .42), (-.12, .42), (-.24, .28), (-.45, .235)]
    prof(prof_pts, .40, m, bev=.022)
    if kind == 'van':
        prof([(-.305, .37), (-.175, .575), (-.10, .575), (-.10, .37)], .405, P('glass'), bev=.004); B(.36, .012, .20, 0, -.25, .37, 'glass', .004, (-.58, 0, 0)); B(.405, .40, .05, 0, .20, .30, 'red', .004)
    else:
        prof([(-.205, .29), (-.10, .40), (-.012, .40), (-.012, .29)], .405, P('glass'), bev=.003); prof([(.012, .29), (.012, .40), (.10, .40), (.20, .29)], .405, P('glass'), bev=.003); B(.35, .012, .17, 0, -.178, .275, 'glass', .003, (-.72, 0, 0)); B(.35, .012, .17, 0, .18, .275, 'glass', .003, (.72, 0, 0))
    for y in (-.29, .29):
        for x in (-.185, .185): Xc(.082, x - .032, x + .032, 'rubber', y, .082); Xc(.048, x - .036, x + .036, 'steel', y, .082)
    for x in (-.135, .135): B(.075, .02, .045, x, -.468, .165, 'lamp', .006); B(.07, .02, .04, x, .47, .17, 'glow_r', .004)
    B(.14, .012, .05, 0, -.472, .15, 'black', .003); B(.42, .03, .035, 0, -.475, .085, 'dsteel', .008); B(.10, .008, .03, 0, -.492, .092, 'white', .001)
    if body == 'police':
        prof([(-.10, .10), (.14, .10), (.14, .275), (-.10, .275)], .408, P('white'), bev=.004); B(.26, .07, .035, 0, 0, .42, 'black', .008); B(.10, .06, .045, -.07, 0, .435, 'glow_r', .01); B(.10, .06, .045, .07, 0, .435, 'glow_c', .01)
    _turn(-56)
def car_red(): _car('red')
def car_blue(): _car('blue')
def car_police(): _car('police')
def car_gray(): _car('gray')
def van(): _car('van', 'van')
def street_lamp():
    Z(.055, 0, .07, 'dsteel', r2=.035); Z(.018, .05, .86, 'dsteel'); T([(0, 0, .84), (.02, 0, .93), (.10, 0, .965), (.20, 0, .955)], .013, 'dsteel'); B(.18, .09, .035, .24, 0, .935, 'dsteel', .01); B(.14, .07, .012, .24, 0, .924, 'lamp', .003); R(.026, .007, 0, 0, .30, 'dsteel')
def barrier():
    for x in (-.34, .34): T([(x - .07, 0, 0), (x, 0, .42)], .016, 'dsteel'); T([(x + .07, 0, 0), (x, 0, .42)], .016, 'dsteel')
    for z in (.20, .34):
        for k in range(8): B(.112, .03, .085, -.392 + k * .112, -.01, z, 'red' if k % 2 else 'white', .002)
    for x in (-.36, .36): S(.034, x, -.01, .47, 'glow_o')
def bin_():
    Z(.13, .02, .40, 'dsteel', r2=.145); [B(.012, .012, .34, math.cos(a * .52) * .142, math.sin(a * .52) * .142, .04, 'green', .002) for a in range(12)]; Z(.15, .40, .425, 'dsteel'); Z(.10, .425, .427, 'black'); B(.09, .06, .05, .03, 0, .42, 'white', .01, (.3, .2, .5)); B(.07, .05, .05, -.05, .02, .42, 'card', .01, (.2, 0, .9))
def street_tree():
    B(.40, .30, .035, 0, 0, 0, 'dsteel', .004); B(.30, .22, .02, 0, 0, .025, 'dwood', .004); Z(.035, .03, .50, 'dwood', r2=.022); T([(0, 0, .42), (.10, 0, .60)], .012, 'dwood'); T([(0, 0, .40), (-.12, .02, .58)], .012, 'dwood')
    rn = random.Random(5); [S(rn.uniform(.075, .12), rn.gauss(0, .13), rn.gauss(0, .08), .70 + rn.gauss(0, .10), 'leaf' if k % 3 else 'green', (1, .9, .85)) for k in range(26)]
def hydrant():
    Z(.10, 0, .035, 'dsteel'); Z(.07, .03, .30, 'red'); Z(.085, .28, .305, 'red'); S(.072, 0, 0, .31, 'red', (1, 1, .8)); Z(.02, .36, .39, 'yellow'); Xc(.032, -.12, .12, 'red', 0, .22); [Xc(.036, s * .115 - .012, s * .115 + .012, 'yellow', 0, .22) for s in (-1, 1)]; Yc(.045, -.12, -.05, 'red', 0, .19); Yc(.05, -.135, -.115, 'yellow', 0, .19)
def cone():
    B(.24, .20, .022, 0, 0, 0, 'black', .006); Z(.085, .02, .36, 'glow_o' if False else 'yellow', r2=.014); Z(.064, .13, .18, 'white', r2=.056); Z(.046, .22, .26, 'white', r2=.038)
def dumpster():
    prof([(-.20, .08), (.22, .08), (.24, .46), (-.24, .42)], .82, P('green'), bev=.012); B(.86, .28, .03, 0, -.10, .435, 'black', .01, (.09, 0, 0)); B(.86, .24, .03, 0, .13, .47, 'black', .01, (.3, 0, 0))
    for x in (-.38, -.13, .13, .38): B(.03, .02, .34, x, -.225, .09, 'dsteel', .003)
    for x in (-.32, .32): Xc(.045, x - .02, x + .02, 'rubber', -.14, .045); Xc(.045, x - .02, x + .02, 'rubber', .14, .045)
    B(.16, .10, .13, .22, -.12, .45, 'black', .05, (0, .2, .4)); B(.18, .008, .10, -.12, -.236, .22, 'white', .002)
def manhole():
    Z(.20, 0, .012, 'dsteel'); [R(.05 + k * .045, .006, 0, 0, .014, 'steel') for k in range(4)]; [B(.012, .34, .008, x, 0, .012, 'steel', .001) for x in (-.09, 0, .09)]
def traffic_light():
    Z(.06, 0, .05, 'dsteel'); Z(.020, .04, .62, 'dsteel'); B(.15, .11, .36, 0, -.01, .60, 'black', .02)
    for z, m in ((.88, 'glow_r'), (.78, 'dsteel'), (.68, 'dsteel')): Yc(.040, -.085, -.065, m, 0, z); B(.10, .06, .010, 0, -.09, z + .042, 'black', .002)
    B(.08, .05, .10, 0, -.02, .30, 'yellow', .01)
def booth():
    B(.66, .46, .04, 0, 0, 0, 'concrete', .004); B(.62, .42, .32, 0, 0, .04, 'blue', .01); [B(.03, .03, .40, x, y, .36, 'white', .004) for x in (-.295, .295) for y in (-.195, .195)]; B(.56, .37, .38, 0, 0, .36, 'glass', .004); B(.72, .54, .05, 0, 0, .75, 'white', .012); B(.30, .02, .07, 0, -.27, .765, 'glow_o', .002); B(.10, .02, .10, .10, -.10, .42, 'glow_g', .002); B(.58, .008, .05, 0, -.214, .22, 'yellow', .001)
def stanchion():
    for x in (-.30, .30): Z(.075, 0, .025, 'gold'); Z(.014, .02, .40, 'gold'); S(.028, x * 0, 0, .42, 'gold')
    [setattr(o, 'location', o.location) for o in ()]; T([(0, 0, .37), (.16, 0, .27), (.34, 0, .24), (.49, 0, .28)], .018, 'red'); T([(0, 0, .37), (-.16, 0, .27), (-.34, 0, .24), (-.49, 0, .28)], .018, 'red')
# --- nuovi arredi di strada (id 1040+)
def excavator():
    for x in (-.17, .17): prof([(-.26, .05), (-.22, .0), (.22, .0), (.26, .05), (.22, .13), (-.22, .13)], .10, P('rubber'), x=x, bev=.01)
    B(.34, .40, .17, 0, .04, .14, 'yellow', .02); B(.17, .22, .24, -.09, -.02, .30, 'glass', .01); B(.19, .24, .02, -.09, -.02, .54, 'yellow', .006); B(.14, .20, .10, .09, .12, .31, 'dsteel', .01)
    T([(.08, -.12, .30), (.08, -.26, .62), (.08, -.40, .70)], .032, 'yellow'); T([(.08, -.40, .70), (.08, -.56, .36)], .026, 'yellow'); prof([(-.64, .20), (-.50, .20), (-.48, .36), (-.58, .36)], .16, P('dsteel'), x=.08, bev=.01); _turn(-62)
def scaffold():
    for x in (-.42, .42):
        for y in (-.12, .14): Z(.014, 0, .98, 'steel', x, y)
    for z in (.32, .66): B(.90, .30, .025, 0, 0, z, 'wood', .004); [B(.90, .02, .02, 0, y, z + .14, 'steel', .003) for y in (-.12, .14)]
    T([(-.42, -.12, .02), (.42, -.12, .32)], .010, 'steel'); T([(.42, -.12, .34), (-.42, -.12, .66)], .010, 'steel'); B(.12, .10, .10, .2, 0, .345, 'blue', .01); Z(.05, .685, .77, 'white', -.2, 0)
def cement_mixer():
    T([(-.2, .1, 0), (-.05, 0, .3)], .015, 'dsteel'); T([(.2, .1, 0), (.05, 0, .3)], .015, 'dsteel'); [Xc(.09, x - .02, x + .02, 'rubber', .08, .09) for x in (-.21, .21)]
    o = cyl(.12, -.18, .06, P('yellow'), z=0, r2=.19, seg=40, bev=.01); o.location = (0, 0, .42); o.rotation_euler = (rad(-28), 0, 0); o = cyl(.19, .06, .20, P('yellow'), z=0, r2=.10, seg=40, bev=.01); o.location = (0, 0, .42); o.rotation_euler = (rad(-28), 0, 0); B(.14, .12, .14, .24, .05, .24, 'dsteel', .01); R(.12, .010, -.24, -.02, .40, 'black', (0, 1.57, 0))
def brick_pile():
    B(.70, .44, .06, 0, 0, 0, 'wood', .004); rn = random.Random(2)
    for j in range(6):
        for i in range(6 - (j == 5) * 3): [B(.108, .05, .05, -.28 + i * .112 + rn.gauss(0, .004), y, .062 + j * .054, 'rust', .004) for y in (-.16, -.08, 0, .08)]
def phone_booth():
    B(.40, .36, .05, 0, 0, 0, 'red', .006); [B(.04, .04, .80, x, y, .05, 'red', .006) for x in (-.18, .18) for y in (-.15, .15)]; B(.42, .38, .10, 0, 0, .84, 'red', .02); B(.30, .01, .05, 0, -.192, .87, 'lamp', .002); B(.33, .012, .74, 0, .14, .08, 'glass', .002); B(.012, .28, .74, -.175, 0, .08, 'glass', .002); B(.14, .07, .20, 0, .10, .44, 'black', .01); B(.05, .03, .16, -.05, .05, .46, 'dsteel', .01)
    [B(.33, .014, .014, 0, -.155, z, 'red', .002) for z in (.25, .45, .65)]; [B(.014, .014, .74, x, -.155, .08, 'red', .002) for x in (-.06, .06)]
def newsstand():
    B(.84, .40, .42, 0, .02, 0, 'green', .01); B(.90, .10, .03, 0, -.18, .42, 'wood', .004); B(.80, .02, .36, 0, .18, .44, 'dwood', .004); rn = random.Random(1)
    [B(.085, .012, .12, -.34 + i * .098, .16 - j * .02, .47 + j * .155, rn.choice(['white', 'red', 'yellow', 'blue', 'teal', 'lamp']), .001, (-.15, 0, 0)) for i in range(8) for j in range(2)]; [B(.12, .07, .02 + .012 * (i % 3), -.3 + i * .15, -.18, .45, rn.choice(['white', 'white', 'yellow']), .002) for i in range(5)]
    [B(.112, .46, .02, -.392 + k * .112, -.06, .86, 'green' if k % 2 else 'white', .002, (.22, 0, 0)) for k in range(8)]; [Z(.012, .42, .84, 'dsteel', x, -.22) for x in (-.42, .42)]
def planter():
    B(.62, .28, .22, 0, 0, 0, 'concrete', .015); B(.56, .22, .02, 0, 0, .205, 'dwood', .002); rn = random.Random(8); [S(rn.uniform(.05, .085), rn.uniform(-.24, .24), rn.uniform(-.07, .07), .25 + rn.uniform(0, .10), 'leaf' if k % 2 else 'green') for k in range(22)]; [S(.020, rn.uniform(-.25, .25), -.10, .28 + rn.uniform(0, .10), rn.choice(['red', 'yellow', 'white'])) for k in range(12)]
def motorbike():
    for y in (-.25, .25): Xc(.105, -.028, .028, 'rubber', y, .105); Xc(.066, -.032, .032, 'steel', y, .105)
    B(.10, .20, .13, 0, .01, .12, 'dsteel', .02); prof([(-.16, .26), (.02, .25), (.06, .36), (-.12, .37)], .12, C('moto', .42, .015, .012, .35, .2), bev=.02); prof([(.02, .27), (.28, .32), (.27, .37), (.05, .34)], .11, P('black'), bev=.015); T([(0, -.25, .105), (0, -.14, .40)], .015, 'steel'); T([(-.13, -.12, .42), (.13, -.12, .42)], .010, 'black'); S(.045, 0, -.20, .35, 'lamp'); T([(.05, .0, .12), (.06, .30, .13)], .02, 'steel'); _turn(-64)
def portable_toilet():
    B(.44, .42, .05, 0, 0, 0, 'dsteel', .004); B(.42, .40, .80, 0, 0, .05, 'blue', .012); B(.32, .015, .70, 0, -.20, .08, 'teal', .008); B(.46, .44, .06, 0, 0, .85, 'white', .025); B(.05, .02, .05, .11, -.215, .42, 'glow_g', .003); [B(.18, .012, .012, 0, -.215, .66 + k * .03, 'black', .001) for k in range(3)]
def work_light():
    [T([(0, 0, .30), (math.cos(a) * .22, math.sin(a) * .16, 0)], .012, 'yellow') for a in (.5, 2.6, 4.7)]; Z(.013, .28, .72, 'steel'); B(.44, .03, .03, 0, 0, .70, 'dsteel', .004); [B(.19, .09, .15, x, -.03, .72, 'yellow', .012) for x in (-.12, .12)]; [B(.16, .012, .12, x, -.08, .735, 'lamp', .003) for x in (-.12, .12)]
def flagpole():
    Z(.10, 0, .06, 'stone', r2=.08); Z(.013, .05, .98, 'steel'); S(.022, 0, 0, .98, 'gold'); prof([(0, .66), (0, .94), (.02, .94), (.02, .66)], .01, P('blue'), bev=0); [B(.055, .012, .26 - .01 * (k % 2), .045 + k * .054, .010 * math.sin(k * 1.3), .68 + .006 * math.sin(k), 'blue', .001, (0, 0, .25 * math.cos(k * 1.3))) for k in range(7)]; S(.055, .20, -.018, .81, 'gold', (1, .3, 1))
def bollards():
    for x in (-.34, 0, .34): Z(.045, 0, .30, 'dsteel', x); Z(.048, .22, .25, 'glow_c', x); S(.045, x, 0, .30, 'dsteel')
def cable_reel():
    for x in (-.14, .14): Xc(.24, x - .015, x + .015, 'wood', 0, .24)
    Xc(.17, -.13, .13, 'black', 0, .24); Xc(.04, -.17, .17, 'steel', 0, .24); _turn(-40)
def pipes_stack():
    [Yc(.075, -.22, .22, 'concrete', -.30 + i * .155, .078 + j * .135) if False else Yc(.075, -.22, .22, 'concrete', -.30 + i * .155 + j * .078, .078 + j * .135) for j in range(3) for i in range(5 - j)]; [Yc(.055, -.225, -.218, 'black', -.30 + i * .155 + j * .078, .078 + j * .135) for j in range(3) for i in range(5 - j)]
def lobby_plant():
    Z(.10, 0, .20, 'white', r2=.13); Z(.115, .195, .205, 'dwood')
    for k in range(16): a = k * 2.4; r = .10 + .012 * k; T([(0, 0, .2), (math.cos(a) * r * .5, math.sin(a) * r * .4, .45 + .012 * k), (math.cos(a) * r * 1.4, math.sin(a) * r, .55 + .018 * k)], .016, 'leaf')
def trash_bags():
    [S(r, x, y, r * .8, 'black', (1, .9, .85)) for r, x, y in ((.12, -.2, 0), (.14, .05, .03), (.10, .24, -.02), (.09, -.05, -.10))]; B(.16, .12, .12, .30, -.12, 0, 'card', .006, (0, 0, .4))
def newspapers():
    rn = random.Random(4); [B(.14, .10, .004, rn.uniform(-.34, .34), rn.uniform(-.10, .10), .002 + k * .001, 'white' if k % 3 else 'card', .001, (0, rn.uniform(-.1, .1), rn.uniform(0, 3))) for k in range(8)]
def steam_grate():
    B(.46, .24, .014, 0, 0, 0, 'dsteel', .003); [B(.018, .20, .01, -.19 + k * .042, 0, .012, 'black', .001) for k in range(10)]; st = C('steam', .55, .58, .62, 0, 1, .10); [ball(.05 + .018 * k, (.02 * math.sin(k * 1.7), 0, .10 + k * .10), st, (1, .6, 1)) for k in range(6)]
def bags_rubble(): rubble()


# comandi della missione dell'hangar: ogni quadro ha due stati (da fare / fatto)
def _panel(done, kind):
    B(.50, .34, .10, 0, 0, 0, 'black', .02); B(.36, .24, .42, 0, .02, .10, 'dsteel', .02); B(.52, .30, .10, 0, -.02, .50, 'hull', .02, (rad(24), 0, 0))
    g = 'glow_g' if done else 'glow_r'
    B(.40, .02, .015, 0, -.19, .60, g, .003); B(.30, .30, .02, 0, .14, .62, 'black', .01, (rad(80), 0, 0)); B(.44, .05, .30, 0, .15, .60, 'black', .02); B(.38, .012, .24, 0, .118, .63, 'panel', .004)
    if kind == 'clamp':
        B(.14, .10, .05, 0, -.05, .60, 'yellow', .01); a = rad(-38 if done else 38)
        o = box((.045, .045, .26), (.13 * math.sin(a), -.08, .62 + .13 * math.cos(a)), P('steel'), .008, (0, a, 0)); S(.045, .26 * math.sin(a), -.08, .62 + .26 * math.cos(a), 'red')
        R(.085, .014, 0, .105, .75, g, (rad(90), 0, 0)); B(.05, .012, .10, -.0, .105, .70, g, .002)
    elif kind == 'pump':
        R(.09, .018, -.10, -.09, .60, 'red', (rad(60), 0, 0)); T([(.18, -.05, .20), (.30, -.10, .30), (.34, -.08, .10), (.30, 0, .02)], .035, 'rubber'); Z(.05, .58, .70, 'gold', .13, -.05)
        n = 8 if done else 2; [B(.028, .012, .10, -.14 + k * .04, .105, .69, g, .002) for k in range(n)]
    else:
        [B(.035, .035, .02, -.15 + (k % 6) * .06, -.10 + (k // 6) * .07, .60 + (k // 6) * .03, ('glow_o', 'glow_c', g)[k % 3], .003) for k in range(12)]
        B(.30, .012, .16, 0, .105, .67, 'glow_c' if done else 'panel', .003); h = .13 if done else .02
        B(.26, .014, .14 - h, 0, .10, .68 + h, 'glow_o' if not done else 'dsteel', .002)
def clamp_on(): _panel(False, 'clamp')
def clamp_off(): _panel(True, 'clamp')
def pump_on(): _panel(False, 'pump')
def pump_off(): _panel(True, 'pump')
def gatectl_on(): _panel(False, 'gate')
def gatectl_off(): _panel(True, 'gate')


def dossier_folder():
    B(.40, .03, .46, 0, .03, .01, 'card', .006); B(.14, .03, .05, -.11, .03, .46, 'card', .006); B(.36, .012, .42, .015, .006, .025, 'white', .002, (0, 0, .03)); B(.40, .03, .38, 0, -.03, .01, 'card', .006, (-.10, 0, 0))
    B(.32, .012, .07, 0, -.075, .20, 'red', .002, (-.10, 0, 0)); [B(.03, .008, .035, -.12 + k * .048, -.083, .217, 'white', .001, (-.10, 0, 0)) for k in range(6)]; Yc(.035, -.085, -.07, 'gold', .12, .32)
def rotary_item():
    fpw.model_rotary()
    fpw.ROOT.scale = (1.55,) * 3; fpw.ROOT.rotation_euler = (0, rad(-6), rad(-68)); fpw.ROOT.location = (-.24, 0, .13)
def rotary_belt():
    B(.40, .26, .20, 0, 0, 0, 'dsteel', .01); B(.42, .27, .03, 0, 0, .15, 'gold', .004); B(.16, .012, .06, 0, -.135, .07, 'glow_o', .002)
    for k in range(9):
        o = fpw.cyl(.016, 0, .10, 'brass', r2=.010, seg=12, bev=0); o.location = (-.16 + k * .04, -.05, .20 + .025 * math.sin(k * .8)); o.rotation_euler = (rad(90), 0, 0)


SPRITES = {957: 'desk', 958: 'office_chair', 959: 'locker', 960: 'bench', 961: 'ticket_machine', 962: 'turnstile', 963: 'rubble', 964: 'oil_drum', 965: 'station_clock', 966: 'signal_red', 967: 'signal_green', 968: 'forklift',
           969: 'pallet', 970: 'crane_hook', 971: 'pipe_valve', 972: 'reactor', 973: 'bunk', 974: 'cargo_net', 975: 'bridge_console', 976: 'captain_chair', 977: 'o2_tank', 978: 'repeater_on', 979: 'repeater_off', 980: 'dish', 981: 'solar',
           982: 'thruster', 983: 'armchair', 984: 'statue', 985: 'piano', 986: 'dining', 987: 'topiary', 988: 'fountain', 989: 'column', 990: 'chandelier', 991: 'barrel', 992: 'floor_lamp', 993: 'armor', 994: 'globe', 995: 'motorboat',
           996: 'ac_unit', 997: 'serum', 998: 'garden_lamp', 999: 'wine_rack',
           900: 'car_red', 901: 'car_blue', 902: 'car_police', 903: 'van', 904: 'street_lamp', 905: 'barrier', 906: 'bench', 907: 'bin_', 908: 'street_tree', 909: 'hydrant', 910: 'cone', 911: 'dumpster', 912: 'car_gray', 913: 'manhole', 914: 'traffic_light', 915: 'booth', 954: 'stanchion',
           1040: 'excavator', 1041: 'scaffold', 1042: 'cement_mixer', 1043: 'brick_pile', 1044: 'phone_booth', 1045: 'newsstand', 1046: 'planter', 1047: 'motorbike', 1048: 'portable_toilet', 1049: 'work_light', 1050: 'flagpole', 1051: 'bollards', 1052: 'cable_reel', 1053: 'pipes_stack', 1054: 'lobby_plant', 1055: 'trash_bags', 1056: 'newspapers', 1057: 'steam_grate',
           1060: 'clamp_on', 1061: 'clamp_off', 1062: 'pump_on', 1063: 'pump_off', 1064: 'gatectl_on', 1065: 'gatectl_off',
           1035: 'rotary_item', 1036: 'rotary_belt', 1037: 'dossier_folder',
           1000: 'dog_run1', 1001: 'dog_run2', 1002: 'dog_run3', 1003: 'dog_run4', 1004: 'dog_bite1', 1005: 'dog_bite2', 1006: 'dog_die1', 1007: 'dog_die2', 1008: 'dog_dead', 1009: 'dog_idle',
           1010: 'drone1', 1011: 'drone2', 1012: 'drone_shoot', 1013: 'drone_die1', 1014: 'drone_die2', 1015: 'rat_r1', 1016: 'rat_r2', 1017: 'rat_l1', 1018: 'rat_l2',
           1019: 'fork_front', 1020: 'fork_back', 1021: 'fork_left', 1022: 'fork_right',
           1023: 'beast_w1', 1024: 'beast_w2', 1025: 'beast_w3', 1026: 'beast_w4', 1027: 'beast_throw1', 1028: 'beast_throw2', 1029: 'beast_pain', 1030: 'beast_die1', 1031: 'beast_die2', 1032: 'beast_dead', 1033: 'acid1', 1034: 'acid2'}


def scene(res=256):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fpw.MATS.clear(); fpw.TAG.clear()
    sc = bpy.context.scene
    fpw.ROOT = bpy.data.objects.new('root', None); sc.collection.objects.link(fpw.ROOT)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam)
    cd.type = 'ORTHO'; cd.ortho_scale = 1.0
    a = rad(9)
    cam.rotation_euler = (math.pi / 2 - a, 0, 0)
    # il fondo dell'immagine e' il pavimento a y = -0.12
    cam.location = (0, -4 * math.cos(a), .5 * math.cos(a) + .5 * (1 - math.cos(a)) + 4 * math.sin(a) - .01)
    sc.camera = cam
    for e, rot, col in ((3.2, (52, 0, -38), (1, .95, .85)), (1.1, (60, 0, 60), (.6, .75, 1)), (1.6, (-50, 0, 20), (.8, .9, 1))):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = col; l.angle = .2
        o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); o.rotation_euler = tuple(rad(q) for q in rot)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .37, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'
    return sc


def render_sprite(name, out='/tmp/props'):
    sc = scene()
    globals()[name]()
    for o in list(sc.objects):      # anche le metaball seguono la rotazione del modello
        if o.type == 'META':
            o.parent = fpw.ROOT
    os.makedirs(out, exist_ok=True)
    sc.render.filepath = f'{out}/{name}.png'
    bpy.ops.render.render(write_still=True)
    return f'{out}/{name}.png'


def to_index(path):
    from sdf2 import quantize
    im = np.asarray(Image.open(path).convert('RGBA'), float) / 255
    n = im.shape[0] // 64
    a = im[..., 3].reshape(64, n, 64, n).mean((1, 3))
    rgb = (im[..., :3] * im[..., 3:]).reshape(64, n, 64, n, 3).mean((1, 3)) / np.maximum(a, 1e-3)[..., None]
    rgb = np.clip((rgb - .02) * 1.12, 0, 1)
    lum = rgb.mean(-1, keepdims=True)
    rgb = np.clip(lum + (rgb - lum) * 1.25, 0, 1)
    return quantize(rgb, a, dither=2.0)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    want = None if not a or a[0] == 'all' else a[0].split(',')
    from gen_metro_ambient import save_sprite
    pal = np.array(__import__('sdf2').palette()); pal = (pal * 255 if pal.max() <= 1 else pal).astype(np.uint8)
    tiles = []
    for i, n in SPRITES.items():
        if want and n not in want:
            continue
        idx = to_index(render_sprite(n))
        save_sprite(i, idx)
        rgba = np.dstack([pal[idx], (idx > 0) * 255]).astype(np.uint8)
        tiles.append((i, n, Image.fromarray(rgba, 'RGBA').resize((128, 128), Image.NEAREST)))
        print('SPRITE', i, n, flush=True)
    if '--sheet' in sys.argv:
        from PIL import ImageDraw
        W = 10
        sh = Image.new('RGB', (W * 132, ((len(tiles) + W - 1) // W) * 146), (92, 92, 100)); d = ImageDraw.Draw(sh)
        for k, (i, n, im) in enumerate(tiles):
            sh.paste(im, (k % W * 132, k // W * 146), im); d.text((k % W * 132, k // W * 146 + 130), f'{i} {n}', fill=(255, 255, 0))
        sh.save(sys.argv[sys.argv.index('--sheet') + 1])
