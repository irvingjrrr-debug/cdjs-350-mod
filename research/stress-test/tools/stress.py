# stress.py <track row> <tag> <steps...>: plays a track of the big playlist and works through the steps.
# steps: mt, range:N, fader:HEX, loop, resize, exit, sort, scroll, back2list, idle:SECONDS, jump
from common2 import *
import glob
row,tag,steps=int(sys.argv[1]),sys.argv[2],sys.argv[3:]
if os.environ.get('LOAD'): os.environ.update(LOAD_CSV='/home/user/work/runs/%s.load'%tag,LOAD_RANGES='0c0adffa,0c0ae07e,0de00020,0de0270c')
if os.environ.get('DSP'): os.environ.update(DSP_PROF='/home/user/work/runs/%s.dsp'%tag,QEMU_BIN='/root/qemu-build-eb/qemu-prof')
f=flash_from_upd(os.environ.get('UPD','/home/user/work/fw/lv.UPD'),'/home/user/work/fw/%s.flash'%tag)
C=SYM.get('bass_apart_counts',0x0c000000); N='starts underruns jumps late hops plain stops nodata'.split()
with Deck(f,'/home/user/work/big/big.img',tag=tag,audio=True,extra=(['-plugin','/home/user/work/load/libload.so,check=off,quiet=on,out=/home/user/work/runs/'+tag] if os.environ.get('LOAD') else [])) as d:
    boot(d); d.rot(4); d.key('push',200,1500); d.key('push',200,3000); print('list',short(d.text())[-1])
    if row: d.rot(row); d.run(500)
    print('load',short(d.text())[-1]); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,90000,'play'); w0=os.path.getsize(d.wav)
    def cnt(): return [d.x(C+4*i) for i in range(8)]
    c=cnt(); t0=d.ms()
    def note(w):
        global c
        n=cnt(); wr,rd=d.x(0x0C7E4D12,'h'),d.x(0x0C7E4D10,'h')
        print('@%d'%d.ms(),'%6d ms %-12s state %d ahead %.1f s speed %.3f  %s'%(d.ms()-t0,w,d.state(),((wr-rd)%2400)/75,(d.x(0xcd48468)&0x3fffff)/0x80000,{k:b-a for k,a,b in zip(N,c,n) if b!=a}),flush=True); c=n
    def sort(): combo(d); d.run(700)
    for s in steps:
        k,_,v=s.partition(':')
        if k=='mt': d.key('mt',100,900)
        elif k=='range':
            for i in range(int(v)): d.key('tempo',100,300)
        elif k=='fader': d.send('5:%d:0:lvl'%int(v,16)); d.send('6:0:0:lvl'); d.run(1500)
        elif k=='idle': d.run(int(float(v)*1000))
        elif k=='loop': d.key('div+',80,2500)
        elif k=='resize':
            for b in ('div-','div-','div-','div-','div-','div+','div+','div+'): d.key(b,80,500)
        elif k=='exit': d.key('reloop',80,800)
        elif k=='sort':
            for i in range(3): sort()
        elif k=='scroll':
            for i in range(20): d.send('3:%d:0:rot'%(5 if i<14 else -9)); d.run(100)
        elif k=='list': d.key('menu',100,1200)
        elif k=='jump':
            d.hold('bpm_lock'); d.run(100)
            for b in ('search+','search-','search+','search-'): d.key(b,80,250)
            d.rel('bpm_lock'); d.run(300)
        note(s)
    print('text',short(d.text())[-1])
    wv='/home/user/work/runs/%s.wav'%tag; d.run(300); b=open(d.wav,'rb').read()[44+w0:]
b=b[:len(b)//4*4]
import wave
wo=wave.open(wv,'wb'); wo.setparams((2,2,44100,0,'NONE','')); wo.writeframes(b); wo.close()
x=np.frombuffer(b,'<i2').reshape(-1,2)
# a gap: 20 or more samples in a row that do not change (the music has noise in it all the time)
same=np.flatnonzero(np.diff(np.r_[0,(np.diff(x[:,0])==0)&(np.diff(x[:,1])==0),0])); st,en=same[::2],same[1::2]; g=[(round(a/44100,2),e-a) for a,e in zip(st,en) if e-a>=20]
print('sound %.1f s, gaps of 20+ equal samples: %d'%(len(x)/44100,len(g)),g[:12])
