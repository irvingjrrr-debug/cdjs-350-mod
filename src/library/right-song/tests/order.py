# order.py <case>: does the deck play the song whose title was picked, after the list was sorted or filtered?
import sys; sys.path.insert(0,'/root/w')
from lab import *
f=flash_from_upd(os.environ['UPD'],'/root/w/t/or%d.flash'%os.getpid())
ANA={'One':128,'Two':124,'Three':100}
def look(d,w):
    d.waitfor(lambda:d.state()==3,30000,'play'); d.run(2500); d.q('stop'); c=d.x(0x0C7E4D10,'h'); e=[]
    for s in range(0,450): e.append(np.abs(np.frombuffer(d.dump(0x0C1D7710+((c+s)%2400)*2352,2352),'>i2').astype(int)).mean())
    d.q('cont'); e=np.maximum(np.diff(e),0); e-=e.mean(); best=max(ANA,key=lambda n:sum(e@np.roll(e,round(k*60/ANA[n]*75)) for k in (1,2,3,4)))
    title=' '.join(short(d.text())[-1].split(']')[0].split()); rec=[(d.x(0x0C9BAEF8+860*i+0x14,'h'),d.x(0x0C9BAEF8+860*i+0x10)) for i in range(3)]
    want=[n for n in ANA if 'Track '+n in ' '.join(short(d.text())[-1].split()) or n in title.split()]
    print('%-26s shows %-14s plays %-6s %s'%(w,want,best,'OK' if want==[best] else '** WRONG **'),rec,flush=True)
def browse(d):
    d.key('menu',100,1200)
def pick(d,r): d.rot(-5); d.run(200); d.rot(r) if r else None; d.run(400); d.key('push',200,300)
with Deck(f,'/root/w/st.img',tag='or%d'%os.getpid()) as d:
    boot(d); load(d,0); look(d,'first')
    for c in sys.argv[1:]:
        k,_,r=c.partition(':')
        if k=='sort': browse(d); combo(d); d.run(1000); pick(d,int(r))
        elif k=='filter': browse(d); combo(d,'back'); d.run(1500); pick(d,int(r))
        elif k=='pick': browse(d); pick(d,int(r))
        elif k=='sortnext': browse(d); combo(d); d.run(1000); browse(d); d.key('next',100,300)
        else: d.key(k,100,300)
        look(d,c)
