import os,sys,json
os.environ['QEMU_EB_BUILD']='/root/qemu-build-eb'
src=open('/mnt/project-files/src/library/list-view/tests/deck.py').read().replace('/home/user/fruitylemonade/','/work/').replace('/home/user/work/runs','/work/runs')
exec(compile(src,'deck','exec'),globals())
from PIL import Image
AT=[(0,1,6),(0,11,17),(0,22,33),(0,38,43),(0,49,54)]
def fw(name):
    out='/work/fw/%s.bin'%name
    if not os.path.exists(out) or os.path.getmtime(out)<os.path.getmtime('/work/fw/%s.UPD'%name): flash_from_upd('/work/fw/%s.UPD'%name,out)
    return out
def boot(d):
    d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot'); d.key('usb',1500,2500)
def load(d,row=0):
    d.rot(2); d.key('push',200,1800)
    for i in range(row): d.rot(1)
    d.key('push',200,800); d.waitfor(lambda:d.state() in (3,5,6),40000,'load')
def shot(d,n):
    p='/work/runs/%s.ppm'%n; d.q('screendump',filename=p); im=Image.open(p); im.load(); im.save(p[:-3]+'png'); return im
PAGES=[(0,1,6),(0,11,17),(0,22,33),(0,38,43),(0,49,54),(64,1,6),(64,11,17),(96,1,6),(96,11,17),(128,1,6),(128,11,17),(160,1,6),(160,11,17)]
def grid(d,row):
    """65x7 dots of a text row as sent to the panel; list of 65 column bit masks, bit 0 = bottom."""
    raw=d.dump(0x0C9B850C,192); cols=[]
    for p,a,b in PAGES:
        o=p+(a,b)[row]; v=int.from_bytes(raw[o:o+5],'little')
        for x in range(5): cols.append(sum(((v>>(r*5+4-x))&1)<<r for r in range(7)))
    return cols
def show(c): return '\n'.join(''.join('#' if v>>r&1 else '.' for v in c) for r in range(6,-1,-1))
def pos(d):
    cur=d.x(0x0C7E4D10,'h'); return d.x(0x0C73F4F0+(cur%2400)*16)
def ours(d,n=1):
    for _ in range(n): d.hold('bpm_lock'); d.run(100); d.key('time',150,150); d.rel('bpm_lock')
    d.run(2000)
