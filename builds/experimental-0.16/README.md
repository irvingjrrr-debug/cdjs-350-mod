# Experimental 0.16

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `1ba513bb8b01a69a9edbcd2470a9b47ed52b5ae5cdddded98c1aef6ac35b56c3`
- Made from: stock 1.14 and FruityLemonade/cdj-850-mods cd16c87, GCC 13.2 (the author uses 15.3)
- Changes: everything in Standard, plus beat jump, loop resize, wide tempo and exFAT
- Checks passed: starts and plays; beat jump and loop resize work; returns to an identical stock 1.14, all in the emulator
- Updater: written to a real USB stick and read back identical (record)
- Known faults: WIDE tempo plays at the wrong speed beyond about 40% either way; exFAT sticks with 128 KB clusters show NO USB (32 and 64 KB work); the rear USB link lists a computer's drive but cannot open it (found in the emulator); FLAC files with an ID3 tag in front stop with E-8305 (found in the emulator)
- Not tested: real deck; MP3; 96 kHz files; BPM above 180; settings after a restart
