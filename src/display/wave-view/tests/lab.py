import os,sys,json
os.environ.setdefault('QEMU_EB_BUILD','/root/w/ws/qemu-build-eb'); os.environ.setdefault('SYMS','/root/w/fw.sym')
os.makedirs('/root/w/runs',exist_ok=True)
src=open('/mnt/project-files/src/library/list-view/tests/deck.py').read().replace('/home/user/fruitylemonade/','/root/w/ws/').replace('/home/user/work/runs','/root/w/runs')
exec(compile(src,'deck','exec'),globals())
if not os.path.exists('/root/w/fw.bin') or os.path.getmtime('/root/w/fw.bin')<os.path.getmtime('/root/w/fw.UPD'): flash_from_upd('/root/w/fw.UPD','/root/w/fw.bin')
def shot(d,n):
    p='/root/w/runs/%s.ppm'%n; d.q('screendump',filename=p)
    from PIL import Image
    Image.open(p).save(p[:-3]+'png'); return p
def boot(d):
    d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot'); d.key('usb',1500,2500)
def load(d,row=0):
    d.rot(2); d.key('push',200,1800)
    for i in range(row): d.rot(1)
    d.key('push',200,800); d.waitfor(lambda:d.state() in (3,5,6),40000,'load')
