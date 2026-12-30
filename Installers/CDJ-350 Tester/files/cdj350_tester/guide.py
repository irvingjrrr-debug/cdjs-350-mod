"""First test of a real CDJ-350, step by step.

The program says what to do, prepares the sticks, asks what you see and hear,
and stops when something is wrong. A stage opens only when the one before it
passed. Progress is kept, so each stage can wait for another day.

  guide            go on where you left off; you judge the sound by ear
  guide record     the same, but the Mac records the deck and judges the sound
  guide status     what has passed
  guide simulate   the same steps on an emulated deck, with nobody at the buttons
  guide simulate one    the same with Test Stick as the only stick
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
import wave
from collections import namedtuple

import numpy as np

from . import cli, runner, signal, sticks

Build = namedtuple('Build', 'folder label sha checks guard')
B = {
    'stock': Build('stock-1.14', '1.14', 'f3ded5970b11037a50041144a8d36bdb7f54534d001da63bdded05b71679c565', 'stock', False),
    'candidate': Build('candidate-0.14', '0.14', '2f3c4a6a41c351616f1c1347c26e27373e70856af80991d284a65cb8a212dc8b', 'stock', False),
    'guard': Build('boot-guard-0.24', '0.24', '8ac2bc0b5bd3f442edab3920cc59db956c4bc711ecd1effd1f49133d307121e4', 'stock', True),
    'standard': Build('standard-guarded-0.27', '0.27', 'c8cdb279f269bb6b92ace5bd0e1c8177902d77def4c6821316cfc242d7337a3a', 'standard', True),
}
BUILDS = os.path.join(os.path.dirname(os.path.dirname(cli.HERE)), 'builds')
STAGES = (
    ('baseline', 'Check the deck on Pioneer\'s 1.14', 'Changes nothing on the deck.'),
    ('candidate', 'Install Candidate 0.14, then go back to 1.14', 'Small risk: 3 changed bytes, no boot guard.'),
    ('guard', 'Install Boot guard 0.24 and rehearse the recovery', 'Small risk: the guard has only worked in the emulator.'),
    ('standard', 'Install Standard guarded 0.27', 'Real new features, with the boot guard.'),
)
# Test Stick keeps the way back. The mods go on a second stick, or on Test Stick too.
BACK, SECOND = 'TEST STICK', 'SECOND STICK'
KEYS_ON = 'Hold USB (in the SOURCE SELECT row, not USB STOP) and RELOOP/EXIT together, and switch the deck on.'
RECOVER = ('Switch on for 3 seconds and off for 5 seconds, three times, also if the display stays dark. '
           'Plug in the %s with 1.14, hold USB and RELOOP/EXIT and switch on until DOWNLOAD shows.' % BACK)
# What to try while listening by ear: (name, question, builds).
MOD = ('standard',)
BY_EAR = (
    ('Plays cleanly', 'Let TEST 1 play for a minute. Is it steady, without gaps, clicks or jumps?', B),
    ('Tempo', 'Move TEMPO to both ends and back to 0.00%. Does the speed follow?', B),
    ('MASTER TEMPO', 'Switch MASTER TEMPO on and move TEMPO again. Does the pitch stay the same? Switch it off afterwards.', B),
    ('Cue and jog wheel', 'Try CUE, PLAY and the jog wheel. Do they react as they always do?', B),
    ('4-beat loop', 'Tap BEAT LOOP + for a 4-beat loop, let it run for a minute, then tap RELOOP/EXIT. Did it stay on the beat and play on afterwards?', B),
    ('Your own music', 'Play an MP3 from a FAT32 stick of your own, and a CD if you have one. Do they play as they always do?', B),
    ('FLAC', 'Load TEST 2, which is a FLAC file. Does it play?', MOD),
    ('Loop set by hand', 'In TEST 1, set a loop with LOOP IN and LOOP OUT. After its first round, does it stay on the beat?', MOD),
    ('Track info', 'With TEST 1 loaded, tap DISPLAY/UTILITY for the info view and turn the knob. Do BPM, key and rating show?', MOD),
    ('Sorting', 'Take the track out of play first: switch the deck off and on and load nothing. Then sort a playlist by BPM. Is the order right?', MOD),
)


def by_ear(build):
    return [(name, question) for name, question, builds in BY_EAR if build in builds]


class Stop(Exception):
    """Something is wrong: nothing more is done to the deck."""


def path_of(build):
    return os.path.join(BUILDS, B[build].folder, sticks.FIRMWARE)


class Recorder:
    """A deck whose sound is also kept as a WAV file."""

    def __init__(self, deck, path):
        self.deck, self.file = deck, wave.open(path, 'wb')
        self.file.setparams((1, 2, 44100, 0, 'NONE', 'not compressed'))

    def __getattr__(self, name):
        return getattr(self.deck, name)

    def audio(self):
        x = self.deck.audio()
        self.file.writeframes(np.rint(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        return x

    def done(self):
        self.file.close()


def dropouts(x, rate=44100, frame=0.004, shortest=0.008):
    """[(second, length)] where the sound was missing. The test track is never quiet."""
    n = int(rate * frame)
    level = np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n).astype(float) ** 2, axis=1))
    quiet = level < 0.2 * np.median(level)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet.astype(int), [0]])))
    return [(a * frame, (b - a) * frame) for a, b in edges.reshape(-1, 2) if (b - a) * frame >= shortest]


def play_through(deck, matcher, seconds=150, wait=90, say=print):
    """Listen to TEST 1 for `seconds` of it. (True/False, what was heard)"""
    rest, points, missing, clock, idle = np.zeros(0, 'f4'), [], [], 0.0, 0
    clipped, levels = 0, []
    need, limit = 5 * 44100, seconds + wait
    while clock + len(rest) / 44100 < limit:
        deck.wait(1)
        rest = np.concatenate([rest, deck.audio()])
        idle += 1
        if idle > limit + 30:
            break
        if len(rest) < need:
            continue
        found = signal.Trace(matcher, rest).points
        if found:
            first, last = found[0][0], found[-1][0] + signal.Trace.WINDOW
            part = rest[int((0 if points else first) * 44100):int(last * 44100)]
            offset = clock + (0 if points else first)
            missing += [(offset + t, n) for t, n in dropouts(part)]
            clipped += int(np.sum(np.abs(part) >= 0.999))
            levels.append(float(np.sqrt(np.mean(part.astype(float) ** 2))))
            points += [(clock + t, p, s) for t, p, s in found]
        clock += len(rest) / 44100
        rest = rest[:0]
        if points and points[-1][1] - points[0][1] >= seconds:
            break
        if points and clock - points[-1][0] > 6:
            break
    if not points:
        return False, 'the test track was not heard'
    if np.median(levels) < 0.003:
        return False, 'the sound is too quiet to judge, turn the input up'
    if clipped > 200:
        return False, 'the sound is too loud for the input, turn the input down'
    skips = [(b[0], b[1] - a[1] - (b[0] - a[0]) * a[2]) for a, b in zip(points, points[1:])]
    skips = [(t, m) for t, m in skips if abs(m) > 0.02]
    played = points[-1][1] - points[0][1]
    text = '%d s heard, %d dropouts, %d skips' % (played, len(missing), len(skips))
    if missing or skips:
        at = sorted([t for t, _ in missing] + [t for t, _ in skips])[0]
        text += ', the first %d s into the recording' % at
    return bool(played >= seconds - 1 and not missing and not skips), text


# --- the person at the deck ---------------------------------------------------

class Person:
    simulated = False
    mods = SECOND              # the stick that carries the mods and the test tracks

    def __init__(self):
        self.device = self.deck = None
        self.voice = False

    def say(self, text):
        print('\n>> ' + text, flush=True)
        if self.voice:
            subprocess.run(['say', text], stderr=subprocess.DEVNULL)

    def do(self, action, text):
        self.say(text)
        input('   Press Return when that is done. ')

    def see(self, what, question):
        self.say(question)
        while True:
            answer = input('   y or n: ').strip().lower()
            if answer in ('y', 'yes', 'n', 'no'):
                return answer[0] == 'y'

    def version(self):
        self.say('Hold DISPLAY/UTILITY for a second and turn the knob to Ver, also called VERSION No. Which version does it show?')
        while True:
            answer = input('   Version, such as 1.14: ').strip().lstrip('vV').replace(',', '.')[:4]
            if len(answer) == 4 and answer[1] == '.' and answer.replace('.', '').isdigit():
                return answer

    def count(self, action, seconds, text):
        self.say(text)
        input('   Press Return at the same moment. ')
        for left in range(seconds, 0, -1):
            print('   %d ' % left, end='\r', flush=True)
            time.sleep(1)
        print('      ')

    def settle(self):
        """The boot guard counts a start as failed until the deck has run for 10 seconds."""
        print('   Leave the deck on. Waiting 15 seconds, so that this counts as a good start.')
        time.sleep(15)

    def listen(self):
        from . import realdeck
        if self.device is None:
            found = realdeck.inputs()
            if not found:
                raise Stop('This Mac has no sound input. Connect an audio interface.')
            self.say('Connect the deck\'s audio output to a line input of the Mac.')
            self.device = found[cli.choose('Which input is it?', [n for _, n in found])][0]
        self.deck = realdeck.RealDeck(self.device)
        return self.deck

    def quiet(self):
        if self.deck:
            self.deck.close()
        self.deck = None

    def skip(self):
        return cli.pressed_return()

    def again(self, check, text):
        self.say('That check failed: %s, %s.' % (check.name, text))
        return self.see('again', 'Shall we try it once more?')

    def stick(self, role, build):
        """Write a stick and check it, after a typed yes."""
        b = B[build]
        while True:
            self.say('Plug the %s into the Mac. It must be FAT32, and empty or made by this program.' % role)
            input('   Press Return when it is in. ')
            good, bad = sticks.usable(role)
            for name, reason in bad:
                print('   %s: can\'t be used, %s.' % (name, reason))
            if good:
                break
            print('   No usable stick found. I never erase sticks; Disk Utility can format one as MS-DOS (FAT32).')
        volume, d = good[cli.choose('Which stick?', [os.path.basename(v) for v, _ in good])] if len(good) > 1 else good[0]
        print('\n   Stick:    %s (%.1f GB, %s)\n   Firmware: %s' % (
            os.path.basename(volume), (d.get('TotalSize') or 0) / 1e9, d['DeviceIdentifier'], b.folder))
        ready = sticks.ready(volume, role, b.sha)
        if ready:
            print('   It holds that version already, so nothing is written.')
        elif input('   Type yes to write it: ').strip().lower() != 'yes':
            raise Stop('Nothing was written.')
        if sticks.identity(sticks.info(volume)) != sticks.identity(d):
            raise Stop('The stick changed while the question was open. Nothing was written.')
        try:
            if not ready:
                sticks.write(volume, role, path_of(build), b.sha, music())
            ejected = sticks.reread_and_eject(d, b.sha)
        except (RuntimeError, OSError) as error:
            raise Stop('The stick is not safe to use: %s.' % error)
        self.say('The stick is checked and holds %s. ' % b.label + ('You can unplug it.' if ejected else 'Eject it in Finder, then unplug it.'))


def music():
    """The test tracks as a rekordbox export, made once."""
    from . import library
    folder = os.path.join(cli.OWN, 'guide-music')
    if not os.path.isdir(folder):
        scratch = os.path.join(cli.OWN, 'scratch-guide')
        shutil.rmtree(scratch, ignore_errors=True)
        made = os.path.join(scratch, 'export')
        library.export(scratch, made, cli.BAKEN, *cli.test_files(scratch))
        shutil.move(made, folder)
        shutil.rmtree(scratch)
    return folder


# --- the same steps on an emulated deck -----------------------------------------

class Simulation(Person):
    """Does on an emulated deck what the text asks, and reads its display."""
    simulated = True

    def __init__(self, work, wrong=None):
        super().__init__()
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        self.work, self.wrong, self.images, self.display = work, wrong or {}, {}, []
        self.flash = os.path.join(work, 'flash.bin')
        shutil.copyfile(cli.flash_image('stock'), self.flash)

    def _on(self, stick=None, install=False):
        from . import emulator
        self._off()
        self.deck = emulator.Emulator(cli.QEMU, cli.SOURCE, self.flash, self.images.get(stick), install=install, save=True)
        return self.deck

    def _off(self):
        if self.deck:
            self.display = list(self.deck.text)
            self.deck.close(keep=True)
            shutil.copyfile(os.path.join(self.deck.dir, 'flash.bin'), self.flash)
            shutil.rmtree(self.deck.dir, ignore_errors=True)
            self.deck = None

    def _shows(self, words, seconds=400):
        """By this computer's clock: Pioneer's recovery program doesn't run the deck's own."""
        until = time.monotonic() + seconds
        while not any(w in t for w in words for t in self.deck.text):
            if time.monotonic() > until or self.deck.process.poll() is not None:
                raise RuntimeError('the display never showed ' + ' or '.join(words))
            time.sleep(0.2)
        time.sleep(2)

    def _boots(self):
        self._shows(('NO DISC', 'E-7024'))
        return any('NO DISC' in t for t in self.deck.text)

    def do(self, action, text):
        self.say(text)
        if action in ('install', 'recover'):
            self._on(self.mods if action == 'install' else BACK, install=True)
            self._shows(('COMPLETE',))
        elif action == 'off':
            self._off()
        elif action == 'start':
            self._on(self.mods)
            self._boots()
        elif action == 'play':
            if not self.deck.playing():
                self.deck.start()
                self.deck.load_first()
        elif action == 'replay':
            self._on(self.mods)
            self.deck.start()
            self.deck.load_first()

    def see(self, what, question):
        self.say(question)
        text = self.deck.text if self.deck else self.display
        answer = {'complete': any('COMPLETE' in t for t in text), 'normal': any('NO DISC' in t for t in text),
                  'E-7024': any('E-7024' in t for t in text)}.get(what, True)
        answer = self.wrong.get(what, answer)
        print('   (emulated deck: %s)' % ('yes' if answer else 'no'))
        return answer

    def settle(self):
        self.deck.wait(15)

    def version(self):
        self._off()
        with open(self.flash, 'rb') as f:
            f.seek(0x60010)
            answer = self.wrong.get('version') or f.read(4).decode()
        print('   (emulated deck: %s)' % answer)
        self._on(self.mods)
        self._boots()
        self.settle()
        return answer

    def count(self, action, seconds, text):
        self.say(text)
        if action == 'on':
            self._on()
            self.deck.wait(seconds)
        else:
            self._off()

    def listen(self):
        return self.wrong['sound'](self.deck) if 'sound' in self.wrong else self.deck

    def quiet(self):
        pass

    def skip(self):
        return False

    def again(self, check, text):
        return False

    def stick(self, role, build):
        from . import fat32
        folder = os.path.join(self.work, role)
        os.makedirs(folder, exist_ok=True)
        sticks.write(folder, role, path_of(build), B[build].sha, music())
        self.images[role] = os.path.join(self.work, role + '.img')
        fat32.build(folder, self.images[role])
        self.say('Stick %s now holds %s.' % (role, B[build].folder))


# --- the stages -------------------------------------------------------------------

class Guide:
    def __init__(self, hands, folder, seconds=150, record=False):
        self.h, self.folder, self.seconds, self.record = hands, folder, seconds, record
        self.file = os.path.join(folder, 'progress.json')
        self.state = {'passed': [], 'deck': None, 'blocked': None}
        if os.path.exists(self.file):
            with open(self.file, encoding='utf-8') as f:
                self.state.update(json.load(f))
        self.matcher, self.results, self.number = None, [], 0
        self.sticks(self.state.get('sticks', 2))

    def sticks(self, number):
        """With one stick, the Mac puts the next version on it before every step."""
        self.state['sticks'] = number
        self.one = number == 1
        self.h.mods = BACK if self.one else SECOND

    def save(self):
        os.makedirs(self.folder, exist_ok=True)
        with open(self.file + '.part', 'w', encoding='utf-8') as f:
            json.dump(self.state, f, indent=1)
        os.replace(self.file + '.part', self.file)

    def note(self, name, ok, text=''):
        self.results.append((name, ok, text))
        print('   %s  %s  %s' % (runner.MARK[ok], name, text), flush=True)

    def must(self, name, ok, wrong):
        self.note(name, ok)
        if not ok:
            raise Stop(wrong)

    def way_back(self, build):
        first = 'First put 1.14 on the %s with Update CDJ-350.command, option 2. ' % BACK if self.one else ''
        return first + self.way_back_steps(build)

    def way_back_steps(self, build):
        if B[build].guard:
            return 'If the deck still starts, install 1.14 from the %s. If it doesn\'t: %s' % (BACK, RECOVER)
        return ('If the deck still starts, install 1.14 from the %s: %s If it doesn\'t start, '
                'don\'t try anything else; note what the display shows and ask Claude.' % (BACK, KEYS_ON))

    def install(self, build, recover=False):
        b, stick = B[build], BACK if recover or build == 'stock' else self.h.mods
        if not recover:
            self.h.stick(stick, build)
        self.state['deck'] = b.folder + ' (installing)'
        self.save()
        self.h.do('off', 'Take out any disc, switch the deck off, and unplug its USB stick and computer cable.')
        self.h.do('recover' if build == 'stock' else 'install', KEYS_ON + ' Let go when the update message shows, and plug in the %s. '
                  'Don\'t switch off and don\'t unplug anything until it says COMPLETE, about 70 seconds.' % stick)
        self.must('Update to %s ends with COMPLETE' % b.label, self.h.see('complete', 'Does the display say COMPLETE?'),
                  'The update did not finish. Leave the stick in, switch off and repeat it with the same two buttons. ' + self.way_back(build))
        self.h.do('off', 'Hold the power switch for over 5 seconds until the deck is off. Unplug the stick.')
        self.starts(build)
        self.state['deck'] = b.folder
        self.save()

    def starts(self, build, times=1):
        for i in range(times):
            if i:
                self.h.do('off', 'Switch the deck off and wait 5 seconds.')
            self.h.do('start', 'Plug in the %s and switch the deck on normally. Leave it on.' % self.h.mods)
            self.must('Starts normally', self.h.see('normal', 'Does the deck start normally?'),
                      'The deck does not start normally. ' + self.way_back(build))
            self.h.settle()

    def check_version(self, build):
        want, shown = B[build].label, self.h.version()
        wrong = 'The deck shows %s, but %s was expected. ' % (shown, want)
        if shown == '1.14':        # COMPLETE looks the same when the deck skipped the file
            wrong += 'The new version was probably not written. Start this stage again; if it shows 1.14 once more, ask Claude. '
        self.must('Version', shown == want, wrong + self.way_back(build))

    def sound(self, build):
        """Does the deck still play as it should? The person listens, unless the Mac records."""
        if self.record:
            return self.recorded(build)
        self.h.do('play', 'Set TEMPO to 0.00%%, switch MASTER TEMPO off, load TEST 1 from the %s and play it.' % self.h.mods)
        for name, question in by_ear(build):
            ok = self.h.see(name, question)
            if not ok and self.h.see('again', 'Shall we try that once more?'):
                ok = self.h.see(name, question)
            self.must(name, ok, 'This did not work: %s. %s' % (name, 'The deck does this on Pioneer\'s own firmware, so write it down '
                      'and ask Claude before anything is installed.' if build == 'stock' and 'baseline' not in self.state['passed']
                      else self.way_back(build)))

    def recorded(self, build):
        """The tester's checks, then the track in one go. Everything is recorded."""
        self.matcher = self.matcher or signal.Matcher()
        self.number += 1
        stamp = '%s %02d %s' % (self.day, self.number, B[build].label)
        print('\n   Press Return during a check to skip it.')
        self.h.do('play', 'Set TEMPO to 0.00%%, switch MASTER TEMPO off, load TEST 1 from the %s and play it.' % self.h.mods)
        deck = Recorder(self.h.listen(), os.path.join(self.folder, stamp + ' checks.wav'))
        try:
            got = runner.run(deck, B[build].checks, self.matcher, skip=self.h.skip, again=self.h.again)
        finally:
            deck.done()
            self.h.quiet()
        self.results += got
        self.h.do('replay', 'Set TEMPO to 0.00%. Load TEST 1 again, play it from the start and don\'t touch anything.')
        deck = Recorder(self.h.listen(), os.path.join(self.folder, stamp + ' play-through.wav'))
        try:
            ok, text = play_through(deck, self.matcher, self.seconds)
        finally:
            deck.done()
            self.h.quiet()
        self.note('Plays without a gap', ok, text)
        bad = [n for n, good, _ in got if not good] + ([] if ok else ['Plays without a gap'])
        if bad:
            raise Stop('These sound checks did not pass: %s. %s' % (', '.join(bad), '' if build == 'stock' else self.way_back(build)))

    def short_starts(self):
        for i in range(3):
            self.h.count('on', 3, 'Short start %d of 3: switch the deck ON.' % (i + 1))
            self.h.count('off', 5, 'Switch it OFF now.')

    def baseline(self):
        self.h.stick(self.h.mods, 'stock')
        self.h.do('start', 'Plug the %s into the deck and switch it on normally.' % self.h.mods)
        shown = self.h.version()
        self.must('Runs Pioneer\'s 1.14', shown == '1.14', 'The deck shows %s. These tests start from Pioneer\'s 1.14, so '
                  'install that first with the updater.' % shown)
        self.state['deck'] = B['stock'].folder
        self.sound('stock')

    def candidate(self):
        self.install('candidate')
        self.check_version('candidate')
        self.starts('candidate', 3)
        self.sound('candidate')
        self.h.say('That works. Now the way back to 1.14.')
        self.install('stock')
        self.check_version('stock')
        self.sound('stock')

    def guard(self):
        self.install('guard')
        self.check_version('guard')
        self.h.do('off', 'Switch the deck off. Unplug the stick. Now we rehearse a deck that doesn\'t start.')
        self.short_starts()
        self.h.do('start', 'Switch the deck on and leave it on.')
        if not self.h.see('E-7024', 'Does the display show E-7024?'):
            self.note('Three short starts open the recovery program', False)
            self.state['blocked'] = 'The boot guard did not work on this deck, so no further mod may be installed.'
            raise Stop('The boot guard does not work on this deck. ' + self.way_back('candidate'))
        self.note('Three short starts open the recovery program', True)
        self.h.do('off', 'Switch the deck off and wait 5 seconds.')
        self.starts('guard')
        self.h.do('off', 'Switch the deck off and unplug the stick. Now once more, with the real way back.')
        if self.one:
            self.h.stick(BACK, 'stock')
        self.short_starts()
        self.install('stock', recover=True)
        self.check_version('stock')
        self.sound('stock')

    def standard(self):
        self.install('standard')
        self.check_version('standard')
        self.starts('standard', 3)
        self.sound('standard')
        if self.one:
            self.h.say('Last, 1.14 goes back on the %s, so that your way back is ready.' % BACK)
            self.h.stick(BACK, 'stock')

    def consent(self, stage):
        ask = self.h.see
        if stage != 'baseline':
            self.must('A deck you can do without', ask('spare', 'This stage changes the deck\'s firmware. In the worst case a repair shop '
                      'has to fix it. Can you do without this deck for some weeks?'), 'Then don\'t install anything on it. The check on 1.14 is all this deck needs.')
            self.must('Safe power', ask('power', 'Is the deck on power that nobody will switch off?'), 'Sort out the power first.')
            leftover = self.state['deck'] not in (None, B['stock'].folder)
            if self.one:
                self.must('Mac beside the deck', ask('mac', 'With one stick, the Mac puts 1.14 back on it whenever you need it. Is the Mac '
                          'beside the deck, and on power?'), 'Bring the Mac first, or use a second stick.')
            else:
                self.h.say('First the way back: the %s with Pioneer\'s 1.14. Keep it beside the deck.' % BACK)
            if leftover or not self.one:
                self.h.stick(BACK, 'stock')
            if leftover:
                # A deck skips a file with the version it already has, so start from 1.14 again.
                self.h.say('The deck still has %s from last time. It goes back to 1.14 first.' % self.state['deck'])
                self.install('stock', recover=True)

    def run(self, only=None):
        """The next stage. True when it passed."""
        if self.state['blocked']:
            print('Blocked: ' + self.state['blocked'])
            return False
        if (self.state['deck'] or '').endswith('(installing)'):
            print('Last time an update was not confirmed as finished: %s.\n%s' % (self.state['deck'], self.way_back(
                next(k for k, b in B.items() if self.state['deck'].startswith(b.folder)))))
            if not self.h.see('settled', 'Does the deck start normally now, with 1.14?'):
                return False
            self.state['deck'] = B['stock'].folder
        left = [s for s in STAGES if s[0] not in self.state['passed']]
        if not left:
            print('All stages have passed.')
            return True
        key, title, risk = left[0]
        self.results, self.number = [], 0
        self.day = datetime.datetime.now().strftime('%Y-%m-%d %H%M%S')
        os.makedirs(self.folder, exist_ok=True)
        print('\n=== %s ===\n%s' % (title, risk))
        why = None
        try:
            self.consent(key)
            getattr(self, key)()
            self.state['passed'].append(key)
        except Stop as stop:
            why = str(stop)
        except RuntimeError as error:
            why = str(error)
        except (KeyboardInterrupt, EOFError):
            why = 'You stopped the test.'
        finally:
            self.h.quiet()
            self.save()
            report = runner.report(self.folder, title, self.results, 'Result: %s\n\nFirmware on the deck now: %s' % (
                'passed' if not why else 'STOPPED. ' + why, self.state['deck']))
        if why:
            self.h.say('STOP. ' + why)
        else:
            self.h.say('Passed: %s.' % title)
            print('   Firmware on the deck now: %s' % self.state['deck'])
        print('   Report and recordings: ' + self.folder + '\n   ' + os.path.basename(report))
        return not why


def status(guide):
    for key, title, risk in STAGES:
        print('  %-7s %s' % ('passed' if key in guide.state['passed'] else 'open', title))
    print('  Firmware on the deck: %s' % (guide.state['deck'] or 'not checked yet'))
    if guide.state['blocked']:
        print('  Blocked: ' + guide.state['blocked'])


def command(arguments):
    simulate = arguments[:1] == ['simulate']
    if simulate:
        one = 'one' in arguments
        work = os.path.join(cli.OWN, 'guide-simulation')
        hands = Simulation(work)
        guide = Guide(hands, os.path.join(work, 'results'), 40, record='record' in arguments)
        guide.sticks(1 if one else 2)
        if not guide.record:
            guide.sound = lambda build: guide.note('Sound', None, 'left to you; add "record" to have it judged')
        try:
            ok = all(guide.run() for _ in STAGES)
        finally:
            hands._off()
        status(guide)
        return 0 if ok else 1
    record = arguments[:1] == ['record']
    guide = Guide(Person(), os.path.join(cli.RESULTS, 'real deck'), record=record)
    print('\nFIRST TEST OF A REAL CDJ-350\n')
    status(guide)
    if arguments[:1] == ['status']:
        return 0
    print('\nYou need: Test Stick, the Mac beside the deck, and headphones or speakers on the deck.%s\n'
          'I say each step, ask what you see and hear, and stop if something is wrong. You can stop with Ctrl-C,\n'
          'but never during an update.' % (' Also a cable from\nthe deck\'s audio output to a line input of the Mac.' if record else ''))
    guide.sticks(2 if cli.yes('Do you also have a second, empty FAT32 stick? It saves swapping. Without it, Test Stick does everything.') else 1)
    guide.h.voice = sys.platform == 'darwin' and cli.yes('Read the steps aloud?')
    while guide.run():
        if len(guide.state['passed']) == len(STAGES):
            return 0
        if not cli.yes('\nGo on with the next stage now? You can also stop here and go on another day.'):
            return 0
    return 1
