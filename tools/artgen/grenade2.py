import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import sys, os, math
import numpy as np
sys.argv=['x',paths.GFX,paths.VGAPAL]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_models as gm
from sdf_render import Shape, render, rot_x, rot_y, rot_z, sd_capsule, sd_round_box, sd_cyl_z
G, GD, POLY, CHROME, CYAN = gm.GLOVE, gm.GLOVE_D, gm.POLY, (150,156,170), (60,230,255)
GL = (214, 128, 40)

def cap(a,b,r): return lambda p: sd_capsule(p,a,b,r)
def box(b,r): return lambda p: sd_round_box(p,b,r)

def grenade(s, c=(0,0,0)):
    c=np.array(c,float)
    s.append(Shape(lambda p: np.linalg.norm(p,axis=-1)-1.45, POLY, 0.55, 30, pos=tuple(c)))
    s.append(Shape(lambda p: sd_cyl_z(p @ rot_x(math.pi/2).T, 1.5, -0.14, 0.14), CYAN, 0.0, pos=tuple(c), emissive=True))
    s.append(Shape(box((0.42,0.32,0.42),0.08), CHROME, 0.8, 40, pos=tuple(c+[0,1.55,0])))
    s.append(Shape(lambda p: np.linalg.norm(p,axis=-1)-0.18, (255,70,50), 0.0, pos=tuple(c+[0.0,1.95,-0.1]), emissive=True))
    # leva (spoon) lungo il fianco destro
    s.append(Shape(cap((0.4,1.7,0),(1.25,0.6,-0.2),0.12), CHROME, 0.8, 40, pos=tuple(c)))

def hand(s):
    # dorso della mano sul lato destro della granata
    s.append(Shape(box((0.55,1.25,1.1),0.55), G, 0.15, 10, pos=(1.75,-1.0,0.2)))
    # quattro dita che passano DAVANTI alla granata (da destra verso sinistra)
    for i,y in enumerate((-0.05,-0.55,-1.0,-1.38)):
        r=0.36-0.025*i
        zf=-math.sqrt(max(1.45**2-y*y,0.2))-r*0.6
        a=(1.75, y+0.05, -0.55); b=(0.85, y, zf+0.05); c=(-0.15-0.1*(i==1), y-0.08, zf-0.05)
        col = G if i%2==0 else GD
        s.append(Shape(cap(a,b,r+0.03), col, 0.2, 12))
        s.append(Shape(cap(b,c,r), col, 0.2, 12))
        s.append(Shape(lambda p: np.linalg.norm(p,axis=-1)-(r*0.95), GL, 0.25, 14, pos=c))
    # pollice che sale sul fianco sinistro a bloccare la leva
    s.append(Shape(cap((1.2,-1.6,-0.6),(-0.6,-1.2,-1.2),0.42), GL, 0.15, 10))
    s.append(Shape(cap((-0.6,-1.2,-1.2),(-1.25,-0.2,-0.9),0.38), GL, 0.15, 10))

def scene(held=True, x=0.0, y=0.0, rz=0.0, ry=0.0):
    s=[]
    if held: grenade(s)
    hand(s)
    R=rot_z(rz)@rot_y(ry)
    for sh in s:
        sh.pos=sh.pos@R.T+np.array([x,y,0]); sh.rot=R@sh.rot
    wrist=np.array([1.9,-1.8,0.2])@R.T+np.array([x,y,0])
    anchor=wrist+np.array([0.0,-14.0,1.0])
    s.append(Shape(cap((0,0,0),tuple(anchor-wrist),1.6), G, 0.12, 8, pos=tuple(wrist)))
    s.append(Shape(cap((0,0,0),tuple((anchor-wrist)*0.15),1.75), GD, 0.1, 8, pos=tuple(wrist)))  # polsino
    return s

def frame(name, held, x, y, rz, ry):
    rgb,a=render(scene(held,x,y,rz,ry),54,48,(0,0,-11),(0,0,0),fov_deg=42)
    gm.to_sprite(rgb,a,name)

frame('grenade_idle', True, -0.7, -1.0, 0.0, 0.0)
frame('grenade_throw', True, -0.7, 0.6, 0.0, 0.0)
frame('grenade_empty', False, -0.7, -1.6, 0.0, 0.0)
