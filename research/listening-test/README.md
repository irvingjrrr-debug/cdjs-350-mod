# Time-stretch and stems on the owner's own tracks

**Status:** both rounds rated by the owner; "Bass apart" won round 2. **Updated:** 25 December 2026

Tested on 30-second vocal passages (20 seconds for stems) from ABBA "Lay All Your Love On Me", Arthur Russell "You And Me Both", Crazy Gang "Every Sunday", David Bowie "Fame" and "Let's Dance", and Erika de Casier "Miss".

## Round 1: what the owner heard

Verdict on a test firmware: **"Not yet, improve it first"**.

| Average stars (of 5) | 6% faster | 6% slower |
| --- | --- | --- |
| Pioneer | 4.2 | 3.0 |
| Improved WSOLA | 4.6 | **2.3** |
| Bungee | 5.0 | 3.8 |

- **Slowing down is the problem.** ABBA and Crazy Gang got 1 star, with doubled hits, smearing and a rough voice. The jump measurements below had predicted the opposite, so they are not enough to judge a method.
- **Stems:** usable for ABBA, Arthur Russell and both Bowie tracks, "only for some tracks" for Erika de Casier, not for Crazy Gang.
- **Overlap:** no difference on ABBA and Arthur Russell. On Crazy Gang 4, 8 and 16 got 2, 3 and 4 stars, so use 16 for difficult tracks.

A few versions had no stars and are left out of the averages: Pioneer on "Let's Dance" slower, the new method on Arthur Russell faster. One listener, versions labelled.

## Round 2: two new versions for slowing down

[Details and code](round-2/README.md). They are in the player as "One piece" and "Bass apart".

| Stars at 6% slower | Fame | ABBA | Crazy Gang | Miss | Average |
| --- | --- | --- | --- | --- | --- |
| Pioneer | 5 | 2 | 3 | 3 | 3.3 |
| One piece | 5 | 3 | 4 | 4 | 4.0 |
| **Bass apart** | 5 | 4 | 4 | 4 | **4.3** |
| Bungee | 5 | 4 | 4 | 4 | 4.3 |

On ABBA, the owner picked Bass apart as the favourite but still heard some doubled hits. It is now in [a test firmware](../../builds/bass-apart-0.18/README.md) for the emulator.

## Time-stretch measurements

Pioneer's method and WSOLA both play the music untouched and jump a few milliseconds now and then. What you hear is how well the two sides of each jump fit.

| All six passages | Pioneer | WSOLA, first tuned version | WSOLA, improved here |
| --- | --- | --- | --- |
| Badly fitting jumps a minute at -6% | 202 | 88 | **54** |
| at +3% | 138 | 46 | **21** |
| at +6% | 203 | 98 | **56** |

- **The improved version** waits for a good moment to jump, and does not jump over a hit. It searches less often than the first version, so it should need no more computing power.
- **Largest gain:** "Let's Dance" and "Miss", where most of Pioneer's jumps fit badly and few of the new ones do.
- **ABBA stays hard.** With so many layers, 6 in 10 jumps still fit badly at +3 and +6%, against more than 9 in 10 for Pioneer.
- **Lost or doubled hits are rare for every method** on this music, unlike in the earlier test with bare clicks.
- **The average sound spectrum hardly differs** between Pioneer and WSOLA. The difference is at the jumps, so it may be subtle on some tracks.

"Badly fitting" means a match below 0.5, where 1 is identical. WSOLA is built to raise that number, so your ears decide, not this table. Bungee and Rubber Band work differently and have no such jumps.

## Stems with Gabox FV4

The vocal model `voc_fv4` ran on all six. The instrumental is the original minus the vocals.

| Difference in the vocals compared with overlap 16 | Overlap 4 | Overlap 8 |
| --- | --- | --- |
| ABBA | -34 dB | -40 dB |
| Arthur Russell | -35 dB | -40 dB |
| Crazy Gang | -19 dB | -28 dB |

Lower means closer. Differences of -35 dB and below are very unlikely to be audible. **Use overlap 8**; 16 takes twice the work and is only worth trying on tracks like Crazy Gang. The other three were compared at 4 and 8 only, and differ by -35 to -39 dB.

This shows how steady the result is, not how clean the split is. There are no original stems to compare with, so that needs a listen.

The test ran on a cloud computer without a graphics chip, so its times say nothing about your Mac.

## Player with feedback form

Stretch and stems listening test, private to the owner. Answers are stored in the page, in the collection `answers`, one entry per track and test. Page source and clip script: `player/`.

## Clips

In `clips/`, each part separated by a short silence:

- `stretch_<track>.mp3`: original, then +6% with Pioneer's method, improved WSOLA, and Bungee
- `stems_<track>.mp3`: original, vocals, instrumental
- `overlap-4-8-16_crazy-gang.mp3`: the vocals at overlap 4, 8 and 16

## Repeat it

- `stretch_tracks.py` and `join_quality.py`: need the work folder that `../time-stretch/bench/run.sh` makes
- `split_stems.py`: needs `audio-separator` 0.49.2; it fetches the model (913 MB) by itself
- Numbers: `join-quality.txt`, `stretch-results.json`, `stems-results.json`

Pioneer's method ran in the emulator's audio chip, not on a real deck.

## Next step

The improved WSOLA now exists as [code for the deck's processor](../time-stretch/prototype/README.md) and looks fast enough. That code is the round 1 version. If the owner picks a round 2 version, the code has to be changed to match and timed again.
