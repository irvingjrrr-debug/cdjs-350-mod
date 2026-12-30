"""Compare the places Club Controls writes (read from its controls.py) with a build's changes to stock MAIN."""
# usage: overlap.py <stock C350MAIN.UPD> <modded C350MAIN.UPD>...
import sys
R=[(0xF6C5E,18,'loop buttons: HID report'),(0xF7064,2,'note +'),(0xF7098,2,'note -'),(0xF71CA,4,'HID bits'),(0xF71D6,2,'HID bits'),
(0x17782,0x17844-0x17782,'cave 1'),(0x178C8,0x17AF0-0x178C8,'cave 2'),(0x17B50,0x80,'cave 3'),
*[(0x139A04+16*i,4,f'debug command {i}') for i in range(5)],(0xC4E90,4,'USB config ptr'),(0x1CAC18,4,'USB config ptr'),(0x1CACD8,40,'port name'),
(0x1CAEDC,4,'pipe table ptr'),(0xF7E60,4,'MIDI init ptr'),(0xF755C,4,'MIDI poll ptr'),(0x2E54,4,'USB completion ptr'),(0xF7492,20,'note builder'),(0xF74A4,12,'note store'),
(0x1CAAFC,198,'[reads] USB config'),(0x1CAEB4,40,'[reads] pipe table'),(0x85512,8,'[calls] channel getter'),(0xF7A40,4,'[calls] completion'),(0xF74D6,4,'[calls] MIDI init'),(0x2AB8,4,'[calls] pipe arm')]
def lz(s,n):
    ring=bytearray(b' '*4096);r=4078;o=bytearray();i=0
    while i<len(s) and len(o)<n:
        f=s[i];i+=1
        for b in range(8):
            if i>=len(s) or len(o)>=n:break
            if f>>b&1:
                c=s[i];i+=1;o.append(c);ring[r]=c;r=r+1&4095
            else:
                p=s[i]|(s[i+1]&0xf0)<<4;l=(s[i+1]&15)+3;i+=2
                for k in range(l):
                    c=ring[p+k&4095];o.append(c);ring[r]=c;r=r+1&4095
    return bytes(o[:n])
def main(p):
    u=open(p,'rb').read();n=int.from_bytes(u[0x60020:0x60024],'big');return u[0x60010:0x60014],n,lz(u[0x60024:0x60024+n],0x38FFE0)
_,_,stock=main(sys.argv[1])
for path in sys.argv[2:]:
    label,_,mod=main(path)
    changes=[]
    for k in range(len(stock)):
        if stock[k]!=mod[k]:
            if changes and k-changes[-1][1]<=3:changes[-1][1]=k
            else:changes.append([k,k])
    print(path,label.decode(),len(changes),'changed ranges')
    for a,l,what in R:
        hits=[(hex(q),hex(e)) for q,e in changes if q<a+l and e>=a]
        if hits:print('  overlap at',hex(a),what,hits)
