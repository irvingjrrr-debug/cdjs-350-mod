# Right song after SORT

**Status:** in [Wave view 0.32](../../../builds/wave-view-0.32/README.md), emulator only. **Updated:** 30 December 2026

**The fault.** A song plays from a rekordbox list, SORT is changed, and a song is picked from that list. The display shows the picked title, but the deck plays the song that stood on that row before. Seen in the emulator in Standard guarded 0.27 and Wave view 0.31.

**Why.** Pioneer's code keeps two memories of the list a song came from, and neither knew about the new order:

1. The player's own copy of the list. Its check (0x0C0B10C8) compares the request, but not the word in which our sorting stores the order. `browse_track_cache` now marks the copy as empty when the order or filter changed, and has it made again from the list on the display
2. The songs already known by row number, around the loaded one (0x0C03767E). `browse_known_tracks` (pool 0x0C037700) drops them once when the copy was made again. Without this second part the neighbours never load and the next pick can hang

NEXT and PREVIOUS now follow the filtered list too. If only SORT is changed and nothing is picked, they stay in the order the song was loaded from.

`right-song.patch` needs list-view, match-filter and light-tick before it. It does not fit Standard, which has another version of the sorting code.

**Tests.** `tests/order.py` compares the title on the display with the beat that is played, `tests/listorder.py` does the same by song number in a list of 600 songs. They use the paths and helper files of the machine they were written on. The patch also adds a unit test.
