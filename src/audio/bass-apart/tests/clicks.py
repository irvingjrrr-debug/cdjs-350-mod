import numpy as np,sys
for t in sys.argv[1:]:
    r=open('/tmp/work/r2/%s.wav'%t,'rb').read()[44:];x=np.frombuffer(r[:len(r)//4*4],'<i2').reshape(-1,2).astype(float)
    nz=np.flatnonzero(np.abs(x[:,0])>50);x=x[nz[0]:nz[0]+44100*20]
    d2=np.abs(np.diff(x,3,axis=0)).max(1); e=d2.reshape(-1)[:len(d2)//441*441].reshape(-1,441).max(1)
    k=np.argsort(e)[-8:];print(t,[(round(i/100,2),int(e[i])) for i in k])
