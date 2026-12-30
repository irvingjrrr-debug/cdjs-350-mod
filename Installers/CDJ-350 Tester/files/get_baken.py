"""Download baken (github.com/M-Igashi/baken, MIT) for this Mac.

usage: get_baken.py <emulator source> <folder>

The emulator's own downloader does the work and checks the release's
checksum. The version is fixed to the one this tester was checked with.
"""
import sys
from types import SimpleNamespace

VERSION = 'v4.20.1'

sys.path.insert(0, sys.argv[1])
from launcher import baken

baken._API_LATEST = 'https://api.github.com/repos/%s/releases/tags/%s' % (baken.REPO, VERSION)
console = SimpleNamespace(good=print, warn=print)
sys.exit(not baken.fetch(console, SimpleNamespace(tools=sys.argv[2], root=sys.argv[2])))
