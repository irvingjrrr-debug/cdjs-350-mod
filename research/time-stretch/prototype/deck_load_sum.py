# Load per second between two runs of different length: deck_load_sum.py <short-profile.csv> <long-profile.csv> <seconds between>
import csv,sys
def rd(f):
    L=open(f).read().splitlines()[1:];return {int(l.split(',')[0],16):[int(x) for x in l.split(',')[1:]] for l in L if l}
a,b=rd(sys.argv[1]),rd(sys.argv[2]);S=float(sys.argv[3]);D={p:[x-y for x,y in zip(v,a.get(p,[0]*11))] for p,v in b.items()}
top=sorted(D,key=lambda p:-D[p][0])[:24]
for p in top[:24]:print(hex(p),D[p][0]/S)
# idle loop: pcs contiguous to hottest
h=top[0];idle={p for p in D if abs(p-h)<0x100 and D[p][0]>.5*D[h][0]*.2}
print('idle range',hex(min(idle)),hex(max(idle)))
B=[sum(D[p][i] for p in D if p not in idle)/S for i in range(11)];I=sum(D[p][0] for p in idle)/S
n=dict(zip('fetch ic_miss rd rd_miss wr wr_miss wb unc_rd unc_wr'.split(),B));print('idle instr/s',I,{k:round(v) for k,v in n.items()})
