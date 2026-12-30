# div.py <upd|stock> <tag> <mt> <lvl or -1> : auto loop, then LOOP DIVIDE -,-,+,+ in the click track
import sys; sys.path.insert(0,'/tmp/work/lab')
from deck import *
upd,tag,mt,lvl=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4],0)
fl='/tmp/work/r2/%s.bin'%tag
if upd=='stock': shutil.copyfile(E+'/extract/cdj350/flash_cdj350.bin',fl)
else: flash_from_upd(upd,fl)
img=sys.argv[5] if len(sys.argv)>5 else 'click.img'
d=Deck(fl,'/tmp/work/r2/'+img,tag=tag,audio=True)
d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot')
d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500); d.rot(1); d.run(500); d.key('push',200,2500)
d.waitfor(lambda:d.state()==3,60000,'play')
if mt: d.key('mt',150,500)
if lvl>=0: d.send('5:%d:0:lvl'%lvl); d.send('6:0:0:lvl')
d.run(3000)
def note(w): print(w,d.ms(),'state',d.state(),'in %d out %d play %d src %x beat %x word %x'%(d.x(0xc7e4d4c),d.x(0xc7e4d74),d.x(0xc7e4d30),d.x(0xc7e5034),d.x(0xc1ab7d4),d.x(0xcd48468)),d.text()[-1:],flush=True)
d.key('div+',80,100); note('auto'); d.run(3000)
for k in ('div-','div-','div-','div+','div+'):
    note('before '+k); d.key(k,80,100); note(k); d.run(1900)
note('end'); shutil.copyfile(d.wav,'/tmp/work/r2/%s.wav'%tag); d.close()
