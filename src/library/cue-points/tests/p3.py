from ct import *
def st(d): return dict(r=ring(d),beat=None)['r']
with Deck(F,S2,tag='p3') as d:
    boot(d); load(d,1); d.run(4000); print(cues(d))
    d.key('play',150,700); print('paused',ring(d))
    pick(d,2); print(rows(d)); push(d); print('push while paused',ring(d),rows(d)); d.rel('bpm_lock'); d.run(1500); print(ring(d)); compare(d,'Bongo Three.mp3')
    d.key('play',150,500); d.key('cue',150,700); print('cued',ring(d)); d.run(800)
    pick(d,-2); print(rows(d)); a=ring(d); push(d); print('push while cued',a,ring(d),rows(d)); d.rel('bpm_lock'); d.run(1500); print(ring(d)); compare(d,'Bongo Three.mp3')
    d.key('cue',150,1000); print('CUE afterwards goes to the old cue point',ring(d)); d.key('play',150,1500); print(ring(d)); compare(d,'Bongo Three.mp3'); print(ev(d))
