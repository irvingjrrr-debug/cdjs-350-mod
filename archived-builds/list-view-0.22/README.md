# List view 0.22

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `21e893b150b3512bd288ea2d47b4ad7779f99ec3e91b5599bdf6a5879989d31f`
- Made from: everything in [Bass apart 0.21](../bass-apart-0.21/README.md), plus the [list view changes](../../src/library/list-view/README.md), GCC 13.2
- New since 0.21:
  - Track lists sorted by BPM show the BPM in front of the title (`128 Fame`). Sorted by key, they show the key (`8A Fame`).
  - `=` in front of a title means its key mixes with the loaded track: the same key, one step around the Camelot wheel, or the same number with the other letter. `*` still marks played tracks and comes first.
  - Hold BPM LOCK and tap DISPLAY to switch between SORT OFF, SORT BPM and SORT KEY, inside a playlist too.
  - Sorting by key now follows the Camelot wheel (1A, 1B, 2A and so on).
- Fixed since 0.21: a playlist can be sorted again while one of its tracks is playing. TRACK SEARCH follows the sorted order.
- Known faults: those of Bass apart 0.21. While the SORT message shows, the last letter of the title before it can stay on screen.
- Not tested: a real deck; tracks without a key or BPM in rekordbox

## Checks, all in the emulator

- Sort order and labels in TRACK and in a playlist, with and without a track playing
- Long titles still scroll with a label in front
- The tester's full run: 23 of 23 passed (tempo, WIDE, loops, resizing, beat jumps, FLAC, rear port)
- The mod project's CDJ-350 tests: 84 passed, 3 skipped
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play
- [Stress test](../../research/stress-test/README.md) of both processors: no gaps in the sound

## How to try it

Quit the emulator, then double-click `Open the deck (List view 0.22).command` in this folder. It needs the CDJ-350 Tester in `Installers/`. Click the deck window first.

| Feature | How |
| --- | --- |
| Which firmware is running | Hold `M` (UTILITY) for 1.5 seconds and turn with `↓` to the version. It must say V0.22 |
| Sort | Open TRACK or a playlist, hold `B` (BPM LOCK) and tap `M` (DISPLAY). Each tap goes to the next order |
| Key match | Load a track that has a key, then go back to the list |
| Everything else | As in [Bass apart 0.21](../bass-apart-0.21/README.md) |

Do not put this file on a real CDJ-350. A deck that crashes while starting has no known way back by buttons.
