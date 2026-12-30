# Cue points 0.29

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `02fb5fafc4183dfe205fc1a05e860716f4f2c96d33ef6e7429f4435ab1177e1f`
- Made from: [Cue points 0.28](../cue-points-0.28/README.md) plus `src/library/cue-points/cue-first.patch` and `src/library/list-view/match-filter.patch`, with the boot guard, GCC 13. `recipe.txt` makes the same file again
- New since 0.28:
  - **Cues load faster on a slow processor.** The cue on the display is loaded as soon as 3 to 4 seconds of music are read ahead, not 8, and before anything else. See the [load measurements](../../research/stress-test/README.md).
  - **BPM match.** A mark in front of a title compares it with the loaded track: `=` the key fits, `:` the BPM is within 6% of what is playing, `+` both.
  - **Track filter.** Hold BPM LOCK and tap BACK: FILTER BPM, FILTER KEY, FILTER BOTH, FILTER OFF. Details: [list view](../../src/library/list-view/README.md).
- Known faults: those of 0.23. Also:
  - Heavy music on a slow processor (MP3 320 kbit/s, +10% or more, MASTER TEMPO): the first cue takes about 3 seconds, and the next one after a far jump 6 to 11 seconds. The display shows `LOAD` meanwhile and the music plays on.
  - On a slow processor LOOP DIVIDE did not start a loop in the first moments after a far jump. Two seconds later it did.
  - Inside a loop a push only shows `LOOP`. Leave the loop first.
  - Hot cues come first, so a track with 8 hot cues shows no memory cues.
  - Names are cut to what fits (8 characters on a cue later than 0:59), and letters outside plain ASCII become `_`.
  - Pushing from pause or from the CUE point ignores QUANTIZE: it starts at once.
  - On the play screen, the filter message mixes with a long title while that scrolls.
- Not tested: a real deck; how fast a real USB stick loads a cue; loops saved in rekordbox; an exFAT stick; more than one player

## Checks, all in the emulator

- Cue loading at 16 ns per instruction, MP3 and FLAC: no gaps in the sound, no cue that stayed on `LOAD`
- The same with a loop, sorting and beat jumps in between
- 8 starts of 8 from pause and from the CUE point landed on the chosen cue
- Loops, RELOOP, CUE, beat jump, turning fast to the last cue, track changes, a track without cues, a long scrolling title
- Sound in memory after a jump against the source file: every sector for WAV, spot checks for MP3
- Cue list, filter and browser together: the filter stays, cues load and jump while the browser is open, and a track loaded from a filtered list plays
- 12 combinations of filter and sort order match the song data of a 608-track playlist (in a build from the same sources)
- The tester's full run: 23 of 23 passed
- The mod project's CDJ-350 tests, on the same sources: 102 passed, 3 skipped
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

Not run again: the beat gaps measured in recorded sound. The result is in [0.25](../cue-points-0.25/README.md).

## How to try it

Quit the emulator, then double-click one of the two start files in this folder. They need the CDJ-350 Tester in `Installers/`. Click the deck window first. UTILITY must say V0.29.

- `Open the deck (Cue points 0.29).command`: the emulator's usual, fast processor
- `Open the deck at real deck speed (Cue points 0.29).command`: 16 ns per instruction, the slow end of the estimate for a real deck

| Step | What you should see |
| --- | --- |
| Press `U`, open PLAYLIST with the knob, then the playlist, then load a song | the normal display |
| Hold `B` (BPM LOCK) and turn the knob | the cue list, for example `D 4/8  READY` |
| Push the knob, still holding `B` | `BEAT`, then `PLAY`: the music goes on from the cue |
| Open the track list and turn the knob | marks in front of titles that fit: `=`, `:` or `+` |
| Hold `B` and tap BACK (`Esc`) | FILTER BPM, KEY, BOTH, OFF; the list gets shorter |
| Hold `B` and tap DISPLAY (`M`) | the list is sorted by BPM, then by key |

Do not put this file on a real CDJ-350. It changes how the deck reads from the stick and the audio interrupt. The boot guard has only been tested in the emulator.
