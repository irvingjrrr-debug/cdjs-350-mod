import sys,json,struct
sys.path.insert(0,'/home/user/work/test')
from common2 import *
S=json.load(open('/home/user/work/big/spec.json'))['tracks']
N={'C':(8,'B'),'G':(9,'B'),'D':(10,'B'),'A':(11,'B'),'E':(12,'B'),'B':(1,'B'),'F#':(2,'B'),'Gb':(2,'B'),'Db':(3,'B'),'C#':(3,'B'),'Ab':(4,'B'),'G#':(4,'B'),'Eb':(5,'B'),'D#':(5,'B'),'Bb':(6,'B'),'A#':(6,'B'),'F':(7,'B')}
MIN={'Am':8,'Em':9,'Bm':10,'F#m':11,'Gbm':11,'C#m':12,'Dbm':12,'G#m':1,'Abm':1,'D#m':2,'Ebm':2,'A#m':3,'Bbm':3,'Fm':4,'Cm':5,'Gm':6,'Dm':7}
def cam(k): return (MIN[k],'A') if k in MIN else N[k]
def kfit(a,b):
    a,b=cam(a),cam(b); d=(a[0]-b[0])%12
    return d==0 or (a[1]==b[1] and d in(1,11))
def bfit(b,p): return abs(b-p)*100<=p*6
def expect(mode,ref,pitch=0,sort=0):
    r=S[ref]; p=r['bpm']*(1+pitch/10000)
    out=[i for i,t in enumerate(S) if i==ref or ((mode in(0,2) or bfit(t['bpm'],p)) and (mode in(0,1) or kfit(t['key'],r['key'])))]
    if sort==1: out.sort(key=lambda i:S[i]['bpm'])
    if sort==2: out.sort(key=lambda i:(cam(S[i]['key'])))
    return out
def ids(d):
    n=d.sym('open_shown'); c=d.sym('open_count'); r=d.sym('open_rows'); x=d.sym('open_index')
    ix=struct.unpack('>%dH'%n,d.dump(x,n*2)); rows=d.dump(r,c*ROW)
    return [struct.unpack('>I',rows[i*ROW+IDO:i*ROW+IDO+4])[0]-1 for i in ix]
ROW,IDO=20,0
def title(d):
    import re
    m=re.findall(r'(S\d{3}|M320 .|F24 .|F16 .)',short(d.text())[-1]); return m[0] if m else short(d.text())[-1]
def loaded_ref(d):
    i=d.sym('filter_id'); return i-1
def check(d,what,mode,ref,sort=0,pitch=0):
    g=ids(d); e=expect(mode,ref,pitch,sort)
    key=lambda i:0
    ok=(sorted(g)==sorted(e))
    if sort==1: ok=ok and all(S[a]['bpm']<=S[b]['bpm'] for a,b in zip(g,g[1:]))
    if sort==2: ok=ok and all(cam(S[a]['key'])<=cam(S[b]['key']) for a,b in zip(g,g[1:]))
    if sort==0: ok=ok and g==e
    print('OK  ' if ok else 'FAIL',what,'rows',len(g),'expected',len(e),'ref',S[ref]['title'],'filter_id',d.sym('filter_id')-1, '' if ok else ([S[i]['title'] for i in g[:8]],[S[i]['title'] for i in e[:8]]))
    return ok
