"""Run real music through stock MASTER TEMPO, tuned WSOLA, Bungee and Rubber Band.

usage: BUNGEE=<bungee program> python3 stretch_tracks.py <folder of WAV files> <output folder> <work folder of time-stretch/bench/run.sh>

The files must be 44.1 kHz stereo. For each track, tempo and method it writes
<track>/<tempo>/<method>.wav, all matched in level to the original, plus
results.json with two scores against the original on the same time line:
  spectrum_db  average difference of the mel spectrum, lower is better
  worst_db     the same for the worst 5% of moments, usually the joins
  hits_*       share of the original's clear hits that are lost or doubled
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import find_peaks, resample_poly

RATE = 44100
TEMPOS = (0.94, 1.03, 1.06)


def stock(audio, speed, bench):
    """The deck's own code in the emulator's DSP core, fed in stereo as on the deck."""
    with tempfile.TemporaryDirectory() as tmp:
        source, target = Path(tmp, "in.s16"), Path(tmp, "out.raw")
        (audio * 32000).clip(-32768, 32767).astype("<i2").tofile(source)
        word = 0x400000 | round(0x80000 * speed)
        seconds = int(len(audio) / RATE / speed)
        subprocess.run(["b/fx", *[f"cdj350_seg{i}.frame" for i in range(1, 5)], "0000", "e2", str(seconds), str(target), "850"],
                       env=dict(os.environ, FX_IN=str(source), FX_STEREO="1", FX_W1=f"{word:06x}", CDJ850_DSP_IPS="2000"),
                       cwd=bench, check=True, capture_output=True)
        return np.fromfile(target, "<i2").reshape(-1, 2) / 32000


def wsola(audio, speed, size=1536, hop=768, reach=640, coarse=4):
    """Tuned WSOLA: the best join is searched on the mono sum, both channels follow it."""
    mono = audio.mean(axis=1)
    low = resample_poly(mono, 1, coarse)
    fade = (np.sin(np.pi * (np.arange(hop) + .5) / hop / 2) ** 2)[:, None]
    quarter = hop // coarse
    out, position, previous = [], float(reach + coarse), reach + coarse
    while position + size + reach + hop + 4 * coarse < len(audio):
        tail = mono[previous + hop:previous + size]
        begin = (previous + hop) // coarse
        first = (int(position) - reach) // coarse
        area = low[first:first + 2 * reach // coarse + quarter]
        score = np.correlate(area, low[begin:begin + quarter], "valid") / np.sqrt(np.convolve(area ** 2, np.ones(quarter), "valid") + 1e-9)
        near = (first + int(np.argmax(score))) * coarse
        starts = range(max(near - coarse - 3, 0), near + coarse + 4)
        start = max(starts, key=lambda s: np.dot(mono[s:s + hop], tail) / np.sqrt(np.dot(mono[s:s + hop], mono[s:s + hop]) + 1e-9))
        out.append(audio[previous + hop:previous + size] * (1 - fade) + audio[start:start + hop] * fade)
        previous = start
        position += hop * speed
    return np.concatenate(out)


def wsola_patient(audio, speed, size=1536, hop=768, reach=640, coarse=4):
    """Like wsola(), but it chooses the moment of each join too.

    The music plays on untouched until it has drifted a little. From then on a
    join is made as soon as one matches well, and at the latest at the limit.
    A join that would skip or repeat a hit has to wait too.
    """
    mono = audio.mean(axis=1)
    low = resample_poly(mono, 1, coarse)
    fade = (np.sin(np.pi * (np.arange(hop) + .5) / hop / 2) ** 2)[:, None]
    quarter = hop // coarse
    quiet = .001 * quarter * np.mean(low ** 2)  # below this, two places count as equal silence
    out, position, previous = [], float(reach + coarse), reach + coarse
    while position + size + reach + hop + 4 * coarse < len(audio):
        natural = previous + hop
        drift = natural - position
        start = natural
        if drift * (1 - speed) > 0 and abs(drift) > reach / 4:
            begin = natural // coarse
            # Only places on the other side of the nominal position, so joins stay few.
            low_end, high_end = (position - reach, position) if drift > 0 else (position, position + reach)
            first = max(int(low_end) // coarse, 0)
            area = low[first:int(high_end) // coarse + quarter]
            tail_low = low[begin:begin + quarter]
            score = (np.correlate(area, tail_low, "valid") + quiet) / np.sqrt((np.convolve(area ** 2, np.ones(quarter), "valid") + quiet) * (tail_low @ tail_low + quiet))
            near = (first + int(np.argmax(score))) * coarse
            urgency = (abs(drift) - reach / 4) / (reach * 3 / 4 - hop * abs(speed - 1))
            span = low[min(begin, near // coarse):max(begin, near // coarse) + quarter]
            loudest = np.max(np.convolve(span ** 2, np.ones(32), "valid"))
            has_hit = loudest > 8 * 32 / quarter * (tail_low @ tail_low + quiet)
            if (score.max() > .97 - .5 * max(urgency, 0) and not has_hit) or urgency >= 1:
                tail = mono[natural:natural + hop]
                starts = range(max(near - coarse - 3, 0), near + coarse + 4)
                start = max(starts, key=lambda s: np.dot(mono[s:s + hop], tail) / np.sqrt(np.dot(mono[s:s + hop], mono[s:s + hop]) + 1e-9))
        out.append(audio[natural:natural + hop] * (1 - fade) + audio[start:start + hop] * fade)
        previous = start
        position += hop * speed
    return np.concatenate(out)


def program(command):
    def run(audio, speed, _):
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp, "in.wav"), Path(tmp, "out.wav")
            sf.write(source, audio, RATE, subtype="PCM_16")
            subprocess.run([*command(speed), str(source), str(target)], check=True, capture_output=True)
            return sf.read(target, always_2d=True)[0]
    return run


METHODS = {
    "pioneer": stock,
    "wsola-tuned": lambda a, s, _: wsola(a, s),
    "wsola-patient": lambda a, s, _: wsola_patient(a, s),
    "bungee": program(lambda s: [os.environ["BUNGEE"], "--speed", str(s)]),
    "rubber-band": program(lambda s: ["rubberband", "--fine", "-q", "-T", str(s)]),
}


def mel(audio, frames_at, size=2048, bands=64):
    """Mel spectrum in dB around the given sample positions, both channels added as power.

    A mono sum would be unfair: Rubber Band treats the channels separately, so their sum partly cancels.
    """
    index = (np.asarray(frames_at).astype(int) + size // 2)[:, None] + np.arange(size)
    power = sum(np.abs(np.fft.rfft(np.pad(channel, size)[index] * np.hanning(size))) ** 2 for channel in audio.T)
    edges = 700 * (10 ** (np.linspace(0, 2595 * np.log10(1 + 16000 / 700), bands + 2) / 2595) - 1)
    f = np.fft.rfftfreq(size, 1 / RATE)
    weights = np.array([np.clip(np.minimum((f - a) / (b - a), (c - f) / (c - b)), 0, None) for a, b, c in zip(edges, edges[1:], edges[2:])])
    return 10 * np.log10(power @ weights.T + 1e-6)


def hits(audio, rise_db):
    """Times (s) of hits: jumps in the short-time level of the treble, at least 9 ms apart."""
    hop = 128
    high = [x - np.convolve(x, np.ones(15) / 15, "same") for x in audio.T]
    level = np.sqrt(sum(np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, axis=1) for x in high))
    level = 20 * np.log10(level + 1e-4)
    rise = level[3:] - level[:-3]
    peaks, _ = find_peaks(rise, height=rise_db, distance=3)
    return (peaks + 2) * hop / RATE


def score(original, output, speed):
    """Compare with the original read at the same place; delay of the method is removed first."""
    step = 512
    count = int(min(len(output), len(original) / speed) / step) - 60
    at = np.arange(30, count) * step
    result = mel(output, at)
    every = slice(None, None, 4)
    lags = range(-4096, 8193, 256)
    errors = [np.abs(mel(original, np.clip((at[every] - lag) * speed, 0, len(original) - 1)) - result[every]).mean() for lag in lags]
    lag = lags[int(np.argmin(errors))]
    # Every method lets the music run slightly early or late between joins, which is
    # not audible, so each frame is compared with the best match within 41 ms.
    around_here = [np.abs(mel(original, np.clip((at - lag) * speed + shift, 0, len(original) - 1)) - result).mean(axis=1)
                   for shift in range(-1792, 1793, 128)]
    best = np.min(around_here, axis=0)
    # A hit counts as lost when not even a much weaker one is left, and as doubled when
    # more clear hits follow each other within 45 ms than in the original.
    clear, delay = hits(original, 9) / speed, lag / RATE
    kept, any_left = hits(output, 9) - delay, hits(output, 5) - delay
    inside = clear[(clear > .5) & (clear < len(output) / RATE - .7)]
    around = lambda times, t: int(np.sum(np.abs(times - t) < .045))
    share = lambda flags: round(100 * float(np.mean(flags)), 1) if len(flags) else 0.0
    return {"spectrum_db": round(float(best.mean()), 2), "worst_db": round(float(np.percentile(best, 95)), 2), "delay_ms": round(delay * 1000), "hits": len(inside),
            "hits_lost_percent": share([around(any_left, t) == 0 for t in inside]),
            "hits_doubled_percent": share([around(kept, t) > around(clear, t) for t in inside])}


def main():
    source, output, bench = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]).resolve()
    tracks = sorted(source.glob("*.wav"))

    def job(item):
        track, speed, name = item
        audio, rate = sf.read(track, always_2d=True)
        assert rate == RATE and audio.shape[1] == 2, track
        stretched = METHODS[name](audio, speed, bench)
        stretched *= np.sqrt(np.mean(audio ** 2) / np.mean(stretched ** 2))
        folder = output / track.stem / f"{round((speed - 1) * 100):+d}"
        folder.mkdir(parents=True, exist_ok=True)
        sf.write(folder / f"{name}.wav", stretched, RATE, subtype="PCM_24")
        return track.stem, folder.name, name, score(audio, stretched, speed)

    results = {}
    with ThreadPoolExecutor(4) as pool:
        for track, tempo, name, values in pool.map(job, [(t, s, m) for t in tracks for s in TEMPOS for m in METHODS]):
            results.setdefault(track, {}).setdefault(tempo, {})[name] = values
            print(f"{track:18} {tempo} {name:12} {values}", flush=True)
    (output / "results.json").write_text(json.dumps(results, indent=2))
    print("\naverage over all tracks")
    for name in METHODS:
        for tempo in next(iter(results.values())):
            rows = [results[t][tempo][name] for t in results]
            print(f"{name:12} {tempo}  spectrum {np.mean([r['spectrum_db'] for r in rows]):.2f} dB  worst {np.mean([r['worst_db'] for r in rows]):.2f} dB  lost {np.mean([r['hits_lost_percent'] for r in rows]):.1f}%  doubled {np.mean([r['hits_doubled_percent'] for r in rows]):.1f}%")


if __name__ == "__main__":
    main()
