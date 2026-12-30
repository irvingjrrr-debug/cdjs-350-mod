"""Does the deck code do as well as the version the owner rated?

usage: python3 quality.py <folder of WAV files> <host program>
"""
import subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import soundfile as sf
LT = Path("/mnt/project-files/research/listening-test")
sys.path[:0] = [str(LT), str(LT / "round-2")]
import stretch_round2 as r2, stretch_tracks as st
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
    audio = audio[:20 * st.RATE]
    output = prototype(audio, speed) if name == "deck code" else r2.two(audio, speed, r2.onset(audio.mean(1)))[0]
    return speed, name, st.score(audio, output, speed), 20 * np.log10(np.sqrt(np.mean(output[st.RATE:-st.RATE] ** 2) / np.mean(audio[st.RATE:-st.RATE] ** 2)))


if __name__ == "__main__":
    rows = {}
    with ProcessPoolExecutor(4) as pool:
        for speed, name, score, level in pool.map(job, [(t, s, n) for t in sorted(Path(sys.argv[1]).glob("*.wav")) for s in (.94, 1.03, 1.06) for n in ("rated version", "deck code")]):
            rows.setdefault((speed, name), []).append((score, level))
    for (speed, name), r in sorted(rows.items()):
        mean = lambda k: np.mean([x[0][k] for x in r])
        print(f"{(speed - 1) * 100:+.0f}% {name:14} spectrum {mean('spectrum_db'):.2f} dB  worst {mean('worst_db'):.2f} dB  hits lost {mean('hits_lost_percent'):.1f}% doubled {mean('hits_doubled_percent'):.1f}%  level {np.mean([x[1] for x in r]):+.2f} dB")
