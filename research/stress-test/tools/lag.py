import sys,wave,numpy as np
def L(t):
    w=wave.open(f'/home/user/work/runs/{t}.wav'); sr=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())[:,0].astype(float); return a,sr
ref,sr=L(sys.argv[1])
def env(a): n=len(a)//220; e=np.sqrt((a[:n*220]**2).reshape(n,220).mean(1)); return e
def third(a):
    a=a[sr:]; d=np.diff(a,3); n=len(d)//441; e=np.abs(d[:n*441]).reshape(n,441).max(1); r=np.sqrt((a[:n*441]**2).reshape(n,441).mean(1))+30; return np.percentile(e/r,[50,99,100]).round(2)
E0=env(ref)
for t in sys.argv[1:]:
    a,_=L(t); e=env(a); out=[]
    for s in (6,8,10,12,14):
        k=int(s*200); x=e[k:k+300]
        if len(x)<300: continue
        x=x-x.mean(); best=(-9,0)
        for l in range(max(-k,-1200),min(len(E0)-k-300,1200)):
            y=E0[k+l:k+l+300]; y=y-y.mean(); c=(x@y)/(np.linalg.norm(x)*np.linalg.norm(y)+1e-9); best=max(best,(c,l))
        out.append('%ds: %.2fs (%.2f)'%(s,best[1]/200,best[0]))
    print(t,'%.1fs'%(len(a)/sr),out,'roughness',third(a))
