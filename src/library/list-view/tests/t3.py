from common2 import *
f=flash_from_upd('/home/user/work/fw/dbg.UPD','/home/user/work/fw/dbg.flash')
with Deck(f,ST+'fat.img',tag='t3') as d:
    seen=[0]
    def dbg(what):
        n=d.sym('dbgn'); b=struct.unpack('>512I',d.dump(SYM['dbg'],2048)); print(what)
        for k in range(seen[0],n): print('    ',[hex(x) for x in b[k%64*8:k%64*8+8]])
        seen[0]=n
    boot(d); dbg('boot'); d.rot(4); d.key('push',200,1500); d.key('push',200,1800); dbg('playlist open')
    combo(d); d.run(1900); dbg('sorted BPM')
    for i in range(6): d.rot(-1)
    d.rot(2); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,60000,'play'); d.run(3000); dbg('loaded'); 
    d.key('menu',150,1500); dbg('browse'); combo(d); d.run(1900); dbg('KEY'); print(short(d.text())[-1])
    d.key('next',150,3000); print(short(d.text())[-1]); dbg('next'); d.key('back',150,1500); d.key('push',150,1800); dbg('reopen'); print(short(d.text())[-1])
