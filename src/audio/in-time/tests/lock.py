# lock.py <upd> <tag> <mt> <lvl> <tempo presses> <counts addr|0> : is the beat still where it was after jumps and loop changes?
# The click track has a click every 1/16. At speed s they must come every 117.1875/s ms, whatever is pressed.
import sys; sys.path.insert(0,'/tmp/work/lab')
from deck import *
import numpy as np
upd,tag,mt,lvl,wide,CNT=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4],0),int(sys.argv[5]),int(sys.argv[6],16)
fl='/tmp/work/r2/%s.bin'%tag; flash_from_upd(upd,fl)
d=Deck(fl,'/tmp/work/r2/click.img',tag=tag,audio=True)
d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot')
d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500); d.rot(1); d.run(500); d.key('push',200,2500)
d.waitfor(lambda:d.state()==3,60000,'play')
for i in range(wide): d.key('tempo',150,500)
if mt: d.key('mt',150,500)
d.send('5:%d:0:lvl'%lvl); d.send('6:0:0:lvl'); d.run(8000)
ev=[]
def mark(w): ev.append((w,d.ms(),os.path.getsize(d.wav)/176400.))
def press(k,after,w=None): mark(w or k); d.key(k,60,after)
mark('start'); d.run(3000)
def jumps(k,n,gap,w):
    d.hold('bpm_lock'); d.run(100)
    for i in range(n): press(k,gap,w)
    d.rel('bpm_lock'); d.run(1500)
S=sys.argv[7] if len(sys.argv)>7 else 'jqlrm'
if 'j' in S: jumps('search+',5,1300,'jump+'); jumps('search-',5,1300,'jump-')
if 'q' in S: jumps('search+',10,190,'quick+'); mark('settle'); d.run(2500)
if 'l' in S:
    press('div+',9000,'loop4')
    for k in ('div-','div-','div-','div+','div+','div+'): press(k,1300)
    press('reloop',2500,'exit')
if 'r' in S:
    press('loop_in',1650); press('loop_out',6000); press('reloop',2500,'exit')
if 'n' in S:
    for q in range(int(os.environ.get('N','4'))): press('div+',2500,'loop4'); jumps('search+',1,3000,'move+'); jumps('search+',1,3000,'move+'); press('div-',2500); jumps('search-',1,3000,'move-'); press('reloop',900+137*q,'exit')
if 'm' in S:
    press('div+',2500,'loop4'); jumps('search+',3,1500,'move+'); jumps('search-',3,1500,'move-'); press('reloop',2500,'exit')
if 'c' in S:
    for i in range(3): press('cue',1200); press('play',3000)
mark('end'); word=d.x(0xcd48468); c=[d.x(CNT+4*i) for i in range(8)] if CNT else ''
LOG=int(os.environ.get('LOG','0'),16)
if LOG: open('/tmp/work/r2/%s.log'%tag,'wb').write(d.dump(LOG,512*24))
wav=open(d.wav,'rb').read(); d.close(); open('/tmp/work/r2/%s.wav'%tag,'wb').write(wav)
json.dump({'ev':ev,'word':word,'counts':c},open('/tmp/work/r2/%s.json'%tag,'w'))
