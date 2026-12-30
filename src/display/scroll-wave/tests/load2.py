# load2.py <fw> <clicks|ours>: load while the whole song is already decoded, so that only playing and drawing are left
from lab import *
import numpy as np
v,view=sys.argv[1:3]; tag='l2-%s-%s'%(v,view)
os.environ.update(LOAD_CSV='/work/runs/%s.csv'%tag,LOAD_RANGES='0c0adffa,0c0ae07e,0de00020,0de00021')
W=lambda:d.x(0x0C7E4D12,'h')
with Deck(fw(v),'/work/stick3/st.img',tag=tag,extra=['-plugin','/work/load/libload.so,check=off,quiet=on,out=/work/runs/'+tag]) as d:
    boot(d); load(d,0); d.waitfor(lambda:d.state()==3,30000,'play')
    if view=='ours': ours(d)
    else:
        for _ in range(int(view)): d.rot(1); d.run(200)
    d.waitfor(lambda:pos(d)>=75*13,30000,'13 s'); w=W(); a=d.ms(); d.run(8000); b=d.ms(); moved=(W()-w)%2400; g=show(grid(d,1)); p=pos(d)/75
r=np.array([[int(q) for q in l.split()] for l in open('/work/runs/%s.csv'%tag) if len(l.split())==16],float)[a:b]
D=np.diff(r[:,:12],axis=0); o=[]
for f,u in((48,24),(96,48)):
    c=sum(D[:,3*i]+D[:,3*i+1]/4*f+D[:,3*i+2]*u for i in(1,2,3))/2000; o.append('%5.2f%% busiest 20 ms %4.1f%%'%(c.mean(),np.convolve(c,np.ones(20)/20,'valid').max()))
print(tag,'to %.1f s, decoded meanwhile %d |'%(p,moved),' | slow memory '.join(o)); print(g)
