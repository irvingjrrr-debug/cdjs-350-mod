# Scroll wave

**Status:** in [Wave view 0.33](../../../builds/wave-view-0.33/README.md), emulator only. **Updated:** 30 December 2026

FruityLemonade's waveform for the CDJ-350, in place of [ours](../light-wave/README.md). Why: [the comparison](../../../research/display-dots/waveform-comparison.md).

- `mods/waveform/`: from [cdj-350-mods](https://github.com/FruityLemonade/cdj-350-mods/tree/8a44cc9/mods/waveform) 8a44cc9 (Experimental 1.23), GPL-2.0-or-later. Three changes, listed at the top of `waveform.c`: it isn't drawn again for read-ahead that is out of view, it starts afresh with every loaded song, and it tells `dot_text` when it is on the display.
- `mods/dot_text/`: what is left of our Wave view. It draws the cue list and the short messages as dots. A message covers the title while the waveform is on, else row 2.
- `shared.patch`: the INFO knob shared with info_order (`c350_info`, also theirs), and two questions to c350_ui and cue_points. Apply it after `match-filter.patch`, in place of `wave-view.patch`.
- `tests/`: the scripts behind the comparison, with paths of the cloud workspace.

Gone with our own waveform: the bar and phrase counter, the beat blocks in the position bar, the ticks on the beats, and BPM LOCK + TIME MODE.

Both mods run in the display task, which is needed at start-up: their pools are in `GATED_BOOT_POOLS`.
