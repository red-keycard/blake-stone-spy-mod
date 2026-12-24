import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
def mag_out():
    rel=mech_click(2400,0.04,0.005)*1.1
    slide=bp(noise(0.09),1200,5000)*np.hanning(int(SR*0.09))*0.35
    return reverb(np.concatenate([rel,slide]),0.4,0.08,0.15,6000,21)
def mag_in():
    slide=bp(noise(0.08),1500,6000)*np.hanning(int(SR*0.08))*0.25
    t=t_axis(0.08)
    clack=mech_click(2000,0.08,0.007)*1.5+lp(noise(0.08),900)*np.exp(-t/0.012)*0.8
    return reverb(np.concatenate([slide,clack,mech_click(3600,0.03,0.003)*0.5]),0.4,0.08,0.15,6000,22)
save("reload_out", mag_out(), 0.75)
save("reload_in", mag_in(), 0.8)
save("reload_rack", weapon_rack(), 0.75)
