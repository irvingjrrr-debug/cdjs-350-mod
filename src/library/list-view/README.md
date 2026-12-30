# List view

**Status:** in [List view 0.22](../../../archived-builds/list-view-0.22/README.md). **Updated:** 26 December 2026

BPM or key in front of list titles, a key-match mark, and sorting on BPM LOCK + DISPLAY.

- `list-view.patch`: the changes to the browse, beat_jump and info_order mods of cdj-850-mods, with unit tests. Apply it after `archived-builds/experimental-0.17/mod-changes.patch` and `src/audio/bass-apart/quant_loops.patch`, on commit cd16c87.
- `match-filter.patch`: the BPM match mark and the track filter, with unit tests. Apply it after 0.28's recipe lines; it also applies after `../cue-points/cue-first.patch`. In [Cue points 0.29](../../../archived-builds/cue-points-0.29/README.md).
- `build.sh`: builds the firmware with Bass apart's `build.py`. Its paths belong to the cloud workspace and need changing elsewhere.
- `tests/`: the emulator scripts that walk through the lists (same remark about paths).

The player keeps its own copies of the list a track was loaded from, for TRACK SEARCH. They reach the same sorting code with 2 or 3 in the third byte of the selection word; the list on the display has 1. Earlier builds mixed them up, so a playlist stopped re-sorting once one of its tracks played.

## BPM match and track filter (match-filter.patch)

A mark in front of a title compares the track with the loaded one: `=` the key fits, `:` the BPM fits, `+` both. A BPM fits within 6% of the BPM that is playing, tempo slider included.

Hold BPM LOCK and tap BACK for FILTER BPM, FILTER KEY, FILTER BOTH and FILTER OFF. The filter works on every track list of a rekordbox stick, together with the sorting, and is off after power-on.

- The loaded track always stays in the list. If a list has no track that fits, it stays whole and the display says NONE FIT.
- A filter the loaded track has no BPM or key for is skipped. Without a loaded track the display says NO TRACK.
- About 0.3 seconds after another track is loaded, the open list is compared with that one and starts at the top. This also happens while someone is scrolling, if the deck moves on to the next track by itself.
- Moving the tempo slider changes the marks at once, but the list only at the next filter step or load.
- TRACK SEARCH follows the filtered list the track was loaded from. The player looks for its place by position, and its copy can store the rows in another order, so `follow_open` matches rows by their place in the whole list.
- Pressed on the play screen while a long title scrolls, the message mixes with the title for a moment.

**Checked in the emulator only (26 December 2026), with cue-first.patch in the build:** 12 combinations of filter and order on a 608-track playlist match the song data exactly, TRACK SEARCH follows the filtered list, tester 23 of 23, install and back to stock. Unit tests: 102 passed, 3 skipped. NONE FIT, NO TRACK and the tempo slider were checked in the unit tests only.

**Cost at 16 ns per instruction (an estimate of a slow real deck):** filtering 608 tracks while an MP3 plays takes about 2 seconds, as sorting does in 0.28. Up to 12 seconds were seen just after a tempo change, in 0.28 as well. No underruns and no gaps in the sound apart from the change to the next song, which 0.28 has too. Tools: `tests/filter_cost.py`, `tests/filter_lists.py`.
