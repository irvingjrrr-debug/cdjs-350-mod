"""Writes tables.h: filters, fades and the square root table of the two-band prototype."""
import numpy as np
from scipy.signal import firwin
def whole(v,total=32768):
    v=np.asarray(v)*total/np.sum(v); r=np.round(v).astype(int); r[np.argmax(abs(v))]+=total-r.sum(); assert abs(r).max()<32768; return r
def put(kind,name,v,shape=''): return f"static const {kind} {name}{shape or f'[{len(v)}]'} = {{ {', '.join(map(str,v))} }};\n"
h1=whole(firwin(48,2500,fs=44100,window=('kaiser',7)))
h2=whole(firwin(64,600,fs=44100/8))
g=firwin(64,2756,fs=44100,window=('kaiser',7))*8     # centre 31.5
up=[]
for p in range(8):                                   # sample t sits at 8(t-4)+7.5 seen from frame p
    up+=list(whole([g[int(31.5+(8*(t-4)+7.5-p))] for t in range(8)]))
fade=lambda n:[min(32767,round(32768*np.sin(np.pi*(i+.5)/n/2)**2)) for i in range(n)]
b=2000/44100; k=np.tan(np.pi*b); n=1/(1+2**.5*k+k*k)  # one Butterworth high-pass section, 2 kHz
hp=[round(16384*x) for x in (n,2*(k*k-1)*n,(1-2**.5*k+k*k)*n)]
open('tables.h','w').write("/* Made by tables.py. */\n"+put('int16_t','down_taps',h1)+put('int16_t','cross_taps',h2)+put('int16_t','up_taps',up)
 +put('int16_t','quarter_taps',[-78,-224,-248,203,1419,3320,5340,6652,6652,5340,3320,1419,203,-248,-224,-78])
 +put('uint16_t','fade_high',fade(320))+put('uint16_t','fade_low',fade(96))+put('uint16_t','root',[min(32768,round(32768*(i/256)**.5)) for i in range(258)])
 +f"enum {{ HP_B = {hp[0]}, HP_A1 = {hp[1]}, HP_A2 = {hp[2]} }};\n")
