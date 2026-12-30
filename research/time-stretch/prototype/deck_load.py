# Plays track <n> of the test stick on stock 1.14 under the emulator cache plugin: deck_load.py <n> <seconds> <tag>
# Needs a copy of ../../../emulator-tests/deck.py beside it, with its paths adjusted.
import sys;sys.path.insert(0,'/tmp/work/lab')
from deck import *
nth,secs,tag=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; flash=sys.argv[4] if len(sys.argv)>4 else E+'/extract/cdj350/flash_cdj350.bin'
extra=['-plugin','/root/qemu-build-eb/libcdj850_cache.so,check=off,quiet=on,out=/tmp/work/lab/runs/'+tag]
d=Deck(flash,E+'/extract/usbmedia3.img',tag=tag,extra=extra)
C=1500
d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot')
d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500)
if nth: d.rot(nth); d.run(800)
d.key('push',200,2500); d.waitfor(lambda:d.state()==3,60000,'play')
print(tag,'playing',d.text()[-3:],flush=True)
d.send('5:%d:0:lvl'%0xC0); d.send('6:0:0:lvl')   # tempo away from zero
d.key('mt',150,500)
d.run(12000,1500); a=d.ms(); print('t0',a,flush=True)
d.run(secs*1000+1,3000); print('end',d.ms(),d.text()[-3:],flush=True); d.close()
