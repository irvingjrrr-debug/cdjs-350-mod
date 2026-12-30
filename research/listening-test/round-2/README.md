# Round 2: slowing down without doubled hits

**Status:** rated; "Bass apart" won ([ratings](../README.md)). **Updated:** 25 December 2026

## The likely cause

When slowing down, the method has to play short pieces twice. In round 1 those pieces were up to about 30 ms long, against 16 ms on Pioneer's deck, and long repeats are easier to hear as an echo or a double hit. The protection of hits also looked at the total loudness, where a loud bass can hide a snare or hi-hat. This fits what the owner marked, but it is not proven.

## The two new versions

| At -6%, average of six tracks | One piece | Bass apart: bass | Bass apart: treble |
| --- | --- | --- | --- |
| Usual length of a repeat | 14 ms | 14 ms | 7 ms |
| Longest 10% | 19 ms and up | 20 ms and up | 12 ms and up |
| Repeats per second | 4.4 | 4.2 | 7.3 |
| Repeats that contain a clear treble hit, a minute | 1 | not checked | 1 |

In round 1 the same kind of hit was caught in a repeat 4 to 26 times a minute, and 9 to 47 times with Pioneer's method. Those counts come from the finished audio, the new ones from the method's own log, so compare them only roughly.

"Bass apart" can shift bass and treble against each other by a few milliseconds.

## Repeat it

`python3 stretch_round2.py <WAV folder> <output folder>`
