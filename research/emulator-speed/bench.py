"""Measure the clickable CDJ-350: its window, its controls and its speed.

    python bench.py EMULATOR_FOLDER [seconds per part | sound]

Opens a deck of its own (its own ports, nothing saved), moves the fader and
the jog the way a hand does, 120 mouse moves a second, and prints the figures.
"""
import json
import os
import re
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time

ONLY_SOUND = sys.argv[2:] == ['sound']
ROOT, PART = os.path.abspath(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 and not ONLY_SOUND else 5
SOURCE = os.path.join(ROOT, 'cdj-850-emulator')
sys.path[:0] = [os.path.join(SOURCE, 'app'), SOURCE]
os.environ.update(CDJ_NAME='bench', CDJ_PANEL_KEYSOCK='42124', CDJ_PANEL_STATESOCK='42024')
TMP = tempfile.mkdtemp(prefix='cdj350-bench-')

import pygame  # noqa: E402
import virtual_deck  # noqa: E402
from launcher import deck, host, model  # noqa: E402
from launcher.layout import Layout  # noqa: E402

MILLISECONDS, FRAMES, PITCH, RANGE = 0x0CD2DCC0, 0x0C7E4D30, 0x0CD4853E, 0x0CD48BC5


def percentiles(values):
    v = sorted(values)
    return 'median %.1f, 95%% %.1f, worst %.1f' % (
        statistics.median(v), v[int(len(v) * .95)], v[-1]) if v else 'none'


def quiet_stick():
    """A copy of the tester's stick with its sound files silenced: they play
    as before, and nobody has to hear the test."""
    with open(os.path.join(ROOT, 'tester', 'test-stick.img'), 'rb') as f:
        image = bytearray(f.read())
    for found in list(re.finditer(rb'RIFF....WAVEfmt ', image, re.S)):
        data = image.index(b'data', found.start())
        size = int.from_bytes(image[data + 4:data + 8], 'little')
        image[data + 8:data + 8 + size] = bytes(size)
    path = os.path.join(TMP, 'quiet.img')
    with open(path, 'wb') as f:
        f.write(image)
    return path


class Bench:
    def __init__(self):
        lay, port = Layout(), host.pick_port_block(6020, 1)
        lay.logs = TMP
        env = dict(os.environ, GUI_DISPLAY='vnc=127.0.0.1:%d' % (port + 1 - 5900), QEMU_EB_BUILD=os.path.join(ROOT, 'qemu-build-eb'))
        argv, env = deck.command(lay, model.load('cdj350'), env)
        quiet = quiet_stick()
        argv = [a.replace(lay.usb_image, quiet) for a in argv]
        ours, theirs = socket.socketpair()
        argv += ['-chardev', 'socket,id=bench,fd=%d' % theirs.fileno(), '-mon', 'chardev=bench,mode=control']
        self.log = os.path.join(TMP, 'qemu.log')
        self.qemu = subprocess.Popen(argv, env=env, pass_fds=(theirs.fileno(),),
                                     stdout=subprocess.DEVNULL, stderr=open(self.log, 'w'))
        self.qmp = ours.makefile('rwb', buffering=0)
        self.qmp.readline()
        self.ask('qmp_capabilities')
        self.app = virtual_deck.App(virtual_deck.parse_args(
            ['--model', 'cdj350', '--prefix', 'bench', '--vnc-base', str(port)]))
        self.view = self.app.decks[0]
        self.flips, self.loops, self.sent, self.times = [], [], [], []
        flip, present, send = self.app.window.flip, self.app._present, self.view.link.send
        app = self.app

        class Window:                           # the real one's methods can't be replaced
            def __getattr__(_, name):
                return getattr(real, name)

            def __setattr__(_, name, value):
                setattr(real, name, value)

            def flip(_):
                flip()
                self.flips.append(time.monotonic())
        real = app.window

        def timed(due=False):
            start = time.monotonic()
            self.loops.append(start)
            present(due)
            self.times.append((time.monotonic() - start) * 1000)

        def sent(tag, datagram):
            self.sent.append((time.monotonic(), datagram))
            return send(tag, datagram)
        app.window, app._present = Window(), timed
        self.view.link.send = sent

    def ask(self, command, **arguments):
        self.qmp.write(json.dumps({'execute': command, 'arguments': arguments}).encode() + b'\n')
        while True:
            answer = json.loads(self.qmp.readline())
            if 'return' in answer:
                return answer['return']

    def peek(self, address, unit='w'):
        out = self.ask('human-monitor-command', **{'command-line': 'xp /1%sx %#x' % (unit, address)})
        return int(out.split(':')[-1], 16)

    def pitch(self):
        p = self.peek(PITCH, 'h')
        return (p - 65536 if p > 32767 else p) / 100

    def text(self):
        with open(self.log) as f:
            return re.findall(r'cdj350-panel: text (.*)', f.read())

    def sound(self):
        with open(self.log) as f:
            return [line.split('audio: ')[1].strip() for line in f if 'underruns' in line]

    def key(self, name, seconds, after):
        key = self.view.face.key_named(name)
        self.view.link.send('bench', key.datagram('hold'))
        time.sleep(seconds)
        self.view.link.send('bench', key.datagram('rel'))
        time.sleep(after)

    def mouse(self, x, y, kind=pygame.MOUSEMOTION):
        s = self.view.scale
        pos = (self.app._left() + x * s, y * s)
        extra = {'buttons': (1, 0, 0), 'rel': (0, 0)} if kind == pygame.MOUSEMOTION else {'button': 1}
        pygame.event.post(pygame.event.Event(kind, pos=pos, **extra))

    def part(self, name, move=None, seconds=PART):
        """Run `move(t)` 120 times a second and report the window's figures."""
        for figures in (self.flips, self.loops, self.sent, self.times):
            figures.clear()
        updates = []
        screen = self.view.screen
        publish = screen.rfb._publish if hasattr(screen, 'rfb') else None
        if publish:
            screen.rfb._publish = lambda: (updates.append(time.monotonic()), publish())
        start, ms = time.monotonic(), self.peek(MILLISECONDS)
        cpu = time.process_time()
        while time.monotonic() - start < seconds:
            if move:
                move(time.monotonic() - start)
            time.sleep(1 / 120)
        wall = time.monotonic() - start
        if publish:
            screen.rfb._publish = publish
        gaps = [1000 * (b - a) for a, b in zip(self.flips, self.flips[1:])]
        print('%-22s window %.0f/s, display %.0f/s, control messages %.0f/s, app CPU %.0f%%, deck speed %.2fx' % (
            name, len(self.flips) / wall, len(updates) / wall, len(self.sent) / wall,
            100 * (time.process_time() - cpu) / wall, (self.peek(MILLISECONDS) - ms) / 1000 / wall))
        print('%22s ms between redraws: %s; ms to draw: %s' % ('', percentiles(gaps), percentiles(self.times)), flush=True)

    def listen(self, seconds=20):
        """Only the sound: gaps, and how much of it waits in the ring."""
        time.sleep(5)
        before = self.sound()[-1]
        time.sleep(seconds)
        after = self.sound()
        def get(line, what):
            return int(re.search(what, line).group(1))
        fills = [get(line, r'fill (\d+)') / 44.1 for line in after[-(int(seconds) // 5):]]
        bends = [line.split('asrc ')[1].split(' %')[0] for line in after[-(int(seconds) // 5):]]
        lost = ', '.join('%d %s' % (get(after[-1], what) - get(before, what), word) for what, word in (
            (r'(\d+) underruns', 'gaps'), (r'(\d+) trims', 'skips')) )
        starved = [get(line, r'(\d+) starved') if 'starved' in line else 0 for line in (before, after[-1])]
        print('SOUND %-14s %-70s %s, %d starved, waiting %s ms, rate %s %%' % (
            os.environ.get('CDJ_DSP_AUDIO', 'default'), os.environ.get('AUDIODEV', 'default'), lost,
            starved[1] - starved[0], '/'.join('%.0f' % f for f in fills), '/'.join(bends)), flush=True)

    def fader(self, share):
        x, top, bottom = self.view.face.slider[:3]
        return x, top + (bottom - top) * share

    def run(self):
        try:
            self.steps()
        except Exception as error:
            print('stopped: %r; the display shows %s' % (error, self.text()[-1:]))
        self.app.running = False

    def steps(self):
        end = time.monotonic() + 60
        while not any('NO DISC' in t for t in self.text()) and time.monotonic() < end:
            time.sleep(.2)
        self.key('USB', 2, 4)
        for _ in range(2):
            self.view.link.send('bench', '3:1:0:rot')
            time.sleep(1)
        push = self.view.face.key_named('ROTARY PUSH')
        for _ in range(2):
            self.view.link.send('bench', push.datagram('hold'))
            time.sleep(.3)
            self.view.link.send('bench', push.datagram('rel'))
            time.sleep(3)
        for _ in range(100):
            a = self.peek(FRAMES)
            time.sleep(.3)
            if self.peek(FRAMES) > a:
                break
        else:
            raise RuntimeError('the track did not play')
        time.sleep(2)
        for _ in range(6):
            if self.peek(RANGE, 'b') == 3:
                break
            self.key('TEMPO RANGE', .2, .6)
        self.listen()
        if ONLY_SOUND:
            return
        self.part('Playing')
        import math
        for kind in (pygame.MOUSEBUTTONDOWN,):
            self.mouse(*self.fader(.5), kind=kind)
        self.part('Playing, fader moving', lambda t: self.mouse(*self.fader(.5 + .4 * math.sin(3 * t))))
        self.mouse(*self.fader(.5))
        time.sleep(1.5)
        ends = []
        for _ in range(8):
            self.mouse(*self.fader(.5))
            time.sleep(1)
            self.mouse(*self.fader(-.02))
            time.sleep(1)
            ends.append(self.pitch())
        print('%-22s %s' % ('0 to the - end, 8 times', ends))
        steps, t0, start = [], time.monotonic(), None
        self.mouse(*self.fader(.5))
        time.sleep(1)
        t0 = time.monotonic()
        while time.monotonic() - t0 < 2:
            self.mouse(*self.fader(.5 - .22 * (time.monotonic() - t0)))
            p = self.pitch()
            if not steps or p != steps[-1][1]:
                steps.append((time.monotonic(), p))
        print('%-22s %s' % ('Ms between tempo steps', percentiles([1000 * (b[0] - a[0]) for a, b in zip(steps[1:], steps[2:])])))
        self.mouse(*self.fader(.5))
        self.mouse(*self.fader(.5), kind=pygame.MOUSEBUTTONUP)
        cx, cy, r = self.view.face.jog
        self.mouse(cx + r * .9, cy, kind=pygame.MOUSEBUTTONDOWN)
        self.part('Playing, jog turning', lambda t: self.mouse(cx + r * .9 * math.cos(3 * t), cy + r * .9 * math.sin(3 * t)))
        self.mouse(cx + r * .9, cy, kind=pygame.MOUSEBUTTONUP)
        self.key('PLAY/PAUSE', .15, 4)
        lags = []
        for i in range(6):                      # the display after a still moment
            screen, seen = self.view.screen, len(self.view.screen.rfb.updates.stamps)
            text, t0 = len(self.text()), time.monotonic()
            last = screen.rfb.updates.last()
            pitch = self.pitch()
            self.mouse(*self.fader(.5), kind=pygame.MOUSEBUTTONDOWN)
            self.mouse(*self.fader(.3 if i % 2 else .7))
            while self.pitch() == pitch and time.monotonic() - t0 < 4:
                time.sleep(.002)
            changed = time.monotonic()
            while screen.rfb.updates.last() < changed and time.monotonic() - changed < 5:
                time.sleep(.002)
            lags.append(1000 * (time.monotonic() - changed))
            time.sleep(3)
        print('%-22s %s' % ('Paused: ms from new tempo to display', percentiles(lags)))
        for line in self.sound()[-1:]:
            print('Sound at the end       ' + line)

    def main(self):
        threading.Thread(target=self.run, daemon=True).start()
        try:
            self.app.run()
        finally:
            self.qemu.terminate()
            self.qemu.wait()
            shutil.rmtree(TMP, ignore_errors=True)


if __name__ == '__main__':
    bench = Bench()
    print('window %s points, %s pixels a point' % (bench.app.window.size, bench.app.ratio))
    bench.main()
