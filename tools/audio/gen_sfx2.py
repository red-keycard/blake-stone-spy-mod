import sys
sys.argv=[sys.argv[0], sys.argv[1]]
import numpy as np
import gen_sfx as g
from gen_sfx import *

def switch():
    # leva industriale: scatto metallico + clunk + relè + ronzio che si accende
    s=0.9
    click1=pad(mech_click(4200,0.03,0.003),s)
    t=t_axis(0.25)
    clunk=lp(noise(0.25),900)*np.exp(-t/0.04)*2.2 + np.sin(2*np.pi*95*t)*np.exp(-t/0.06)*0.9
    clunk=np.concatenate([np.zeros(int(SR*0.045)),clunk])
    click2=np.concatenate([np.zeros(int(SR*0.05)),mech_click(2600,0.04,0.006)*0.8])
    relay=np.concatenate([np.zeros(int(SR*0.16)),mech_click(5200,0.02,0.002)*0.5,np.zeros(int(SR*0.03)),mech_click(5000,0.02,0.002)*0.4])
    th=t_axis(0.6)
    hum=(np.sin(2*np.pi*60*th)+0.5*np.sin(2*np.pi*120*th)+0.25*np.sin(2*np.pi*180*th))
    he=np.minimum(th/0.08,1)*np.exp(-np.maximum(th-0.1,0)/0.18)
    hum=np.concatenate([np.zeros(int(SR*0.2)),hum*he*0.22+bp(noise(0.6),2000,6000)*he*0.04])
    x=mix(click1,clunk,click2,relay,hum)
    return reverb(x,0.6,0.12,0.22,5000,7)

def teleport(arrive=True):
    s=1.3; t=t_axis(s)
    # sweep: in arrivo scende, in partenza sale
    f0,f1=(1800,180) if arrive else (180,1800)
    f=f0*(f1/f0)**(t/s)
    ph=2*np.pi*np.cumsum(f)/SR
    env=np.sin(np.pi*np.minimum(t/s,1))**0.7
    sweep=(np.sin(ph)+0.4*np.sin(2*ph+0.5)+0.2*np.sin(3.01*ph))*env*0.35
    # scintillio granulare
    sh=np.zeros(len(t)); r=np.random.default_rng(5 if arrive else 6)
    for _ in range(70):
        st=int(r.uniform(0.05,1.1)*SR); fr=r.uniform(2500,8000); d=int(SR*0.05)
        tt=np.arange(d)/SR
        if st+d<len(t): sh[st:st+d]+=np.sin(2*np.pi*fr*tt)*np.exp(-tt/0.012)*r.uniform(0.1,0.3)
    sh*=env
    # aria che si sposta
    whoosh=bp(noise(s),400,4000)*env*0.35
    # colpo grave di materializzazione (alla fine in arrivo, all'inizio in partenza)
    tb=t_axis(0.5)
    boom=(np.sin(2*np.pi*55*tb*(1-0.3*tb))*np.exp(-tb/0.15)+lp(noise(0.5),300)*np.exp(-tb/0.06)*0.8)*1.1
    off=int(SR*(0.95 if arrive else 0.0))
    boomf=np.concatenate([np.zeros(off),boom])
    x=mix(sweep,sh,whoosh,boomf)
    return reverb(x,1.4,0.35,0.3,7000,9)

save("097", switch(), 0.7)
save("013", teleport(False), 0.75)
save("014", teleport(True), 0.75)
