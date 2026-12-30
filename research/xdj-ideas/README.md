# Which XDJ display and workflow features fit the CDJ-350?

**Status:** the first three ideas are built in [List view 0.22](../../archived-builds/list-view-0.22/README.md), emulator only; the rest is on paper. **Updated:** 25 December 2026

## Answer

Yes, mostly in browsing. The best fits show BPM or key in the track list, mark tracks that match the playing key, and put sorting on a button. Artwork and anything that needs a touch screen or a network do not fit. Waveforms do, as small ones: this was corrected on 29 December, see [display dots](../display-dots/README.md).

The CDJ-350 shows two rows of text, 13 characters at a time (longer text scrolls), plus fixed symbols.

## Worth building, in this order

Effort is an estimate from reading the code.

| # | Feature | On the XDJ | On the CDJ-350 | Effort |
| --- | --- | --- | --- | --- |
| 1 | BPM or key in the track list | list columns | in front of the title: `128 Fame` when sorted by BPM, `8A Fame` when sorted by key | small to medium |
| 2 | Key match | matching keys turn green | `=` in front of tracks whose key fits the playing track | small, after 1 |
| 3 | Sort from a button | MENU opens the sort menu | hold BPM LOCK and tap DISPLAY: DEFAULT, BPM, KEY | small |
| 4 | Load lock | LOAD LOCK setting | UTILITY item that refuses a load while a track plays | small |
| 5 | Memory cues with countdown | bars and beats to the next cue | a track page such as `CUE 12.3 BARS`; hold BPM LOCK and tap TRACK SEARCH to step through the cues | medium to large |
| 6 | Track filter | filter by BPM, key or tag | show only tracks near the playing BPM, in a matching key or both; hold BPM LOCK and tap BACK (written, planned for Cue points 0.29) | medium |
| 7 | Slip mode | track runs on silently during a loop or scratch | port of the CDJ-850 mod | large |
| 8 | Emergency loop | 4-beat loop if the next track cannot play | same, when the stick stops delivering | medium, risky to get wrong |

## Why these look possible

- **1 and 2:** the browse mod already rewrites list titles to add `*` to played tracks, and already looks up BPM and key for each track to sort them.
- **3:** sorting already works but sits in UTILITY > SORT. BPM LOCK is already a shift key in Experimental 0.17 and later. The combinations with DISPLAY and TRACK SEARCH are not used by our mods; this still has to be checked against the original firmware.
- **5:** the CDJ-350's firmware contains code that handles rekordbox's memory cue data (`PCOB`), but the player offers no memory cues. Whether the cues reach the player is not known.
- **7:** the mod exists for the CDJ-850 only and its author still calls it a prototype.

## Already on the CDJ-350

| XDJ feature | Where |
| --- | --- |
| Letter jump | hold the rotary for 1 second in a list sorted by name |
| Text search | SEARCH in the browse menu |
| Playing history | HISTORY in the browse menu |
| Tag list | near match: PLAYLIST adds a track to a playlist on the stick |
| End-of-track warning | the position bar flashes from 30 seconds, faster from 15 |
| Key, exact BPM, rating, played marks, quantize, beat jump | our builds |

## Does not fit

| XDJ feature | Why |
| --- | --- |
| Artwork, touch preview, needle search | too few dots, no touch |
| Phase meter against the other deck, beat sync, shared stick | no network between decks. The CDJ-350's own beat display shows only its own track |
| Hot cue pads | no spare buttons |

## What it rests on

Read, not tested:

- [XDJ-1000 manual](https://archive.org/download/manualsonline-id-710763a7-8b0f-4c63-949a-174dae893e85/710763a7-8b0f-4c63-949a-174dae893e85.pdf): display p.13, key match, sort menu, tag list and history pp.24-30, slip and emergency loop pp.19-22
- [XDJ-RX3 manual](https://www.fullcompass.com/common/files/86723-XDJRX3UserGuide.pdf): track filter p.40, load lock pp.42-43, cue countdown p.25
- [CDJ-350 manual](https://la-bs.com/Objets/CDJ-350_me.pdf): display p.15, browsing p.19, playlists p.20
- [CDJ-350 firmware notes](https://github.com/FruityLemonade/cdj-850-emulator/blob/main/docs/cdj350.md), the source of the `browse`, `beat_jump` and `loop_roll` mods, and stock 1.14 unpacked

## Not known yet

- How readable a BPM in front of the title is with 13 characters.
- Whether rows that are not selected also scroll.
- Whether memory cues reach the player.

## Next step

Build 1, 2 and 3 together as one test firmware for the emulator.
