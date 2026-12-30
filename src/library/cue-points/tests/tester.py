import sys,os
os.environ['CDJ350_WORK']='/root/tw'; sys.path.insert(0,'/root/tw/code')
from cdj350_tester import cli
N='experimental-0.25'; cli.FIRMWARES[N]='Cue points 0.25'; cli.UPDATES[N]='/root/fw/c25.UPD'; pass; cli.EXFAT+=(N,); cli.CABLE+=(N,)
if sys.argv[1:]==['install']: cli.update_file=lambda f:'/root/fw/c25.UPD' if f==N else '/root/fw/stock.UPD'
if __name__=='__main__':
    w=sys.argv[1]
    if w=='prep': 
        cli.test_stick()
        for n in (N,'stock'):
            try: print(cli.flash_image(n))
            except Exception as e: print(n,repr(e))
    if w=='check':
        for r in cli.one_firmware(N): print(r)
    if w=='install':
        for r in cli.install_check(N): print(r)
