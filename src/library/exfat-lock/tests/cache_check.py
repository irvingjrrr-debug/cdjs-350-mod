#!/usr/bin/env python3
"""Runs a build's exFAT code behind a model of the deck's write-back cache.

  python3 src/library/exfat-lock/tests/cache_check.py wave-view-0.31 [more builds]

The model and the steps (mount, open a folder, read a track, write a file) are the mod
author's test_cdj850_exfat_cache.py, fetched at commit 07da636; this only feeds it the mods
of our builds. Needs CDJ350_BUILD, the sh-elf compiler and CDJ_EMULATOR. No QEMU."""
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src'))
import make_firmware as mf
COMMIT = '07da6369563f6bd468edace108bc51b3128ae13d'


def check(name):
    base, steps = mf.recipe(name)
    repo = os.path.join(mf.WORK, 'cdj-850-mods')
    if subprocess.run(['git', '-C', repo, 'cat-file', '-e', COMMIT], capture_output=True).returncode:
        subprocess.run(['git', '-C', repo, 'fetch', '-q', 'origin', COMMIT], check=True)
    with tempfile.TemporaryDirectory() as work:
        tree = os.path.join(work, 'tree')
        added = mf.assemble(steps, tree)
        for file in ('tests/sh2a.py', 'tests/test_cdj850_exfat_cache.py'):
            text = subprocess.run(['git', '-C', repo, 'show', COMMIT + ':' + file], capture_output=True, check=True).stdout
            Path(tree, file).write_bytes(text)
        code = """
import sys, tempfile, pathlib
sys.path[:0] = [%r, %r, %r]
sys.path.append(%r)
import patcher
chosen = list(patcher.PROVEN) + list(patcher.EXPERIMENTAL)
sys.path[:0] = [%r, %r, %r]
import test_cdj850_exfat_cache as t, payloadbuild, exfat_image
for mod in %r:
    chosen += [mod] if mod not in chosen else []
have = payloadbuild.payload_mods('cdj350')
chosen = [m for m in chosen if m in have]
work = pathlib.Path(tempfile.mkdtemp()); (work / 'm' / 'Music').mkdir(parents=True)
(work / 'm' / 'Music' / 'A long track name.wav').write_bytes(t.TRACK)
exfat_image.make_image(str(work / 'm'), str(work / 'x.img'), 8, 'mbr', 4)
t.BUILDS['ours'] = lambda: ('cdj350', chosen)
try:
    t.test_stick_mounts_browses_and_reads_behind_the_cache('ours', (work / 'x.img').read_bytes())
    print('PASS')
except t.Hang as e:
    print('HANG:', e)
""" % (os.path.join(mf.WORK, 'cdj-350-mods'), tree + '/vendor/scripts/firmware', tree + '/vendor', tree + '/mods',
       tree, tree + '/tests', tree + '/mods', added)
        done = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=tree)
        print(name + ':', (done.stdout.strip().splitlines() or ['ERROR'])[-1], flush=True)
        if done.returncode:
            print(done.stderr[-2500:])


if __name__ == '__main__':
    for name in sys.argv[1:]:
        check(name)
