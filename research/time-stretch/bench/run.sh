#!/usr/bin/env bash
# Measure stock MASTER TEMPO against WSOLA and Rubber Band.
# usage: run.sh <cdj-850-emulator folder> <empty work folder>
# Needs cc, python3 with numpy, rubberband, and a prepared extract/cdj350.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; emu="$(cd "$1" && pwd)"; mkdir -p "$2"; cd "$2"
python3 -I "$here/extract_segments.py" "$emu/extract/cdj350/main_unpacked.bin" .
# The emulator's DSP bench, with one addition: FX_IN=<mono s16 file> as the source.
sed 's/^static int16_t src_next(double \*ph)$/static int16_t *fin; static long fin_n, fin_p;\nstatic int16_t src_next(double *ph)/; s/^    if (src_noise) {/    if (fin) return fin[fin_p++ % fin_n];\n    if (src_noise) {/; s/^    src_beat = getenv("FX_SRC") != NULL;/&\n    if (getenv("FX_IN")) { FILE *g = fopen(getenv("FX_IN"), "rb"); fseek(g, 0, SEEK_END); fin_n = ftell(g) \/ 2; rewind(g); fin = malloc(fin_n * 2); if (fread(fin, 2, fin_n, g) != (size_t)fin_n) return 1; fclose(g); }/' "$emu/scripts/dsp/fx_harness.c" > fx_in.c
sed "s#\$here/fx_harness.c#$PWD/fx_in.c#; s#^here=.*#here=$emu/scripts/dsp; root=$emu#" "$emu/scripts/dsp/build_fx.sh" > build.sh
# A second addition: FX_STEREO=1 reads FX_IN as interleaved left/right samples.
python3 - fx_in.c <<'PATCH'
import sys
path = sys.argv[1]; text = open(path).read()
def swap(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)
swap("static int16_t blk[84];", "static int16_t blk[84], blr[84];")
swap("{ blk[k] = feed_next(&ph); }", "{ blk[k] = feed_next(&ph); blr[k] = getenv(\"FX_STEREO\") ? feed_next(&ph) : blk[k]; }")
swap("{ r = l = (uint16_t)blk[pos - 4]; }", "{ r = (uint16_t)blk[pos - 4]; l = (uint16_t)blr[pos - 4]; }")
open(path, "w").write(text)
PATCH
bash build.sh "$PWD/b"
python3 "$here/measure.py" | tee results.txt
