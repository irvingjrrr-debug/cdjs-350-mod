import pickle,sys,collections
for row in (0,2):
    A,B=[pickle.load(open('/work/runs/cmp-%s-%d.pkl'%(v,row),'rb')) for v in('up123','n33')]
    for view,step in(('close',3),('mid',6),('medium',12)):
        col=[]
        for S in(A[view],B[view]):
            d=collections.defaultdict(collections.Counter)
            for p,ms,g in S:
                b=p//step
                def bad(q): return sum(d[q+c-22].most_common(1)[0][0]!=m for c,m in enumerate(g) if c!=22 and d.get(q+c-22))
                b=min((b,b-1,b+1),key=bad) if d else b
                for c,m in enumerate(g):
                    if c!=22 and m: d[b+c-22][m]+=1
            col.append({k:v.most_common(1)[0][0] for k,v in d.items()})
        best=max((sum(col[0][k]==col[1].get(k+o) for k in col[0] if k+o in col[1]),sum(k+o in col[1] for k in col[0]),o) for o in(-1,0,1))
        print(row,view,'%d of %d columns equal (offset %d)'%best)
