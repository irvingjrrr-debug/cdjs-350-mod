import sys,numpy as np
for t in sys.argv[1:]:
    r=open('/tmp/work/r2/%s.wav'%t,'rb').read()[44:];x=np.abs(np.frombuffer(r[:len(r)//4*4],'<i2').reshape(-1,2)[:,0].astype(float))
    e=np.maximum.reduceat(x,np.arange(0,len(x),44)); on=[];last=-99
    for i in np.flatnonzero(e>1500):
        if i-last>30: on.append(i)
        last=i if i-last>30 else last
    on=np.array(on)*44/44100*1000; g=np.diff(on); m=np.median(g); 
    odd=[(round(on[i]/1000,2),round(g[i]-m,1)) for i in range(len(g)) if abs(g[i]-m)>1.5 and on[i]>on[-1]-12500]
    print(t,'median %.1f'%m,'odd gaps (time s, extra ms):',odd)
