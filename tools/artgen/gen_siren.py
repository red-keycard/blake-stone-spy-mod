import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import sys
import numpy as np
sys.argv=['x',paths.MOD,paths.VGAPAL]
import gen_city as gc

def siren(lit):
    rgb=np.zeros((64,64,3)); a=np.zeros((64,64))
    cx=31.5
    def put(x,y,c):
        rgb[y,x]=c; a[y,x]=1
    for x in range(28,36): put(x,0,(70,72,78))          # piastra al soffitto
    for y in (1,2):
        for x in range(30,34): put(x,y,(90,92,98) if x<32 else (60,62,68))
    for x in range(28,36): put(x,3,(150,152,160) if x<32 else (100,102,110))  # base cromata
    for y in range(4,10):                                # cupola
        hw=3.6 if y<8 else 3.6-(y-7)*1.1
        for x in range(64):
            dx=(x-cx)/hw
            if abs(dx)<=1:
                shade=1-0.45*abs(dx)-0.2*max(dx,0)
                if lit:
                    c=np.array((255,60,40))*shade+np.array((255,200,170))*max(0,0.6-abs(dx+0.25))*(1 if 5<=y<=7 else 0.4)
                else:
                    c=np.array((110,15,12))*shade
                    if abs(dx+0.4)<0.2 and y<8: c=c+40
                put(x,y,np.clip(c,0,255))
    return gc.quantize(rgb,a)

for i,lit in ((916,False),(917,True)):
    idx=siren(lit)
    gc.save_sprite(i,idx); gc.save_preview(f"sprite_{i}",idx)
