"""Odd logs, installing, playing and the blank chip image. edge.py <case>"""
from deck import *
B26='/root/w/fw/b26.UPD'; case=sys.argv[1]; base='/root/w/fl/e-%s.bin'%case
if case.startswith('log'):
    flash_from_upd(B26,base); f=bytearray(open(base,'rb').read()); S=0x3d0000
    if case=='log-full': f[S:0x3f0000]=bytes.fromhex('b007600d')*32768; want='NO DISC'
    if case=='log-zero': f[S:0x3f0000]=bytes(0x20000); want='NO DISC'
    if case=='log-half': f[S:S+12]=bytes.fromhex('b007600d'+'f7ffffff'+'b007fffd'); want='NO DISC'     # power lost while writing
    if case=='log-last': f[S:0x3f0000]=bytes.fromhex('b007600d')*32764+bytes.fromhex('b007ffff')*3+b'\xff'*4; want='E-7024'
    open(base,'wb').write(f)
    with Deck(base,None,tag='e-'+case,writable=True) as d:
        t=time.time()
        while time.time()-t<30 and not (any(want in x for x in d.text()) and (want!='NO DISC' or d.ms()>11000)): time.sleep(.3)
        ok=any(want in x for x in d.text()); d.close(); g=open(d.flash,'rb').read()[S:0x3f0000]
        ch=[(i,f[S+i:S+i+4].hex(),g[i:i+4].hex()) for i in range(0,0x20000,4) if g[i:i+4]!=f[S+i:S+i+4]]
        print(case,want,'PASS' if ok else 'FAIL','changed entries',ch[:4])
if case=='install':
    cur=E+'/extract/cdj350/flash_cdj350.bin'; import mk
    for n in ('b24','b26'):
        mk.fat('/root/w/fw/%s.UPD'%n,'/root/w/img/i-%s.img'%n)
        with Deck(cur,'/root/w/img/i-%s.img'%n,script='0:+usb,0:+reloop,14000:-usb,14000:-reloop',tag='e-install',writable=True) as d:
            t=time.time()
            while time.time()-t<250 and not any('COMPLETE' in x for x in d.text()): time.sleep(.5)
            time.sleep(1); u=open('/root/w/fw/%s.UPD'%n,'rb').read(); d.close(); a=open(d.flash,'rb').read()
            print('install',n,'over',cur.split('/')[-1],a[0x60000:len(u)]==u[0x60000:],'log empty',set(a[0x3d0000:0x3f0000])=={255}); cur=base+n; shutil.copyfile(d.flash,cur)
if case=='play':
    flash_from_upd(B26,base)
    with Deck(base,'/root/w/img/demo.img',tag='e-play',writable=True) as d:
        d.waitfor(lambda:any('NO DISC' in x for x in d.text()),30000,'boot'); d.key('usb',1500,2500); d.rot(2); d.run(800); d.key('push',200,1500); d.key('push',200,2500)
        d.waitfor(lambda:d.state()==3,60000,'play'); print('playing at',d.ms(),flush=True)
        for i in range(3):
            f,m=d.x(0x0C7E4D30),d.ms(); d.run(3000); print('  speed %.3f until %d ms'%((d.x(0x0C7E4D30)-f)/75/((d.ms()-m)/1000),d.ms()))
        d.close(); print('  log',open(d.flash,'rb').read()[0x3d0000:0x3d0008].hex())
if case=='chip':
    u=open('/mnt/project-files/builds/stock-1.14/C350MAIN.UPD','rb').read(); f=bytearray(b'\xff'*0x400000); f[:0x40000]=u[:0x40000]; f[0x60000:len(u)]=u[0x60000:]
    open('/root/w/fl/chip.bin','wb').write(f); print('same as emulator image',bytes(f)==open(E+'/extract/cdj350/flash_cdj350.bin','rb').read())
    with Deck('/root/w/fl/chip.bin',None,tag='e-chip',writable=True) as d:
        d.waitfor(lambda:any('NO DISC' in x for x in d.text()),30000,'boot'); print('chip image from the update file starts: PASS')
