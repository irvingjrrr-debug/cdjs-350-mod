import sys; from deck import *
name,flash,secs=sys.argv[1],sys.argv[2],float(sys.argv[3])
so=os.environ['QEMU_EB_BUILD']+'/libcdj850_cache.so'
with Deck(flash,None,tag='cache-'+name,writable=False,extra=['-plugin',so+',out=/root/w/runs/cache-'+name]) as d:
    time.sleep(secs); print(name,d.ms(),d.text()[-2:]); print(name,'ended'); d.close()
