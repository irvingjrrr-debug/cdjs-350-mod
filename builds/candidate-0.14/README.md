# Candidate 0.14

**Status:** emulator only. **Updated:** 25 December 2026

- File: `C350MAIN.UPD`, SHA-256 `2f3c4a6a41c351616f1c1347c26e27373e70856af80991d284a65cb8a212dc8b`
- Made from: stock 1.14, with `build_candidate.py` in this folder
- Changes: 3 bytes, which skip wasted work in USB audio decoding. You will probably not notice a difference.
- Checks passed: identical audio in a processor simulation; starts, plays a WAV at normal speed and returns to an identical stock 1.14 in the emulator
- Updater: written to a real USB stick and read back identical (record)
- Known faults: none found
- Not tested: real deck
