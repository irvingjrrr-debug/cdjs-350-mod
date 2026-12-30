import os,subprocess,sys
sys.path.insert(0,'/mnt/project-files/Installers/CDJ-350 Updater')
def fat(upd,out,mb=64):
    with open(out,'wb') as f: f.truncate(mb<<20)
    subprocess.run(['sfdisk','-q',out],input=b'2048,,c\n',check=True)
    subprocess.run(['mkfs.vfat','-F','32','-s','1','--offset','2048',out,str((mb<<10)-1024)],check=True,stdout=subprocess.DEVNULL)
    if upd: subprocess.run(['mcopy','-i',out+'@@1M',upd,'::C350MAIN.UPD'],check=True)
if __name__=='__main__': fat(sys.argv[1] or None,sys.argv[2])
