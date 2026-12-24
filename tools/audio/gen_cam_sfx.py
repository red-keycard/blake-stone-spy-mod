import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
def beep():
    t=t_axis(0.09); return np.sin(2*np.pi*1850*t)*np.minimum(1,t/0.004)*np.exp(-t/0.05)
def brk():
    s=0.8; t=t_axis(s)
    glass=hp(noise(s),3000)*np.exp(-t/0.08)*0.8
    r=np.random.default_rng(3); tink=np.zeros(len(t))
    for _ in range(12):
        st=int(SR*r.uniform(0.02,0.4)); f=r.uniform(3000,7000); tt=t_axis(0.06)
        x=np.sin(2*np.pi*f*tt)*np.exp(-tt/0.015)*r.uniform(0.1,0.3); tink[st:st+len(x)]+=x[:len(t)-st]
    zap=np.sign(np.sin(2*np.pi*90*t))*bp(noise(s),200,3000)*np.exp(-t/0.2)*0.4*(t<0.35)
    return reverb(mix(glass,tink,zap),0.6,0.12,0.2,7000,4)
def klaxon():
    s=2.4; t=t_axis(s)
    gate=((t%0.6)<0.42).astype(float)
    f=np.where((t%1.2)<0.6, 520, 640)
    ph=2*np.pi*np.cumsum(f)/SR
    x=(signal.sawtooth(ph)*0.5+np.sign(np.sin(ph))*0.3)*gate
    x=lp(x,3500)
    return reverb(x,1.0,0.3,0.3,5000,6)
save('camera_beep',beep(),0.5)
save('camera_break',brk(),0.8)
save('alarm_klaxon',klaxon(),0.7)
