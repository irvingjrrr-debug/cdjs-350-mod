# Bass apart 0.20

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `2812d6b78bad2cd20a53b4f88e712d3d8361b9827aff98eabbc824103e15af74`
- Made from: stock 1.14, all mods of [Experimental 0.17](../experimental-0.17/README.md), and [Bass apart](../../src/audio/bass-apart/README.md) with its `quant_loops.patch`, GCC 13.2
- New since 0.19: the new MASTER TEMPO also plays inside loops. It reads the loop ahead from memory, including the jump back to its start
- Where Pioneer's method still plays with MASTER TEMPO on: in loops without a beat grid or with QUANTIZE off, on CDs, and beyond 16%
- For about 55 ms after a jump, and after some changes of loop size or leaving a loop, the track plays at its original speed until the stretch has caught up
- Known faults: those of Experimental 0.17
- Not tested: a real deck; WAV, AIFF and FLAC files with the new stretch; the jog wheel

## Checks, all in the emulator

- The tester's full run with MASTER TEMPO off: tempo to 16% and WIDE to -50%, 4-beat loop on the beat, loop resize from 8 to 1/4 beat, beat jumps of 1, 4 and 16, a FLAC file, a computer's drive over the rear port
- MASTER TEMPO on, 5% slower and 5% faster, with a click track, and 5% slower with ABBA: 4-beat loop, sizes down to 1/4 beat and back up, leaving the loop, a loop set by hand. No gaps in the sound counted
- MASTER TEMPO off: every click within 1.5 ms of its place through the same steps
- LOOP IN pressed at 14 places in the beat, with MASTER TEMPO off (on 0.19) and on (0.20): the start always landed on the nearest beat
- Processor idle for 62% of the samples in a loop at 5% faster, against 47% outside a loop with 0.19
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

## Where the features are

Click the deck window first. Keys are the emulator's; the names in capitals are the buttons on the deck.

| Feature | How |
| --- | --- |
| Which firmware is running | Hold `M` (UTILITY) for 1.5 seconds and turn with `↓` to the version. It must say V0.20 |
| WIDE tempo | Press `P` (TEMPO RANGE) until WIDE. The order is ±6, ±10, ±16, WIDE, and the emulator starts at ±10, so press it twice. Then move the TEMPO fader |
| Quantized loops | On by default, for tracks with a rekordbox beat grid. `Q` LOOP IN, `W` LOOP OUT, `E` RELOOP/EXIT. In UTILITY: QUANTIZE ON or OFF, and Q SIZE 1, 1/2 or 1/4 beat |
| 4-beat loop and loop resize | `2` (LOOP DIVIDE +) starts a 4-beat loop. While it plays, `1` halves it and `2` doubles it |
| Beat jump | Hold `B` (BPM LOCK) and tap `]` or `[` (SEARCH). Jump size: hold `B` and tap `1` or `2`, or JUMP SIZE in UTILITY |
| New stretch | `K` (MASTER TEMPO) on, tempo up to 16% either way, also in loops |

**To try it:** quit the emulator, then double-click `Open the deck (Bass apart 0.20).command` in this folder. It needs the CDJ-350 Tester in `Installers/`.

Do not put this file on a real CDJ-350. It adds a new task and changes the audio interrupt, and a deck that crashes while starting has no known way back by buttons.
