# Standard guarded 0.27

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `c8cdb279f269bb6b92ace5bd0e1c8177902d77def4c6821316cfc242d7337a3a`
- Made from: [Standard 0.15](../../archived-builds/standard-0.15/README.md) plus the [boot guard](../../src/boot/boot-guard/README.md), GCC 13.2. Features and known faults are those of 0.15
- Checks passed, all in the emulator: starts; three quick switch-offs open recovery; recovery installs 1.14; a version broken on purpose came back too
- Not repeated: the feature checks of 0.15, because only the guard was added
- Not tested: a real deck
