"""Split tracks into vocals and instrumental with Gabox voc_fv4 at several overlaps.

usage: python split_stems.py <folder of WAV files> <output folder> [--overlaps 4,8,16]

For every track and overlap it writes <track>/overlap-N/vocals.wav and
instrumental.wav, where the instrumental is the original minus the vocals.
Timings and comparisons go to <output folder>/results.json after every split,
so a run that is stopped can be started again and continues.

Needs: pip install "audio-separator[cpu]==0.49.2" soundfile
"""
import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from audio_separator.separator import Separator

MODEL = "mel_band_roformer_vocals_fv4_gabox.ckpt"


def level(x):
    return 10 * np.log10(np.mean(np.square(x, dtype=np.float64)) + 1e-12)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--overlaps", default="4,8,16")
    ap.add_argument("--models", type=Path, default=Path.home() / ".cache" / "cdj350-stem-models")
    args = ap.parse_args()
    overlaps = sorted(int(n) for n in args.overlaps.split(","))
    tracks = sorted(args.source.glob("*.wav"))
    if not tracks:
        ap.error(f"no WAV files in {args.source}")
    args.output.mkdir(parents=True, exist_ok=True)
    args.models.mkdir(parents=True, exist_ok=True)
    record = args.output / "results.json"
    results = json.loads(record.read_text()) if record.exists() else {}

    for overlap in overlaps:
        todo = [t for t in tracks if str(overlap) not in results.get(t.stem, {})]
        if not todo:
            continue
        separator = Separator(
            log_level=logging.WARNING, model_file_dir=str(args.models), output_dir=str(args.output),
            normalization_threshold=1.0, sample_rate=44100,
            mdxc_params={"segment_size": 256, "override_model_segment_size": False,
                         "batch_size": 1, "overlap": overlap, "pitch_shift": 0})
        separator.load_model(MODEL)
        for track in todo:
            audio, rate = sf.read(track, dtype="float32", always_2d=True)
            if rate != 44100 or audio.shape[1] != 2:
                raise SystemExit(f"{track.name}: needs 44.1 kHz stereo")
            start = time.time()
            stems = separator.separate_numpy(audio, rate)
            seconds = time.time() - start
            vocals = next(v for k, v in stems.items() if k.lower() == "vocals")[:len(audio)]
            instrumental = audio - vocals
            folder = args.output / track.stem / f"overlap-{overlap}"
            folder.mkdir(parents=True, exist_ok=True)
            sf.write(folder / "vocals.wav", vocals, rate, subtype="PCM_24")
            sf.write(folder / "instrumental.wav", instrumental, rate, subtype="PCM_24")
            length = len(audio) / rate
            results.setdefault(track.stem, {})[str(overlap)] = {
                "seconds": round(seconds, 1), "audio_seconds": round(length, 1),
                "times_real_time": round(length / seconds, 2), "device": str(separator.torch_device),
                "vocals_db": round(level(vocals), 1), "instrumental_db": round(level(instrumental), 1)}
            record.write_text(json.dumps(results, indent=2))
            print(f"{track.stem} overlap {overlap}: {seconds:.0f} s for {length:.0f} s of music", flush=True)

    # How far each lower overlap is from the highest one, relative to the vocals' level.
    top = overlaps[-1]
    for track in tracks:
        best, _ = sf.read(args.output / track.stem / f"overlap-{top}" / "vocals.wav")
        for overlap in overlaps[:-1]:
            other, _ = sf.read(args.output / track.stem / f"overlap-{overlap}" / "vocals.wav")
            results[track.stem][str(overlap)][f"difference_from_{top}_db"] = round(level(other - best) - level(best), 1)
    record.write_text(json.dumps(results, indent=2))
    print(f"done: {record}")


if __name__ == "__main__":
    main()
