"""Check how a USB stick is formatted, and copy it into an image for the emulator.

    stick.py check <folder>            would the club players mount this stick?
    stick.py image <folder> <out.img>  copy the stick's files into a disk image

The stick itself is only read. The verdicts are what Pioneer's own firmware did
in the emulator (see research/club-players/README.md). Entries marked "read"
come from published lists instead and were not tried here.
"""
import os
import plistlib
import shutil
import subprocess
import sys

PLAYERS = ("CDJ-2000NXS", "XDJ-1000MK2", "CDJ-2000NXS2", "CDJ-3000")


def verdict(filesystem, scheme):
    """{player: text} for a diskutil file system type and partition scheme."""
    fs, gpt = filesystem.lower(), "GUID" in scheme
    old = PLAYERS[:3]
    if fs == "exfat":
        out = dict.fromkeys(old, "NO, it shows NO USB (tested)")
        out["CDJ-3000"] = "yes (read, not tested)"
    elif fs == "msdos":
        out = dict.fromkeys(old, "NO, it shows NO USB on a GUID/GPT stick (tested)" if gpt else "yes (tested)")
        out["CDJ-3000"] = "not known for GUID/GPT" if gpt else "yes (read, not tested)"
    elif fs == "hfs":
        out = dict.fromkeys(PLAYERS, "not known for GUID/GPT" if gpt else "yes (read, not tested)")
    else:
        out = dict.fromkeys(PLAYERS, "NO (read, not tested)")
    return out


def info(target):
    return plistlib.loads(subprocess.run(["diskutil", "info", "-plist", target], check=True,
                                         capture_output=True).stdout)


def check(folder):
    volume = info(folder)
    fs = volume.get("FilesystemType", "unknown")
    scheme = info(volume["ParentWholeDisk"]).get("Content", "unknown")
    print("%s: %s, %s" % (volume.get("VolumeName") or folder, fs, scheme))
    for player, text in verdict(fs, scheme).items():
        print("  %-13s %s" % (player, text))
    if not os.path.isfile(os.path.join(folder, "PIONEER", "rekordbox", "export.pdb")):
        print("  There is no rekordbox library here (PIONEER/rekordbox/export.pdb): players show plain folders only.")


def image(folder, out):
    import fat32
    need = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(folder) for f in fs
               if os.path.isfile(os.path.join(r, f)))
    free = shutil.disk_usage(os.path.dirname(out)).free
    if need * 1.05 + (2 << 30) > free:
        sys.exit("Not enough room: the stick holds %.1f GB and this disk has %.1f GB free." % (need / 1e9, free / 1e9))
    tmp = out + ".tmp"
    try:
        fat32.build(folder, tmp)
        os.replace(tmp, out)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print("Copied %.1f GB." % (need / 1e9))


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        check(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "image":
        image(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
