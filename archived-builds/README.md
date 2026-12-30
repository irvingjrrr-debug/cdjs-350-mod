# Archived builds

**Not for a real CDJ-350.** These builds are faulty or replaced, and the first real-deck test doesn't need any of them. The ones in use are in [builds](../builds/). **Updated:** 30 December 2026

Nothing was deleted or changed. Each folder is complete, its start file still opens it in the emulator, and newer recipes still take parts from here. To bring one back, move its folder to `builds/`.

## With the exFAT fault

Their exFAT code is the kind that [froze a real CDJ-850](../research/failed-mods/README.md) when an exFAT stick was plugged in. This was read in the source and has not happened on a CDJ-350. The emulator doesn't show it.

| Build | Also wrong with it | Replaced by |
| --- | --- | --- |
| [experimental-0.16](experimental-0.16/README.md) | wrong speed beyond about 40%, 128 KB exFAT sticks and the rear-port drive don't open, no boot guard | 0.17 |
| [experimental-0.17](experimental-0.17/README.md) | no boot guard. Newer recipes use its `mod-changes.patch` | 0.19 |
| [bass-apart-0.19](bass-apart-0.19/README.md) | no boot guard; the new MASTER TEMPO doesn't play in loops | 0.20 |
| [bass-apart-0.20](bass-apart-0.20/README.md) | no boot guard; the new MASTER TEMPO stops at -16% | 0.21 |
| [bass-apart-0.21](bass-apart-0.21/README.md) | no boot guard | 0.22 |
| [list-view-0.22](list-view-0.22/README.md) | no boot guard; jumps and loops drift off the beat | 0.23 |
| [in-time-0.23](in-time-0.23/README.md) | nothing more that matters | 0.25 |
| [cue-points-0.25](cue-points-0.25/README.md) | the cue list mixes with a long scrolling title | 0.28 |
| [list-view-guarded-0.26](list-view-guarded-0.26/README.md) | jumps and loops drift off the beat, as in 0.22 | 0.23 |
| [cue-points-0.28](cue-points-0.28/README.md) | cues load slowly on a slow processor | 0.29 |
| [cue-points-0.29](cue-points-0.29/README.md) | the cue list and messages lose their first characters | 0.30 |
| [wave-view-0.30](wave-view-0.30/README.md) | nothing more that matters | [0.31](../builds/wave-view-0.31/README.md), which has the fix |

## Replaced, without that fault

| Build | Why it is here | Replaced by |
| --- | --- | --- |
| [standard-0.15](standard-0.15/README.md) | no boot guard, otherwise the same mods | [0.27](../builds/standard-guarded-0.27/README.md) |
| [bass-apart-0.18](bass-apart-0.18/README.md) | no boot guard; the new MASTER TEMPO doesn't play in loops | 0.19 |
