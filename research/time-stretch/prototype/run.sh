#!/usr/bin/env bash
# Build the stretch prototype, check that the deck build and the PC build give the
# same samples, and estimate the time it needs on the CDJ-350's processor.
# usage: run.sh <work folder> <stereo 44.1 kHz WAV files...>
# Needs gcc, sh-elf-gcc (Ubuntu: gcc-sh-elf), ffmpeg and python3.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$1"; work="$(cd "$1" && pwd)"; shift
gcc -O2 -o "$work/host" "$here/host.c" "$here/stretch.c"
gcc -O2 -o "$work/sh2a_time" "$here/sh2a_time.c"
sh-elf-gcc -m2a-nofpu -mb -mrenesas -O2 -ffreestanding -fno-builtin -nostdlib \
    -Wl,-Ttext=0x0C000000,-e,_stretch_init -o "$work/proto.elf" "$here/stretch.c" -lgcc
sh-elf-objcopy -O binary "$work/proto.elf" "$work/proto.bin"; sh-elf-size "$work/proto.elf"
where() { sh-elf-nm "$work/proto.elf" | awk -v n="_stretch_$1" '$3 == n { print $1 }'; }
for track in "$@"; do
    ffmpeg -nostdin -y -loglevel error -i "$track" -t 20 -ar 44100 -ac 2 -f s16le "$work/in.s16"
    for speed in 0.84 0.94 1.03 1.06 1.16; do for fill in 48 96; do
        printf '%s: ' "$(basename "$track")"
        "$work/sh2a_time" "$work/proto.bin" 0c000000 "$(where init)" "$(where wants)" "$(where feed)" "$(where hop)" "$speed" "$work/in.s16" "$work/deck.s16" "$fill"
        "$work/host" "$speed" "$work/in.s16" "$work/pc.s16" 2>/dev/null
        cmp "$work/deck.s16" "$work/pc.s16"
    done; done
done
