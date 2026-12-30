# inpt.py <upd> <tag> <mt> <lvl> <addr of quant_loops_last_pos etc, or 0>: LOOP IN pressed at many places in the beat; where does it land?
import sys; sys.path.insert(0,'/tmp/work/lab')
from deck import *
upd,tag,mt,lvl=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4],0)
fl='/tmp/work/r2/%s.bin'%tag; flash_from_upd(upd,fl)
d=Deck(fl,'/tmp/work/r2/click.img',tag=tag,audio=False)
d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot')
d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500); d.rot(1); d.run(500); d.key('push',200,2500)
d.waitfor(lambda:d.state()==3,60000,'play')
if mt: d.key('mt',150,500)
if lvl>=0: d.send('5:%d:0:lvl'%lvl); d.send('6:0:0:lvl')
d.run(2500); beat=60/128*75
for i in range(14):
    p=d.x(0xc7e4d30); d.key('loop_in',60,500); q=d.x(0xc7e4d4c)
    f=lambda x:((x-37.5)/beat)
    print('pressed near beat %.2f  loop in frame %d = beat %.3f'%(f(p),q,f(q)),flush=True); d.run(430+37*(i%5))
d.close()
