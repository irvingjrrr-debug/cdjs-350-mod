# Can the CDJ-350 run the new stretch fast enough?

**Status:** answered by calculation, not on a real deck. **Updated:** 25 December 2026

**This is the round 1 version, which the owner rated below Pioneer's when slowing down.** Two new candidates are in [round 2](../../listening-test/round-2/README.md). The winner, "Bass apart", is now [written for the deck](../../../src/audio/bass-apart/README.md).

## Answer

Yes, with room to spare. The improved WSOLA needs about 4 to 8% of the main processor. The deck uses roughly 35 to 50% while it plays an MP3 with MASTER TEMPO on, so about 40 to 57% together.

| Six of the owner's tracks, tempo -16% to +16% | Expected memory speed | Memory twice as slow |
| --- | --- | --- |
| Average load | 4 to 6% | 6 to 8% |
| Slowest single step (one per 17.4 ms) | 2.3 ms, 13% | 3.2 ms, 18% |
| The deck already, playing an MP3 | about 35% | about 50% |

It needs 4 KB for code, 28 KB for sound in memory and about 4 KB of stack.

## Does it still sound like the clips?

It uses whole numbers only, because the other mods are built without floating point. On the six passages it does as well as the version in the clips: 53, 19 and 60 badly fitting jumps a minute at -6, +3 and +6%, against 54, 21 and 56. The test tones and clicks come out clean at -6, +3, +6 and +10%.

## How the time was worked out

- The code was built for the deck's processor and run in a small simulator, `sh2a_time.c`. Its output matches the PC build sample for sample.
- The simulator counts on the slow side: one instruction at a time although the chip can start two, and empty caches before every step.
- The memory delay is an estimate from the SDRAM type in the service manual (16-bit, 66 MHz). That is why the table also shows twice the delay.
- The deck's own load comes from 20 seconds of MP3 playback of stock 1.14 in the emulator, counting instructions and cache misses, with the same charges. One generated test track, one bitrate.

## What is still open

- **Fitting it in.** The audio chip does the stretching today, and loops, cues and the time display count on that. This is the hard part, and it is not started.
- **Timing between tasks.** A step takes longer than the 1.9 ms between two blocks for the audio chip, so it has to run in the background with at least one finished step in reserve. A tempo change would then be heard some 20 to 35 ms later.
- **A real deck.** Only a measurement there proves the speed.

Nothing here is in a mod or a firmware. Whether it goes into one is the owner's decision after [listening](../../listening-test/README.md).

## Files

- `stretch.c`, `stretch.h`, `fade.h`: the prototype
- `run.sh`: builds it, compares both builds and measures the time; results in `timing.txt`
- `quality.py`: compares it with the version in the clips
- `deck_load.py`, `deck_load_sum.py`: the measurement of the deck's own load
