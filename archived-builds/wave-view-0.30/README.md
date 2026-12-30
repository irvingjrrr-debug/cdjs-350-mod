# Wave view 0.30

**Status:** emulator only. **Updated:** 29 December 2026

- File: `C350MAIN.UPD`, SHA-256 `e30870863af864d885778e9aefb0a90dff3b4e95743c1513debfe176fd11282b`
- Made from: [Cue points 0.29](../cue-points-0.29/README.md) plus `src/display/wave-view`, with the boot guard, GCC 13. See `recipe.txt`
- New since 0.29:
  - **Moving waveform.** 2.6 seconds of the track in one text row, with a fixed line for "now" and a tick on every beat. It is measured from the music, so it needs no rekordbox data.
  - **Phrase counter.** `CHORUS   12.3` means the chorus lasts another 12 bars and 3 beats. Without rekordbox's phrase analysis it shows `BAR 5.3 OF 8`, counted in groups of 8 from the first bar.
  - **Beat blocks.** The position bar becomes four blocks, and the block of the current beat is lit. The normal bar returns for the last 30 seconds.
  - The cue list and short messages no longer lose their first characters to Pioneer's icons, and no longer mix with a scrolling title.
- It is off after every start.
- Known faults: those of 0.29, except the message that mixed with a long title. Also:
  - A half-updated picture can flash by, because the display gets it in several parts.
  - Quiet passages show as a flat line.
- Not tested: a real deck; phrases from a real rekordbox export (only made-up phrase data); the waveform with an exFAT stick, FLAC or CD; the sound was not listened to; the two start files on a Mac

## Checks, all in the emulator

- Phrase and bar counter against tracks with known phrases, with jumps in between: 180 of 180 readings right
- Looked at: both views, pause, loops, beat jump, track change, browse list, UTILITY, cue list, filter message, last 30 seconds
- At 16 ns per instruction the display keeps its 50 updates per second
- The tester's full run: 23 of 23 passed
- The mod project's CDJ-350 tests, on the same sources: 103 passed, 2 skipped
- Estimated load of the main processor while a 320 kbit/s MP3 test track plays at normal speed: 34.1% without the waveform, 35.6% with it (slow memory: 49.9% and 52.0%). FLAC, WIDE tempo and MASTER TEMPO were not measured with it
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play

## How to try it

Quit the emulator, then double-click one of the two start files in this folder. They need the CDJ-350 Tester in `Installers/`. The first start updates the emulator, which takes a minute or two. Without that update the waveform does not show. UTILITY must say V0.30.

| Step | What you should see |
| --- | --- |
| Load a song and press PLAY | the normal display |
| Hold `B` (BPM LOCK) and tap `T` (TIME MODE) | `WAVE`: title above, waveform below, four beat blocks |
| The same again | `WAVE + PHRASE`: waveform above, phrase and countdown below |
| The same again | `WAVE OFF` |

Do not put this file on a real CDJ-350. It draws on the display from a task the deck needs to start. The boot guard has only been tested in the emulator.
