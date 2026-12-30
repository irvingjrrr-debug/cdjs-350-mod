"""Write the four DSP boot segments of CDJ-350 MAIN 1.14: extract_segments.py <main_unpacked.bin> <outdir>"""
import sys

BASE, FIRST = 0x0C000000, 0x0C1406B8
with open(sys.argv[1], "rb") as f:
    image = f.read()
at = FIRST - BASE
for i in range(1, 5):
    words = int.from_bytes(image[at:at + 3], "big")
    frame = image[at:at + 6 + 3 * words]
    with open(f"{sys.argv[2]}/cdj350_seg{i}.frame", "wb") as f:
        f.write(frame)
    at += len(frame)
