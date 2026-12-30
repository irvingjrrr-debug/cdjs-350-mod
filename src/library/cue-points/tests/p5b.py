from ct import *
with Deck(F,S2,tag='p5') as d:
    boot(d); load(d,0); d.run(4000)
    # next tracks
    n=len(d.lines)
    for i in range(4):
        d.key('next',150,3500); 
        print(cues(d)); pick(d,1,False); d.run(600); print(rows(d),ring(d)['st']); push(d); d.run(900); print(rows(d),ring(d)); d.rel('bpm_lock'); d.run(300)
