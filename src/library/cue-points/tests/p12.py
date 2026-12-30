# sweep: frequency = 300 + 10*t Hz, so the sound that comes out tells its place in the track
from ct import *
mode=sys.argv[1]; mt='mt' in sys.argv[2:]
with Deck(F,'/root/work/st/fat3.img',tag='p12'+mode+str(mt),audio=True) as d:
    boot(d); load(d,0); d.run(3000); c=cues(d); print(mode,'MT' if mt else '',[x[1] for x in c])
    if mt: d.key('mt',150,500)
    if mode=='paused': d.key('play',150,400)
    if mode=='cued': d.key('play',150,400); d.key('cue',150,500)
    pick(d,2); push(d); d.run(1200); d.rel('bpm_lock'); print(d.state(),ring(d),ev(d)); wavf=d.wav; d.run(300)
import shutil; shutil.copy(wavf,'/root/work/a_%s%s.wav'%(mode,'_mt' if mt else ''))
