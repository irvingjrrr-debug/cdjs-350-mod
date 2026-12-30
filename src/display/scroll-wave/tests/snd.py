from lab import *
import pickle
v,n=sys.argv[1],int(sys.argv[2])
with Deck(fw(v),'/work/stick2/st.img',tag='snd-%s-%d'%(v,n),audio=True) as d:
    boot(d); load(d,4); d.run(1500)
    for i in range(n): d.rot(1); d.run(200)
    for i in range(6-n): d.run(700)
    d.run(24000); w=d.wav
    b=open(w,'rb').read()[44:]
open('/work/runs/snd-%s-%d.raw'%(v,n),'wb').write(b)
