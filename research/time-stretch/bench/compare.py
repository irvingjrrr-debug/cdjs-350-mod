"""Compare time-stretch methods on the generated sounds.

usage: BUNGEE=<bungee program> python3 compare.py <work folder of run.sh>

Needs numpy, scipy, python-stretch (Signalsmith), soundstretch and rubberband.
Also writes listen_<method>_<tempo>.wav files of a small generated beat.
"""
import numpy as np, subprocess, os, sys, time, wave
from scipy.signal import resample_poly
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import measure as M
os.chdir(sys.argv[1])
SR=44100
def wr(p,x):
    with wave.open(p,'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes((x*32000).clip(-32768,32767).astype('<i2').tobytes())
def rd(p):
    import wave as w
    with w.open(p) as f: return np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,f.getnchannels())[:,0]/32000
def cli(cmd): subprocess.run([str(c) for c in cmd],check=True,capture_output=True)
def rb(e): return lambda n,sp:(cli(['rubberband',e,'-T',sp,n+'.wav','o.wav']),rd('o.wav'))[1]
def st(n,sp): cli(['soundstretch',n+'.wav','o.wav',f'-tempo={(sp-1)*100}']);return rd('o.wav')
def bg(n,sp): cli([os.environ['BUNGEE'],'--speed',sp,n+'.wav','o.wav']);return rd('o.wav')
def ss(cheap):
    def f(n,sp):
        import python_stretch as ps
        s=ps.Signalsmith.Stretch(); s.preset(1,SR,cheap); s.setTimeFactor(sp)
        return s.process(rd(n+'.wav')[None].astype('float32'))[0]
    return f
def ws(**k): return lambda n,sp:M.wsola(rd(n+'.wav'),sp,**k)
macs=[0]
def cw(n,sp,N=2048,H=1024,tol=768,D=4):
    x=rd(n+'.wav'); xd=resample_poly(x,1,D); w=np.sin(np.pi*(np.arange(H)+.5)/H/2)**2; out=[];p=float(tol+D);prev=int(p);h=H//D;k=0
    while p+N+tol+H+4*D<len(x):
        t=x[prev+H:prev+N];td=xd[(prev+H)//D:(prev+H)//D+h];c0=(int(p)-tol)//D;seg=xd[c0:c0+2*tol//D+h]
        c=np.correlate(seg,td,'valid')/np.sqrt(np.convolve(seg**2,np.ones(h),'valid')+1e-9);b=(c0+int(np.argmax(c)))*D
        r=range(max(b-D-3,0),b+D+4);v=[np.dot(x[s:s+H],t)/np.sqrt(np.dot(x[s:s+H],x[s:s+H])+1e-9) for s in r];s=r[int(np.argmax(v))]
        macs[0]+=len(c)*h+len(v)*H*2+2*2*H; k+=1
        out.append(t*(1-w)+x[s:s+H]*w);prev=s;p+=H*sp
    y=np.concatenate(out);cw.m=macs[0]/(len(y)/SR);macs[0]=0;return y
A={'stock':lambda n,sp:M.dsp(n,sp,1)[0],'WSOLA decks4all':ws(),'WSOLA longer':ws(N=2048,H=1024,tol=768),'WSOLA longest':ws(N=4096,H=2048,tol=1024),'WSOLA tuned':lambda n,sp:cw(n,sp,N=1536,H=768,tol=640),'SoundTouch':st,'Rubber Band R2':rb('--fast'),'Rubber Band R3':rb('--fine'),'Bungee':bg,'Signalsmith':ss(False),'Signalsmith cheap':ss(True)}
def purity(y,fs,w=6):
    y=y[SR*2:SR*5];P=np.abs(np.fft.rfft(y*np.blackman(len(y))))**2;F=np.fft.rfftfreq(len(y),1/SR);m=np.zeros(len(F),bool)
    for f in fs:m|=abs(F-f)<w
    return 10*np.log10(P[m].sum()/P[~m].sum())
def clk(y,sp):
    y=y[SR*2:SR*5];e=np.convolve(np.abs(y),np.ones(30)/30,'same');pk=M.clicks(np.concatenate([np.zeros(SR*2),y]));g=np.diff([p for p,_ in pk])/SR*1000;t=250/sp
    return len(pk),int(sum(round(x/t)-1 for x in g if x>1.5*t)),int(sum(g<.5*t)),(np.abs(g[(g>.5*t)&(g<1.5*t)]-t).max() if len(g) else 0),20*np.log10(np.median([a for _,a in pk])/REF)
for n in('chord','bass','click','mix'): wr(n+'.wav',M.S[n])
REF=np.median([a for _,a in M.clicks(M.S['click'])])
SP=(.94,1.03,1.06,1.10)
print('%-18s'%'purity dB | chord',*SP,'| bass',*SP,'| clicks at',*SP,'(missing/doubled/worst shift ms/level dB)')
for a,f in A.items():
    try:
        r=['%6.1f'%purity(f('chord',s),(220,277.18,329.63,440)) for s in SP]+['|']+['%6.1f'%purity(f('bass',s),(55,)) for s in SP]+['|']
        for s in SP: c=clk(f('click',s),s); r.append('%d/%d/%.1f/%.1f'%(c[1],c[2],c[3],c[4]))
        t=time.process_time(),os.times().children_user; f('chord',1.06); d=time.process_time()-t[0]+os.times().children_user-t[1]
        print('%-18s'%a,*r,'| cpu %.3f s for 9 s'%d,flush=True)
    except Exception as e: print(a,'FAILED',repr(e)[:200], getattr(e,'stderr',b'')[:300])
print('WSOLA tuned: %.1f million multiply-adds per second of mono audio'%(cw.m/1e6))
for a in('stock','WSOLA tuned','Bungee','Rubber Band R3'):
    for sp in(.94,1.06): wr('listen_%s_%+d.wav'%(a.replace(' ','-').lower(),round((sp-1)*100)),A[a]('mix',sp)[:SR*6])
