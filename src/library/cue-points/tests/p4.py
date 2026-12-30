from ct import *
lock=lambda d:(d.x(0x0CD48BFE,'b'),d.x(0x0CD4843D,'b'))
with Deck(F,S2,tag='p4') as d:
    boot(d); load(d,0); d.run(4000); txt=lambda:short(d.text())[-1]
    print('lock before',lock(d)); d.key('bpm_lock',150,800); print('tap',lock(d)); d.key('bpm_lock',150,800); print('tap',lock(d))
    pick(d,1); d.rel('bpm_lock'); d.run(1500); print('after a hold with knob: lock',lock(d),txt())
    d.hold('bpm_lock'); d.run(200); a=ring(d)['fr']; d.key('search+',150,400); print('beat jump',a,ring(d)['fr']); d.key('div+',150,300); print(txt()); d.key('div-',150,300); d.rel('bpm_lock'); d.run(1800)
    d.rot(1); d.run(500); print('knob alone',txt(),'page',d.x(0x0CD48BE2,'b')); d.rot(-1)
    d.key('loop_in',150,1500); d.key('loop_out',150,1200); print('loop',ring(d),d.x(0x0CD48BD1,'b'))
    pick(d,4,False); push(d); print('push in loop',ring(d),rows(d)); d.run(900); d.rel('bpm_lock'); d.run(1500)
    d.key('reloop',150,800); print('exit loop',ring(d),d.x(0x0CD48BD1,'b'))
    pick(d,1); push(d); d.run(1500); print(rows(d),ring(d)); d.rel('bpm_lock'); d.run(1500); compare(d,'Aria Eight.mp3')
    d.key('reloop',150,1500); print('RELOOP after a far jump',ring(d),d.x(0x0CD48BD1,'b')); compare(d,'Aria Eight.mp3',60); d.key('reloop',150,800); print('exit',ring(d))
    d.key('cue',150,1000); print('CUE',ring(d)); print(ev(d))
