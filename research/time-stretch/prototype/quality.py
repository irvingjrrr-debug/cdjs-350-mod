"""Does the prototype do as well as the Python version in the clips?

usage: python3 quality.py <folder of WAV files> <host program>
"""
import subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
sys.path[:0] = [str(p) for p in (Path(__file__).resolve().parents[2] / "listening-test", Path(__file__).resolve().parents[1] / "bench")]
import join_quality, stretch_tracks as st
HOST = Path(sys.argv[2]).resolve()


def prototype(audio, speed):
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp, "a"), Path(tmp, "b")
        (audio * 32767).round().clip(-32768, 32767).astype("<i2").tofile(a)
        subprocess.run([HOST, str(speed), a, b], check=True, capture_output=True)
        return np.fromfile(b, "<i2").reshape(-1, 2) / 32767


def job(item):
    track, speed, name = item
    audio, _ = sf.read(track, always_2d=True)
    output = prototype(audio, speed) if name == "prototype" else st.wsola_patient(audio, speed)
    return speed, name, len(output) / st.RATE - .5, join_quality.joins(audio, output, speed), st.score(audio, output, speed)


if __name__ == "__main__":
    rows = {}
    with ProcessPoolExecutor(4) as pool:
        for speed, name, *row in pool.map(job, [(t, s, n) for t in sorted(Path(sys.argv[1]).glob("*.wav")) for s in st.TEMPOS for n in ("in the clips", "prototype")]):
            rows.setdefault((speed, name), []).append(row)
    for (speed, name), r in sorted(rows.items()):
        q = np.concatenate([x[1] for x in r]); seconds = sum(x[0] for x in r)
        mean = lambda k: np.mean([x[2][k] for x in r])
        print(f"{(speed - 1) * 100:+.0f}% {name:13} joins per second {len(q) / seconds:.1f}  average fit {q.mean():.2f}  bad joins a minute {60 * np.sum(q < .5) / seconds:.0f}"
              f"  spectrum {mean('spectrum_db'):.2f} dB  worst {mean('worst_db'):.2f} dB  hits lost {mean('hits_lost_percent'):.1f}% doubled {mean('hits_doubled_percent'):.1f}%")
    import measure
    def purity(y, tones):
        y = y[st.RATE * 2:st.RATE * 5]; p = np.abs(np.fft.rfft(y * np.blackman(len(y)))) ** 2; f = np.fft.rfftfreq(len(y), 1 / st.RATE)
        near = np.any([abs(f - t) < 6 for t in tones], axis=0)
        return 10 * np.log10(p[near].sum() / p[~near].sum())
    for speed in (.94, 1.03, 1.06, 1.10):
        run = lambda n: prototype(np.stack([measure.S[n]] * 2, 1), speed)[:, 0]
        gaps = np.diff([p for p, _ in measure.clicks(run("click"))]) / 44.1
        print(f"{(speed - 1) * 100:+.0f}% generated sounds: chord {purity(run('chord'), (220, 277.18, 329.63, 440)):.0f} dB, bass {purity(run('bass'), (55,)):.0f} dB, clicks every {gaps.min():.0f} to {gaps.max():.0f} ms, wanted {250 / speed:.0f}")
