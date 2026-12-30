# Wave view 0.33

**Status:** emulator only. **Updated:** 30 December 2026

- File: `C350MAIN.UPD`, SHA-256 `8d60c528a98587f0a79351ef289dd1e6e3b67d078df9c4e849128eb122fca8b2`
- Made from: [Wave view 0.32](../wave-view-0.32/README.md), with [Scroll wave](../../src/display/scroll-wave/README.md) in place of our own waveform. GCC 13. See `recipe.txt`

## New since 0.32

- FruityLemonade's waveform under the title, seven dots high, with three zooms: 2.6, 5.2 and 10.4 seconds across
- It is on the INFO knob, after the phase meter. It stays on when the next song loads, and is off after every start
- No bar counter. The phrase countdown, the four beat blocks and the ticks on the beats are gone with it, and Pioneer's position bar is back
- BPM LOCK + TIME MODE no longer switches the view
- Short messages such as `BJUMP +4` cover the title while the waveform is on, so it stays visible

## How to try it

Double-click `Open the deck (Wave view 0.33).command`. UTILITY must say V0.33.

| Step | What you should see |
| --- | --- |
| Load a song and press PLAY | the normal display |
| Turn the knob right four clicks: BPM and key, rating, phase meter, waveform | the title, with the waveform below |
| One and two clicks further | wider zooms |
| Turn it left | back through the same pages |

## Checks, all in the emulator or a model

- Waveform: 628 of 628 columns the same as in Experimental 1.23, two songs, all three zooms
- The tester's full run: 23 of 23 passed
- Installs over stock 1.14, and stock installs back over it. Both are identical to their files and play
- Sound with the widest zoom on: 22 seconds the same sample for sample as with it off, and as in 0.32
- Load of the main processor, MP3 320 kbit/s: the waveform adds about 1 point (1.3 to 1.6 with slow memory), as in 0.32. At +16% with MASTER TEMPO and the widest zoom: 58% (82% with slow memory). These are estimates
- Song order after SORT and NEXT: 10 of 10 right
- exFAT behind the cache model: PASS
- Unit tests of the CDJ-350 mods, their waveform's own included: all pass except the two loop tests that also fail in 0.31 and 0.32, because the test lacks two helper functions
- Looked at: cue list over the waveform, messages with it on and off, loop, pause, browse list, next song, UTILITY
- The waveform and the cue list also show in the emulator version that the start files use

## Known faults and what was not tested

- A real deck, and the start files on a Mac
- The note icon in front of the title is missing while the waveform is on
- It shows nothing further ahead than the deck has read, and no beats, cues or loops
- The waveform with FLAC, WAV or CD
- The known faults of 0.32 that are not about its waveform

Code of this build runs in the audio interrupt, in the 1 ms tick and in the display task the deck needs to start. Do not put this file on a real CDJ-350. The boot guard has only been tested in the emulator.
