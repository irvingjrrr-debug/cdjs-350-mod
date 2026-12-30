# Bass apart 0.18

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `430cd1295b0c59bd8e3b10465bce46e34583a731fac7a8b2ab7886d4937da778`
- Made from: stock 1.14, the Standard mods of FruityLemonade/cdj-850-mods cd16c87 (as in Standard 0.15) and [Bass apart](../../src/audio/bass-apart/README.md), GCC 13.2
- Changes: with MASTER TEMPO on, a USB track is stretched by the main processor with the "Bass apart" method instead of by the audio chip
- Where Pioneer's method still plays: in loops, on CDs, and beyond 16%. For about 50 ms after a jump or track change the track plays at its original speed, and the lost time is made up in the next moments
- Checks passed, all in the emulator: see [the source's README](../../src/audio/bass-apart/README.md)
- Known faults: those of Standard 0.15 (FLAC files with an ID3 tag in front stop with E-8305)
- Not tested: a real deck; WAV, AIFF and FLAC files with the new stretch; LOOP DIVIDE; the jog wheel; how it sounds to the owner in the deck itself

**To try it:** quit the emulator, then double-click `Open the deck (Bass apart 0.18).command` in this folder. It needs the CDJ-350 Tester in `Installers/`.

Do not put this file on a real CDJ-350. It adds a new task and changes the audio interrupt, and a deck that crashes while starting has no known way back by buttons.
