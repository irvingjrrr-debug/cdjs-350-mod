from ct import *
t=sys.argv[1]
with Deck(F,S2,tag='p1'+t) as d:
    boot(d)
    row,name,n={'wav':(2,'Cold Memory.wav',3),'mp3':(0,'Aria Eight.mp3',5),'vbr':(4,'Vbr Echo.mp3',2)}[t]
    load(d,row); d.run(4000); print(cues(d)); pick(d,n); print(rows(d)); push(d); d.run(1500); print(rows(d),ev(d)); d.rel('bpm_lock'); d.run(1500); compare(d,name); print(ring(d))
    pick(d,-n+ -1); push(d); d.run(2500); print(rows(d),ev(d)); compare(d,name); d.rel('bpm_lock')
