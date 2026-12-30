#!/usr/bin/env python3
"""Make the full 4 MB image of the CDJ-350's flash chip (IC101) from an update file.

usage: make_chip_image.py <C350MAIN.UPD> <out.bin> [--swap]

The update file holds everything: boot program, recovery program and firmware.
The settings area stays blank, so the deck starts with its defaults. --swap
exchanges the two bytes of every word: the deck reads the high byte first, most
chip programmers expect the low byte first. Before writing, read the old chip
and compare: "CDJ-350 MAIN" must read the same way in both files at 0x60000.
"""
import sys

swap = '--swap' in sys.argv
source, target = [a for a in sys.argv[1:] if a != '--swap']
with open(source, 'rb') as f:
    update = f.read()
if update[0x60000:0x6000C] != b'CDJ-350 MAIN' or len(update) > 0x3F0000:
    sys.exit('not a CDJ-350 update file')
image = update[:0x40000] + b'\xff' * 0x20000 + update[0x60000:]
image = bytearray(image.ljust(0x400000, b'\xff'))
if swap:
    image[0::2], image[1::2] = image[1::2], image[0::2]
with open(target, 'xb') as f:
    f.write(image)
print('wrote', target, 'with bytes swapped' if swap else '')
