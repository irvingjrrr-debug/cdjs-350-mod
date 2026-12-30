"""Reads what the deck sends to the panel and compares it with the test tracks.

Decodes the dots of row 2 with MAIN's own font and checks the phrase, the
countdown and the beat block against the play position. lab.py is a small
helper around src/library/list-view/tests/deck.py (boot, load, paths of the cloud workspace).
usage: counts.py <row of the track list> <phrase|bar>
"""
from lab import *
FONT = {}


def cells(d, row):
    """The 13 cells of a text row from the six packed pages (see cdj350_display.h)."""
    raw = d.dump(0x0C9B850C, 192)
    at = [(0, 1, 6), (0, 11, 17), (0, 22, 33), (0, 38, 43), (0, 49, 54), (64, 1, 6), (64, 11, 17),
          (96, 1, 6), (96, 11, 17), (128, 1, 6), (128, 11, 17), (160, 1, 6), (160, 11, 17)]
    return [raw[p + (a, b)[row]:p + (a, b)[row] + 5] for p, a, b in at], raw


def expected(kind, beat):
    phrases, end = [(1, 'INTRO'), (33, 'UP'), (65, 'CHORUS'), (129, 'DOWN'), (161, 'CHORUS'), (225, 'OUTRO')], 257
    if kind == 'bar':
        return 'BAR %d.%d OF 8' % ((beat - 1) // 4 % 8 + 1, (beat - 1) % 4 + 1)
    now = [n for b, n in phrases if b <= beat][-1]
    left = min([b for b, _ in phrases if b > beat] + [end]) - beat
    count = '%d.%d' % (left // 4, left % 4)
    return now + ' ' * (13 - len(now) - len(count)) + count


row, kind = int(sys.argv[1]), sys.argv[2]
bpm, first = ((128, .5), (124, .3), (100, 1.0))[0 if kind == 'phrase' else 2]
with Deck('/root/w/fw.bin', '/root/w/st.img', tag='counts-' + kind) as d:
    boot(d)
    font = d.dump(0x0C13EB3A, 128 * 6)
    for c in range(0x20, 0x7F):
        FONT.setdefault(font[c * 6:c * 6 + 5], chr(c))
    load(d, row)
    d.run(1500)
    if d.state() != 3:
        d.key('play')
    for _ in range(2):
        d.hold('bpm_lock'); d.run(100); d.key('time', 150, 150); d.rel('bpm_lock')
    d.run(2000)
    good = bad = 0
    seen = set()
    for k in range(90):
        d.q('stop')
        got, raw = cells(d, 1)
        text = ''.join(FONT.get(c, '?') for c in got).rstrip()
        bar = int.from_bytes(raw[184:188], 'big') & 0x3FFFFFFF
        cur = d.x(0x0C7E4D10, 'h')
        pos = d.x(0x0C73F4F0 + cur * 16)
        d.q('cont')
        beat = int((pos / 75 - first) * bpm / 60) + 1
        # the display is up to 40 ms behind
        ok = any(text == expected(kind, b).rstrip() and bar == 0x3F000000 >> (b - 1) % 4 * 8 for b in (beat, beat - 1) if b > 0)
        good, bad = good + ok, bad + (not ok)
        seen.add(text)
        if not ok:
            print('at %.2f s, beat %d: [%s] bar %08x' % (pos / 75, beat, text, bar))
        d.run(130)
        if k in (30, 60):       # on to other phrases
            d.hold('bpm_lock'); d.key('div+', 100, 100); d.key('div+', 100, 100); d.key('div+', 100, 100); d.key('search+', 100, 100); d.rel('bpm_lock'); d.run(2500)
    print(kind, good, 'right,', bad, 'wrong;', len(seen), 'different texts, such as', sorted(seen)[:3], sorted(seen)[-3:])
