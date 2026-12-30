from common import *
short=lambda L:[t.split('] (')[0].replace('[','') for t in L]
def boot(d):
    d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot'); d.key('usb',1500,2500)
def combo(d,k='menu'):
    d.hold('bpm_lock'); d.run(150); d.key(k,120,200); d.rel('bpm_lock'); d.run(300)
def show(d,n): return short(d.text()[n:])
def rows(d,k):
    # walk down the open list, giving the last text after each step
    out=[]
    for i in range(k):
        out.append(short(d.text())[-1]); n=len(d.text()); d.rot(1); d.run(200)
    for i in range(k+1): d.rot(-1)
    return out
