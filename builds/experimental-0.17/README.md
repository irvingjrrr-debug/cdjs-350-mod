# Experimental 0.17

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `e3e03fdd021a6ba3b7d82fa74da3015d3b3279e3799c8f8980e7cd4c848d39d8`
- Made from: stock 1.14 and FruityLemonade/cdj-850-mods cd16c87 with [mod-changes.patch](mod-changes.patch), GCC 13.2
- Changes: Experimental 0.16 with three faults fixed. WIDE tempo is right over its whole range; exFAT sticks with 128 KB clusters open; the deck opens a computer's drive over the rear USB port
- Checks passed, all in the emulator: the tester's full run from a USB stick and again over the rear cable; exFAT with 32, 64 and 128 KB clusters; six of the owner's rekordbox tracks over the cable; installs over stock and over 0.16; stock 1.14 installs back over it unchanged
- Updater: written to a real USB stick and read back identical (record)
- Known faults: FLAC files with an ID3 tag in front stop with E-8305; exFAT sticks without a partition table show NO USB; exFAT drives do not open over the rear cable; the drive list flickers
- Not tested: real deck; 96 kHz files; BPM above 180; settings after a restart. Fast WIDE settings were checked by the speed the deck sets, since the emulator cannot play that fast
