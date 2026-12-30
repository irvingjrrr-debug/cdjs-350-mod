"""deckrun.py <model> <stick.img> <tag> <port> "<steps>": boots a one-board player with no window or sound, screenshots along the way."""
import os,sys,time,socket,subprocess
R='/home/user/emu/cdj-nxs2-qemu'; sys.path[:0]=[R,R+'/scripts/run']
from launcher import deck,model
from launcher.layout import Layout
import cdj_monsock
mid,img,tag,port,steps=sys.argv[1:6]
class L(Layout):
    usb_image=property(lambda s: img)
lay=L(); m=model.load(mid)
out='/home/user/emu/shots/'+tag; os.makedirs(out,exist_ok=True)
env=dict(os.environ,GUI_DISPLAY='none',NOSOUND='1',CDJ_PANEL_KEYSOCK=port)
argv,env=deck.command(lay,m,env)
i=argv.index('-serial'); argv[i+1]='file:%s/serial.log'%out
mon='/tmp/dr-%s.sock'%tag
if os.path.exists(mon): os.remove(mon)
argv+=['-monitor','unix:%s,server=on,wait=off'%mon]
q=subprocess.Popen(argv,env=env,stdout=open(out+'/qemu.log','w'),stderr=subprocess.STDOUT)
t0=time.time(); n=0
try:
    while not os.path.exists(mon): time.sleep(.2)
    for s in steps.split(';'):
        w=s.split()
        if not w: continue
        if q.poll() is not None: print('qemu exited',q.returncode); break
        if w[0]=='wait': time.sleep(float(w[1]))
        elif w[0]=='key': socket.socket(socket.AF_INET,socket.SOCK_DGRAM).sendto(w[1].encode(),('127.0.0.1',int(port)))
        elif w[0]=='sendkey': cdj_monsock.command(mon,s.strip())
        elif w[0]=='shot':
            n+=1; p='%s/%02d-%s.ppm'%(out,n,w[1]); cdj_monsock.command(mon,'screendump '+p); time.sleep(.5)
            subprocess.run(['convert',p,p[:-3]+'png']); os.path.exists(p) and os.remove(p)
    print(tag,'done',round(time.time()-t0),'s')
finally:
    q.terminate()
