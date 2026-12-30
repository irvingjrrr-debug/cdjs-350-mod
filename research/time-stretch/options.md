# Which time-stretch method should the CDJ-350 get?

**Status:** answered, not built. **Updated:** 25 December 2026

## Answer

Write our own **tuned WSOLA**. It is the only good option here that looks light enough for the deck, and it was far cleaner than Pioneer's method at every tempo tested.

élastique is not available for this project. It is a commercial product from zplane: a licence buys [ready-made libraries and example code](https://licensing.zplane.de/licensing), the price is on request, and no hobby licence is listed. Nothing suggests a version for the CDJ-350's processor. I found no open copy on GitHub.

## The élastique family

| Version | Made for |
| --- | --- |
| Pro | [best quality](https://steinberg.help/nuendo/v8/en/cubase_nuendo/topics/time_stretch_and_pitch_shift_algorithms/time_stretch_and_pitch_shift_algorithms_elastique_r.html) for full mixes, with an option that keeps voices natural when the pitch changes |
| Efficient | less processor load, lower quality than Pro |
| Soloist | single voices or instruments, not full mixes |

The [DAW overview](https://www.widebluesound.com/blog/top-daws-and-their-time%E2%80%91stretch-algorithms-2025/) lists élastique in most big music programs, including Ableton Live, Cubase, FL Studio and Reaper. It is a vendor blog and names no sources for its quality claims.

The [video](https://www.youtube.com/watch?v=ZR6IU7KgUPU) is a Reaper test from 2017 that stretches sounds to four times their length. That shows up faults well, but DJ tempo changes are much smaller. Only its title, description and chapters could be read, not what is said in it.

## Open methods, measured

Same generated sounds as the [first test](README.md), with a slightly more forgiving tone measure, so the stock figures are a little higher here. For tones, higher is cleaner; the range covers -6, +3, +6 and +10%.

| Method | Chord, dB | Bass, dB | Clicks lost or doubled | Work on a computer | Licence |
| --- | --- | --- | --- | --- | --- |
| Pioneer's own | 8 to 13 | 13 to 21 | 6 | | |
| WSOLA, decks4all's settings | **-5** to 32 | 33 to 48 | 0 | | GPL 3 |
| **WSOLA, tuned** | 34 to 38 | 73 to 76 | 0 | lowest | our own code |
| [SoundTouch](https://www.surina.net/soundtouch) | 32 to 35 | 28 to 30 | 0 | 1x | LGPL |
| [Signalsmith Stretch](https://github.com/Signalsmith-Audio/signalsmith-stretch) | 39 to 54 | 63 to 76 | 0 | | MIT |
| [Bungee](https://github.com/bungee-audio-stretch/bungee) | 51 to 55 | 55 | 0 | 4x | MPL 2 |
| [Rubber Band](https://breakfastquay.com/rubberband/license.html), best mode | 63 to 66 | 67 to 69 | 0 | 19x | GPL or paid |

"Work" is the number of processor instructions for the same nine seconds, with SoundTouch as 1x. Only three were counted. "Lowest" for tuned WSOLA is an estimate from its 5 million multiply-adds a second for one channel.

Full table: [compare-results.txt](bench/compare-results.txt). Script: [compare.py](bench/compare.py).

## What fixed the +3% problem

The first WSOLA test did badly at +3% because its slices were too short. Slices of 1,536 samples (35 ms) instead of 1,024, with a wider search, fixed it. Searching at quarter resolution first, then fine, cost no measurable quality.

## Why not Bungee or Rubber Band

Bungee sounds cleaner and is the best open choice for a Raspberry Pi or Mac player. On a computer it already needs about 76 million instructions a second for one channel, using instructions that handle several numbers at once. The CDJ-350 has none of those and runs at 200 MHz, so stereo would very likely not fit beside everything else. Rubber Band is heavier still.

## Listen

listen/ has the same small generated beat at -6% and +6% with Pioneer's method, tuned WSOLA, Bungee and Rubber Band.

## Not known yet

- How tuned WSOLA sounds with real music. Generated sounds do not settle that.
- Its true cost on the CDJ-350's processor.

## Next step

Compare the same methods on five or six of your own tracks, then write the WSOLA module in C and count its cost in the emulator.
