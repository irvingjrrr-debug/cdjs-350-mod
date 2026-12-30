from lab import *
import pickle
v,row=sys.argv[1],int(sys.argv[2])
out={}
with Deck(fw(v),'/work/stick2/st.img',tag='cmp-%s-%d'%(v,row)) as d:
    boot(d); load(d,row); d.run(1000)
    if d.state()!=3: d.key('play')
    d.run(9000)
    views=['ours'] if v=='o32' else ['close','mid','medium']
    if v=='o32': ours(d)
    else:
        for _ in range(4): d.rot(1); d.run(700)
    for n in views:
        if n in('mid','medium'): d.rot(1); d.run(1200)
        shot(d,'c-%s-%d'%(n,row)); S=[]
        for k in range(int(os.environ.get('N','50'))):
            d.q('stop'); S.append((pos(d),d.ms(),grid(d,1))); d.q('cont'); d.run(45)
        out[n]=S; print(row,n,'title',d.text()[-1][:22]); print(show(S[25][2]))
pickle.dump(out,open('/work/runs/cmp-%s-%d.pkl'%(v,row),'wb'))
