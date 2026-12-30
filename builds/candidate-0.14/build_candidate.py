"""Rebuild the untested CDJ-350 0.14 candidate from Pioneer's v1.14 update.

usage: python3 build_candidate.py <cdj-850-mods checkout> <stock C350MAIN.UPD> <output C350MAIN.UPD>

Applies two unmodified mods from FruityLemonade/cdj-850-mods (built at commit cd16c87):
wav_swap_half and cached_decode_buf. Refuses any input but the stock v1.14 file.
"""
import hashlib
import os
import sys

STOCK_SHA256 = "f3ded5970b11037a50041144a8d36bdb7f54534d001da63bdded05b71679c565"
MODS = ["wav_swap_half", "cached_decode_buf"]

if len(sys.argv) != 4:
    sys.exit(__doc__)
repo, source, target = map(os.path.abspath, sys.argv[1:])
if os.path.exists(target):
    sys.exit("Output already exists; not overwriting: " + target)
sys.path[:0] = [os.path.join(repo, p) for p in ("mods", "vendor/scripts/firmware", "vendor")]
import c850_repack
import patch_main
import validate

with open(source, "rb") as f:
    stock = f.read()
if hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
    sys.exit("Input is not Pioneer's unmodified v1.14 C350MAIN.UPD.")

report, spans = {}, {}
image = c850_repack.unpack_main(stock)
patched = patch_main.patch(image, MODS, "cdj350", report, spans)
if any(report.get(name, ("",))[0] != "applied" for name in MODS):
    sys.exit("A mod was not applied: %s" % report)
output = c850_repack.build_upd(stock, patched, version="0.14", model="cdj350")
profile = patch_main.PATCH_SETS["cdj350"].profile
checks = validate.verify(stock, output, "cdj350", {"main"}, {"main": spans}, {"main": profile})
print(checks.text())
if checks.exit_code:
    sys.exit("Validation failed; nothing written.")
with open(target, "xb") as f:
    f.write(output)
print("Wrote", target, hashlib.sha256(output).hexdigest())
