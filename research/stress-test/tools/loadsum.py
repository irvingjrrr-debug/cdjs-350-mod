# loadsum.py <tag>: the main processor's load between the marks of a stress run, from the per-millisecond lines
import sys,re,numpy as np
for tag in sys.argv[1:]:
    a=np.array([[int(v) for v in l.split()] for l in open('/home/user/work/runs/%s.load'%tag).read().splitlines() if len(l.split())==16],float)
    d=np.diff(a[:,:12],axis=0); feeds=np.diff(a[:,12])
    marks=[(int(m[1]),m[2]) for m in re.finditer(r'@(\d+) +\d+ ms (\S+)',open('/home/user/work/runs/%s.out'%tag).read())]
    off=0  # line n belongs to firmware millisecond n+1
    def cyc(D,fill,unc): return np.stack([D[:,3*i]+D[:,3*i+1]/4*fill+D[:,3*i+2]*unc for i in range(4)],1)
    print('==',tag); print('%-11s | per cent of 200 MHz: mean total (stretch, feeder, other) at normal / slow memory | busiest 1 s, busiest 20 ms stretch+feeder | feeder worst us'%'step')
    for (t0,_),(t1,n) in zip(marks,marks[1:]):
        out=[]
        for fill,unc in ((48,24),(96,48)):
            c=cyc(d[t0:t1],fill,unc)[:,1:]/200000*100
            if not len(c): continue
            tot=c.sum(1); w=lambda x,k: np.convolve(x,np.ones(k)/k,'valid').max() if len(x)>=k else x.mean()
            f=a[t0+1:t1+1,13:16]; fw=(f[:,0]+f[:,1]/4*fill+f[:,2]*unc).max()/200
            out.append('%3.0f (%2.0f %2.0f %3.0f) 1s %3.0f rt20 %3.0f fw %4.0f'%(tot.mean(),*c.mean(0),w(tot,1000),w(c[:,0]+c[:,1],20),fw))
        print('%-11s | '%n+'  |  '.join(out),flush=True)
