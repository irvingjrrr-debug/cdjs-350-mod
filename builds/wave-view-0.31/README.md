# Wave view 0.31

**Status:** emulator only. **Updated:** 30 December 2026

- File: `C350MAIN.UPD`, SHA-256 `b414ca6aa8ee68f881b4c2ac2b521dc4a8558ffb89391a4e0189703eea660b71`
- Made from: [Wave view 0.30](../../archived-builds/wave-view-0.30/README.md) plus the [exFAT lock fix](../../src/library/exfat-lock/README.md), with the boot guard, GCC 13. See `recipe.txt`
- New since 0.30: an exFAT stick should no longer freeze the deck. The features are the same
- Known faults: the others of 0.30
- Not tested: a real deck; everything else listed as not tested for 0.30, except an exFAT stick with the waveform off. The two start files have not been opened on a Mac

## Checks

- Cache model of the main processor: open an exFAT stick, open a folder, read a track, write a file. 0.26 and 0.30 hang there, 0.31 gets through
- The tester's full run in the emulator: 23 of 23 passed
- exFAT sticks with 32 and 128 KB clusters in the emulator: the library opens, a WAV and a FLAC play at normal speed
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play
- 0.30 made again with the same compiler gives exactly its file, so the lock fix is the only change

The display and waveform checks of 0.30 were not repeated.

## How to try it

Quit the emulator, then double-click one of the two start files in this folder. They need the CDJ-350 Tester in `Installers/`. UTILITY must say V0.31. The controls are those of 0.30: hold `B` (BPM LOCK) and tap `T` (TIME MODE) for the waveform.

Do not put this file on a real CDJ-350. It draws on the display from a task the deck needs to start. The boot guard has only been tested in the emulator.
