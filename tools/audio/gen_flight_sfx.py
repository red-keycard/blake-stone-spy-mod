import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
from gen_sfx import *
r=np.random.default_rng(77)
def sweep(f0,f1,s,shape='sin'):
    t=t_axis(s); f=f0*(f1/f0)**(t/s); ph=2*np.pi*np.cumsum(f)/SR
    return np.sin(ph) if shape=='sin' else signal.sawtooth(ph,0.5)
def laser():
    s=0.22; t=t_axis(s)
    x=sweep(2400,500,s)*np.exp(-t/0.07)*0.8+sweep(1200,300,s,'tri')*np.exp(-t/0.05)*0.4
    x+=bp(noise(s),3000,9000)*np.exp(-t/0.01)*0.3
    return reverb(x,0.5,0.1,0.2,8000,1)
def enemy_shot():
    s=0.35; t=t_axis(s)
    x=sweep(700,180,s,'tri')*np.exp(-t/0.12)*0.8+lp(noise(s),1500)*np.exp(-t/0.05)*0.4
    return reverb(x,0.6,0.15,0.25,6000,2)
def explode():
    s=1.6; t=t_axis(s)
    boom=lp(noise(s),600,4)*np.exp(-t/0.35)*2.0+np.sin(2*np.pi*48*t*(1-0.3*t))*np.exp(-t/0.3)*1.2
    crack=bp(noise(s),1500,7000)*np.exp(-t/0.06)*0.8
    deb=bp(noise(s),800,4000)*np.exp(-t/0.5)*0.25*(r.random(len(t))>0.97)
    return reverb(mix(boom,crack,deb),1.5,0.4,0.3,5000,3)
def flyby():
    s=1.4; t=t_axis(s); env=np.exp(-((t-0.6)/0.25)**2)
    f=220*(1-0.35*np.tanh((t-0.6)*6))
    x=np.sin(2*np.pi*np.cumsum(f)/SR)*env*0.4+bp(noise(s),500,3500)*env*0.6
    return reverb(x,0.8,0.2,0.2,6000,4)
def shield_hit():
    s=0.6; t=t_axis(s)
    x=lp(noise(s),900)*np.exp(-t/0.08)*1.5+np.sin(2*np.pi*90*t)*np.exp(-t/0.1)
    x+=np.sin(2*np.pi*1400*t)*np.sin(2*np.pi*9*t)*np.exp(-t/0.25)*0.25
    return reverb(x,0.6,0.15,0.2,6000,5)
def alarm():
    s=1.2; t=t_axis(s)
    gate=((t%0.3)<0.18).astype(float)
    x=np.sign(np.sin(2*np.pi*880*t))*0.25*gate*np.exp(-t/2)
    return lp(x,4000)
def engine():  # loop di 4 s, senza click
    s=4.0; t=t_axis(s)
    x=lp(noise(s),220,4)*1.6+np.sin(2*np.pi*55*t)*0.35+np.sin(2*np.pi*110*t)*0.12
    x+=bp(noise(s),900,2400)*0.08*(1+0.3*np.sin(2*np.pi*0.5*t))
    n=int(SR*0.3); x[:n]=x[:n]*np.linspace(0,1,n)+x[-n:]*np.linspace(1,0,n); x=x[:-n]
    return x
def music():  # loop d'azione ~16 s: basso pulsante + pad + percussioni
    bpm=128; beat=60/bpm; bars=8; s=beat*4*bars; t=t_axis(s)
    out=np.zeros(len(t))
    roots=[55,55,65.4,49]  # A, A, C, G
    for b in range(bars):
        root=roots[b%4]
        for k in range(8):
            st=int(SR*(b*4*beat+k*beat/2)); d=int(SR*beat/2*0.9)
            tt=np.arange(d)/SR
            note=root*(2 if k%4==3 else 1)
            out[st:st+d]+=signal.sawtooth(2*np.pi*note*tt)*np.exp(-tt/0.15)*0.35
        # pad
        st=int(SR*b*4*beat); d=int(SR*4*beat); tt=np.arange(d)/SR
        pad=sum(np.sin(2*np.pi*root*m*tt+m) for m in (2,3,4.0))*0.07*np.minimum(1,tt/0.5)*np.minimum(1,(4*beat-tt)/0.5)
        out[st:st+d]+=pad
        for k in range(4):
            st=int(SR*(b*4*beat+k*beat)); tt=t_axis(0.25)
            kick=np.sin(2*np.pi*60*tt*(1-tt*2))*np.exp(-tt/0.08)*0.9
            out[st:st+len(tt)]+=kick[:len(out)-st]
            if k%2==1:
                sn=bp(noise(0.2),1200,7000)*np.exp(-t_axis(0.2)/0.05)*0.5
                out[st:st+len(sn)]+=sn[:len(out)-st]
            hh=hp(noise(0.05),7000)*np.exp(-t_axis(0.05)/0.01)*0.15
            st2=int(SR*(b*4*beat+k*beat+beat/2)); out[st2:st2+len(hh)]+=hh[:len(out)-st2]
    out=lp(out,6000)
    return reverb(out,1.0,0.25,0.15,6000,9)[:len(out)]
def dock():
    s=3.0; t=t_axis(s)
    x=lp(noise(s),400)*np.exp(-((t-1.2)/0.6)**2)*1.2
    for c in (1.6,2.1,2.4):
        st=int(SR*c); m=mech_click(1200,0.2,0.04)*1.5; x[st:st+len(m)]+=m
    x+=sweep(300,80,s)*np.exp(-t/1.0)*0.3
    return reverb(x,1.2,0.35,0.3,5000,10)
save('fl_laser',laser(),0.6)
save('fl_enemy_shot',enemy_shot(),0.6)
save('fl_explode',explode(),0.9)
save('fl_flyby',flyby(),0.7)
save('fl_hit',shield_hit(),0.8)
save('fl_alarm',alarm(),0.5)
# loop: niente taglio della coda (save taglia solo il silenzio)
save('fl_engine',engine(),0.5)
save('fl_music',music(),0.75)
save('fl_dock',dock(),0.8)
