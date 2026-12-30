exec(open('/tmp/work/r2/t2.py').read().split('def rate')[0].replace("sys.argv[5],16","sys.argv[5],16"))
d.key('mt',150,500); d.key('tempo',100,500); d.key('tempo',100,500)
for h in (0xa0,0xb0,0xb3,0xc0,0x60,0x80,0xa0):
    d.send('5:%d:0:lvl'%h); d.send('6:0:0:lvl'); d.run(5000)
    s,t=d.x(0xc7e4d10,'h'),d.ms(); d.run(2500); r=((d.x(0xc7e4d10,'h')-s)%2400)/(d.ms()-t)*1000/75
    show('fader %02x speed %.3f moved %.3f'%(h,(d.x(0xcd48468)&0x3fffff)/0x80000,r))
d.key('div+',80,6000); show('loop'); d.close()
