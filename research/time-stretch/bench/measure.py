import numpy as np, subprocess, os, sys, wave
from concurrent.futures import ThreadPoolExecutor
SR=44100; T=np.arange(SR*9)/SR
chord=sum(.15*np.sin(2*np.pi*f*T+i) for i,f in enumerate((220,277.18,329.63,440)))
bass=.5*np.sin(2*np.pi*55*T)
click=np.zeros(len(T)); 
for k in range(0,len(T)-400,SR//4): click[k:k+200]+=.8*np.exp(-np.arange(200)/25)*np.sin(2*np.pi*2500*np.arange(200)/SR)
rng=np.random.default_rng(1)
b=T%.5;e=T%.25
mix=.45*np.sin(2*np.pi*(50+120*np.exp(-b*30))*b)*np.exp(-b*8)+.1*(rng.random(len(T))*2-1)*np.where(e>.125,np.exp(-(e-.125)*60),0)+.12*sum(2*((T*f)%1)-1 for f in(220,277.18,329.63))
S=dict(chord=chord,bass=bass,click=click,mix=mix*.8)
for n,x in S.items(): (x*32000).clip(-32768,32767).astype('<i2').tofile(n+'.s16')
def dsp(n,sp,mt):
    w=(0x400000 if mt else 0)|int(round(0x80000*sp)); o=f'dsp_{n}_{sp}_{mt}.raw'
    r=subprocess.run(['b/fx',*[f'cdj350_seg{i}.frame' for i in range(1,5)],'0000','e2','7',o,'850'],env=dict(os.environ,FX_IN=n+'.s16',FX_W1='%06x'%w,CDJ850_DSP_IPS=os.environ.get('IPS','2000')),capture_output=True,text=True)
    return np.fromfile(o,'<i2').reshape(-1,2)[:,0]/32000, r.stderr.strip().splitlines()[-1]
def wsola(x,sp,N=1024,H=512,tol=384):
    w=np.sin(np.pi*(np.arange(H)+.5)/H/2)**2; out=[];p=float(tol);prev=int(p); 
    while p+N+tol+H<len(x):
        t=x[prev+H:prev+N]; c0=int(p)-tol; seg=x[c0:c0+2*tol+H]
        c=np.correlate(seg,t,'valid'); en=np.convolve(seg**2,np.ones(H),'valid')
        s=c0+int(np.argmax(c/np.sqrt(en+1e-9)))
        out.append(t*(1-w)+x[s:s+H]*w); prev=s; p+=H*sp
    return np.concatenate(out)
def rb(n,sp):
    x=np.fromfile(n+'.s16','<i2'); 
    with wave.open(n+'.wav','wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(SR);f.writeframes(x.tobytes())
    o=f'rb_{n}_{sp}.wav'; subprocess.run(['rubberband','-q','-T',str(sp),n+'.wav',o],check=True)
    with wave.open(o) as f: return np.frombuffer(f.readframes(f.getnframes()),'<i2')/32000
def resid(y,fs):
    y=y[SR*2:SR*2+SR*3]; t=np.arange(len(y))/SR
    A=np.concatenate([[np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t)] for f in fs]).T
    # magnitude spectrum: energy within +-3 Hz of the wanted tones against the rest
    P=np.abs(np.fft.rfft(y*np.hanning(len(y))))**2; F=np.fft.rfftfreq(len(y),1/SR)
    m=np.zeros(len(F),bool)
    for f in fs: m|=abs(F-f)<3
    return 10*np.log10(P[m].sum()/P[~m].sum()), F[P.argmax()]
def clicks(y):
    y=y[SR*2:SR*2+SR*3]; e=np.convolve(np.abs(y),np.ones(60)/60,'same'); pk=[];i=0;th=.25*e.max()
    while i<len(e):
        if e[i]>th:
            j=i+int(np.argmax(e[i:i+150])); pk.append((j,e[j])); i=j+200
        else:i+=1
    return pk
if __name__=='__main__':
    print('sanity',dsp('chord',1.0,0)[1]); 
    jobs=[(n,sp) for n in('chord','bass','click') for sp in(1.0,1.03,1.06,.94,1.10)]
    with ThreadPoolExecutor(4) as ex: D=dict(zip(jobs,ex.map(lambda a:dsp(a[0],a[1],1),jobs)))
    y,_=dsp('chord',1.06,0); print('MT off 1.06 peak',resid(y,(233,))[1])
    for n,sp in jobs:
        d,info=D[n,sp]; w=wsola(S[n],sp); r=rb(n,sp)
        if n!='click':
            fs=(220,277.18,329.63,440) if n=='chord' else (55,)
            print(n,sp,*[ '%s %.1f dB pk %.1f'%(k,*resid(v,fs)) for k,v in(('stock',d),('wsola',w),('rubber',r))],info if sp==1.06 else '')
        else:
            for k,v in(('stock',d),('wsola',w),('rubber',r)):
                p=clicks(v); g=np.diff([a for a,_ in p])/SR*1000; print(n,sp,k,'count',len(p),'expected %.1f'%(12*sp),'gaps ms',np.round(g[:14],1))
