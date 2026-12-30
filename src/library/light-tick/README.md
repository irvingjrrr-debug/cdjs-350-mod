# Light tick

**Status:** in [Wave view 0.32](../../../builds/wave-view-0.32/README.md), emulator only. **Updated:** 30 December 2026

- `light-tick.patch`: the 20-second counter for the played mark `*` looked up the loaded song a thousand times a second, in an interrupt. It now does so every 8 ms and counts 8 ms
- `cue-points.patch`: the cue points told the track reader to stop even when it was idle. The order then stayed and could have stopped the next song's reading. It is sent only while the reader runs. A PLAY press is also forgotten together with the song it was meant for. Both were found in the code, not seen on the deck

Both patches come after the mods they change, before `guard`.
