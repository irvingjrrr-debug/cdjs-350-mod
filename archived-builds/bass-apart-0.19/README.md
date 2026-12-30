# Bass apart 0.19

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `ef2c924f5ef8bf431ef3524db8ed84f6ee9ded8713e80060429b26a693583ea5`
- Made from: stock 1.14, all mods of [Experimental 0.17](../experimental-0.17/README.md), and [Bass apart](../../src/audio/bass-apart/README.md) with its `quant_loops.patch`, GCC 13.2
- New since 0.18: WIDE tempo, beat jump, loop resize, exFAT and a computer's drive over the rear USB port. A loop set with LOOP IN and LOOP OUT stays on the beat from its first pass
- Where Pioneer's method still plays with MASTER TEMPO on: in loops, on CDs, and beyond 16%
- Known faults: those of Experimental 0.17
- Not tested: a real deck; WAV, AIFF and FLAC files with the new stretch; the jog wheel

## Checks, all in the emulator

- The tester's full run with MASTER TEMPO off: tempo to 16% and WIDE to -50%, 4-beat loop on the beat, loop resize from 8 to 1/4 beat, beat jumps of 1, 4 and 16, a FLAC file, a computer's drive over the rear port
- MASTER TEMPO on, with ABBA: no gaps in the sound at 5% slower and 5% faster. The processor was idle for 54% and 47% of the samples, against 56% and 50% with 0.18
- LOOP IN and LOOP OUT by hand, pressed early and late: on the beat from the first pass, within 2 ms, with MASTER TEMPO off. With it on, clicks shift by up to 11 ms, so this check can't tell
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

## Where the features are

Click the deck window first. Keys are the emulator's; the names in capitals are the buttons on the deck.

| Feature | How |
| --- | --- |
| Which firmware is running | Hold `M` (UTILITY) for 1.5 seconds and turn with `↓` to the version. It must say V0.19 |
| WIDE tempo | Press `P` (TEMPO RANGE) until WIDE. The order is ±6, ±10, ±16, WIDE, and the emulator starts at ±10, so press it twice. Then move the TEMPO fader |
| Quantized loops | On by default, for tracks with a rekordbox beat grid. `Q` LOOP IN, `W` LOOP OUT, `E` RELOOP/EXIT. In UTILITY: QUANTIZE ON or OFF, and Q SIZE 1, 1/2 or 1/4 beat |
| 4-beat loop and loop resize | `2` (LOOP DIVIDE +) starts a 4-beat loop. While it plays, `1` halves it and `2` doubles it |
| Beat jump | Hold `B` (BPM LOCK) and tap `]` or `[` (SEARCH). Jump size: hold `B` and tap `1` or `2`, or JUMP SIZE in UTILITY |
| New stretch | `K` (MASTER TEMPO) on, tempo up to 16% either way, outside a loop |

**To try it:** quit the emulator, then double-click `Open the deck (Bass apart 0.19).command` in this folder. It needs the CDJ-350 Tester in `Installers/`.

Do not put this file on a real CDJ-350. It adds a new task and changes the audio interrupt, and a deck that crashes while starting has no known way back by buttons.
