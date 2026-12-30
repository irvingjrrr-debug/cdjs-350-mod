"""How long the emulated deck itself takes from a key to a changed sound.

    python latency.py EMULATOR_FOLDER TESTER_FILES FLASH_IMAGE TEST_STICK

The deck runs on instruction-counted time, so the figures don't depend on the
computer. The sound buffer in front of the speakers is left out (nearly 0 here).
"""
import os
import random
import statistics
import sys
import time

import numpy as np

ROOT, TESTER, FLASH, STICK = map(os.path.abspath, sys.argv[1:5])
SOURCE = os.path.join(ROOT, 'cdj-850-emulator')
sys.path[:0] = [TESTER, os.path.join(SOURCE, 'app')]
import face  # noqa: E402
from cdj350_tester import emulator, signal  # noqa: E402

RATE, TIMES = 44100, 6
MS = emulator.MILLISECONDS
keys = face.load('cdj350')


class Deck(emulator.Emulator):
    lead = -1e9

    def press(self, name, seconds=.12):
        """Returns when it was pressed, in ms of the recording."""
        key = keys.key_named(name)
        before = self._peek(MS)
        self._send(key.datagram('hold'))
        at = (before + self._peek(MS)) / 2
        self.wait(seconds)
        self._send(key.datagram('rel'))
        return at

    def follow(self, seconds):
        """Wait, learning how recording time and deck time relate."""
        end = self._peek(MS) + seconds * 1000
        while self._peek(MS) < end:
            size = os.path.getsize(self.wav) - 44
            self.lead = max(self.lead, size / 4 / 44.1 - self._peek(MS))
            time.sleep(.003)

    def fader(self, word):
        at = self._peek(MS)
        self._send('5:%d:0:lvl' % (word >> 8))
        self._send('6:%d:0:lvl' % (word & 255))
        return at


def level(x, at_ms, span=5):
    n = int(span * 44.1)
    i = int(at_ms * 44.1)
    return np.sqrt(np.mean(x[i:i + n] ** 2)) if i + n < len(x) else 0


def first(x, start, wanted, limit=1500):
    for t in np.arange(start, start + limit, 1.0):
        if wanted(level(x, t)):
            return t - start
    return None


def bend(m, x, at):
    """When the playing speed changed: where the lines before and after meet."""
    def line(a, b):
        pts = []
        for t in np.arange(a, b, .1):
            part = x[int(t * RATE):int((t + .25) * RATE)].astype(float)
            best = max((m.position(part, s) for s in (1, .952)), key=lambda p: p[1])
            pts.append((t, best[0]))
        t, p = np.array(pts).T
        k = np.median(np.diff(p) / np.diff(t))
        return k, np.median(p - k * t)
    k0, c0 = line(at / 1000 - 1.4, at / 1000 - .3)
    k1, c1 = line(at / 1000 + 1, at / 1000 + 2.4)
    return (c1 - c0) / (k0 - k1) * 1000 - at if abs(k0 - k1) > .02 else None


def main():
    env = {'CDJ_DSP_AUDIO': '1:4000:0:0'}
    popen = emulator.subprocess.Popen
    emulator.subprocess.Popen = lambda *a, **k: popen(*a, **dict(k, env=dict(k['env'], **env)))
    deck = Deck(os.path.join(ROOT, 'qemu-build-eb', 'qemu-system-sh4eb'), SOURCE, FLASH, STICK)
    out, matcher = {}, signal.Matcher()
    try:
        deck.start()
        deck.load_first()
        deck._send('7:128:0:lvl')
        deck._send('8:0:0:lvl')
        deck.fader(0x8000)
        for _ in range(5):
            if deck._peek(emulator.RANGE, 'b') == emulator.RANGES[6]:
                break
            deck.press('TEMPO RANGE')
            deck.wait(.6)
        deck.follow(5)
        plan = []
        for tempo in ('off', 'on'):
            if tempo == 'on':
                deck.press('MASTER TEMPO')
                deck.follow(1)
                deck.fader(0x9000)              # a slower speed, so that the stretch works
                deck.follow(3)
            for _ in range(TIMES):
                plan.append(('pause', tempo, deck.press('PLAY/PAUSE')))
                deck.follow(1.5 + random.random() / 10)
                plan.append(('play', tempo, deck.press('PLAY/PAUSE')))
                deck.follow(1.5 + random.random() / 10)
            for i in range(4):
                deck.fader(0x8000)
                deck.follow(3)
                plan.append(('fader', tempo, deck.fader(0x8000 + int(.048 / RANGE * 0x8000))))
                deck.follow(3)
            deck.fader(0x8000)
            deck.follow(1)
        time.sleep(.5)
        x = deck.audio()
        for what, tempo, at in plan:
            at += deck.lead
            usual = .12
            if what == 'pause':
                got = first(x, at, lambda v: v < .1 * usual)
            elif what == 'play':
                got = first(x, at, lambda v: v > .4 * usual)
            else:
                got = bend(matcher, x, at)
            out.setdefault((what, tempo), []).append(got)
    finally:
        deck.close()
    for (what, tempo), values in out.items():
        good = [v for v in values if v is not None]
        print('%-20s MASTER TEMPO %-3s %-6s median %s ms  %s' % (
            os.path.basename(FLASH), tempo, what, round(statistics.median(good)) if good else '-',
            [None if v is None else round(v) for v in values]), flush=True)


RANGE = .06
if __name__ == '__main__':
    main()
