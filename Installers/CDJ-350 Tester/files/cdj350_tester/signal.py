"""The test track, and finding out from a recording what the deck did to it.

The track is quiet noise that never repeats, plus one steady tone. The tone's
pitch gives the playing speed. Matching a slice of the noise against the whole
track gives the exact position in it. No clock or file position from the deck
is needed, so the same code judges a real deck and the emulator.
"""
import wave

import numpy as np

BPM = 128.0
BEAT = 60 / BPM
FIRST_BEAT = 0.5
SECONDS = 180
TONE = 2200.0
LOW, HIGH = 150.0, 800.0
RATE = 2205                 # the matching works at this rate; the noise ends at 800 Hz
SIZES = [1 / 16, 1 / 8, 1 / 4, 1 / 2, 1, 2, 4, 8, 16, 32]


def _band(x, rate, low, high):
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / rate)
    spectrum[(f < low) | (f > high)] = 0
    return np.fft.irfft(spectrum, len(x))


def make(rate=44100, seconds=SECONDS):
    """The track as float samples in -1..1."""
    coarse = np.random.Generator(np.random.PCG64(350)).random(int(SECONDS * RATE)) - 0.5
    noise = _band(coarse, RATE, LOW, HIGH)
    noise *= 0.12 / noise.std()
    n = int(SECONDS * rate)
    spectrum = np.zeros(n // 2 + 1, complex)
    small = np.fft.rfft(noise)
    spectrum[:len(small)] = small * (n / len(noise))
    x = np.fft.irfft(spectrum, n)
    x += 0.15 * np.sin(2 * np.pi * TONE * np.arange(n) / rate)
    return x[:int(seconds * rate)]


def pcm16(seconds=SECONDS):
    return np.rint(np.clip(make(seconds=seconds), -1, 1) * 32767).astype('<i2')


def write_wav(path, seconds=SECONDS):
    pcm = pcm16(seconds)
    with wave.open(path, 'wb') as f:
        f.setparams((2, 2, 44100, 0, 'NONE', 'not compressed'))
        f.writeframes(np.repeat(pcm, 2).tobytes())


class Matcher:
    def __init__(self, rate=44100):
        self.rate = rate
        ref = _band(make(RATE * 2)[::2], RATE, LOW, HIGH)
        self.ref = ref
        self.size = 1 << int(np.ceil(np.log2(len(ref) + RATE)))
        self.spectrum = np.fft.rfft(ref, self.size)
        self.energy = np.concatenate([[0], np.cumsum(ref ** 2)])

    def speed(self, x):
        """Playing speed from the tone, or None when it is not there."""
        n = 1 << 18
        w = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
        f = np.fft.rfftfreq(n, 1 / self.rate)
        k = (f > 200) & (f < 5000)
        i = int(np.argmax(np.where(k, w, 0)))
        if w[i] < 0.002 * len(x) / 4 or w[i] < 6 * np.sqrt(np.mean(w[k] ** 2)):
            return None
        a, b, c = np.log(w[i - 1:i + 2] + 1e-12)
        return (i + 0.5 * (a - c) / (a - 2 * b + c)) * self.rate / n / TONE

    def position(self, x, speed):
        """(seconds into the track at the start of x, how sure 0..1)."""
        x = _band(x, self.rate, LOW * speed * 0.9, HIGH * speed * 1.1)
        n = int(len(x) / self.rate * speed * RATE)
        y = np.interp(np.arange(n) * self.rate / speed / RATE, np.arange(len(x)), x)
        c = np.fft.irfft(self.spectrum * np.conj(np.fft.rfft(y, self.size)), self.size)[:len(self.ref) - n]
        e = np.sqrt((self.energy[n:n + len(c)] - self.energy[:len(c)]) * np.sum(y ** 2)) + 1e-9
        r = np.abs(c) / e                    # abs: an inverting audio input is fine
        i = int(np.argmax(r))
        at = float(i)
        if 0 < i < len(r) - 1:
            a, b, d = r[i - 1:i + 2]
            at += 0.5 * (a - d) / (a - 2 * b + d + 1e-12)
        return at / RATE, float(r[i])


class Trace:
    """Where the deck was in the track, every 0.1 s of a recording.

    feed() may be called again as more sound arrives; since(t) looks only at
    what came after t seconds.
    """

    WINDOW, STEP = 0.25, 0.1

    def __init__(self, matcher, x=()):
        self.m = matcher
        self.x = np.zeros(0, 'f4')
        self.points = []                      # (time, position, speed)
        self.start = self._at = 0
        self.feed(x)

    def feed(self, x):
        if len(x):
            self.x = np.concatenate([self.x, np.asarray(x, 'f4')])
        rate = self.m.rate
        size, step = int(self.WINDOW * rate), int(self.STEP * rate)
        while self._at + size <= len(self.x):
            at, self._at = self._at, self._at + step
            part = self.x[at:at + size].astype(float)
            speed = self.m.speed(part)
            if speed is None or not 0.2 < speed < 2.2:
                continue
            position, sure = self.m.position(part, speed)
            if sure > 0.6:
                self.points.append((at / rate, position, speed))

    @property
    def length(self):
        return len(self.x) / self.m.rate

    def since(self, start):
        view = object.__new__(Trace)
        view.m, view.x, view.start = self.m, self.x[int(start * self.m.rate):], start
        view.points = [(t - start, p, s) for t, p, s in self.points if t >= start]
        return view

    def speed(self):
        """The steady speed at the end of the recording, or None."""
        last = [s for t, p, s in self.points if t > len(self.x) / self.m.rate - 2]
        if len(last) < 8 or np.ptp(last) > 0.01:
            return None
        return float(np.median(last))

    def jumps(self):
        """[(time, beats jumped, position landed on)], forward positive."""
        out = []
        for (t0, p0, s0), (t1, p1, s1) in zip(self.points, self.points[1:]):
            if t1 - t0 > 1:
                continue
            moved = p1 - p0 - (t1 - t0) * (s0 + s1) / 2
            if abs(moved) > 0.02:
                out.append((t1, moved / BEAT, p1))
        return out

    def loop(self, sizes=SIZES):
        """The loop's length in beats at the end of the recording, or None.

        A loop makes the sound repeat, so it matches itself one length later.
        Judged by that and not by jumps(), so the shortest loops work too.
        """
        rate = self.m.rate
        speed = self.m.speed(self.x[-int(0.5 * rate):]) or 1
        for beats in sizes:
            lag = beats * BEAT / speed * rate
            spare = int(0.006 * rate)
            # The deck wraps on 2 ms blocks, so a short loop's rounds are not
            # all equally long. Compare one round with the round before it, at
            # a few places, and keep the best match.
            for back in np.linspace(0, min(lag, 0.3 * rate), 4):
                stop = len(self.x) - int(back)
                need = int(2 * lag) + spare + 2
                if need > stop:
                    return None
                x = _band(self.x[stop - need:stop].astype(float), rate, LOW * speed, HIGH * speed)
                end = x[-int(lag):]
                for shift in range(int(lag) - spare, int(lag) + spare, 6):
                    other = x[len(x) - len(end) - shift:len(x) - shift]
                    match = np.dot(end, other) / np.sqrt(np.dot(end, end) * np.dot(other, other) + 1e-12)
                    if match > 0.75:
                        return beats
        return None

    def loop_starts(self):
        """Exact positions the deck jumped back to, in seconds into the track."""
        rate, out = self.m.rate, []
        ref_time = np.arange(len(self.m.ref)) / RATE
        for (t0, p0, s0), (t1, p1, s1) in zip(self.points, self.points[1:]):
            if t1 - t0 > 1 or p1 - p0 - (t1 - t0) * s1 > -0.02:
                continue
            end = t1 + self.WINDOW
            a, b = int(t0 * rate), min(len(self.x), int(end * rate))
            t = np.arange(a, b) / rate
            x = _band(self.x[a:b].astype(float), rate, LOW * s1 * 0.9, HIGH * s1 * 1.1)
            before = np.interp(p0 + (t - t0) * s0, ref_time, self.m.ref)
            after = np.interp(p1 + (t - t1) * s1, ref_time, self.m.ref)
            tail = t > t1
            gain = np.dot(x[tail], after[tail]) / np.dot(after[tail], after[tail])
            # The splice is where "after" starts to explain the sound better.
            better = np.cumsum((x - gain * before) ** 2 - (x - gain * after) ** 2)
            cut = t[int(np.argmin(better))]
            out.append(p1 + (cut - t1) * s1)
        return out


def off_beat(position):
    """Distance in seconds from the nearest beat of the track's grid."""
    return (position - FIRST_BEAT + BEAT / 2) % BEAT - BEAT / 2
