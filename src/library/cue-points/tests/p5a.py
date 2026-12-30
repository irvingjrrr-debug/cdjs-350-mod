from ct import *
with Deck(F,S2,tag='p5') as d:
    boot(d); load(d,0); d.run(4000)
    d.hold('bpm_lock'); d.run(100); d.send('3:8:0:rot'); d.run(60); r=ring(d); push(d); print('fast turn to H, push at once',r,rows(d),ev(d)); d.rel('bpm_lock'); d.run(1500); print(ring(d),rows(d),ev(d)); compare(d,'Aria Eight.mp3')
    # push again and again
    pick(d,-3); 
    for i in range(4): push(d); print(ring(d)['fr'],end=' ')
    d.rel('bpm_lock'); print(ev(d))
