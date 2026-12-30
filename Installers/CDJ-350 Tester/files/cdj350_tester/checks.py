"""What is tested, what you are asked to do, and how each result is judged.

A check's `press` names the emulator's action; `ask` is the same thing in
words, for a real deck. The judge sees only the sound since the check began.
It returns True, False or None (not decided yet) and what it measured.
"""
from collections import namedtuple

from .signal import SIZES, off_beat

Check = namedtuple('Check', 'name ask press judge firmwares patience')
ALL = ('stock', 'standard', 'experimental')
MODS = ('standard', 'experimental')
NEW = ('experimental',)


def steady(expected, tolerance=0.004):
    def judge(t):
        speed = t.speed()
        if speed is None:
            return None, 'no steady sound'
        return abs(speed - expected) <= tolerance or None, 'speed %.3fx, expected %.3fx' % (speed, expected)
    return judge


def jumped(beats):
    def judge(t):
        found = [b for _, b, _ in t.jumps()]
        ok = any(abs(b - beats) < 0.05 for b in found)
        text = 'jumped ' + ', '.join('%+.2f' % b for b in found) + ' beats' if found else 'no jump'
        return ok or None, text
    return judge


def looping(beats):
    def judge(t):
        found = t.loop()
        text = 'no loop' if found is None else 'loop of %s beats' % size(found)
        return found == beats or None, text
    return judge


def on_the_beat(t):
    starts = t.loop_starts()
    if len(starts) < 2:
        return None, 'the loop did not repeat'
    off = max((off_beat(p) for p in starts[-2:]), key=abs)
    return abs(off) < 0.015, 'loop starts %+.0f ms from the beat' % (off * 1000)


def leaves_loop(t):
    last = [p for p in t.points if p[0] > t.length - 4]
    if t.length < 5 or len(last) < 30:
        return None, 'no steady sound'
    back = [j for j in t.jumps() if j[0] > t.length - 4]
    return not back or None, 'plays on' if not back else 'still looping'


def size(beats):
    return str(int(beats)) if beats >= 1 else '1/%d' % round(1 / beats)


def checks():
    out = [
        Check('Plays at normal speed', 'Set the TEMPO fader to the middle (0.00%) and play TEST 1 from the start.',
              ('fader', 6, 0), steady(1.0), ALL, 60),
        Check('Tempo +16%', 'Press TEMPO until the range is 16, then move the fader all the way to +.',
              ('fader', 16, 16), steady(1.16), ALL, 60),
        Check('Tempo -16%', 'Move the fader all the way to -.',
              ('fader', 16, -16), steady(0.84), ALL, 40),
        Check('WIDE tempo -30%', 'Press TEMPO until the range is WIDE, then set the fader to -30%, as near as you can.',
              ('fader', 100, -30), steady(0.70, 0.02), NEW, 60),
        Check('WIDE tempo -50%', 'Set the fader to -50%, as near as you can.',
              ('fader', 100, -50), steady(0.50, 0.02), NEW, 60),
        Check('Back to normal speed', 'Press TEMPO until the range is 6, then set the fader to 0.00%.',
              ('fader', 6, 0), steady(1.0), ALL, 60),
        Check('4-beat loop', 'Tap LOOP DIVIDE + once to start a 4-beat loop.',
              ('key', 'div+'), looping(4), ALL, 30),
        Check('Loop starts on the beat', 'Leave the loop running.',
              None, on_the_beat, MODS, 20),
    ]
    for beats, key, sign in ((8, 'div+', '+'), (4, 'div-', '-'), (2, 'div-', '-'), (1, 'div-', '-'),
                             (1 / 2, 'div-', '-'), (1 / 4, 'div-', '-')):
        out.append(Check('Loop resized to ' + size(beats), 'Tap LOOP DIVIDE %s once.' % sign,
                         ('key', key), looping(beats), NEW, 40))
    out.append(Check('Loop exit', 'Tap RELOOP/EXIT once.', ('key', 'reloop'), leaves_loop, ALL, 30))
    for beats in (1, 4, 16):
        for sign, key, arrow in ((1, 'search+', '>>'), (-1, 'search-', '<<')):
            out.append(Check('Beat jump %+d' % (sign * beats),
                             ('Hold BPM LOCK and tap LOOP DIVIDE -/+ until the jump size is %d. Then h' % beats
                              if sign > 0 else 'H') + 'old BPM LOCK and tap SEARCH %s once.' % arrow,
                             ('jump', beats, key), jumped(sign * beats), NEW, 60))
    out.append(Check('FLAC file plays', 'Load TEST 2 (a FLAC file) and play it.',
                     ('next',), steady(1.0), MODS, 60))
    return out


assert all(b in SIZES for b in (1 / 4, 1 / 2, 1, 2, 4, 8))
