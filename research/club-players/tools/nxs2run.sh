#!/bin/bash
# nxs2run.sh <stick> : headless CDJ-2000NXS2, screenshots of its screen
s=$1; cd /home/user/emu/cdj-nxs2-qemu; o=/home/user/emu/shots/nxs2-$s; mkdir -p $o
MODULE=none NOSOUND=1 GUI_DISPLAY=none DJLINK=0 MEDIA_MODE=img MEDIA_IMG_SRC=/home/user/emu/stick/$s.img AUTOLOAD=${AL:-0} ICOUNT=${IC:-shift=2,sleep=off} setsid bash scripts/run/rig.sh n2$s 400 > $o/rig.log 2>&1 &
p=$!; T=n2${s}1
.venv/bin/python - $T $o "$2" <<'P'
import sys,time,os,socket,subprocess,glob
sys.path.insert(0,'scripts/run'); import cdj_monsock
t,o,steps=sys.argv[1:4]
def mon():
    g=glob.glob('/tmp/cdj-%s-gui-mon.sock'%t); return g and g[0]
b=time.time()
while not mon() and time.time()-b<30: time.sleep(.5)
print(mon(), glob.glob('/tmp/cdj-panel-keys*')); n=0
for s in steps.split(';'):
    w=s.split()
    if w[0]=='wait': time.sleep(float(w[1]))
    elif w[0]=='key':
        import cdj_panelsock; cdj_panelsock.sender().sendto(w[1].encode(),'/tmp/cdj-panel-keys-%s.sock'%t)
    else:
        n+=1; p='%s/%02d-%s.ppm'%(o,n,w[1]); cdj_monsock.command(mon(),'screendump '+p); time.sleep(.6)
        subprocess.run(['convert',p,p[:-3]+'png']); os.path.exists(p) and os.remove(p)
P
kill -- -$p 2>/dev/null; sleep 1
