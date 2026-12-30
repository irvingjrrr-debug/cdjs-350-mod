# Bass apart: MASTER TEMPO on the main processor

**Status:** built as [Bass apart 0.21](../../../archived-builds/bass-apart-0.21/README.md) with all Experimental features, and as [0.18](../../../archived-builds/bass-apart-0.18/README.md) with the Standard ones. Emulator only. **Updated:** 25 December 2026

## How it works

1. The audio chip is told to play at normal speed.
2. A task of its own reads the decoded music ahead of the playing position and stretches it. Bass (below 600 Hz) and treble are stretched apart. It keeps about 45 to 60 ms ready.
3. The interrupt that feeds the audio chip plays those blocks, and moves the deck's own playing position through the original music at the chosen tempo. So the time display, cues and loops stay right.

| File | What it is |
| --- | --- |
| `mods/bass_apart/cdj350/patch.py` | the five places in firmware 1.14 that are changed |
| `.../payload/bass_apart.c`, `entry.S` | the task, the interrupt part and the message to the audio chip |
| `.../payload/stretch.c`, `stretch.h`, `tables.h` | the stretch itself; `tables.py` makes the tables |
| `build.py` | builds the update file on a copy of the mod project, and runs that project's checks |
| `quant_loops.patch` | a fix for loops set by hand, see below; the feeder code here needs it |
| `tests/` | the scripts behind the results below; their paths are those of the cloud workspace |

`python3 build.py <stock C350MAIN.UPD> <cdj-850-mods> <cdj-350-mods> <label> <out.UPD> [standard|experimental]`, with `CDJ850_SH_ELF` naming the compiler. Work on a copy of cdj-850-mods: apply `archived-builds/experimental-0.17/mod-changes.patch` (for Experimental), then `quant_loops.patch`, both with `patch -p1`.

## Results in the emulator, ABBA as a 320 kbit/s MP3

| Check | Result |
| --- | --- |
| Tempo at 0.90, 0.95, 1.05, 1.06, 1.10 and 1.16 | the playing position moves at the set speed, within the accuracy of the reading (about 1%); over 24 s it matched Pioneer's to 0.02% at 0.95 |
| Gaps in the sound | none counted in any run |
| Pause, search, loops, next track, MASTER TEMPO off and on, fast fader moves | same deck states as with Pioneer's firmware |
| Running into the next track | the stretch goes on without a restart |
| Installing over stock 1.14, then stock over it | both complete, flash identical to each file, both play |
| Taking over from the audio chip | no click left (an early build had one) |
| Sound of the code, six tracks at -6, +3 and +6%, outside the firmware | matches the version the owner rated: spectrum within 0.01 dB, clear hits lost 0%, doubled 0.8 to 1.2% (rated version 0.6 to 1.1%) |

## Inside loops (from 0.20)

The task asks the quantize mod for the loop's start, end and exact length, and reads on from the start when it reaches the end, as the player will. It notes each wrap; the interrupt checks that the player makes the same one, and starts afresh if not. Loops without a beat grid, or with QUANTIZE off, are left to the audio chip.

LOOP IN was pressed at 14 places in the beat, once with MASTER TEMPO off and once on. The loop's start always landed on the nearest beat.

## Slower than 16%, and against Pioneer's method

Four tracks, 14 seconds each, outside the firmware. Clear hits heard twice:

| Speed | Bass apart | Pioneer |
| --- | --- | --- |
| -16% | 2.7% | 22% |
| -25% | 5.8% | 25% |
| -40% | 12% | 52% |
| +16% | 5.3% | 2.2% |
| +30% | 3.3% | 1.4% |

The spectrum measure favours Pioneer at every speed by 0.2 to 0.35 dB, but it did so at -6% too, where the owner rated Bass apart higher. So from 0.21 Bass apart plays down to -40%, and Pioneer's method still plays above +16%, where it doubles fewer hits and the processor has less to spare. Nobody has listened to these speeds side by side yet.

## Loops set by hand: the first pass

Measured with a click on every quarter beat at 128 BPM, MASTER TEMPO off:

| LOOP OUT, after LOOP IN | Standard 0.15 | Bass apart 0.19 |
| --- | --- | --- |
| 1.73 s, before the beat | 7 ms out of step | within 2 ms |
| 1.88 s, close to the beat | 62 ms out of step | not measured |
| 2.03 s, after the beat | not measured | within 2 ms |

The clicks are 117 ms apart, so the method can't see whole steps of 117 ms: 0.15's real error can be larger than the number.

The quantize mod moves the loop's end to the beat, but the player still jumps back the moment it handles LOOP OUT. So the first pass is too short or too long by however far the key was from the beat. Later passes are right. A 4-beat loop from LOOP DIVIDE has no such fault. With MASTER TEMPO off the fault is in 0.15 too, so Bass apart is not its cause. The fix plays on to the loop's end when the key came early, and starts the first repeat further in when it came late.

LOOP DIVIDE - and + in Pioneer's 1.14, Standard 0.15 and 0.18 repeat slices of the loop, and the change itself falls off the beat (two clicks about 80 and 40 ms early). Experimental's loop resize, in 0.19, changes the loop's length instead and stayed within 2 ms.

## Processor load

Estimated with a timing model of the processor: about 19% on average when slowing down 6%, and 24% when speeding up 6% with pessimistic memory timing. That comes on top of the 35 to 50% the deck already uses. The model used pieces of 768 samples; the firmware uses 672. A real deck has not been measured.

## Not done yet

- Shorter wait after a jump.
