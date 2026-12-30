from lab import *
v=sys.argv[1]; F={}
def rows(d,w):
    out=[]
    for r in(0,1):
        c=grid(d,r); t=''
        for i in range(13):
            k=tuple(c[i*5:i*5+5]); t+=F.get(k,'#')
        out.append(t)
    print('%-34s [%s] [%s]'%(w,*out),flush=True)
    if out[1].count('#')>6: print(show(grid(d,1)))
def combo(d,f,after=200): d.hold('bpm_lock'); d.run(150); f(); d.run(after)
with Deck(fw(v),'/work/stick2/st.img',tag='feat-'+v) as d:
    boot(d); font=d.dump(0x0C13EB3A,768)
    for ch in range(0x20,0x7f):
        q=int.from_bytes(font[ch*6:ch*6+5],'little'); F.setdefault(tuple(sum(((q>>(r*5+4-x))&1)<<r for r in range(7)) for x in range(5)),chr(ch))
    load(d,4); d.run(1500); rows(d,'loaded, page 0')
    for n in('rating','bpm key','phase?','wave close'): d.rot(1); d.run(500); rows(d,'knob +1 '+n)
    combo(d,lambda:d.key('search+',100,250)); rows(d,'beat jump, wave on'); d.rel('bpm_lock'); d.run(2200); rows(d,'1.5 s later')
    combo(d,lambda:d.rot(1)); rows(d,'cue list over the wave'); shot(d,'cue-'+v); d.rot(1); rows(d,'next cue'); d.rel('bpm_lock'); d.run(3000); rows(d,'list closed')
    combo(d,lambda:d.key('time',100,250)); rows(d,'BPM LOCK + TIME MODE'); d.rel('bpm_lock'); d.run(2000)
    d.key('div+',80,1500); rows(d,'auto loop'); d.key('reloop',80,500)
    d.key('play',100,1500); rows(d,'paused'); a=grid(d,1); d.run(500); print('still while paused:',a==grid(d,1)); d.key('play',100,1000)
    d.key('menu',100,1500); rows(d,'browse list'); d.rot(-2); rows(d,'browse, other song'); d.key('push',200,3500); d.waitfor(lambda:d.state()==3,30000,'2nd'); d.run(2500); rows(d,'second song'); print(d.text()[-1])
    d.key('menu',1800,800); rows(d,'UTILITY'); d.key('menu',1800,800); d.run(500); rows(d,'back')
    for i in range(4): d.rot(-1); d.run(400); rows(d,'knob -1')
    combo(d,lambda:d.key('search+',100,250)); rows(d,'beat jump, wave off'); d.rel('bpm_lock'); d.run(2000); rows(d,'end')
