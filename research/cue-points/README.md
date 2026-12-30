# Can the CDJ-350 browse and play up to 8 rekordbox cues?

**Status:** answered in the emulator, built into [Cue points 0.29](../../archived-builds/cue-points-0.29/README.md). Not run on a real deck. **Updated:** 26 December 2026

## Answer

Yes. The cues are on the stick, but Pioneer's firmware never shows them. The mod reads them itself. Hold BPM LOCK and turn the browse knob to choose a cue, then push the knob to play from it. The jump has no gap, also to a cue minutes away.

## Where the cues are

| File on the stick, per track | Holds |
| --- | --- |
| `ANLZ0000.DAT` | hot cues A to C and the memory cues |
| `ANLZ0000.EXT` | all cues, hot cues A to H included, with names and colours |

Stock 1.14 has code for the first file only to serve other players, not for its own use. The mod reads both, puts hot cues first and fills up to 8 with memory cues.

## How it should feel in the hand

The CDJ-350 has no vibration motor, so "haptic" can only mean the knob's own clicks, the push and the BPM LOCK button. The suggestion, and what 0.25 does:

| You do | The deck does | Why |
| --- | --- | --- |
| Hold BPM LOCK | nothing yet | it is already the shift key for beat jump and sorting |
| Turn one click | opens the list on the cue you chose last | the first click never moves you by accident |
| Turn on | one click, one cue | you can count cues without looking |
| Turn past the end | stays on the last cue | the end is a fixed point, so a fast spin to the left is always the first cue |
| Push the knob | plays from the cue; with QUANTIZE on, on the next beat | same push as loading a track |
| Push again | plays from the same cue again | for repeating a drop |
| Let go | normal display, at once or 1.2 s after a push | you see what happened |
| Tap BPM LOCK alone | BPM LOCK as before | nothing is lost |

The music never stops while you look. A push that comes before the cue is loaded waits for it.

## What the display shows

```
D 4/8  READY        letter, number of cues, state
1:00 Drop           time and name
```

| State | Meaning |
| --- | --- |
| `LOAD` | being read from the stick |
| `READY` | a push jumps without a gap |
| `BEAT` | waiting for the next beat |
| `PLAY` | jumped |
| `LOOP` | not possible inside a loop; leave it first |
| `END` | too close to the end of the track |

Memory cues have the letter `M`. A cue without a name shows `HOT CUE` or `MEMORY`. A track without cues shows `NONE ON TRACK`.

## How the jump works

The deck keeps up to 32 seconds of sound in memory. A cue inside that is reached at once. For any other cue the mod reads its first 1.9 seconds beside the playing sound, for the chosen cue and the next one in the direction you turn. On the push it switches over, and the deck's own reader goes on from there.

## What it rests on

- Measured in the emulator: see the checks in [Cue points 0.25](../../archived-builds/cue-points-0.25/README.md).
- Read in the firmware with [Ghidra](../ghidra/README.md): the reader, the key and the display code. Notes for whoever changes it: [src/library/cue-points](../../src/library/cue-points/README.md).

## Not known yet

- How it behaves on a real deck, above all how fast a real USB stick loads a cue.
- Whether the choice of BPM LOCK is comfortable with one hand. On the CDJ-350 that can only be tried on the deck itself.
- Sticks exported from the owner's own collection: only test tracks were used.

## Ideas for later

- A light as a second signal, for example the CUE button blinking while a cue loads. Not looked into yet.
- Setting the deck's CUE point to the chosen cue, for example with BPM LOCK + CUE.
- Loops saved in rekordbox: by the code only their start is used, as a plain cue. Not tested.

## Next step

The owner tries 0.29 in the emulator and says what feels wrong.
