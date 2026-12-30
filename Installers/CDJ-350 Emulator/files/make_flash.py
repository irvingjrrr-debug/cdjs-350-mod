"""Make the emulator's flash images for the modded updates from the stock one.

usage: make_flash.py <stock flash image> <firmware folder> <output folder>

Like the deck's own updater, this replaces only 0x60000-0x3EFFFF: the boot,
recovery and settings areas stay as they are in the stock image.
"""
import os
import sys

START, END, SIZE = 0x60000, 0x3F0000, 0x400000

stock_path, firmware, out = sys.argv[1:]
with open(stock_path, "rb") as f:
    stock = f.read()
if len(stock) != SIZE:
    sys.exit("unexpected stock image size: %d" % len(stock))
for name in ("standard", "experimental"):
    with open(os.path.join(firmware, name, "C350MAIN.UPD"), "rb") as f:
        update = f.read()
    if update[START:START + 12] != b"CDJ-350 MAIN" or len(update) > END:
        sys.exit("not a CDJ-350 update: " + name)
    if update[:0x40000] != stock[:0x40000]:
        sys.exit("the boot area differs from stock: " + name)
    image = stock[:START] + update[START:].ljust(END - START, b"\xff") + stock[END:]
    path = os.path.join(out, name + ".bin")
    with open(path + ".tmp", "wb") as f:
        f.write(image)
    os.replace(path + ".tmp", path)
