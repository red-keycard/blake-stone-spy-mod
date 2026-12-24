import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import sys, math
import numpy as np
sys.argv=['x',paths.MOD,paths.VGAPAL]
import gen_city as gc
r=np.random.default_rng(3)
CX,CY=32,31
def frame(k):
    rgb=np.zeros((64,64,3)); a=np.zeros((64,64))
    def put(x,y,c,al=1):
        if 0<=x<64 and 0<=y<64: rgb[y,x]=c; a[y,x]=al
    # polvere (grigio caldo), cresce e si dirada
    rad=[3.0,6.0,8.5,10.5][k]; dens=[0.5,0.9,0.75,0.45][k]
    for y in range(64):
        for x in range(64):
            d=math.hypot(x-CX,(y-CY)*1.15)
            if d<rad and r.random()<dens*(1-0.5*d/rad):
                g=150-int(40*d/rad)+r.integers(-12,12)
                put(x,y,(g,g-8,g-20))
    # nucleo luminoso e scintille
    if k<=1:
        core=[(255,255,220),(255,220,120)][k]
        for dx in range(-2+k,3-k):
          for dy in range(-2+k,3-k):
            if abs(dx)+abs(dy)<=2-k:
                put(CX+dx,CY+dy,core)
        n=[9,12][k]
        for i in range(n):
            ang=r.uniform(0,2*math.pi); L=[6,11][k]+r.integers(0,2)
            for t in range(1,L):
                c=(255,200-15*t,60) if t<L-1 else (230,120,30)
                put(int(round(CX+math.cos(ang)*t*([1.0,1.2][k]))),int(round(CY+math.sin(ang)*t*0.9+(0.06*t*t if k else 0))),c)
    return gc.quantize(rgb,a)
for k in range(4):
    idx=frame(k); gc.save_sprite(918+k,idx); gc.save_preview(f"sprite_{918+k}",idx)
