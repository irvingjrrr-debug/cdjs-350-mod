import sys,json,numpy as np
from collections import OrderedDict
def onsets(t):
    r=open('/tmp/work/r2/%s.wav'%t,'rb').read()[44:]; x=np.abs(np.frombuffer(r[:len(r)//4*4],'<i2').reshape(-1,2)[:,0].astype(float))
    e=np.maximum.reduceat(x,np.arange(0,len(x),11)); on=[]; last=-999
    for i in np.flatnonzero(e>1500):
        if i-last>120: on.append(i)
        last=i
    return np.array(on)*11/44.1
BRIEF='-b' in sys.argv
for t in [a for a in sys.argv[1:] if a!='-b']:
    j=json.load(open('/tmp/work/r2/%s.json'%t)); s=(j['word']&0x3fffff)/0x80000; step=117.1875/s
    on=onsets(t); ev=j['ev']; t0=ev[0][2]*1000
    ref=on[(on>t0)&(on<t0+2900)]; ph=np.angle(np.exp(2j*np.pi*ref/step).mean())/2/np.pi*step
    res=(on-ph+step/2)%step-step/2
    print('==',t,'speed %.4f'%s,'mt',bool(j['word']&0x400000),'counts',j['counts'],'spread before %.1f ms'%res[(on>t0)&(on<t0+2900)].std())
    for i,(w,ms,at) in enumerate(ev[:-1]):
        a=at*1000; b=ev[i+1][2]*1000; f=lambda u,v:(lambda q:'%6.1f'%np.median(q) if len(q) else '   -  ')(res[(on>=a+u)&(on<min(a+v,b))])
        g=(on>=a+100)&(on<b)
        if not BRIEF: print('  %-9s 80-500 ms %s | 500-1300 %s | later %s | worst %5.1f'%(w,f(80,500),f(500,1300),f(1300,1e9),np.abs(res[g]).max() if g.any() else 0))
    a=[(w,np.median(res[(on>=at*1000+500)&(on<ev[i+1][2]*1000)])) for i,(w,ms,at) in enumerate(ev[:-1]) if ((on>=at*1000+500)&(on<ev[i+1][2]*1000)).any()]
    print('  most off, 0.5 s after an event: %s %.1f ms; at the end %.1f ms; %d events'%(*max(a,key=lambda v:abs(v[1])),a[-1][1],len(ev)-1))
