#!/usr/bin/env python3
"""Add the boot guard to a finished CDJ-350 update file (stock 1.14 or a mod of it).

usage: add_guard.py <in.UPD> <out.UPD> <label, like 0.24> <cdj-850-mods>

Run it last, on the file that the normal build made. It changes four things in
the unpacked firmware and nothing else, and checks that:
  - the literal at 0x0C000010 (first call of the firmware) -> early.c,
    which goes on to whatever was there before (the mod loader, or stock)
  - the literal at 0x0C0AE44C (a call in the 1 ms tick) -> tick.c, likewise
  - tick.c's code, in debug shell commands that nothing runs
  - early.c's code, in the empty space that the start-up clears right afterwards
Needs sh-elf-gcc ($CDJ850_SH_ELF, default sh-elf-).
"""
import hashlib, os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
BASE, FIRST, TICK = 0x0C000000, 0x0C000010, 0x0C0AE44C
STOCK_TICK = 0x0C0C6EBC
TICK_AT, TICK_END = 0x0C017960, 0x0C017B08     # then MY_ENTRY, 4 bytes
EARLY_AT, EARLY_SIZE = 0x0C360000, 0x400       # far from the image's end: the last 8 KB may still sit in the cache
RAM_TEST_START = 0x0C362000                    # ram-test/add_start.py, behind the guard
CAVE_SHA = '85e289b1964c1b2050ef9adba919a50bdb268e04083a225c426774e91c77866a'
FLAGS = ['-m2a-nofpu', '-mb', '-mrenesas', '-Os', '-ffreestanding', '-fno-builtin', '-nostdlib', '-fno-common',
         '-fno-asynchronous-unwind-tables', '-Wall', '-Werror']


def compiled(sources, at, defines=()):
    tool = os.environ.get('CDJ850_SH_ELF', 'sh-elf-')
    with tempfile.TemporaryDirectory() as t:
        elf, out = t + '/a.elf', t + '/a.bin'
        subprocess.run([tool + 'gcc', *FLAGS, *defines, '-Wl,-Ttext=%#x' % at, '-Wl,-e,%#x' % at, '-Wl,--no-warn-rwx-segments',
                        '-o', elf, *[os.path.join(HERE, s) for s in sources]], check=True)
        sizes = subprocess.run([tool + 'size', '-A', elf], check=True, capture_output=True, text=True).stdout
        for line in sizes.splitlines():
            if line.startswith(('.data', '.bss', '.rodata')) and int(line.split()[1]): sys.exit('unexpected section: ' + line)
        subprocess.run([tool + 'objcopy', '-O', 'binary', '-j', '.text', elf, out], check=True)
        return open(out, 'rb').read()


def word(image, at): return struct.unpack_from('>I', image, at - BASE)[0]


def add(upd, label, mods):
    sys.path.insert(0, os.path.join(mods, 'vendor', 'scripts', 'firmware'))
    import c850_repack as repack
    old = repack.unpack_main(upd)
    old = old[0] if isinstance(old, tuple) else old
    first = word(old, FIRST)
    if first not in (0x0C0AE3F4, 0x0C1CC700, RAM_TEST_START): sys.exit('unknown first call %#x' % first)
    second = word(old, TICK)
    if second != STOCK_TICK and not 0x0DE00020 <= second < 0x0DF6FFFC: sys.exit('unknown tick call %#x' % second)
    tick = compiled(['tick.c'], TICK_AT, ['-DNEXT=%#x' % second])
    early = compiled(['early.S', 'early.c'], EARLY_AT, ['-DNEXT=%#x' % first])
    if len(tick) > TICK_END - TICK_AT or len(early) > EARLY_SIZE: sys.exit('the guard is too big')
    if hashlib.sha256(old[TICK_AT - BASE:TICK_END + 4 - BASE]).hexdigest() != CAVE_SHA: sys.exit('the debug shell code is not stock')
    if any(old[EARLY_AT - 0x1000 - BASE:EARLY_AT + 0x1000 - BASE]): sys.exit('no empty space for the guard')
    new = bytearray(old)
    new[TICK_AT - BASE:TICK_END + 4 - BASE] = tick.ljust(TICK_END + 4 - TICK_AT, b'\0')
    new[EARLY_AT - BASE:EARLY_AT - BASE + len(early)] = early
    struct.pack_into('>I', new, FIRST - BASE, EARLY_AT)
    struct.pack_into('>I', new, TICK - BASE, TICK_AT)
    out = repack.build_upd(upd, bytes(new), version=label, model='cdj350')
    if len(out) > 0x3D0000: sys.exit('no room for the start log')
    return out


if __name__ == '__main__':
    source, target, label, mods = sys.argv[1:]
    data = add(open(source, 'rb').read(), label, mods)
    open(target, 'wb').write(data)
    print(len(data), 'bytes, sha256', hashlib.sha256(data).hexdigest())
