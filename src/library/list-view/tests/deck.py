import json,os,sys,time,struct,tempfile,re
os.environ.setdefault('QEMU_EB_BUILD','/root/qemu-build-eb')
E='/home/user/fruitylemonade/cdj-850-emulator'
import json,socket,subprocess,threading,shutil
sys.path.insert(0,E+'/scripts/run')
import cdj_panelsock
W7,W8,W9=1,2,3
KEYS={k:(w,m) for k,w,m in [('play',1,0x200),('cue',1,0x400),('loop_in',1,0x800),('loop_out',1,0x1000),('reloop',1,0x2000),('div-',1,0x4000),('div+',1,0x8000),('bpm_lock',1,1),
 ('menu',2,0x100),('prev',2,0x200),('next',2,0x400),('search-',2,0x800),('search+',2,0x1000),('eject',2,1),('vinyl',2,2),('mt',2,4),('tempo',2,8),('time',3,0x100),('back',3,0x200),('playlist',3,0x400),('usb',3,1),('disc',3,2),('pc',3,4)]}
SYM=json.load(open(os.environ['SYMS'])) if os.environ.get('SYMS') else {}
for l in open('/dev/null'):
    m=re.findall(r'0x([0-9a-fA-F]{8})\s+_?(\w+)',l) or [(a,b) for a,b in re.findall(r'^([0-9a-fA-F]{8})\s+_?(\w+)',l)]
    for a,b in m: SYM[b]=int(a,16)
STATE,SRC=0x0CD48D11,0x0CD48D06
def flash_from_upd(upd,out):
    f=bytearray(open(E+'/extract/cdj350/flash_cdj350.bin','rb').read()); u=open(upd,'rb').read()
    f[0x60000:0x3F0000]=b'\xff'*(0x3F0000-0x60000); f[0x60000:len(u)]=u[0x60000:]
    open(out,'wb').write(f); return out
class Deck:
    n=0
    def __init__(s,flash,usb,script='',tag='run',writable=False,audio=False,extra=()):
        Deck.n+=1; s.t=tempfile.mkdtemp(prefix='lab-'); s.sock='lab-%d-%d'%(os.getpid(),Deck.n)
        s.usb=None; snap='off' if writable else 'on'
        s.flash=s.t+'/flash.bin'; shutil.copyfile(flash,s.flash)
        env=dict(os.environ,CDJ850_PANEL_SCRIPT=script,CDJ_PANEL_KEYSOCK=s.sock)
        a=[os.environ.get('QEMU_BIN',os.environ['QEMU_EB_BUILD']+'/qemu-system-sh4eb'),'-M','cdj350','-display','none','-monitor','none','-serial','none','-icount','shift='+os.environ.get('SHIFT','2')+',align=off,sleep=off','-drive',f'if=pflash,format=raw,file={s.flash},snapshot={snap}']
        if usb:
            s.usb=s.t+'/usb.img'; shutil.copyfile(usb,s.usb)
            a+=['-drive',f'if=none,id=usbstk,format=raw,file={s.usb},snapshot={snap}','-device','usb-storage,drive=usbstk,port=1']
        if audio:
            s.wav=s.t+'/out.wav'; env.update(CDJ_DSP_AUDIO='1',CDJ_DSP_AUDIO_ASRC='0'); a+=['-audio',f'wav,path={s.wav}']
        qs,qc=socket.socketpair(); a+=['-chardev',f'socket,id=qmp,fd={qc.fileno()}','-mon','chardev=qmp,mode=control']+list(extra)
        s.p=subprocess.Popen(a,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,pass_fds=(qc.fileno(),),env=env); qc.close()
        qs.settimeout(120); s.qs=qs; s.qmp=qs.makefile('rwb',buffering=0); s.lines=[]; s.log=open('/home/user/work/runs/%s.log'%tag,'w')
        threading.Thread(target=s._pump,daemon=True).start(); s.qmp.readline(); s.q('qmp_capabilities')
    def _pump(s):
        for r in s.p.stderr:
            l=r.decode(errors='replace').rstrip(); s.lines.append(l); s.log.write(l+'\n'); s.log.flush()
    def q(s,c,**k):
        s.qmp.write(json.dumps({'execute':c,'arguments':k}).encode()+b'\n')
        while 1:
            r=json.loads(s.qmp.readline())
            if 'error' in r: raise RuntimeError(r)
            if 'return' in r: return r['return']
    def x(s,a,u='w'): return int(s.q('human-monitor-command',**{'command-line':f'xp /1{u}x {a:#x}'}).split(':')[-1],16)
    def sym(s,n): return s.x(SYM[n])
    def dump(s,a,n):
        p=s.t+'/d.bin'; s.q('pmemsave',val=a,size=n,filename=p); return open(p,'rb').read()
    def send(s,m):
        k=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); k.sendto(m.encode(),(cdj_panelsock.HOST,cdj_panelsock.port_for(s.sock))); k.close()
    def _k(s,n,d,op):
        w,m=KEYS[n] if n!='push' else (0,0x100)
        o,v=(((13,m>>8) if m>>8 else (14,m)) if w==0 else ((0x10+2*w-1,m>>8) if m>>8 else (0x10+2*w,m)))
        s.send(f'0x{o:02x}:{v}:{d}:{op}')
    def ms(s): return s.x(0x0CD2DCC0)
    def run(s,ms,cap=300):
        t=s.ms(); e=time.monotonic()+cap
        while s.ms()-t<ms:
            if time.monotonic()>e: raise TimeoutError('guest stuck')
            if s.p.poll() is not None: raise RuntimeError('qemu died '+'\n'.join(s.lines[-5:]))
            time.sleep(.02)
    def key(s,n,d=200,after=600): s._k(n,d,'or'); s.run(d+after)
    def hold(s,n): s._k(n,0,'hold')
    def rel(s,n): s._k(n,0,'rel')
    def rot(s,n): s.send(f'3:{n}:0:rot'); s.run(500)
    def state(s): return s.x(STATE+s.x(SRC,'b'),'b')
    def text(s,since=0): return [l.split('text ')[1] for l in s.lines[since:] if 'cdj350-panel: text' in l]
    def waitfor(s,f,ms,what=''):
        t=s.ms()
        while not f():
            if s.ms()-t>ms: raise TimeoutError(what+' '+repr(s.text()[-6:]))
            s.run(100)
    def close(s):
        try: s.qmp.write(b'{"execute":"quit"}\n'); s.p.wait(10)
        except Exception: s.p.kill()
        s.log.close()
    def __enter__(s): return s
    def __exit__(s,*a): s.close()
