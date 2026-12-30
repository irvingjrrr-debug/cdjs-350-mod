"""Starts a guarded deck again and again on the same flash. life.py <name> <upd> crash|normal"""
from deck import *
name,upd,kind=sys.argv[1:4]; STICK='/root/w/img/u-stock.img'
ST=open('/mnt/project-files/builds/stock-1.14/C350MAIN.UPD','rb').read()
cur='/root/w/fl/life-%s.bin'%name; flash_from_upd(upd,cur); u=open(upd,'rb').read()
KEYS_='0:+usb,0:+reloop,14000:-usb,14000:-reloop'
def log():
    f=open(cur,'rb').read()[0x3d0000:0x3f0000]; r=[]
    for i in range(0,len(f),4):
        if f[i:i+4]==b'\xff'*4: break
        r.append(f[i:i+4].hex())
    return r
def boot(what,until,cap,guest=0,usb=None,script=''):
    """power on; off when `until` shows (or after cap host seconds); guest: at least that many ms"""
    with Deck(cur,usb,script=script,tag='life-%s'%name,writable=True) as d:
        t=time.time()
        while time.time()-t<cap:
            time.sleep(.2)
            if until and any(until in x for x in d.text()) and d.ms()>=guest: break
            if not until and guest and d.ms()>=guest: break
        ms=d.ms(); tx=[x.split('] (')[0].strip('[ ').strip() for x in d.text()][-3:]; rec=any('E-7024' in x or 'DOWNLOAD' in x for x in d.text()) or (d.ms()==0 and 'COMPLETE' in ' '.join(d.text())); d.run if 0 else None
        d.close(); shutil.copyfile(d.flash,cur)
    print('%-9s %-34s %5.1fs guest %6d ms  recovery=%-5s %s  log %s'%(name,what,time.time()-t,ms,rec,tx,log()),flush=True); return rec
ok=[]
if kind=='crash':
    for i in 1,2,3: ok.append(not boot('start %d'%i,None,12))
    ok.append(boot('start 4, no keys','E-7024',60)); ok.append(not boot('start 5 (tries the mod again)',None,12))
    for i in 6,7: boot('start %d'%i,None,12)
    ok.append(boot('start 8, USB+RELOOP, stock stick','COMPLETE',250,usb=STICK,script=KEYS_))
    f=open(cur,'rb').read(); same=f[:len(ST)]==ST and set(f[len(ST):0x3f0000])=={255}; print(name,'flash = Pioneer 1.14 byte for byte:',same); ok.append(same)
    ok.append(not boot('stock starts','NO DISC',60))
else:
    for i in 1,2: ok.append(not boot('normal start %d, 12 s'%i,'NO DISC',100,guest=12000)); ok.append(log()[-1]=='b007600d')
    for i in 1,2,3: ok.append(not boot('quick off %d, 3 s'%i,None,60,guest=3000)); ok.append(log()[-1]=='b007ffff')
    ok.append(boot('then: no keys','E-7024',60)); ok.append(log()[-1]=='b0070ec0')
    ok.append(not boot('next start is normal','NO DISC',100,guest=12000)); ok.append(log()[-1]=='b007600d')
    ok.append(boot('service mode still installs stock','COMPLETE',250,usb=STICK,script=KEYS_))
    f=open(cur,'rb').read(); same=f[:len(ST)]==ST and set(f[len(ST):0x3f0000])=={255}; print(name,'flash = Pioneer 1.14:',same); ok.append(same)
print(name,'PASS' if all(ok) else 'FAIL',ok)
