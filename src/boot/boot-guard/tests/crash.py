"""Guarded firmware that fails on purpose. crash.py <kind> <in> <out>: puts a fault into the unpacked image."""
import sys,struct
sys.path.insert(0,'/root/w/cdj-850-mods/vendor/scripts/firmware'); import c850_repack as R
kind,src,out=sys.argv[1:]; u=open(src,'rb').read(); im=R.unpack_main(u); im=bytearray(im[0] if isinstance(im,tuple) else im)
def put(a,h): im[a-0xc000000:a-0xc000000+len(h)//2]=bytes.fromhex(h)
if kind=='hang':  put(0x0C0AE3F4,'affe0009')           # start-up clear hangs: before the kernel runs
if kind=='illegal': put(0x0C0AE3F4,'fffdfffd')         # illegal instruction there
if kind=='kernel': put(im[0x18]<<24|im[0x19]<<16|im[0x1a]<<8|im[0x1b],'affe0009')  # kernel start hangs
if kind=='player': put(0x0C0C6804,'affe0009')       # the player task hangs at its first look at the panel
open(out,'wb').write(R.build_upd(u,bytes(im),model='cdj350'))
