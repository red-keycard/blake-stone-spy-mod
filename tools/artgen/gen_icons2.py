import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import sys, struct
import numpy as np
from PIL import Image, ImageDraw
sys.argv=['x',paths.MOD,paths.VGAPAL]
import gen_city as gc
def icon(name, draw):
    im=Image.new('RGBA',(26,12),(0,0,0,0)); d=ImageDraw.Draw(im); draw(d)
    a=np.array(im).astype(float); idx=gc.quantize(a[...,:3],(a[...,3]>0).astype(float))
    with open(f'{paths.GFX}/{name}.bsm','wb') as f:
        f.write(b'BSM1'+struct.pack('<HH',26,12)+idx.astype(np.uint8).tobytes())
    Image.fromarray(np.dstack([gc.PAL[idx].astype(np.uint8),((idx>0)*255).astype(np.uint8)]),'RGBA').resize((104,48),Image.NEAREST).save(f'{paths.GFX}/{name}.png')
def shotgun(d):
    d.rectangle([1,4,9,7],fill=(70,74,84)); d.rectangle([9,3,24,4],fill=(150,154,166)); d.rectangle([9,5,24,6],fill=(120,124,134))
    d.rectangle([12,7,17,8],fill=(36,36,40)); d.rectangle([4,8,6,10],fill=(36,36,40)); d.point([(14,2),(18,2),(22,2)],fill=(255,140,40))
def rail(d):
    d.rectangle([1,5,8,7],fill=(50,54,64)); d.rectangle([8,4,25,4],fill=(175,182,192)); d.rectangle([8,7,25,7],fill=(175,182,192))
    d.rectangle([8,5,25,6],fill=(90,235,255)); d.rectangle([3,2,7,3],fill=(36,36,40)); d.rectangle([3,8,5,10],fill=(36,36,40))
icon('icon_shotgun',shotgun); icon('icon_rail',rail); print('ok')
