"""The two stretch versions of listening round 2: "one" (One piece) and "two" (Bass apart).

usage: python3 stretch_round2.py <folder of 44.1 kHz stereo WAV files> <output folder> [speed, default 0.94]

Differences from wsola_patient() in ../stretch_tracks.py: shorter jumps, joins are
kept away from hits heard in the treble (above 2 kHz), and the level is held steady
where two pieces do not match. "two" does this separately below and above 600 Hz.
Floating point experiment; not written for the deck yet.
"""
import sys
from pathlib import Path
import numpy as np,soundfile as sf
from scipy.signal import butter,firwin,fftconvolve,sosfilt
SR=44100
S=butter(4,2000,'high',fs=44100,output='sos')
def onset(x):  # treble onset strength, 1.45ms frames
    h=sosfilt(S,x); n=64; e=10*np.log10(np.mean(h[:len(h)//n*n].reshape(-1,n)**2,1)+1e-7)
    r=np.maximum(e[4:]-np.maximum.reduce([e[:-4],e[1:-3]]),0); return np.r_[0,0,0,0,r]
def ramp(n): return (np.sin(np.pi*(np.arange(n)+.5)/n/2)**2)[:,None]
def stretch(a,sp,on,lmin,lmax,fade,win,step=128,b=.25,c=.06,wait=.5):
    """plays on; joins of lmin..lmax samples, chosen for match, no repeated hit, short length.
    returns audio and log of joins (jump, fit, strongest onset repeated)"""
    m=a.mean(1); n=len(a); f=ramp(fade); sign=1 if sp<1 else -1
    out=[];src=lmax+fade;pos=float(src);log=[];dev=[]
    q=.001*win*np.mean(m**2)
    while max(src,pos)+lmax+win+fade+step<n:
        d=(src-pos)*sign            # how far ahead (slow) or behind (fast) of nominal
        joined=False
        if d>lmin/2:
            top=min(int(lmax*(1+wait/2)),int(d+lmax/2)); Ls=np.arange(lmin,top+1)
            if len(Ls):
                ref=m[src:src+win]
                if sign>0: area=m[src-top:src-lmin+win]; 
                else: area=m[src+lmin:src+top+win]
                num=np.correlate(area,ref,'valid')+q; en=np.convolve(area**2,np.ones(win),'valid')+q
                fit=num/np.sqrt(en*(ref@ref+q)); fit=fit[::-1] if sign>0 else fit   # index = L-lmin
                # hits inside what is heard twice / left out, for every length
                lo=(src-top)//64 if sign>0 else src//64; hi=(src+fade)//64+1 if sign>0 else (src+top+fade)//64+1
                o=on[lo:hi]
                if sign>0: cm=np.maximum.accumulate(o[::-1]); base=len(o)-1; at=np.minimum((Ls+fade)//64,base)
                else: cm=np.maximum.accumulate(o); at=np.minimum((Ls+fade)//64,len(o)-1)
                hit=np.clip(cm[at]-3,0,9)/9
                cost=(1-fit)+b*4*hit+c*Ls/lmax*4
                k=int(cost.argmin()); urg=(d-lmin/2)/(lmax/2)
                if cost[k]<.05+.4*max(urg,0)**3 or (d>=lmax/2+lmin/2 and (cm[at][k]<5 or d>=lmax/2+lmin/2+lmax*wait)):
                    L=int(Ls[k]); new=src-sign*L
                    rho=max(fit[k],-.3); out.append((a[src:src+fade]*(1-f)+a[new:new+fade]*f)/np.sqrt(f*f+(1-f)**2+2*f*(1-f)*rho)); src=new+fade; pos+=fade*sp
                    log.append((L,fit[k],cm[at][k])); joined=True
        if not joined: out.append(a[src:src+step]); src+=step; pos+=step*sp
        dev.append(src-pos)
    return np.concatenate(out),np.array(log),np.array(dev)
def split(a,fc,taps=511):
    h=firwin(taps,fc,fs=SR); lo=fftconvolve(a,h[:,None],mode='same'); return lo,a-lo
def two(a,sp,on,fc=600,low=(220,1000,768,1024),high=(220,560,320,512)):
    l,h=split(a,fc)
    x,lx,dx=stretch(l,sp,np.zeros_like(on),*low,c=.01); y,ly,dy=stretch(h,sp,on,*high,c=.01)
    # each band starts at source lmax+fade; the average drift gives the lasting offset
    at=lambda p,d:(p[1]+p[2]+np.mean(d))/sp
    k=round(at(low,dx)-at(high,dy)); x=np.pad(x,((max(k,0),0),(0,0))); y=np.pad(y,((max(-k,0),0),(0,0)))
    n=min(len(x),len(y)); return x[:n]+y[:n],(lx,ly),(dx,dy)
VERSIONS={'one':lambda a,s,o:stretch(a,s,o,330,800,512,768,c=.01),
     'two':lambda a,s,o:two(a,s,o)}

if __name__=='__main__':
    speed=float(sys.argv[3]) if len(sys.argv)>3 else .94
    Path(sys.argv[2]).mkdir(parents=True,exist_ok=True)
    for f in sorted(Path(sys.argv[1]).glob('*.wav')):
        a,rate=sf.read(f,always_2d=True); assert rate==SR and a.shape[1]==2,f
        for name,run in VERSIONS.items():
            y,_,_=run(a,speed,onset(a.mean(1))); y*=np.sqrt(np.mean(a**2)/np.mean(y**2))
            sf.write(Path(sys.argv[2],f'{f.stem}_{name}_{speed}.wav'),y,SR,subtype='PCM_24')
