import sys,numpy as np
for tag in sys.argv[1:]:
    n=0
    for l in open('/home/user/work/runs/%s-profile.csv'%tag).read().splitlines()[1:]:
        v=l.split(','); pc=int(v[0],16)
        if not(0x0c0adffa<=pc<0x0c0ae07e or pc==0x0c03197e): n+=int(v[1])
    a=[int(x) for x in [l for l in open('/home/user/work/runs/%s.load'%tag).read().splitlines() if len(l.split())==16][-1].split()]
    for fill,unc in ((48,24),(96,48)): c=sum(a[3*i]+a[3*i+1]/4*fill+a[3*i+2]*unc for i in (1,2,3)); print(tag,fill,'cycles per instruction %.2f = %.1f ns'%(c/n,c/n*5))
