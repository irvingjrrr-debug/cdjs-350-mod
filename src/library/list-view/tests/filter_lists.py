from chk import *
w=sys.argv[1]; f=flash_from_upd('/home/user/work/mf/dbg.UPD','/home/user/work/fw/f3%s.flash'%w)
def nxt(t): return [i for i,x in enumerate(S) if x['title'].startswith(t)][0]
with Deck(f,'/home/user/work/big/big.img',tag='f3'+w) as d:
    boot(d); d.rot(4); d.key('push',200,1500); d.key('push',200,3000); d.key('push',200,2500); d.waitfor(lambda:d.state()==3,90000,'play'); d.run(2500); d.key('menu',100,1200)
    def filt(): combo(d,'back'); d.run(1800)
    def srt(): combo(d); d.run(1800)
    if w=='a':
        for m in(1,2,3): filt(); check(d,'filter %d'%m,m,0)
        lst=ids(d); d.rot(9); print('cursor',title(d)); d.key('push',200,2500); d.run(4000); print('loaded',title(d),'want',S[lst[9]]['title'],'list len',len(ids(d)))
        for k in (1,2): d.key('next',150,3000); print('next ->',title(d),'want',S[lst[9+k]]['title'])
        d.key('prev',100,300); d.key('prev',100,3000); print('prev prev ->',title(d))
        d.key('menu',100,2500); r=loaded_ref(d); check(d,'browser again',3,r); print('screen',short(d.text())[-1])
    if w=='b':
        for s in (0,1,2):
            for m in (1,2,3,0): filt(); check(d,'sort %d filter %d'%(s,m),m,0,s)
            if s<2: srt()
    if w=='c':
        filt(); srt(); check(d,'bpm+sort bpm',1,0,1); srt(); check(d,'bpm+sort key',1,0,2)
        lst=ids(d); d.rot(5); print('cursor',title(d)); d.key('push',200,2500); d.run(4000); print('loaded',title(d),'want',S[lst[5]]['title'])
        for k in (1,2,3): d.key('next',150,3000); print('next ->',title(d),'want',S[lst[5+k]]['title'])
    if w=='d':  # filter off, plain next; then filter on with a track loaded from the whole list
        d.rot(20); lst=ids(d); d.key('push',200,2500); d.run(3500); print('loaded',title(d)); d.key('next',150,3000); print('next',title(d),'want',S[21]['title'])
        d.key('menu',100,1500); filt(); r=loaded_ref(d); check(d,'filter after next',1,r); d.key('menu',100,800); d.key('next',150,3500); print('next with filter on',title(d),'whole list next is',S[r+1]['title'])
        d.key('menu',100,2500); check(d,'list after next',1,loaded_ref(d))
