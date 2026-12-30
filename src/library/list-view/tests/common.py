from deck import *
import numpy as np, wave
ST='/home/user/work/sticks/'; EXP='/home/user/work/fw/exp.flash'; STD='/home/user/work/fw/std.flash'; STOCK=E+'/extract/cdj350/flash_cdj350.bin'
PF=0x0C7E4D30
GRID=0x0C9B8F34
def load(d,nth=0):
    d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot')
    d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500)
    if nth: d.rot(nth); d.run(800)
    d.key('push',200,2500); d.waitfor(lambda:d.state()==3,60000,'play')
def frame(d): return d.x(PF)
def speed(d,ms=5000):
    f,t=frame(d),d.ms(); d.run(ms); return (frame(d)-f)/75/((d.ms()-t)/1000)
def audio(d):
    b=open(d.wav,'rb').read()[44:]; b=b[:len(b)//4*4]; return np.frombuffer(b,'<i2')[0::2].astype(float)/32768
def onsets(x,thr=.12,gap=.12):
    # kick onsets: 5 ms peak envelope rising from quiet
    h=110; e=np.abs(x[:len(x)//h*h]).reshape(-1,h).max(1); r=[];last=-1e9
    for i in range(6,len(e)):
        if e[i]>thr and e[i-6:i-1].max()<e[i]*.5 and (i-last)*h/44100>gap: r.append(i*h/44100); last=i
    return np.array(r)
def newtext(d,n): return [t for t in d.text()[n:]]
