import os,sys,re,wave; V=os.environ.get('V','c25'); os.environ['SYMS']='/root/fw/%s.UPD.sym'%V; sys.path.insert(0,'/root/work'); from lab import *
import numpy as np
pass
def cues(d):
    b=d.dump(SYM['cue_points_list'],8*20); return [(chr(b[i*20+4]),int.from_bytes(b[i*20:i*20+4],'big'),b[i*20+5:i*20+19].split(b'\0')[0].decode()) for i in range(d.sym('cue_points_n'))]
ev=lambda d:{k:d.sym('cue_points_'+k) for k in 'reads ring_jumps slot_jumps loads copies lost stops last_from last_to last_due ready'.split()}
rows=lambda d:[''.join(chr(c) if 32<=c<127 else '.' for c in d.dump(a,13)) for a in (SYM['cp_row1'],SYM['cp_row2'])]
def pick(d,n,wait=True):
    "hold, open, go n clicks; leaves BPM LOCK held"
    d.hold('bpm_lock'); d.run(150); d.rot(1)
    for i in range(abs(n)): d.rot(1 if n>0 else -1)
    if wait: d.waitfor(lambda:d.sym('cue_points_ready')>>d.x(SYM['cp_sel'],'b')&1,8000,'ready')
def push(d): d.key('push',150,350)
def ringpcm(d,n0,n):
    "n frames of the ring from slot n0 as int16 stereo"
    out=b''
    while n: k=min(n,2400-n0%2400); out+=d.dump(0x0C1D7710+(n0%2400)*2352,k*2352); n0+=k; n-=k
    return np.frombuffer(out,'>i2').reshape(-1,2).astype(int)
def src(name):
    if name.endswith('wav'):
        w=wave.open(A+name); return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(int)
    r=subprocess.run(['ffmpeg','-v','error','-i',A+name,'-f','s16le','-ac','2','-'],capture_output=True).stdout
    return np.frombuffer(r,'<i2').reshape(-1,2).astype(int)
def compare(d,name,span=420):
    "ring after a jump (slot audio, then the seam to the read-ahead) against the file"
    w0=d.x(0x0C7E4D10,'h'); fr=d.x(0x0C73F4F0+w0*16); s=src(name)
    old=d.x(0x0C7E4D14,'h'); f0=d.x(0x0C73F4F0+old*16)
    p=ringpcm(d,w0,span); best=None
    for off in range(-3000,3001):
        a=fr*588+off
        if a<0: continue
        q=s[a:a+400]; e=np.abs(q-p[:400]).mean()
        if best is None or e<best[0]: best=(e,off)
    off=best[1]; q=s[fr*588+off:fr*588+off+len(p)]; e=np.abs(q-p[:len(q)]).max(1)
    print(name,'frame',fr,'offset',off,'max error',e.max(),'first bad frame',int(np.argmax(e>60))//588 if (e>60).any() else None)
F='/root/fw/%s.flash'%V
S2='/root/work/st/fat2.img'; A='/root/work/st/s2/audio/'; import subprocess
