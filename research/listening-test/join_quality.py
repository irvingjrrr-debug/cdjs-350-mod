"""How well do the two sides of every join fit together?

usage: python3 join_quality.py <folder of WAV files> <work folder of time-stretch/bench/run.sh>

Pioneer's method and WSOLA both play the music untouched and now and then jump
a few milliseconds. This finds the jumps by locating pieces of the output in the
original, then compares what would have played on with what plays instead, over
12 ms (1 = identical, 0 = unrelated, below 0 = they cancel each other).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

import stretch_tracks as st


def joins(original, output, speed, size=512, step=256):
    x, y = original.mean(axis=1), output.mean(axis=1)
    seen = []
    for o in range(st.RATE // 2, len(y) - size - 1, step):
        begin = max(int(o * speed) - 5000, 0)
        area, piece = x[begin:begin + 9000 + size], y[o:o + size]
        fit = np.correlate(area, piece, "valid") / np.sqrt(np.convolve(area ** 2, np.ones(size), "valid") * (piece @ piece) + 1e-12)
        best = int(np.argmax(fit))
        if fit[best] > .97:
            seen.append((o, begin + best - o))
    quality = []
    for (_, before), (o, after) in zip(seen, seen[1:]):
        if 100 < abs(after - before) < 1500:
            old, new = x[o + before:o + before + size], x[o + after:o + after + size]
            if len(old) == len(new) == size:
                quality.append(float(old @ new / np.sqrt((old @ old) * (new @ new) + 1e-12)))
    return quality


def job(item):
    track, speed, name, bench = item
    audio, _ = sf.read(track, always_2d=True)
    output = st.METHODS[name](audio, speed, bench)
    return track.stem, speed, name, len(output) / st.RATE - .5, joins(audio, output, speed)


if __name__ == "__main__":
    tracks, bench = sorted(Path(sys.argv[1]).glob("*.wav")), Path(sys.argv[2]).resolve()
    names = ("pioneer", "wsola-tuned", "wsola-patient")
    everything = {}
    with ProcessPoolExecutor(4) as pool:
        for track, speed, name, seconds, q in pool.map(job, [(t, s, n, bench) for t in tracks for s in st.TEMPOS for n in names]):
            print(f"{track:18} {round((speed - 1) * 100):+d}% {name:14} joins per second {len(q) / seconds:.1f}  average fit {np.mean(q):.2f}  bad joins (fit below 0.5) {100 * np.mean(np.array(q) < .5):.0f}%", flush=True)
            everything.setdefault((name, speed), []).append((len(q), seconds, q))
    print("\nall tracks together")
    for (name, speed), rows in sorted(everything.items()):
        q = np.concatenate([r[2] for r in rows]); seconds = sum(r[1] for r in rows)
        print(f"{name:14} {round((speed - 1) * 100):+d}%  joins per second {len(q) / seconds:.1f}  average fit {q.mean():.2f}  bad joins {100 * np.mean(q < .5):.0f}% = {60 * np.sum(q < .5) / seconds:.0f} a minute")
