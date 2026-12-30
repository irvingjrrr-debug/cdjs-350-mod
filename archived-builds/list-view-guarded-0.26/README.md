# List view guarded 0.26

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `04160c2016f1361c2547ab88bc4cdcc8715fe58abcf1e284febd07505899b5bc`
- Made from: [List view 0.22](../list-view-0.22/README.md) plus the [boot guard](../../src/boot/boot-guard/README.md), GCC 13.2. Features and known faults are those of 0.22
- Checks passed, all in the emulator: installs; starts; plays a track from USB at the right speed; three quick switch-offs open recovery; four versions broken on purpose came back to 1.14
- Not repeated: the full feature run of 0.22, because only the guard was added
- Not tested: a real deck

Do not put this file on a real CDJ-350 before Boot guard 0.24 and Standard guarded 0.27 have worked on it.
