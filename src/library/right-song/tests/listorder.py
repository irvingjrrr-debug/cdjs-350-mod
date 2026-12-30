# listorder.py track|playlist [util]: on a stick of 600 songs, does the deck load the picked song after SORT and FILTER changes, and does NEXT follow the shown order?
import sys,json; sys.path.insert(0,'/root/w')
from lab import *
S=json.load(open('/root/w/big/spec.json'))['tracks']; f=flash_from_upd(os.environ['UPD'],'/root/w/t/lo%d.flash'%os.getpid()); bad=0
R=lambda d:[(d.x(0x0C9BAEF8+860*i+0x14,'h'),d.x(0x0C9BAEF8+860*i+0x10)) for i in range(3)]
def look(d,w,num=None):
    global bad
    n=len(d.lines); d.run(4500); d.waitfor(lambda:d.state() in(3,5,6),40000,w); r=R(d); t=' '.join(d.text()[n:]) or d.text()[-1]
    s=S[r[0][1]-1]; import re
    shown=[x['title'] for x in S if x['title'] in t]; ok=s['title'] in shown and (num is None or r[0][0]==num); bad+=not ok
    print('%-22s row %4d plays %-10s %6s %-3s shown %s %s'%(w,r[0][0],s['title'],s['bpm'],s['key'],shown[:3],'OK' if ok else '** WRONG **'),[(a,S[b-1]['bpm'],S[b-1]['key']) for a,b in r[1:] if b],flush=True)
def pick(d,r,w):
    d.rot(-20);d.rot(-20); d.rot(r) if r else None; d.run(400); d.key('push',200,300); look(d,w,r+1)
with Deck(f,'/root/w/big/big.img',tag='lo%d'%os.getpid()) as d:
    boot(d)
    if sys.argv[1]=='track': d.rot(2); d.key('push',200,3000)
    else: d.rot(4); d.key('push',200,1500); d.key('push',200,3000)
    print(short(d.text())[-1]); d.rot(12); d.key('push',200,300); look(d,'load 12')
    for k,r in [(c.split(':')[0],int(c.split(':')[1])) for c in sys.argv[2:]]:
        d.key('menu',100,1500); combo(d,*([] if k=='sort' else ['back'])); d.run(2200); pick(d,r,k+' pick %d'%r); d.key('next',100,300); look(d,'  next',r+2)
    print('WRONG',bad)
