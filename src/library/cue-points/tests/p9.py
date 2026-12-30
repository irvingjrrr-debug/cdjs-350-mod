from ct import *
row=int(sys.argv[1]); mode=sys.argv[2]
with Deck(F,S2,tag='p9%d%s'%(row,mode)) as d:
    boot(d); load(d,row); d.run(4000); c=cues(d); ok=0
    print(row,mode,len(c),'cues')
    if mode=='cued': d.key('cue',150,0) ; d.run(500)
    sel=0
    for n in range(4):
        # stand still
        if mode=='paused': d.key('play',150,500)
        else:
            d.key('play',150,500) if d.state()==3 else None; d.key('cue',150,500)
        a=d.state(); pick(d,1 if n<3 else -1); push(d); d.run(300); r=ring(d); s=d.x(SYM['cp_sel'],'b'); f=c[s][1]*75//1000
        d.rel('bpm_lock'); d.run(400); r2=ring(d)
        print(' from state',a,'to cue',s+1,'frame',f,'->',r['st'],r['fr'],r2['fr'],'presses left',d.x(SYM['cp_press_play'],'b'))
    print(ev(d))
