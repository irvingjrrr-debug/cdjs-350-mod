# Lean tempo

**Status:** in [Wave view 0.32](../../../builds/wave-view-0.32/README.md), emulator only. **Updated:** 30 December 2026

The same MASTER TEMPO as [In time](../in-time/README.md), with less work for the processor and 2.5 KB less memory in the whole build. The sound is meant to be identical: 20 of 20 test pieces and 6 of 6 timed runs came out the same, sample for sample.

- The search for the best joint and the filters do the same sums in fewer steps
- Sound goes from the deck's buffer straight into the stretch and from there straight into the output queue; two copies in between are gone

| Main processor, +16 %, MASTER TEMPO on | 0.31 | 0.32 |
| --- | --- | --- |
| MP3 320 kbit/s | 60 % | 54 % |
| MP3 320 kbit/s with the waveform | 62 % | 55 % |
| FLAC 24-bit | 52 % | 46 % |
| MP3 320 kbit/s with the waveform, slow memory | 86 % | 78 % |

The figures are estimates from the emulator's cache model ([how](../../../research/stress-test/README.md)), not from a deck. `mods/bass_apart/` replaces the folder of In time in a recipe.
