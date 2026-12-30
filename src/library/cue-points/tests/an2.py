import sys,wave,numpy as np
for f in sys.argv[1:]:
    w=wave.open(f); r=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())[:,0].astype(float)
    d=np.abs(np.convolve(a,[1,-2*np.cos(2*np.pi*55/r),1],'same')); h=np.convolve(np.abs(np.diff(a,2)),np.ones(40)/40,'same'); th=h.max()*.35
    on=[i for i in range(1,len(h)) if h[i]>th and h[i-1]<=th]; o=[on[0]]
    for i in on:
        if i-o[-1]>r*.1: o.append(i)
    print(f,'beats at',[round(x/r,3) for x in o]); print('  gaps ms',[round((b-a_)*1000/r,1) for a_,b in zip(o,o[1:])])
