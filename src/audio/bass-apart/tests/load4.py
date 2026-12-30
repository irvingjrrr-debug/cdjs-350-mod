import re,collections
s=open('/tmp/work/r2/t2.py').read().split('def rate')[0]
exec(s)
d.key('mt',150,500); d.send('5:%d:0:lvl'%lvl); d.send('6:0:0:lvl'); d.run(4000); d.key('div+',80,8000); show('in loop')
C=collections.Counter(); t=d.ms(); N=0
while d.ms()-t<12000:
    r=d.q('human-monitor-command',**{'command-line':'info registers'}); C[re.search(r'pc=0x(\w+)',r)[1]]+=1;N+=1; time.sleep(.004)
top=C.most_common(1)[0][0]; idle=sum(v for k,v in C.items() if abs(int(k,16)-int(top,16))<0x40)
print(tag,'samples',N,'idle at',top,'%.1f%%'%(100*idle/N)); show('end'); d.close()
