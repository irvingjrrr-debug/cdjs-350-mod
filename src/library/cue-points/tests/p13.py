from ct import *
mode,pre=sys.argv[1],int(sys.argv[2])
with Deck(F,'/root/work/st/fat3.img',tag='p13'+mode+sys.argv[2]) as d:
    boot(d); load(d,0); d.run(pre)
    d.key('play',150,400)
    if mode=='cued': d.key('cue',150,500)
    pick(d,2,False)
    for i in range(2):
        d.run(300); print(mode,pre,d.state(),'aud',d.x(0x0C7E4ED7,'b'),'sub',hex(d.x(0x0C7E4ED5,'b')),'mode',d.x(0x0C7E4ED6,'b'),'dec',d.x(0x0CD3E4D6,'b'),'done',d.x(0x0C7E4EED,'b'),'bg',d.x(SYM['cp_bg'],'b'),'ready',d.sym('cue_points_ready'),'slots',d.dump(SYM['cp_slot'],24).hex(),[d.x(0x0C7E4F36,'h'),d.x(0x0C7E4F38,'h'),d.x(0x0C7E4EAE,'b'),d.x(0x0C7E4F1C,'b'),d.x(0x0C7E4DFC,'h'),d.x(0x0C7E4DF9,'b')],ring(d)['wr'],ring(d)['rd'],d.sym('cue_points_loads'),'rd',d.x(SYM['cp_rd'],'b'))
