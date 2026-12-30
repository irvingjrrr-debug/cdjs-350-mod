from ct import *
row=int(sys.argv[1])
with Deck(F,'/root/work/st/fat4.img',tag='p14%d'%row,audio=True) as d:
    boot(d); load(d,row); d.run(3000); print(row,cues(d),ring(d)); 
    pick(d,2,False); t=d.ms(); d.waitfor(lambda:d.sym('cue_points_ready')&4,9000,'ready'); print('ready after',d.ms()-t,ev(d)); push(d); d.run(2000); d.rel('bpm_lock'); print(d.state(),ring(d),ev(d)); w=d.wav; d.run(1500)
import shutil; shutil.copy(w,'/root/work/a_fmt%d.wav'%row)
