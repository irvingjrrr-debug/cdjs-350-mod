# Do the deck's two processors keep up with everything on at once?

**Status:** answered in the emulator, real deck open. **Updated:** 26 December 2026

## Answer

Yes, by estimate. With [List view 0.22](../../archived-builds/list-view-0.22/README.md) no run at or above a quarter of the emulator's speed had a gap in the sound. All loads below are estimates, because the emulator does not copy a real deck's timing.

| | Main processor (SH7263, 200 MHz) | Audio processor (DSP56371, 180 MHz) |
| --- | --- | --- |
| Normal playing, worst case | 60%, or 83% if its memory is slow (MP3 320 kbit/s, +16%) | about 26 to 40% |
| Left over | 40%, or 17% | about 60% or more |
| Pioneer's own firmware, same track and speed | 35%, or 50% | about the same |
| Short peaks | 100% and more for a second or two while it reads ahead or sorts 600 tracks. That work waits; the sound does not | not a concern in these runs |
| Slowed down on purpose | clean at 16 ns per instruction, breaks at 32 ns. A real deck is estimated at 11 to 20 ns | keeps up with 900 instructions per sample, fails at 600. A real one has 4,081 clock cycles per sample |

The main processor is the tighter of the two. FLAC with slow memory comes out at 20 ns, just beyond the 16 ns that was tested, so that case has no direct proof. Its load estimate (74%) still leaves room.

## What was run

Each run is about 25 to 30 seconds with MASTER TEMPO on and a playlist of 608 tracks: play, start a loop, resize it, leave it, open the list, sort it three times, scroll, and beat jump.

| Run | File | Speed | Average load while playing | Gaps |
| --- | --- | --- | --- | --- |
| A | MP3 320 kbit/s | -38% | 44% (63% slow memory) | 0 |
| B | MP3 320 kbit/s | +16% | 60% (83%) | 0 |
| C | FLAC 24-bit | +16% | 51% (74%) | 0 |
| D | FLAC 24-bit | -38% | 40% (58%) | 0 |

- The new stretch takes 18 to 22% of the main processor (24 to 29% with slow memory).
- The audio interrupt took at most 0.14 ms (0.26 ms) of the 1.9 ms it has.
- The deck stayed 12 to 17 seconds ahead of the music at normal emulator speed.
- At 16 ns, run B (MP3, +16%) read ahead only slowly, from 3 to 8 seconds over the run. That is the case with the least room.
- At 32 ns, B had 14 gaps and C had 11, so the test does show a break when there is one.
- WIDE at +25%, where Pioneer's stretch runs on the audio processor, also had no gaps.

## Cue points: does loading a cue keep up?

Measured on 26 December with [Cue points 0.28](../../archived-builds/cue-points-0.28/README.md) and with the change that goes into 0.29 (`src/library/cue-points/cue-first.patch`). Emulator only, same method and same limits as above.

- **Normal playing costs nothing extra.** MP3 320 kbit/s at +16% with MASTER TEMPO: 60% for 0.28 and for In time 0.23 (84% with slow memory). Stock: 35% (50%).
- **While cues load and jump the processor is fully busy**, for as long as someone keeps jumping. That work waits for the sound: no run at 16 ns or faster had a gap.
- **At 16 ns 0.28 loads cues too slowly**, because a cue waited until 8 seconds were read ahead. The change loads the chosen cue as soon as the music allows it.

Time until READY for six cues in a row, each followed at once by a far jump (first cue, then the others):

| Track and speed | Processor | 0.28 | With the change |
| --- | --- | --- | --- |
| MP3 320, normal tempo | 16 ns | 3.5 s, then 5.9 to 7.0 s | 0.8 s, then 0.8 to 2.2 s |
| MP3 320, +10%, MASTER TEMPO | 16 ns | 8.8 s, then mostly not within 12 s | 3.6 s, then 5.7 to 7.5 s |
| MP3 320, +16%, MASTER TEMPO | 16 ns | 11.5 s, then mostly not within 12 s | 2.9 s, then 10.2 to 11.4 s |
| FLAC 24-bit, +16%, MASTER TEMPO | 16 ns | 1.1 s, then 2.2 to 4.5 s | 0.7 s, then 0.7 to 1.3 s |

The two heavy MP3 rows can't get much better: the processor has little time left there, and a cue is 1.9 seconds of music to decode. Waiting between jumps shortens them. Raw output: `results/cue-points/` (9 in the name: the change; 10: the finished 0.29; 28 or 4: 0.28), script: `tools/stress_cues.py`.

The clickable deck can run at 16 ns too: `src/library/cue-points/try_own_track.py open slow`. The owner's Mac keeps up with it at 1.00x while a track plays.

## How the numbers are made

- Main processor: a QEMU plugin counts instructions, cache misses and uncached reads (`tools/mk_load.py`), and charges 48 or 96 cycles per cache line. Those two costs are assumptions, not measurements.
- Audio processor: a patched copy of the emulator's DSP counts instructions per sample (`tools/mk_dsp.py`): about 1,040 to 1,100. The percentage assumes 1 to 1.5 clock cycles per instruction. A few bursts when a command arrives were left out, because the emulator runs those outside normal time.
- A gap is 20 or more equal samples in a row. Small clicks would not be counted.
- Slowing down: `SHIFT` in `tools/stress.py` for the main processor, `CDJ850_DSP_IPS` for the audio processor.
- The scripts have paths from the cloud workspace. Raw output is in `results/`; the digit in a name is `SHIFT` (A4 is run A at 16 ns), U and V are the audio processor at +16% and +25%, S1 is stock.

## Not known yet

- The real cost of a memory access on a CDJ-350
- WIDE above +25%: the emulator falls behind there even on stock
- Loops without a beat grid at the speed limits
- A USB stick that reads slowly

## Next step

Measure on a spare deck, see [testing ground](../testing-ground/README.md).
