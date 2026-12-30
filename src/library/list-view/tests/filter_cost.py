# time from the key to the finished list, 608 tracks, a track playing
from chk import *
upd,tag,mode=sys.argv[1:4]; f=flash_from_upd(upd,'/home/user/work/fw/c%s.flash'%tag); C=SYM['bass_apart_counts']
import numpy as np
with Deck(f,'/home/user/work/big/big.img',tag='c'+tag,audio=True) as d:
    boot(d); d.rot(4); d.key('push',200,1500); d.key('push',200,3000); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,90000,'play'); d.run(4000)
    w0=os.path.getsize(d.wav); u0=d.x(C+4)
    if mode in('mt','oldmt'): d.key('mt',100,900); d.send('5:%d:0:lvl'%0x200); d.send('6:0:0:lvl'); d.run(1500)
    d.key('menu',100,2500)
    def t(what,act):
        a=d.ms(); act(); b=d.ms()
        while d.x(0x0C9998F0)!=4: d.run(30)
        print('audio %.1f s %-10s'%((os.path.getsize(d.wav)-w0)/176400,short(d.text())[0][:0]+str(d.x(0x0C9B8162,'h'))),'%-14s keys %d ms, then list ready after %d ms, shown %s'%(what,b-a,d.ms()-b,d.sym('open_shown') if 'open_shown' in SYM else '-'),flush=True); d.run(1500)
    def comb(k): d.hold('bpm_lock'); d.run(100); d.key(k,60,40); d.rel('bpm_lock')
    for i in range(2 if mode=='old' else 10 if mode=='oldmt' else 6):
        if mode[:3]!='old': t('filter',lambda:comb('back'))
        if i<3 or mode=='oldmt': t('sort',lambda:comb('menu'))
    for i in range(2):
        d.key('back',150,1200); t('open playlist',lambda:d.key('push',60,30))
    n=(os.path.getsize(d.wav)-w0); d.run(300); b=open(d.wav,'rb').read()[44+w0:]; b=b[:len(b)//4*4]; x=np.frombuffer(b,'<i2').reshape(-1,2)
    same=np.flatnonzero(np.diff(np.r_[0,(np.diff(x[:,0])==0)&(np.diff(x[:,1])==0),0])); g=[(round(a/44100,2),e-a) for a,e in zip(same[::2],same[1::2]) if e-a>=20]
    print('state',d.state(),'underruns',d.x(C+4)-u0,'sound %.1f s, gaps %d'%(len(x)/44100,len(g)),[(float(a),int(b)) for a,b in g[:12]], 'level there',[int(np.abs(x[int(a*44100)-2000:int(a*44100)+2000]).max()) for a,_ in g[:3]])
