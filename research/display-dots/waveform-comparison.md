# Which waveform: ours or FruityLemonade's?

**Status:** answered in the emulator, built into [Wave view 0.33](../../builds/wave-view-0.33/README.md). **Updated:** 30 December 2026

## Answer

FruityLemonade's. It shows how loud every part of the music is, where ours is a flat line between the kicks. Side by side on the same ten seconds of a song: `waveform-comparison.mp4`.

| | Ours (0.32) | FruityLemonade's (1.23) |
| --- | --- | --- |
| Height | 5 dots, plus beat ticks | 7 dots |
| Columns at the lowest height, three real songs | 79 to 85% | 4 to 5% |
| Follows the loudness (correlation, three real songs) | 0.59 to 0.73 | 0.78 to 0.82 |
| Zooms | 2.6 s | 2.6, 5.2 and 10.4 s |
| A column changes height while it moves | 0.2 to 1.3% | never seen |
| Added processor load, closest zoom | 0.8 points | 1.8 points |
| Added processor load, widest zoom | none | 4.6 points; 1.0 after our change |
| Kicks on a plain beat | clearer: 3.2 dots against 1.0 between them | 6.3 against 4.3 |
| Beats marked | yes | no |
| Switched with | BPM LOCK + TIME MODE | INFO knob |

Ours is better at one thing: single kicks and beats stand out more.

## What it rests on

- Both builds ran in cdj-850-emulator 9c3a659 with the same songs: passages from ABBA, David Bowie and Crazy Gang, and a made-up beat, loud and 14 dB quieter
- The dots were read from what is sent to the display, about 50 pictures per case. Load is an estimate, see [stress test](../stress-test/README.md)
- **Compare load only while the same amount of music is being decoded.** Reading ahead changes it by more than any waveform does; the first figures here were wrong for that reason

## Not known yet

How either looks on a real CDJ-350's display.
