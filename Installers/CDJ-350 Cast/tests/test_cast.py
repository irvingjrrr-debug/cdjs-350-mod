"""python tests/test_cast.py  (with the cast venv's Python plus numpy)

Runs the real cast program against a pretend speaker. The deck is a small
script that writes a tone the way the emulator does."""
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'files')]
import cast
from fake_speaker import FakeSpeaker

DECK = r'''
import math, os, struct, sys, time
mode, seconds = sys.argv[1], float(sys.argv[2])
path = os.environ['AUDIODEV'].split('path=')[1]
f = open(path, 'wb')
f.write(b'RIFF' + bytes(40))
rate, n, start = 44100, 0, time.monotonic()
time.sleep(0)
while (now := time.monotonic() - start) < seconds:
    time.sleep(0.023)
    if mode == 'stall' and 3 < now < 5:
        continue
    want = int(now * rate)
    f.write(b''.join(struct.pack('<hh', *(2 * [int(12000 * math.sin(2 * math.pi * 441 * i / rate))])) for i in range(n, want)))
    f.flush()
    n = want
'''


def tone(sound):
    """Per 100 ms: is the 441 Hz tone there?"""
    x = np.frombuffer(bytes(sound[:len(sound) // 4 * 4]), '<i2').reshape(-1, 2)[:, 0].astype(float)
    return np.array([np.sqrt((x[i:i + 4410] ** 2).mean()) > 6000 for i in range(0, len(x) - 4410, 4410)]), x


class CastTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = t.name
        with open(os.path.join(t.name, 'deck.py'), 'w') as f:
            f.write(DECK)

    def run_cast(self, speaker, mode='steady', seconds=8, answers=''):
        deck = os.path.join(self.folder, 'deck.command')
        with open(deck, 'w') as f:
            f.write('exec "%s" "%s/deck.py" "$@"\n' % (sys.executable, self.folder))
        self.process = subprocess.Popen(
            [sys.executable, '-u', os.path.join(HERE, '..', 'files', 'cast.py'), '--speaker', '127.0.0.1:%d' % speaker.port,
             '--deck', deck, mode, str(seconds)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, start_new_session=True,
            env=dict(os.environ, TMPDIR=self.folder))
        if answers is not None:
            self.process.stdin.write(answers)
            self.process.stdin.close()
            self.process.stdin = None
        return self.process

    def finish(self, timeout=50):
        out = self.process.communicate(timeout=timeout)[0]
        self.assertNotIn('Traceback', out)
        self.assertEqual([d for d in os.listdir(self.folder) if d.startswith('cdj350-cast-')], [])
        return out

    def test_sound_arrives_whole(self):
        speaker = FakeSpeaker(self.folder)
        self.run_cast(speaker, seconds=14)
        out = self.finish()
        self.assertEqual(self.process.returncode, 0, out)
        self.assertEqual((speaker.kind, speaker.length, speaker.header), ('audio/wav', None, cast.wav_header()))
        on, x = tone(speaker.sound)
        first, last = np.flatnonzero(on)[[0, -1]]
        self.assertTrue(on[first:last].all(), 'gaps in the tone')
        self.assertGreater(last - first, 130)
        # A pure tone obeys x[n+1] + x[n-1] = 2 cos(w) x[n]; a lost or doubled frame breaks that.
        middle = x[(first + 2) * 4410:(last - 2) * 4410]
        error = np.abs(middle[2:] + middle[:-2] - 2 * np.cos(2 * np.pi * 441 / 44100) * middle[1:-1])
        self.assertLess(error.max(), 5, 'the wave has a jump')
        # Real time: as many seconds of sound as passed.
        (t0, b0), (t1, b1) = speaker.arrivals[0], speaker.arrivals[-1]
        self.assertAlmostEqual((b1 - b0) / 176400, t1 - t0, delta=0.15)
        self.assertIn('seconds behind the deck', out)
        self.assertAlmostEqual(float(out.split('is about ')[1].split()[0]), 2.1, delta=0.5)
        self.assertEqual(speaker.quits, 1)

    def test_stall_is_silence_not_an_end(self):
        speaker = FakeSpeaker(self.folder)
        self.run_cast(speaker, 'stall', 9)
        self.finish()
        (t0, b0), (t1, b1) = speaker.arrivals[0], speaker.arrivals[-1]
        self.assertAlmostEqual((b1 - b0) / 176400, t1 - t0, delta=0.15)
        self.assertEqual(speaker.loads, 1)
        on, _ = tone(speaker.sound)
        self.assertGreater(on[-25:].sum(), 15)

    def test_reloads_after_an_error_but_not_after_a_stop(self):
        for reason, loads in (('ERROR', 2), ('CANCELLED', 1)):
            speaker = FakeSpeaker(self.folder, prebuffer=0.5)
            self.run_cast(speaker, seconds=9)
            while speaker.state != 'PLAYING':
                time.sleep(0.1)
            time.sleep(3)
            speaker.finish(reason)
            out = self.finish()
            self.assertEqual(speaker.loads, loads, reason)
            self.assertEqual('silent now' in out, reason == 'CANCELLED')

    def test_other_app_takes_over(self):
        speaker = FakeSpeaker(self.folder, prebuffer=0.5)
        self.run_cast(speaker, seconds=8)
        while speaker.state != 'PLAYING':
            time.sleep(0.1)
        time.sleep(2)
        speaker.app = 'SPOTIFY'
        speaker.tell(media=False)
        out = self.finish()
        self.assertIn('silent now', out)
        self.assertEqual((speaker.app, speaker.quits), ('SPOTIFY', 0))

    def test_busy_speaker_is_left_alone(self):
        speaker = FakeSpeaker(self.folder, app='SPOTIFY')
        self.run_cast(speaker, answers='n\n')
        self.assertIn('Left as it was', self.finish())
        self.assertEqual((speaker.app, speaker.loads, speaker.quits), ('SPOTIFY', 0, 0))

    def test_refused(self):
        speaker = FakeSpeaker(self.folder, refuse=True)
        self.run_cast(speaker)
        self.assertIn('error 104', self.finish())
        self.assertEqual(self.process.returncode, 1)

    def test_ctrl_c(self):
        speaker = FakeSpeaker(self.folder, prebuffer=0.5)
        self.run_cast(speaker, seconds=40)
        while speaker.state != 'PLAYING':
            time.sleep(0.1)
        time.sleep(2)
        os.killpg(self.process.pid, signal.SIGINT)
        self.process.communicate(timeout=25)
        self.assertEqual(speaker.quits, 1)

    def test_only_the_secret_address_is_served(self):
        import http.client
        pipe = os.path.join(self.folder, 'p')
        stream = cast.Stream(pipe)
        server, url = cast.serve(stream, '127.0.0.1')
        c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        c.request('GET', '/cdj350.wav')
        self.assertEqual(c.getresponse().status, 404)
        stream.close()
        server.shutdown()

    def test_search_finds_a_speaker(self):
        """Announced on the network as a real one is."""
        import socket
        import uuid
        import zeroconf
        speaker = FakeSpeaker(self.folder)
        ident = uuid.uuid4()
        address = cast.own_address('192.0.2.1')
        zc = zeroconf.Zeroconf()
        zc.register_service(zeroconf.ServiceInfo(
            '_googlecast._tcp.local.', 'Fake-%s._googlecast._tcp.local.' % ident.hex, speaker.port,
            addresses=[socket.inet_aton(address)], server='fake-cast.local.',
            properties={'id': ident.hex, 'fn': 'Kitchen', 'md': 'Google Home'}))
        try:
            casts, browser = cast.find_speakers(6)
            self.assertIn('Kitchen', [c.name for c in casts])
            browser.stop_discovery()
        finally:
            zc.close()

    def test_deck_list(self):
        names = [n for n, _ in cast.decks()]
        self.assertEqual(names[-2:], ['Standard 0.15', 'Stock 1.14'])
        versions = [float(n.split(',')[0].split()[-1]) for n in names[:-2]]
        self.assertEqual(versions, sorted(versions, reverse=True))
        self.assertTrue(all(os.path.exists(c[0]) for _, c in cast.decks()))
        print(names)


if __name__ == '__main__':
    unittest.main()
