# after PLAY from the cue: time of each click after the first one, less what it must be
import sys,json; sys.argv,a=[sys.argv[0]],sys.argv[1:]
exec(open('/tmp/work/r2/lockr.py').read())
for t in a:
    j=json.load(open('/tmp/work/r2/%s.json'%t)); s=(j['word']&0x3fffff)/0x80000; step=117.1875/s; on=onsets(t); ev=j['ev']; print('==',t,'%.3f'%s,j['counts'])
    for i,(w,ms,at) in enumerate(ev[:-1]):
        if w!='play': continue
        q=on[(on>=at*1000-20)&(on<ev[i+1][2]*1000)]; k=np.round((q-q[0])/step); print('  play: ',' '.join('%.1f'%v for v in (q-q[0]-k*step)[:20]))
