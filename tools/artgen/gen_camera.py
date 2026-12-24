import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import paths  # noqa: E401,E402
import sys
import numpy as np
sys.argv=['x',paths.MOD,paths.VGAPAL]
import gen_city as gc

BODY, BODY_D, BODY_L, LENS, GLASS, MOUNT = (196,200,208), (120,124,134), (232,234,240), (20,22,30), (60,90,140), (80,82,90)

def cam(kind):
    rgb=np.zeros((64,64,3)); a=np.zeros((64,64))
    def put(x,y,c):
        if 0<=x<64 and 0<=y<64: rgb[y,x]=c; a[y,x]=1
    def rect(x0,y0,x1,y1,c):
        for y in range(y0,y1+1):
            for x in range(x0,x1+1): put(x,y,c)
    # staffa al soffitto
    rect(29,0,34,1,MOUNT); rect(31,2,32,5,MOUNT)
    if kind=='broken':
        # corpo inclinato e penzolante, obiettivo rotto, cavi
        for i in range(10):
            rect(28+i//2, 6+i, 33+i//2, 7+i, BODY_D if i%3 else BODY)
        put(34,17,(30,30,30)); put(35,18,(255,200,80)); put(33,19,(255,240,160)); put(36,16,(255,160,40))
        rect(31,6,31,12,(40,40,40))
        return gc.quantize(rgb,a)
    rect(31,5,32,6,MOUNT)
    if kind in ('front','alert'):
        rect(26,7,37,15,BODY); rect(26,7,37,7,BODY_L); rect(26,15,37,15,BODY_D)
        rect(24,6,39,6,BODY_D)                           # tettuccio parasole
        for y in range(9,15):                            # obiettivo rotondo
            for x in range(28,36):
                dx,dy=x-31.5,y-11.5
                d=dx*dx+dy*dy
                if d<=9: put(x,y,LENS)
                if d<=4: put(x,y,GLASS)
                if d<=1: put(x,y,(150,200,250))
        put(36,8,(255,40,30) if kind=='alert' else (40,200,60))
        if kind=='alert':
            put(35,8,(255,120,90)); put(36,9,(200,30,20)); put(37,8,(200,30,20))
    else:
        # vista di profilo: corpo allungato, obiettivo da un lato
        rect(24,8,39,14,BODY); rect(24,8,39,8,BODY_L); rect(24,14,39,14,BODY_D)
        rect(22,7,41,7,BODY_D)
        lens_x = 21 if kind=='left' else 40
        rect(min(lens_x,lens_x+2),9,max(lens_x,lens_x+2)-0,13,LENS)
        rect(lens_x+ (1 if kind=='left' else 0),10,lens_x+(1 if kind=='left' else 1),12,GLASS)
        if kind=='right':
            rgb=rgb; 
        put(30 if kind=='left' else 33,9,(40,200,60))
    return gc.quantize(rgb,a)

for sid,k in ((922,'front'),(923,'left'),(924,'right'),(925,'broken'),(926,'alert')):
    idx=cam(k); gc.save_sprite(sid,idx); gc.save_preview(f'sprite_{sid}',idx)
print('ok')
