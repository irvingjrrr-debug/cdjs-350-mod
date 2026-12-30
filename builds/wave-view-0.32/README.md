# Wave view 0.32

**Status:** emulator only. **Updated:** 30 December 2026

- File: `C350MAIN.UPD`, SHA-256 `d46701c33e726c5f8e1e85e1991e24730b09d696806bca55d5c22bb405634145`
- Made from: [Wave view 0.31](../wave-view-0.31/README.md) with [Lean tempo](../../src/audio/lean-tempo/README.md), [Light wave](../../src/display/light-wave/README.md), [Light tick](../../src/library/light-tick/README.md) and [Right song](../../src/library/right-song/README.md). See `recipe.txt`
- The features and controls are those of 0.31. The bar counter is unchanged

## New since 0.31

- After a SORT change, the deck plays the song that was picked. In 0.27 and 0.31 it could play another one
- MASTER TEMPO, the waveform and the song lookup need less of the main processor: 54 % instead of 60 % with an MP3 at +16 %, 55 % instead of 62 % with the waveform. These are estimates from the emulator
- About 2.5 KB less memory
- Three smaller faults found while reading the code: see Light wave and Light tick

## Checks, all in the emulator or a model

On this file:

- The tester's full run: 23 of 23 passed
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play
- Song order: after SORT, filter, NEXT and PREVIOUS the shown title and the played song match in 14 of 14 cases. The same on a playlist of 600 songs, 5 of 5
- exFAT behind the cache model: PASS
- Unit tests of the song list: 61 passed, 8 skipped, as in 0.31. Loops, FLAC and WIDE: 28 passed, 2 failed. The same 2 fail in 0.31, because the test lacks two helper functions; with them it passes

On earlier versions of this build, before the last changes to the song list and the played mark:

- Load, against 0.31: no gaps, no buffer underruns, lower load in every case
- Jumps and loops with MASTER TEMPO stay within about 2 ms of the beat. 5 of 5 cue jumps land where 0.31's do
- Phrases and bars: 90 of 90 right. Waveform: no wrong column, also after a change of song
- A run at +16 % with loop, resize, jump, sort and scroll: no gaps

## Known faults and what was not tested

- A real deck, and the start files on a Mac
- The next cue can still take 6 to 11 seconds to load after a far jump, as in 0.31
- The played mark `*` passes its unit test, but did not appear in the emulated list, in 0.31 either
- The other known faults of 0.31 and 0.30

Code of this build runs in the audio interrupt, in the 1 ms tick and in the display task the deck needs to start. Do not put this file on a real CDJ-350. The boot guard has only been tested in the emulator.
