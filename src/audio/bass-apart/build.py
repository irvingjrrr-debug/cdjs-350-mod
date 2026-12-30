"""Build a test firmware: the Standard mods, or all of them, plus Bass apart.
usage: build.py <C350MAIN.UPD 1.14> <cdj-850-mods> <cdj-350-mods> <label> <out.UPD> [standard|experimental]
For Experimental, apply archived-builds/experimental-0.17/mod-changes.patch to a copy of cdj-850-mods first.
The two repositories stay as they are: the build works on a copy."""
import hashlib, os, shutil, sys, tempfile
stock, mods850, mods350, label, out = sys.argv[1:6]
base = sys.argv[6] if len(sys.argv) > 6 else 'standard'
here = os.path.dirname(os.path.abspath(__file__))
work = tempfile.mkdtemp()
tree = work + '/tree'
shutil.copytree(mods850, tree, ignore=shutil.ignore_patterns('.git', '__pycache__'))
shutil.copytree(here + '/mods/bass_apart', tree + '/mods/bass_apart')
sys.path[:0] = [tree + '/mods', tree + '/vendor/scripts/firmware', tree + '/vendor', mods350]
import patcher
import modelfw, players.cdj350 as player
patch = modelfw.mod_patch('bass_apart', 'cdj350')
patcher.MODS['bass_apart'] = list(patch.MODS)
# The validator then checks that these words reach the stock functions in service mode.
player.GATED_BOOT_POOLS = player.GATED_BOOT_POOLS | set(patch.GATED_BOOT_POOLS)
mods = tuple(patcher.PROVEN) + (tuple(patcher.EXPERIMENTAL) if base == 'experimental' else ()) + ('bass_apart',)
patcher.BUILDS['bass-apart'] = {'mods': mods}
data = patcher.patch_update(open(stock, "rb").read(), "bass-apart", label, lambda text: None)
open(out, 'wb').write(data)
print(len(data), 'bytes, sha256', hashlib.sha256(data).hexdigest())
import payloadbuild
print({k: hex(v) for k, v in payloadbuild.build(list(mods), 'cdj350').symbols.items() if 'bass_apart' in k or 'payload_end' in k})
shutil.rmtree(work)
