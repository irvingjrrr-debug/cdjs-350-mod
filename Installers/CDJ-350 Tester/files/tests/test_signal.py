import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from cdj350_tester import flac, signal as s

M = s.Matcher()
X = s.make()


def play(parts, speed=1.0, hum=0.0):
    """parts: [(start s, length s)] of the track, played one after another."""
    out = []
    for start, length in parts:
        n = int(length * 44100 / speed)
        out.append(np.interp((start * 44100 + np.arange(n) * speed), np.arange(len(X)), X))
    y = np.concatenate(out)
    rng = np.random.default_rng(1)
    return -0.3 * y + hum * np.sin(np.arange(len(y)) * 2 * np.pi * 50 / 44100) + rng.normal(0, 0.003, len(y))


@pytest.mark.parametrize('speed', [0.5, 0.84, 0.94, 1.0, 1.06, 1.16, 1.5, 2.0])
def test_speed_and_position(speed):
    t = s.Trace(M, play([(40, 4 * speed)], speed, hum=0.1))
    assert t.speed() == pytest.approx(speed, abs=0.001)
    assert t.points[0][1] == pytest.approx(40, abs=0.002)
    assert not t.jumps()


@pytest.mark.parametrize('beats', [1, -1, 4, -4, 16, -16])
def test_jump(beats):
    t = s.Trace(M, play([(60, 2), (62 + beats * s.BEAT, 2)]))
    assert [j[1] for j in t.jumps()] == pytest.approx([beats], abs=0.01)


@pytest.mark.parametrize('beats', s.SIZES[:9])
def test_loop_length(beats):
    n = max(3, int(2 / (beats * s.BEAT)) + 2)
    t = s.Trace(M, play([(60, 1)] + [(61, beats * s.BEAT)] * n))
    assert t.loop() == beats


@pytest.mark.parametrize('beats', [1 / 16, 1 / 8, 1 / 4, 1 / 2])
def test_loop_with_uneven_rounds(beats):
    """The deck wraps on blocks of 84 samples."""
    rounds = [(61, beats * s.BEAT + (i % 3 - 1) * 84 / 44100) for i in range(60)]
    assert s.Trace(M, play([(60, 1)] + rounds)).loop() == beats


def test_plain_playing_is_no_loop():
    assert s.Trace(M, play([(60, 16)])).loop() is None


def test_silence_and_hum():
    t = s.Trace(M, 0.1 * np.sin(np.arange(88200) * 2 * np.pi * 50 / 44100))
    assert t.speed() is None and not t.points


@pytest.mark.parametrize('late', [0, 0.02, -0.1])
def test_loop_start_is_found(late):
    start = s.FIRST_BEAT + 128 * s.BEAT + late
    t = s.Trace(M, play([(start - 1, 1)] + [(start, 4 * s.BEAT)] * 3))
    found = t.loop_starts()
    assert len(found) == 2
    assert [s.off_beat(p) for p in found] == pytest.approx([late] * 2, abs=0.004)


def test_feeding_in_pieces_gives_the_same_trace():
    x = play([(60, 2), (70, 2)])
    t = s.Trace(M)
    for i in range(0, len(x), 7000):
        t.feed(x[i:i + 7000])
    assert t.points == s.Trace(M, x).points
    assert [round(j[1]) for j in t.since(1).jumps()] == [round(8 / s.BEAT)]


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='needs ffmpeg')
def test_flac_is_lossless(tmp_path):
    path = str(tmp_path / 'x.flac')
    pcm = s.pcm16(30)
    flac.write(path, pcm)
    out = subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-err_detect', 'crccheck+explode', '-i', path,
                          '-f', 's16le', '-'], capture_output=True, check=True)
    assert not out.stderr
    got = np.frombuffer(out.stdout, '<i2').reshape(-1, 2)
    whole = len(pcm) // flac.BLOCK * flac.BLOCK
    assert len(got) == whole and (got == pcm[:whole, None]).all()
