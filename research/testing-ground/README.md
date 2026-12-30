# Where should new features be tested?

**Status:** proposed. **Updated:** 25 December 2026

## Answer

Four stages, cheapest and safest first. A feature moves on only when it passes.

| Stage | What it answers | Ready? |
| --- | --- | --- |
| 1. Mac bench | Does the algorithm sound right? | Started, for time-stretch |
| 2. Emulator | Does the deck boot, play and go back to stock? | Yes |
| 3. Timing model | Is it fast enough, and does it use memory safely? | The tool exists for the CDJ-850 and has been used by its author on the CDJ-350 |
| 4. Spare deck | Is it true on real hardware? | Needs hardware |

The emulator is not a stopwatch. It does not model how long memory takes, and playback falls behind above about +30% tempo even with stock firmware.

## The spare deck

- A second CDJ-350 that is allowed to break, not one you play on.
- A way to rewrite its flash chip directly. The deck only starts its recovery program when the firmware's checksum is wrong, so a mod that crashes at start-up has no known button rescue. The chip or connector to use still has to be identified on the board.
- A copy of its flash, taken before the first mod.
- An audio interface to record the output.

## What to measure on stock first

| Test | How |
| --- | --- |
| Power on to ready | film the display |
| Track load to first sound | record output and button click |
| Cue and loop jump | same |
| USB reading speed | large WAV on a slow and a fast stick |
| MASTER TEMPO at +3, +6 and -6% | record the test clicks and chord |

Repeat each five times and note the middle value. Without these numbers there is no way to tell whether a mod made the deck faster.

## Next step

Record the MASTER TEMPO test on your current deck with its original firmware. It needs no mod and carries no risk.
