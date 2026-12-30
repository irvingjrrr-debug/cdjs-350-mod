import sys,numpy as np
src=np.fromfile(sys.argv[1],'<i2').reshape(-1,2).astype(np.float32).mean(1)
from scipy.signal import fftconvolve
for tag,sp in (a.split(':') for a in sys.argv[2:]):
    sp=float(sp); r=open('/tmp/work/r2/%s.wav'%tag,'rb').read()[44:]; o=np.frombuffer(r[:len(r)//4*4],'<i2').reshape(-1,2).astype(np.float32).mean(1)
    o=o[-44100*22:-44100]
    W=1024
    def find(q,lo,hi):
        s=src[lo:hi];c=fftconvolve(s,q[::-1],'valid');e=np.convolve(s**2,np.ones(W),'valid');k=(c/np.sqrt(e*(q@q)+1e3)); i=int(k.argmax()); return lo+i,float(k[i])
    p0,c0=max((find(o[i:i+W],44100*4,44100*13) for i in (0,3000,9000)),key=lambda v:v[1]) if 0 else find(o[:W],44100*4,44100*13)
    # refine start by majority over a few
    P=[]
    for i in range(0,len(o)-W,2048):
        q=o[i:i+W]
        if q@q<1e7: continue
        a=int(p0+i*sp); p,c=find(q,max(a-6000,0),min(a+6000,len(src))); P.append((p-a,c))
    P=np.array(P); print(tag,'start',p0/44100,round(c0,3),'corr mean',P[:,1].mean().round(4),'5%',np.percentile(P[:,1],5).round(3),'drift ms p5/50/95',(np.percentile(P[:,0],[5,50,95])/44.1).round(1),'first/last',(np.median(P[:20,0])/44.1).round(1),(np.median(P[-20:,0])/44.1).round(1),'rms',o.std().round(),'max step',np.abs(np.diff(o)).max(), 'src step',np.abs(np.diff(src[p0:p0+44100*20])).max())
