import sys;sys.path.insert(0,'/tmp/work/lab')
from deck import *
upd,tag,lvl,secs=sys.argv[1],sys.argv[2],int(sys.argv[3],0),float(sys.argv[4]); CNT=int(sys.argv[5],16) if len(sys.argv)>5 else 0
fl='/tmp/work/r2/%s.bin'%tag
if upd=='stock': shutil.copyfile(E+'/extract/cdj350/flash_cdj350.bin',fl)
else: flash_from_upd(upd,fl)
d=Deck(fl,(sys.argv[6] if len(sys.argv)>6 else E+'/extract/usbmedia3.img'),tag=tag,audio=True)
def show(w):
    c=[d.x(CNT+4*i) for i in range(8)] if CNT else []
    print(w,d.ms(),'state',d.state(),'word %x sent %x mt %x sector %d wr %d'%(d.x(0xcd48468),(d.x(0xc7e4fd6,'b')<<16)|(d.x(0xc7e4fd7,'b')<<8)|d.x(0xc7e4fd8,'b'),d.x(0xcd48bc4,'b'),d.x(0xc7e4d10,'h'),d.x(0xc7e4d12,'h')),c,flush=True)
d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot'); print('boot ok',d.ms())
d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500); d.key('push',200,2500)
d.waitfor(lambda:d.state()==3,60000,'play'); print(d.text()[-3:])
d.run(2000); show('mt off')
d.key('mt',150,500); show('mt on')
if lvl>=0: d.send('5:%d:0:lvl'%lvl); d.send('6:0:0:lvl')
d.run(1000); show('tempo')
w0=os.path.getsize(d.wav);t0=d.ms();s0=d.x(0xc7e4d10,'h')
for i in range(4): d.run(int(secs*250)); show('..')
print('sectors/s',(d.x(0xc7e4d10,'h')-s0)*1000/(d.ms()-t0),'wav',w0,os.path.getsize(d.wav))
shutil.copyfile(d.wav,'/tmp/work/r2/%s.wav'%tag); d.close()
