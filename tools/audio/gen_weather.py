import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
r=np.random.default_rng(9)
def rain():
    s=10.0; t=t_axis(s)
    x=bp(noise(s),400,9000)*0.25 + lp(noise(s),500)*0.15
    drops=np.zeros(len(t))
    for _ in range(1600):
        st=r.integers(0,len(t)-2000); f=r.uniform(1500,6000); tt=t_axis(0.03)
        d=np.sin(2*np.pi*f*tt)*np.exp(-tt/0.006)*r.uniform(0.02,0.12); drops[st:st+len(d)]+=d
    x=x+drops
    n=int(SR*0.5); x[:n]=x[:n]*np.linspace(0,1,n)+x[-n:]*np.linspace(1,0,n); return x[:-n]
def thunder(seed):
    rr=np.random.default_rng(seed); s=5.0; t=t_axis(s)
    crack=bp(noise(s),800,5000)*np.exp(-t/0.12)*0.6
    rumble=lp(noise(s),180,4)*(np.exp(-t/1.6))*3.0
    mod=1+0.6*np.sin(2*np.pi*rr.uniform(1.5,3)*t)*np.exp(-t/2)
    return reverb(crack+rumble*mod,2.5,0.8,0.35,3000,seed)
save('rain_loop',rain(),0.6)
save('thunder_1',thunder(1),0.9)
save('thunder_2',thunder(2),0.9)
