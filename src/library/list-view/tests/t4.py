from common2 import *
f=flash_from_upd('/home/user/work/fw/lv.UPD','/home/user/work/fw/lv.flash')
def walk(d,name,k=6):
    for i in range(k): d.rot(-1)
    L=[short(d.text())[-1].split(']')[1].strip()]
    for i in range(k-1): d.rot(1); d.run(300); L.append(short(d.text())[-1].split(']')[1].strip())
    print(name,L,flush=True)
def row2(d): return d.dump(0x0C9B88F3,40).split(b'\0')[0]
if sys.argv[1]=='a':
  with Deck(f,ST+'fat.img',tag='t4a') as d:
    boot(d); d.rot(4); d.key('push',200,1500); d.key('push',200,1800); combo(d); d.run(1900); walk(d,'BPM')
    for i in range(6): d.rot(-1)
    d.rot(3); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,60000,'play'); d.run(3000)
    print('playing',short(d.text())[-1]); d.key('menu',150,1500); walk(d,'BPM, Aria 8A plays')
    combo(d); d.run(1900); walk(d,'KEY'); combo(d); d.run(1900); walk(d,'OFF'); combo(d); d.run(1900); walk(d,'BPM')
    d.key('next',150,4000); print('next ->',short(d.text())[-1]); d.key('menu',150,1500); print('after next',short(d.text())[-1]); walk(d,'BPM')
    d.rot(-1); d.run(5000); print('scroll?',show(d,0)[-6:])
    d.key('bpm_lock',150,800); print('BPM LOCK tap:',short(d.text())[-2:]); d.key('menu',150,1200); print('DISPLAY tap:',short(d.text())[-1])
    d._k('menu',1500,'or'); d.run(2500); print('DISPLAY hold:',short(d.text())[-1]); print('state',d.state())
else:
  with Deck(f,ST+'fat.img',tag='t4b') as d:
    boot(d); d.rot(2); d.key('push',200,1800); combo(d); d.run(1900); walk(d,'TRACK BPM')
    d.key('back',150,1200); d.rot(2); d.key('push',200,1500); d.key('push',200,1800); walk(d,'playlist BPM')
    d.key('back',150,1200); d.key('back',150,1200); d.rot(-2); d.key('push',200,1800); walk(d,'TRACK again'); combo(d); d.run(1900); walk(d,'TRACK KEY after the way back')
    d.key('back',150,1200); print(short(d.text())[-1]); combo(d); d.run(1900); print('combo on top menu',short(d.text())[-1]); d.key('push',200,1800); walk(d,'TRACK OFF')
    # artist -> album -> tracks, key -> tracks
    d.key('back',150,1200); d.rot(1); d.key('push',200,1500); print('KEY menu',short(d.text())[-1]); combo(d); d.run(1900); d.key('push',200,1500); print('key list',short(d.text())[-1]); print('state',d.state())
