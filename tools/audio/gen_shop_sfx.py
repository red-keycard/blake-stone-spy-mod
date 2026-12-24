import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
def shotgun():
    s=0.9; t=t_axis(s)
    boom=lp(noise(s),1800,4)*np.exp(-t/0.09)*2.2+np.sin(2*np.pi*70*t)*np.exp(-t/0.08)*1.2
    crack=bp(noise(s),2000,9000)*np.exp(-t/0.015)*1.0
    zap=np.sin(2*np.pi*np.cumsum(1200*np.exp(-t*6))/SR)*np.exp(-t/0.1)*0.3
    return reverb(mix(boom,crack,zap),1.2,0.3,0.3,6000,1)
def pump():
    a=mech_click(1800,0.08,0.01)*1.2; b=mech_click(2400,0.06,0.008)
    return reverb(np.concatenate([a,np.zeros(int(SR*0.12)),b]),0.4,0.08,0.15,6000,2)
def charge():
    s=0.32; t=t_axis(s); f=300*(8**(t/s))
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.minimum(1,t/0.05)*0.5+bp(noise(s),3000,9000)*0.1*(t/s)
def railfire():
    s=1.2; t=t_axis(s)
    crack=hp(noise(s),2500)*np.exp(-t/0.03)*1.2
    tone=np.sin(2*np.pi*np.cumsum(2400*np.exp(-t*3)+200)/SR)*np.exp(-t/0.25)*0.6
    boom=lp(noise(s),400)*np.exp(-t/0.2)*1.4
    return reverb(mix(crack,tone,boom),1.5,0.4,0.35,7000,3)
def buy():
    t=t_axis(0.25); return (np.sin(2*np.pi*880*t)*(t<0.1)+np.sin(2*np.pi*1320*t)*(t>=0.1))*np.exp(-t/0.15)*0.6
def deny():
    t=t_axis(0.3); return np.sign(np.sin(2*np.pi*180*t))*np.exp(-t/0.15)*0.3
def move():
    t=t_axis(0.05); return np.sin(2*np.pi*1500*t)*np.exp(-t/0.02)*0.4
save('shotgun_fire',shotgun(),0.95); save('shotgun_pump',pump(),0.7); save('rail_charge',charge(),0.6)
save('rail_fire',railfire(),0.95); save('shop_buy',buy(),0.5); save('shop_deny',deny(),0.5); save('shop_move',move(),0.4)
