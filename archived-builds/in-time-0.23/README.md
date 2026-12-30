# In time 0.23

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `2a833bd5969bf934b83555a2c8bc937da76c7b6ccba7eb7715799c95ea0237b3`
- Made from: [List view 0.22](../list-view-0.22/README.md), the [timing fixes](../../src/audio/in-time/README.md) and the [boot guard](../../src/boot/boot-guard/README.md), GCC 13. `recipe.txt` makes the same file again
- New since 0.22: after a jump, a cue, or a change to a loop the music is back on the beat after about 55 ms, at any tempo, and quick presses no longer add up
- Fixed since 0.22: beat jump and loop resize no longer lose a part of a block each time; a loop moved with beat jump no longer drifts; no slow restart after jumping back
- Known faults: in the first 55 ms after a jump, a hit can still come up to 3 ms off at -6%, 9 ms at ±16% and about 20 ms at -38%. Then it is corrected. Loops without a beat grid, and speeds above +16%, still use Pioneer's method. If fast jumps outrun what the deck has read from the stick, the original plays on until there is enough, and up to about 0.1 s of that is made good afterwards; the rest is lost. Seen only with the emulated processor at a quarter of its speed: ten fast jumps at +15% ended 45 ms off.
- Not tested: a real deck; how the joins sound to the ear; music other than a click track for the timing

## Timing, measured in the emulator

A track with a click on every 1/16 at 128 BPM. The numbers are the largest error left half a second after a press, and at the end of the run.

| Speed, MASTER TEMPO | 0.22 | 0.23 |
| --- | --- | --- |
| -5%, on | 15 ms, 15 ms at the end | 2.5 ms, 0.8 ms at the end |
| -14 to -15%, on | 66 ms, 65 ms | 4.8 ms, 2.0 ms |
| +15%, on | 42 ms or more, 41 ms | 3.2 ms, 1.9 ms |
| -38%, on | 90 ms, 26 ms | 5.0 ms, 0.1 ms |
| -25% and +5%, on | not measured | 3.8 ms, 2.2 ms |
| -15%, off | 45 ms, 27 ms (moving loops) | 2.6 ms, 1.7 ms |
| +5%, off | not measured | 5.7 ms, 4.2 ms |

The rows for ±15% are from this file. The others are from the build before it, which differs only in how fast an error of 10 ms or more is made good (now 3%, before 0.9%). The runs of 0.22 have 33 to 41 presses, those of 0.23 have 41 to 71: beat jumps, ten of them fast, 4-beat loops, resizing, loops by hand and moved loops. The clicks are 117 ms apart, so larger errors look smaller than they are. The stretch itself moves single clicks by 1 to 3 ms, also without a jump.

## Checks, all in the emulator

- The tester's full run: 23 of 23 passed (tempo, WIDE, loops, resizing, beat jumps, FLAC, rear port)
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play
- No gaps from the stretch in any timing run (0 underruns)
- The mod project's CDJ-350 tests: 74 passed, 14 skipped (most of those need a live emulator setup), with [tests.patch](../../src/audio/in-time/tests.patch)
- PLAY from the cue point at -15%: the second click is 1 ms off, where 0.22 was 11 ms off (measured on an earlier build of 0.23)

## Where the features are

As in [List view 0.22](../list-view-0.22/README.md). UTILITY must say V0.23.

**To try it:** quit the emulator, then double-click `Open the deck (In time 0.23).command` in this folder. It needs the CDJ-350 Tester in `Installers/`.

Do not put this file on a real CDJ-350. It adds a new task and changes the audio interrupt. The boot guard has only been tested in the emulator.
