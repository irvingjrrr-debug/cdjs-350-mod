import sys,wave,numpy as np
for f in sys.argv[1:]:
    w=wave.open(f); r=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())[:,0].astype(float)
    N=int(r*.02); out=[]; 
    for i in range(0,len(a)-N,N):
        b=a[i:i+N]; lv=np.sqrt((b*b).mean())
        if lv<60: out.append((i/r,None,0)); continue
        n=16384; S=np.abs(np.fft.rfft(b*np.hanning(N),n)); fr=S.argmax()*r/n; out.append((i/r,(fr-300)/10,lv))
    # compress to runs
    print(f,r); st=None
    for t,p,lv in out:
        k=None if p is None else round(p-t)
        if st is None or (k is None)!=(st[0] is None) or (k is not None and abs(k-st[0])>2):
            if st: print('   %.2f-%.2fs %s'%(st[1],t,'silent' if st[0] is None else 'track %.1f to %.1f s, level %d'%(st[2],lp,st[3])))
            st=[k,t,p,lv]
        lp=p
    print('   %.2f-end %s'%(st[1],'silent' if st[0] is None else 'track %.1f to %.1f'%(st[2],lp)))
