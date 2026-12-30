# Wave view

**Status:** in [Wave view 0.30](../../../archived-builds/wave-view-0.30/README.md), emulator only. **Updated:** 29 December 2026

A moving waveform and a phrase counter in the text rows, and the beat of the bar in the position bar. How the display works: [research/display-dots](../../../research/display-dots/README.md).

- `mods/wave_view/`: the mod. It stands in front of the routine that packs the display (`0x0C0654F4`), puts its dots in, and gives Pioneer its own back afterwards. The text underneath is never changed.
- `wave-view.patch`: the key in beat_jump, rekordbox's phrase tag in cue_points, and two questions to c350_ui ("is a message showing", "is the cue list open"). Apply it after `match-filter.patch`.
- `tests/stick.py`: test tracks with known phrases. `tests/counts.py`: decodes what is sent to the panel and compares it with them. `tests/lab.py`: starts the deck. Paths are those of the cloud workspace.

## Good to know when you change it

- The waveform is measured from the audio ring, so it needs no file and also shows tracks without rekordbox data. At most 24 new sectors are measured per pass.
- One column is 3/75 s (40 ms). The line is at column 20 of 65. The wave is 5 dots high at most; the beats are the dots above it, two for the first beat of a bar.
- **Text drawn as text loses its first characters to Pioneer's icons** (one on the play screen, two in lists). The emulator did not show that before. So the cue list and the short messages are drawn here as dots too.
- Phrases: `PSSI` in `ANLZ0000.EXT`, scrambled from its 19th byte on since rekordbox 6. Up to 84 phrases, read by cue_points along with the cues.
- The code runs in the display task, which is needed at start-up: the pool is in `GATED_BOOT_POOLS`.
