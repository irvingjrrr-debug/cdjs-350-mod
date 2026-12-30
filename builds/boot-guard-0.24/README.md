# Boot guard 0.24

**Status:** emulator only. **Updated:** 26 December 2026

- File: `C350MAIN.UPD`, SHA-256 `8ac2bc0b5bd3f442edab3920cc59db956c4bc711ecd1effd1f49133d307121e4`
- Made from: stock 1.14 plus the [boot guard](../../src/boot/boot-guard/README.md), GCC 13.2. No other change: 758 bytes differ in the unpacked firmware
- Purpose: a rehearsal. It plays like 1.14, but lets you try the way back while the deck still works
- Checks passed, all in the emulator: installs over 1.14; normal starts; three quick switch-offs open recovery; recovery installs 1.14; a version broken on purpose came back too
- Not tested: a real deck

## Rehearsal on the deck

1. Install it like any other version. Start it and leave it on for 15 seconds.
2. Switch on, wait 3 seconds, switch off, wait 5 seconds. Three times.
3. Switch on. `E-7024` must show. Switch off.
4. Switch on and wait: the deck starts normally again.
5. Repeat step 2. Then put in the 1.14 stick, hold USB and RELOOP/EXIT and switch on. `DOWNLOAD`, then `COMPLETE`.

If step 3 shows a normal start instead, the guard doesn't work on your deck. Go back to 1.14 the usual way and don't rely on it.
