from common2 import *
import sys
f='/home/user/work/fw/lv.flash'
which=sys.argv[1]
with Deck(f,ST+'fat.img',tag='t2'+which) as d:
    boot(d)
    def up(k):
        for i in range(k): d.rot(-1)
    def walk(name,k=6):
        up(k); print('--',name)
        print('   ',short(d.text())[-1])
        for i in range(k-1): d.rot(1); d.run(300); print('   ',short(d.text())[-1])
    if which=='playlist':
        d.rot(4); d.key('push',200,1500); print('playlists:',short(d.text())[-1]); d.key('push',200,1800)
    else:
        d.rot(2); d.key('push',200,1800)
    walk('default order')
    for want in ('BPM','KEY','DEFAULT'):
        n=len(d.text()); combo(d); print('after combo:',show(d,n)); d.run(1900); print('settled:',short(d.text())[-1]); walk(want)
    combo(d); d.run(1900); up(6)            # BPM
    d.rot(2); print('load:',short(d.text())[-1]); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,60000,'play'); d.run(3000)
    print('playing:',short(d.text())[-1]); d.key('menu',150,1500); print('browse:',short(d.text())[-1]); walk('BPM, one track playing')
    combo(d); d.run(1900); walk('KEY, playing'); combo(d); d.run(1900); walk('DEFAULT, playing')
    print('state',d.state())
