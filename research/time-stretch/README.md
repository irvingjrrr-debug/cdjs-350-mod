# Can MASTER TEMPO sound better?

**Status:** "Bass apart" chosen by ear and running in a test firmware, emulator only. **Updated:** 25 December 2026

## Answer

Yes. Pioneer's method on this deck looks very simple: it repeats or drops a fixed slice of about 15.6 ms, without looking for a place where the sound matches. Short hits can vanish when you speed up, or play twice when you slow down.

## Measurements

Pioneer's audio program from firmware 1.14, run in the emulator's model of the audio chip, against two other methods.

**Steady tones.** How far the wanted notes stand above added noise, in dB. Higher is cleaner.

| Four-note chord | Stock | WSOLA (decks4all's settings) | Rubber Band |
| --- | --- | --- | --- |
| no change | 68 | 69 | 69 |
| +3% | 9 | **-4** | 62 |
| +6% | 9 | 27 | 35 |
| -6% | 9 | 27 | 31 |
| +10% | 5 | 17 | 38 |

**Short clicks, four per second for 3 seconds.**

| Tempo | Expected | Stock | WSOLA | Rubber Band |
| --- | --- | --- | --- | --- |
| +6% | about 13 | 11, one missing | 13 | 13 |
| -6% | about 11 | 14, three doubled | 11 | 11 |
| +10% | about 13 | 11, two missing | 13 | 13 |

WSOLA looks for the best-matching spot before joining two pieces. It is not better everywhere: at +3% it did worse than stock on the chord, so its settings need work before it is used.

Raw numbers: [results.txt](bench/results.txt). The bass rows there are not a fair ranking, because the measure punishes a tiny pitch drift as if it were noise. To repeat the test: `bench/run.sh <emulator folder> <work folder>`.

## Where a better version would run

- **Audio chip:** little room. Pioneer's program already fills 3,824 of 4,096 words, so new code would have to replace the old stretch.
- **Main processor:** more room, and floating point. It would stretch the audio first and send it to the audio chip at normal speed. A [prototype](prototype/README.md) needs about 4 to 8% of it. The hard part is that loops, cues and the time display assume the audio chip does the stretching.

Rubber Band's best mode is meant for much faster processors, so it is a reference here, not a candidate.

## Not known yet

- Whether a real deck behaves exactly like the emulator. A recording of a real CDJ-350 with MASTER TEMPO on would settle it.
- How it sounds to you: real music is measured in [the test on your tracks](../listening-test/README.md), with clips.

## Next step

The version that won [round 2](../listening-test/round-2/README.md), "Bass apart", now plays inside [a test firmware](../../archived-builds/bass-apart-0.18/README.md). It needs about 19 to 24% of the main processor, more than the first prototype. What is left is a listen in the emulator, loops, and a real deck.

Earlier: 
A tuned WSOLA now does well at every tempo tested, including +3%. See [the comparison of methods](options.md), which replaces the WSOLA column above, and [the test on real tracks](../listening-test/README.md), which improved it further.
