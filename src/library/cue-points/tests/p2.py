from ct import *
with Deck(F,S2,tag='p2') as d:
    boot(d); load(d,2); d.run(4000)
    s=src('Cold Memory.wav')
    def chk(what):
        w0=d.x(0x0C7E4D10,'h'); wr=d.x(0x0C7E4D12,'h'); n=(wr-w0)%2400
        m=d.dump(0x0C73F4F0,2400*16); p=d.dump(0x0C1D7710,2400*2352); bad=[]
        for k in range(n):
            i=(w0+k)%2400; fr=int.from_bytes(m[i*16:i*16+4],'big')
            a=np.frombuffer(p[i*2352:i*2352+2352],'>i2').reshape(-1,2); b=s[fr*588:fr*588+588]
            if len(b)<588 or np.abs(a[:len(b)]-b).max()>0: bad.append((k,i,fr))
        f=[int.from_bytes(m[((w0+k)%2400)*16:((w0+k)%2400)*16+4],'big') for k in range(n)]
        print(what,'sectors ahead',n,'bad',len(bad),bad[:3],bad[-2:],'jumps in frame order',[(k,f[k],f[k+1]) for k in range(n-1) if f[k+1]!=f[k]+1][:4])
    chk('start'); pick(d,3); push(d); chk('just after'); d.run(1500); chk('later'); print(ev(d)); d.rel('bpm_lock'); d.run(2000); chk('later still')
    pick(d,-1); push(d); chk('C'); d.run(1000); chk('C later'); print(ev(d),rows(d))
