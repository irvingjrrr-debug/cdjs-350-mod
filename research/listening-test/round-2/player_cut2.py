# Cut the round 2 clips for the player. Paths are those of the cloud machine; adjust them first.
import sys,os,json;sys.path.insert(0,'/tmp/work/r2')
from cand import *
import stretch_tracks as st
O='/home/user/player/audio/'
def cut(x,a,b):
    x=x[round(a*SR):round(b*SR)].copy();n=900;r=np.linspace(0,1,n)[:,None];x[:n]*=r;x[-n:]*=r[::-1];return x
def do(t):
    a,_=sf.read(f'/tmp/work/real/src/{t}.wav',always_2d=True);r=[]
    for m,s in(('one','r2one'),('two','r2two')):
        y,_=sf.read(f'/tmp/work/r2/out/{t}_{m}_0.94.wav',always_2d=True); y*=np.sqrt(np.mean(a**2)/np.mean(y**2))
        q=st.score(a,y,.94); d=q['delay_ms']/1000; c=cut(y,8/.94+d,22/.94+d); pk=abs(c).max(); c*=min(1,.89/pk)
        w=f'/tmp/work/r2/{t}{s}.wav'; sf.write(w,c,SR,subtype='PCM_24'); os.system(f'ffmpeg -nostdin -y -loglevel error -i {w} -map_metadata -1 -b:a 256k {O}{t}_slow_{s}.mp3')
        r.append((t,m,q,round(pk,2),len(c)/SR))
    return r
if __name__=='__main__':
    with ProcessPoolExecutor(4) as P:
        for r in P.map(do,['abba','crazy-gang','bowie-fame','erika-de-casier']): print(*r,sep='\n')
