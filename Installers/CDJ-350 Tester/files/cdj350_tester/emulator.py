"""An emulated CDJ-350 that presses its own buttons."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

# button: (word, bit) on the deck's panel link
KEYS = {'play': (1, 0x200), 'reloop': (1, 0x2000), 'div-': (1, 0x4000), 'div+': (1, 0x8000),
        'bpm_lock': (1, 1), 'next': (2, 0x400), 'search-': (2, 0x800), 'search+': (2, 0x1000),
        'tempo': (2, 8), 'usb': (3, 1), 'pc': (3, 4), 'push': (0, 0x100)}
MILLISECONDS, PITCH, RANGE = 0x0CD2DCC0, 0x0CD4853E, 0x0CD48BC5
FRAMES = 0x0C7E4D30                          # position in the track, 75 a second
STATE, SOURCE = 0x0CD48D11, 0x0CD48D06
PLAYING = 3
RANGES = {6: 1, 10: 2, 16: 3, 100: 4}


class Emulator:
    name = 'emulator'
    count = 0

    def __init__(self, qemu, source, flash, stick=None, cable=None, log=None, install=False, save=False):
        """stick: an image for the top port. cable: UDP port of the rear one.
        install: power on holding USB + RELOOP, and keep what is written to flash.
        save: a normal start that keeps it too."""
        sys.path.insert(0, os.path.join(source, 'scripts', 'run'))
        import cdj_panelsock
        self.panel = cdj_panelsock
        Emulator.count += 1
        self.dir = tempfile.mkdtemp(prefix='cdj350-test-')
        self.sock = 'cdj350-test-%d-%d' % (os.getpid(), Emulator.count)
        self.text, self.jump_size, self.read_to = [], None, 44
        shutil.copyfile(flash, os.path.join(self.dir, 'flash.bin'))
        env = dict(os.environ, CDJ_PANEL_KEYSOCK=self.sock, CDJ_DSP_AUDIO='1', CDJ_DSP_AUDIO_ASRC='0')
        if install:
            env['CDJ850_PANEL_SCRIPT'] = '0:+usb,0:+reloop,14000:-usb,14000:-reloop'
        if cable:
            env['CDJ_USBF_HOST'] = str(cable)
        self.wav = os.path.join(self.dir, 'out.wav')
        command = [qemu, '-M', 'cdj350', '-display', 'none', '-monitor', 'none', '-serial', 'none',
                   '-icount', 'shift=2,align=off,sleep=off', '-audio', 'wav,path=' + self.wav,
                   '-drive', 'if=pflash,format=raw,snapshot=%s,file=%s/flash.bin' % ('off' if install or save else 'on', self.dir)]
        if stick:                                # snapshot: the image itself never changes
            command += ['-drive', 'if=none,id=stick,format=raw,snapshot=on,file=' + stick,
                        '-device', 'usb-storage,drive=stick,port=1']
        ours, theirs = socket.socketpair()
        command += ['-chardev', 'socket,id=qmp,fd=%d' % theirs.fileno(), '-mon', 'chardev=qmp,mode=control']
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                        env=env, pass_fds=(theirs.fileno(),))
        theirs.close()
        ours.settimeout(60)
        self._ours, self.qmp = ours, ours.makefile('rwb', buffering=0)
        self.log = open(log or os.path.join(self.dir, 'log.txt'), 'w')
        threading.Thread(target=self._read_log, daemon=True).start()
        self.qmp.readline()
        self._ask('qmp_capabilities')

    def _read_log(self):
        for raw in self.process.stderr:
            line = raw.decode(errors='replace')
            self.log.write(line)
            self.log.flush()
            if 'cdj350-panel: text' in line:
                self.text.append(line.split('text ', 1)[1].strip())

    def _ask(self, command, **arguments):
        self.qmp.write(json.dumps({'execute': command, 'arguments': arguments}).encode() + b'\n')
        while True:
            answer = json.loads(self.qmp.readline())
            if 'error' in answer:
                raise RuntimeError(answer['error'])
            if 'return' in answer:
                return answer['return']

    def _peek(self, address, unit='w'):
        out = self._ask('human-monitor-command', **{'command-line': 'xp /1%sx %#x' % (unit, address)})
        return int(out.split(':')[-1], 16)

    def wait(self, seconds):
        start, limit = self._peek(MILLISECONDS), time.monotonic() + 60 + 20 * seconds
        while self._peek(MILLISECONDS) - start < seconds * 1000:
            if time.monotonic() > limit or self.process.poll() is not None:
                raise RuntimeError('the emulated deck stopped')
            time.sleep(0.02)

    def _until(self, ready, seconds, what):
        for _ in range(int(seconds * 10)):
            if ready():
                return
            self.wait(0.1)
        raise RuntimeError('%s; the display shows %s' % (what, self.text[-1:] or 'nothing'))

    def _send(self, message):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(message.encode(), (self.panel.HOST, self.panel.port_for(self.sock)))

    def _button(self, name, how, ms=0):
        word, bit = KEYS[name]
        low = 14 if word == 0 else 0x10 + 2 * word
        self._send('0x%02x:%d:%d:%s' % (low - 1 if bit >> 8 else low, bit >> 8 or bit, ms, how))

    def key(self, name, seconds=0.15, after=0.6):
        self._button(name, 'or', int(seconds * 1000))
        self.wait(seconds + after)

    def turn(self, clicks):
        self._send('3:%d:0:rot' % clicks)
        self.wait(1)

    def install(self):
        """Let the deck's own updater finish; returns the flash it leaves."""
        self._until(lambda: any('COMPLETE' in t or 'ERROR' in t or 'E-' in t for t in self.text), 240, 'the update did not finish')
        self.wait(3)
        end = [t.split(']')[0].strip('[ ') for t in self.text][-1:]
        self.close(keep=True)
        with open(os.path.join(self.dir, 'flash.bin'), 'rb') as f:
            flash = f.read()
        shutil.rmtree(self.dir, ignore_errors=True)
        return flash, end[0]

    def start(self):
        """Boot, open the drive and play the first track."""
        self._until(lambda: any('NO DISC' in t for t in self.text), 30, 'the deck did not start')
        self.key('usb', 1.5, 2.5)

    def cable_drive(self):
        """USB+PC, then the first drive in the list."""
        self._button('usb', 'hold')
        self.wait(0.1)
        self.key('pc', 0.4, 0.1)
        self._button('usb', 'rel')
        self.wait(3)
        self.key('push', 0.2, 5)

    def load_first(self):
        self.check_open()
        self.turn(2)
        self.key('push', 0.2, 2)
        self.key('push', 0.2, 2)
        shown = len(self.text)
        self._until(lambda: self.playing() or any('E-8' in t for t in self.text[shown:]), 30,
                    'the track did not play')
        if not self.playing():
            raise RuntimeError('the display shows %s' % self.text[-1:])

    def check_open(self):
        if not any('ARTIST' in t for t in self.text[-3:]):
            raise RuntimeError('the drive did not open; the display shows %s' % self.text[-1:])

    def next_track(self):
        """Skip to the next track; returns (its title, its speed)."""
        shown = len(self.text)
        self.key('next', 0.15, 1.5)
        def error():
            return any('E-8' in t for t in self.text[shown:])
        try:
            self._until(lambda: self.playing() or error(), 6, '')
        except RuntimeError:                  # after an error the deck waits for PLAY
            self.key('play')
            self._until(lambda: self.playing() or error(), 10, 'the track did not play')
        self.wait(1)
        speed = 0 if error() else self.track_speed(4)
        if error():
            code = next(t for t in self.text[shown:] if 'E-8' in t).split(']')[0].strip('[ ')
            title = self.text[shown].split(']')[0].strip('[ ')
            raise RuntimeError('%s: the display shows %s' % (title, code))
        return self.text[-1].split(']')[0].strip('[ '), speed

    def playing(self):
        return self._peek(STATE + self._peek(SOURCE, 'b'), 'b') == PLAYING

    def track_speed(self, seconds=5):
        frame, ms = self._peek(FRAMES), self._peek(MILLISECONDS)
        self.wait(seconds)
        return (self._peek(FRAMES) - frame) / 75 / ((self._peek(MILLISECONDS) - ms) / 1000)

    def press(self, action):
        if action is None:
            return
        if action[0] == 'key':
            self.key(action[1])
        elif action[0] == 'next':
            self.key('next', 0.15, 2)
        elif action[0] == 'fader':
            self._fader(*action[1:])
        elif action[0] == 'jump':
            self._button('bpm_lock', 'hold')
            self.wait(0.25)
            self._jump_size(action[1])
            self.key(action[2], 0.12, 0.8)
            self._button('bpm_lock', 'rel')

    def _jump_size(self, beats):
        """Down to 1, then up, since the size is saved and only shown briefly."""
        sizes = [1, 2, 4, 8, 16, 32]
        if self.jump_size is None:
            for _ in sizes:
                self.key('div-', 0.12, 0.3)
            self.jump_size = 1
        while self.jump_size != beats:
            up = self.jump_size < beats
            self.key('div+' if up else 'div-', 0.12, 0.3)
            self.jump_size = sizes[sizes.index(self.jump_size) + (1 if up else -1)]

    def _fader(self, tempo_range, percent):
        for _ in RANGES:
            if self._peek(RANGE, 'b') == RANGES[tempo_range]:
                break
            self.key('tempo', 0.15, 0.5)
        else:
            raise RuntimeError('there is no tempo range %d' % tempo_range)
        low, high = 0x0100, 0xFF00               # the ends wrap around when noise is added
        want = percent * 100
        def at(level):
            self._send('5:%d:0:lvl' % (level >> 8))
            self._send('6:%d:0:lvl' % (level & 255))
            self.wait(0.9)                       # the deck smooths the fader
            pitch = self._peek(PITCH, 'h')
            return pitch - 65536 if pitch > 32767 else pitch
        rising = at(high) > at(low)
        for _ in range(14):
            middle = (low + high) // 2
            pitch = at(middle)
            if abs(pitch - want) <= 5:
                return
            if (pitch < want) == rising:
                low = middle
            else:
                high = middle

    def audio(self):
        """The sound since the last call, one channel."""
        with open(self.wav, 'rb') as f:
            f.seek(self.read_to)
            raw = f.read()
        raw = raw[:len(raw) // 4 * 4]
        self.read_to += len(raw)
        return np.frombuffer(raw, '<i2')[::2].astype('f4') / 32768

    def close(self, keep=False):
        try:
            self.qmp.write(b'{"execute":"quit"}\n')
            self.process.wait(10)
        except Exception:
            self.process.kill()
        self.log.close()
        if not keep:
            shutil.rmtree(self.dir, ignore_errors=True)
