# a long title that scrolls: the list must show whole rows, and the title must scroll on afterwards
from ct import *
with Deck(F,'/root/work/st/fat5.img',tag='p20'+V) as d:
    boot(d); load(d,0); d.run(3000)
    for wait in (300,2600):
        d.run(wait); n=len(d.lines); d.hold('bpm_lock'); d.run(300)
        for i in range(8): d.rot(1 if wait<999 else -1); d.run(130)
        d.run(2500); push(d); d.run(900); L=d.text(n); d.rel('bpm_lock'); m=len(d.lines); d.run(6000)
        for t in L: print(t)
        print('--- let go'); T=d.text(m); print(len(T),'texts'); [print(t) for t in T[:12]+T[-3:]]
