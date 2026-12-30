from common2 import *
f=flash_from_upd(sys.argv[1],'/home/user/work/fw/lv.flash')
with Deck(f,ST+'fat.img',tag='t1') as d:
    boot(d); print('top',short(d.text())[-1])
    for i in range(8):
        d.rot(1); print(i,short(d.text())[-1])
