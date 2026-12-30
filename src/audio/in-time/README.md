# In time: jumps and loops stay on the beat

**Status:** in [In time 0.23](../../../archived-builds/in-time-0.23/README.md), emulator only. **Updated:** 26 December 2026

## The fault

After a jump the new MASTER TEMPO (Bass apart) needs about 55 ms before stretched sound is ready. Until then the original plays at normal speed. At -6% it is then 3 ms too far, at ±16% about 9 ms. Up to 0.22 this was made good slowly, at 0.9%, and never more than 10 ms of it. Quick jumps in a row added up.

## The fix

1. The interrupt counts every 1.9 ms block that plays at the wrong speed. Nothing assumes 55 ms.
2. The stretched sound starts where the music must be by then, not where the original stopped. The stretch joins the two as it joins any two pieces, away from drum hits where it can.
3. The deck's own playing position waits, or goes two blocks at a time, until it agrees. The next jump then counts from the right place.
4. What can't be joined at once is made good at 0.9%, or 3% from 10 ms on.

A click inside the first 55 ms can still be early or late by up to the numbers above (about 20 ms at -38%).

## Smaller faults fixed with it

| Fault | Where | Since |
| --- | --- | --- |
| Beat jump rounded each jump to a block, about 1 ms, and forgot it | `beat_jump` | the mod itself |
| A loop moved with beat jump could lose its name on the grid. It then ran in whole frames and drifted about 10 ms a pass | `beat_jump`, `quant_loops` | the mod itself |
| A resized loop forgot the part of a block its pass began with, and could be shifted by 1 to 6 blocks if resized right after its start | `quant_loops` | the mod itself |
| After jumping back while far ahead in memory, the stretch waited for up to a third of a second | `bass_apart` | 0.18 |

## Files

- `mods/bass_apart/`: the whole mod, a changed copy of the one in `../bass-apart/`, which older builds still use
- `in-time.patch`: the changes to `quant_loops` and `beat_jump`, applied after `list-view.patch`
- `tests.patch`: for the mod project's own tests, not needed to build. Its simulated deck lacked the two functions that switch interrupts off and on, so a loop test failed on 0.23. It also adds a test for resized loops
- `tests/lock.py`: plays a track with a click on every 1/16, presses jumps and loop buttons, and records the sound
- `tests/lockr.py`: says how far the clicks are off the beat after each press (`-b` for a summary)
- `tests/cuer.py`: the same after PLAY from the cue point

The paths in the tests belong to the cloud workspace.
