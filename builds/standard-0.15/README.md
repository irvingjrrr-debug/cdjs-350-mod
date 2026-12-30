# Standard 0.15

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `e09b46802ce436ea732a4c2b7c5eb3de7843c64989f8e1da32dbc9aa4b5ade0c`
- Made from: stock 1.14 and FruityLemonade/cdj-850-mods cd16c87, GCC 13.2 (the author uses 15.3)
- Changes: quantized loops, FLAC, track info, played markers, sorting
- Checks passed: starts and plays; loops land within one frame of the beat; FLAC tempo, track info, sorting and markers are right; returns to an identical stock 1.14, all in the emulator
- Updater: written to a real USB stick and read back identical (record)
- Known faults: FLAC files with an ID3 tag in front stop with E-8305 (found in the emulator)
- Not tested: real deck; MP3; 96 kHz files; BPM above 180; settings after a restart
