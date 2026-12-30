import os,sys
os.environ.setdefault('QEMU_EB_BUILD','/root/qemu-build-eb')
src=open('/mnt/project-files/src/library/list-view/tests/deck.py').read().replace('/home/user/fruitylemonade/','/root/cues/').replace('/home/user/work/runs','/root/work/runs')
exec(compile(src,'deck','exec'),globals())
short=lambda L:[t.split('] (')[0].replace('[','') for t in L]
def boot(d):
    d.waitfor(lambda:any('NO DISC' in t for t in d.text()),30000,'boot'); d.key('usb',1500,2500)
def load(d,row=0):
    # TRACK list -> track
    d.rot(2); d.key('push',200,1800)
    for i in range(row): d.rot(1)
    d.key('push',200,800); d.waitfor(lambda:d.state() in (3,5,6),40000,'load')
ring=lambda d:dict(st=d.state(),rd=d.x(0x0C7E4D10,'h'),wr=d.x(0x0C7E4D12,'h'),old=d.x(0x0C7E4D14,'h'),fr=d.x(0x0C7E4D30),cue=d.x(0x0C7E4D4C),ms=d.ms())
ST='/root/work/st/fat.img'
