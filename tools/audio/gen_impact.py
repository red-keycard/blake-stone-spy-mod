import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
def impact(seed, ric):
    r=np.random.default_rng(seed)
    s=0.5; t=t_axis(s)
    # colpo secco su cemento/metallo + detriti
    crack=bp(noise(0.05),1500,9000)*np.exp(-t_axis(0.05)/0.006)*1.4
    thud=lp(noise(0.12),700)*np.exp(-t_axis(0.12)/0.025)*1.2
    deb=np.zeros(int(SR*s))
    for _ in range(r.integers(4,8)):
        st=int(SR*r.uniform(0.02,0.25)); d=mech_click(r.uniform(2500,6000),0.02,0.003)*r.uniform(0.1,0.3)
        deb[st:st+len(d)]+=d[:len(deb)-st]
    x=mix(crack,thud,deb)
    if ric:
        tt=t_axis(0.35); f=r.uniform(2600,3600)*(1-0.35*tt/0.35)
        whine=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt/0.12)*0.35
        x=mix(x,np.concatenate([np.zeros(int(SR*0.01)),whine]))
    return reverb(x,0.7,0.18,0.25,6000,seed)
for i,(sd,ric) in enumerate(((11,False),(12,True),(13,False),(14,False))):
    save(f"impact_{i+1}", impact(sd,ric), 0.8)
