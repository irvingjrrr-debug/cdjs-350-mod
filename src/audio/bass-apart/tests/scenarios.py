# scenario test: pause, cue, search, tempo sweep, master tempo off/on, loop, zero tempo
import sys
src=open('/tmp/work/r2/t1.py').read().split("d.key('mt',150,500); show")[0]
exec(src)
from time import monotonic
def rate(w,ms=1500):
    s,t=d.x(0xc7e4d10,'h'),d.ms(); d.run(ms); e,u=d.x(0xc7e4d10,'h'),d.ms()
    r=((e-s)%2400)/(u-t)*1000/75; word=d.x(0xcd48468)
    show(w); print('    rate %.4f word %.4f'%(r,(word&0x3fffff)/0x80000),flush=True)
def tempo(l): d.send('5:%d:0:lvl'%l); d.send('6:0:0:lvl'); d.run(700)
d.key('mt',150,500)
S=sys.argv[7]
if 'a' in S:
    for l in (0x3ff,0x300,0x208,0x200,0x1f8,0x100,0): tempo(l); rate('lvl %x'%l)
    tempo(0x100); d.key('tempo',150,500); rate('range2'); d.key('tempo',150,500); rate('range3')
if 'b' in S:
    tempo(0xC0); d.key('cue',150,1500); show('cued'); d.key('play',150,500); rate('from cue')
    d.key('search+',1200,500); rate('after search'); d.key('search-',900,500); rate('after search back')
    d.key('mt',150,500); rate('mt off'); d.key('mt',150,500); rate('mt on')
    for i in range(6): d.key('play',80,120+37*i)
    d.run(800); show('hammer play')
    for i in range(6): d.key('next' if i%2 else 'prev',80,90+61*i)
    d.run(3000); show('hammer track')
    if d.state()!=3: d.key('play',150,900)
    rate('end')
if 'c' in S:
    tempo(0xC0); rate('before'); d.key('loop_in',150,1800); d.key('loop_out',150,300); rate('loop',900); d.run(4000); show('loop'); d.key('reloop',150,500); rate('after loop')
    d.key('div-',150,1500); show('beat loop'); rate('bl'); d.key('reloop',150,500); rate('after'); d.key('next',150,1500); show('next'); rate('next track'); d.key('usb',100,300)
if 'd' in S:
    tempo(0xC0); d.key('search+',1200,500); rate('after search'); d.key('search-',900,500); rate('after search back')
    d.key('mt',150,500); rate('mt off'); d.key('mt',150,500); rate('mt on')
    for i in range(8): d.key('mt',60,40+23*i)
    rate('hammer mt'); 
    for i in range(12): d.send('5:%d:0:lvl'%(0 if i%2 else 0x3ff)); d.send('6:0:0:lvl'); d.run(90)
    tempo(0xC0); rate('hammer tempo')
    for i in range(6): d.key('next' if i%2 else 'prev',80,90+61*i)
    d.run(3000); rate('hammer track')
if 'e' in S:
    tempo(0x340); d.run(12000); show('before end'); d.run(15000); show('past end'); rate('next track')
if 'f' in S:
    tempo(0x100); rate('10'); 
    for i in range(3): d.key('tempo',150,500); rate('range %d'%i)
shutil.copyfile(d.wav,'/tmp/work/r2/%s.wav'%tag); d.close()
