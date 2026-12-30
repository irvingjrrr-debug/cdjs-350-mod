import pickle,subprocess,sys,numpy as np,collections
T=['02 ABBA','04 DANCE','03 GANG','05 QUIET','01 Track One With A Long Title']
G=[(139.67,.650),(120.19,.836),(120.19,.255),(128,.5),(128,.5)]
print('%-6s %-6s | heights 0..7 %% of buffered columns | distinct/entropy | corr with loudness dB | shape changes %% | kick-vs-between dots')
for row in range(5):
    raw=subprocess.run(['ffmpeg','-v','error','-i','/work/stick2/s/device/Contents/make_test_stick/Test stick/%s.mp3'%T[row],'-f','s16le','-ac','2','-ar','44100','-'],capture_output=True).stdout
    x=np.frombuffer(raw,'<i2').astype(float).mean(1) if 0 else np.frombuffer(raw,'<i2').astype(float).reshape(-1,2).mean(1)
    n=len(x)//588; rms=np.sqrt((x[:n*588].reshape(n,588)**2).mean(1))+1
    for v,lab,name,step,head,maxh in (('o32','ours','ours',3,20,5),('up123','mid','theirs close',3,22,7),('up123','medium','theirs mid',6,22,7)):
        S=pickle.load(open('/work/runs/cmp-%s-%d.pkl'%(v,row),'rb'))[lab]
        seen=collections.defaultdict(list); lead=0
        for p,ms,g in S:
            b=p//step
            def hs(m):
                h=0
                while m>>h&1 and h<maxh: h+=1
                return h
            if seen:   # the picture may be one column behind the position that was read
                def bad(q): 
                    t=[(hs(m),seen[q+c-head][-1]) for c,m in enumerate(g) if abs(c-head)>1 and seen.get(q+c-head) and hs(m)]
                    return sum(a!=z for a,z in t)/max(1,len(t))
                b=min((b,b-1,b+1),key=bad)
            for c,m in enumerate(g):
                if abs(c-head)<=1: continue
                k=b+c-head
                h=0
                while m>>h&1 and h<maxh: h+=1
                if v=='o32' and m==0: h=0
                if h: seen[k].append(h)
        H=np.array([h for l in seen.values() for h in l]); hist=np.bincount(H,minlength=8)/len(H)
        ent=-sum(p*np.log2(p) for p in hist if p)
        # bins may be off by one when position read and picture disagree: fraction of samples that differ from the column's usual height
        ch=np.mean([h!=collections.Counter(l).most_common(1)[0][0] for l in seen.values() for h in l])
        ks=sorted(k for k in seen if len(seen[k])>=3 and k>0 and (k+1)*step<n); hh=np.array([np.mean(seen[k]) for k in ks])
        best=max((np.corrcoef(hh,[20*np.log10(rms[max(0,k*step+o):k*step+o+step].max()) for k in ks])[0,1],o) for o in range(-6,7))
        bpm,first=G[row]; o=best[1]
        ph=((np.array(ks)*step+o+step/2)/75-first)*bpm/60%1
        kick=hh[(ph<.15)|(ph>.93)].mean(); btw=hh[(ph>.4)&(ph<.8)].mean()
        print('%-6s %-12s |'%(T[row][3:9],name),' '.join('%3.0f'%(q*100) for q in hist),'| std %.2f | %.2f bits | %.2f (lag %d) | %4.1f | %.1f vs %.1f'%(H.std(),ent,best[0],o,ch*100,kick,btw))
