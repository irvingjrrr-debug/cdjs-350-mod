# Cue points 0.28

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `d4a788fe3eb2ae6cba7a7efa3f78f9a141399e96d3619403e34d514c7fa3f036`
- Made from: [Cue points 0.25](../cue-points-0.25/README.md) plus `src/library/cue-points/clean-display.patch`, with the boot guard, GCC 13. `recipe.txt` makes the same file again
- New since 0.25: the cue list no longer mixes with a long title that is scrolling. In 0.25 cues A to C could show cut-off text for a moment. After BPM LOCK is let go the title scrolls again. The controls are the same
- Known faults: those of 0.23. Also, as in 0.25:
  - At the processor speed expected of a real deck, a cue in an MP3 of 320 kbit/s takes 3 to 7 seconds to load, and often more than 12 at +10% or more. Improved in [0.29](../cue-points-0.29/README.md).
  - Inside a loop a push only shows `LOOP`. Leave the loop first.
  - Hot cues come first, so a track with 8 hot cues shows no memory cues.
  - Names are cut to what fits (8 characters on a cue later than 0:59), and letters outside plain ASCII become `_`.
  - Pushing from pause or from the CUE point ignores QUANTIZE: it starts at once.
- Not tested: a real deck; how fast a real USB stick loads a cue; sticks from the owner's own collection; loops saved in rekordbox; an exFAT stick; tempo away from 0% while jumping to a cue; more than one player

## Checks, all in the emulator

Run again on this file:

- A long scrolling title: all 8 cues show whole rows, up and down the list, and the title scrolls on afterwards
- 8 starts of 8 from pause and from the CUE point landed on the chosen cue
- Loops, RELOOP, CUE, beat jump, turning fast to the last cue, track changes and a track without cues
- Sound in memory after a jump against the source file, spot checks for MP3 and variable-bitrate MP3
- The tester's full run: 23 of 23 passed
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

Not run again, because only the display code changed: the measured beat gaps in recorded sound, the every-sector WAV check and the mod project's own tests. Their results are in [0.25](../cue-points-0.25/README.md).

## How to try it

Quit the emulator, then double-click `Open the deck (Cue points 0.28).command` in this folder. It needs the CDJ-350 Tester in `Installers/`. Click the deck window first. UTILITY must say V0.28.

| Step | What you should see |
| --- | --- |
| Load a track with rekordbox cues | the normal display |
| Hold `B` (BPM LOCK), turn the knob one click | the cue list, for example `A 1/8  READY` |
| Turn on | one click, one cue |
| Push the knob, still holding `B` | `BEAT`, then `PLAY`: the music goes on from the cue |
| Let go of `B` | the normal display |

Do not put this file on a real CDJ-350. It changes how the deck reads from the stick and the audio interrupt. The boot guard has only been tested in the emulator.
