import sys,os,tempfile,json,shutil,contextlib
sys.path.insert(0,'/mnt/project-files/src'); os.environ['CDJ350_BUILD']='/root/cues'
import make_firmware as m
B='/root/b/builds'; shutil.rmtree(B,ignore_errors=True); os.makedirs(B+'/cue-points-0.25'); os.symlink('/mnt/project-files/builds/stock-1.14',B+'/stock-1.14')
for f in ('README.md','recipe.txt'): shutil.copy('/mnt/project-files/archived-builds/cue-points-0.25/'+f,B+'/cue-points-0.25')
m.BUILDS=B; W='/root/b/w25'; shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
m.tempfile.TemporaryDirectory=lambda:contextlib.nullcontext(W)
m.folder=lambda n:os.path.join(B,n)
m.cmd_build('cue-points-0.25')
import patcher,payloadbuild
b=payloadbuild.build(list(patcher.BUILDS['project']['mods']),'cdj350')
json.dump({k.lstrip('_'):v for k,v in b.symbols.items()},open('/root/fw/c25.UPD.sym','w')); shutil.copy(B+'/cue-points-0.25/C350MAIN.UPD','/root/fw/c25.UPD')
