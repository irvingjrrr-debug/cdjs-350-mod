from common2 import *
import sys
# a long title on the highlighted row, with a label in front: does it scroll?
with Deck('/home/user/work/fw/lv.flash',ST+'fat.img',tag='t5') as d:
    boot(d); d.rot(2); d.key('push',200,1800); combo(d); d.run(1900)
    for i in range(6):
        n=len(d.text()); print('row',i); d.run(5000); print('  ',[x for x in short(d.text())[n:]][:40]); d.rot(1)
