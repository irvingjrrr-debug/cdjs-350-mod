# Cue points 0.25

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `ffd731448c96f219408182552350ea9b303d3dccfb2af4637cf8f85e391e5fd3`
- Made from: [In time 0.23](../in-time-0.23/README.md) plus [cue points](../../src/library/cue-points/README.md), with the boot guard, GCC 13. `recipe.txt` makes the same file again
- New since 0.23: hold BPM LOCK and turn the browse knob to choose one of up to 8 rekordbox cues; push the knob to play from it. The display shows the cue, its time and name, and whether it is ready. Why it feels the way it does: [research/cue-points](../../research/cue-points/README.md)
- Known faults: those of 0.23. Also:
  - Inside a loop a push only shows `LOOP`. Leave the loop first.
  - Hot cues come first, so a track with 8 hot cues shows no memory cues.
  - While a long title scrolls, the display can mix it with the cue for a moment. Fixed in [0.28](../cue-points-0.28/README.md).
  - Names are cut to what fits (8 characters on a cue later than 0:59), and letters outside plain ASCII become `_`.
  - Pushing from pause or from the CUE point ignores QUANTIZE: it starts at once.
- Not tested: a real deck; how fast a real USB stick loads a cue; sticks from the owner's own collection; loops saved in rekordbox; an exFAT stick; tempo away from 0% while jumping to a cue; more than one player

## Checks, all in the emulator

- Cues of six test tracks are read right: 8 hot cues, hot and memory cues mixed, memory cues only, names, none
- After a jump the sound in memory is the same as the source file: every sector for WAV, spot checks for MP3 and variable-bitrate MP3
- Recorded sound, WAV, FLAC, M4A and AIFF: the beats around a jump are 500 to 502 ms apart where 500 is exact, with MASTER TEMPO on (WAV) and off
- From pause and from the CUE point, 8 starts of 8 landed on the chosen cue in this file, and nothing of the old place is heard first
- CUE, RELOOP, beat jump, LOOP DIVIDE and the knob without BPM LOCK work as before; so does a cue after a track change
- Turning straight to the last cue and pushing at once: the music plays on until the cue is there, then jumps
- The tester's full run: 23 of 23 passed
- The mod project's CDJ-350 tests: 86 passed, 2 skipped, with the test fix from [In time](../../src/audio/in-time/README.md) (`tests.patch`)
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

## How to try it

Quit the emulator, then double-click `Open the deck (Cue points 0.25).command` in this folder. It needs the CDJ-350 Tester in `Installers/`. Click the deck window first. UTILITY must say V0.25.

| Step | What you should see |
| --- | --- |
| Load a track with rekordbox cues | the normal display |
| Hold `B` (BPM LOCK), turn the knob one click | the cue list, for example `A 1/8  READY` |
| Turn on | one click, one cue |
| Push the knob, still holding `B` | `BEAT`, then `PLAY`: the music goes on from the cue |
| Let go of `B` | the normal display |

Do not put this file on a real CDJ-350. It changes how the deck reads from the stick and the audio interrupt. The boot guard has only been tested in the emulator.
