# Light wave

**Status:** in [Wave view 0.32](../../../builds/wave-view-0.32/README.md), emulator only. **Updated:** 30 December 2026

The waveform and phrase counter of [Wave view](../wave-view/README.md), drawn only when something changes: the next column, another song, a new grid or more read-ahead. It looks the same.

One fault is gone too: a column's level was remembered by its place in the buffer and the song's number only. A second song with the same number could have shown levels of the first. That was found in the code, never seen on the display. In 0.32, 220 of 220 columns of a second song showed its own sound.

`mods/wave_view/` replaces the folder of Wave view in a recipe; `wave-view.patch` is still needed.
