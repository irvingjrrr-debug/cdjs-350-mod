# What do other CDJ-350 owners report, and does it change our plan?

**Status:** answered. **Updated:** 25 December 2026

## Answer

The Standard mods work on real CDJ-350s. Two owners say so, one after about 8 hours of use. Neither report covers the Experimental mods, nor the files built in this project.

## Reports from real decks

| Who | Build | Result |
| --- | --- | --- |
| yuri-861, [GitHub issue 2](https://github.com/FruityLemonade/cdj-350-mods/issues/2), 28 and 30 November | 1.15, then 1.16, from the web patcher | Two clean installs. Loops, track info, played markers and sorting work. FLAC was not part of this test. |
| metalhguitarist, [Reddit](https://www.reddit.com/r/PioneerDJ/comments/1y4k0uw/flac_quantize_2decimal_bpm_more_on_the_cdj350_emu/), early December | patcher build of that week | About 8 hours on one deck. FLAC (16-bit, 44.1 kHz), loops, sorting, markers, MP3, WAV, AIFF and CD work. A delay of up to a second when holding SEARCH and scrubbing fast. |

What this does not prove:

- The loop code [changed on 18 December](https://github.com/FruityLemonade/cdj-850-mods/commit/ca24318), after both reports. Our 0.15, 0.16 and 0.17 have the newer code.
- Our files were compiled with GCC 13.2, the author's with 15.3, so they are not the tested files.
- Nobody reports a return to stock 1.14 on a real deck. The author says it is possible.

## Statements checked in the firmware

Read in stock 1.14 with [Ghidra](../ghidra/README.md).

| Statement by the mod author | What the code does |
| --- | --- |
| "You need to increase the version number" to go back to stock | Not needed. The deck skips a file only if its version matches the installed one (first digit and last two). Pioneer's own 1.14 installs over 0.15, 0.17, 1.15 or 1.16. |
| "The recovery mode is left untouched" | True, but it is not a way out of every crash. The boot program starts recovery only when the checksum of the main firmware is wrong, and it reads no buttons. A mod with a good checksum that crashes at start-up never reaches it. |

The update keys (USB + RELOOP/EXIT) are handled by the main firmware. The mods' hooks step aside in that mode, so a mod that only fails while playing should still leave the update keys working. This is read from the code, not tested.

## Problems from the other threads

| Problem | Likely meaning for us |
| --- | --- |
| [Set up chaos](https://www.reddit.com/r/PioneerDJ/comments/x54p7w/cdj_350_set_up_chaos/): firmware 1.01 shows NO USB with several sticks, and the update bar does not move | The thread has no solution. Pioneer's [change history](https://www.pioneerdj.com/-/media/pioneerdj/downloads/firmwares/players/cdj-350/cdj-350-firmware-change-history-ver114-en.pdf) added some USB 3.0 sticks in 1.04 and more in 1.14, so a USB 3.0 stick on old firmware is a good suspect. Update an old deck with a plain USB 2.0 stick, FAT32, or from a CD. |
| [cdj 350's](https://www.reddit.com/r/PioneerDJ/comments/1d9covd/cdj_350s/) | Buying advice only. Nothing technical to use. |

The same change history says USB 3.0 sticks run at "USB 2.0 full speed", which supports the 1.2 MB/s limit in [hardware.md](../../docs/hardware.md).

## Wishes worth taking over

| Wish | State |
| --- | --- |
| LOOP DIVIDE should resize the active loop | Already in Experimental 0.17 |
| Mark a track as played after 1 minute instead of 20 seconds | Small: one number, `PLAYED_MS` in `mods/browse/cdj350/payload/browse.c` |
| TRACK SEARCH steps through memory cues | New work |

## Not known yet

- Other issues on the author's GitHub pages: the issue lists could not be read today.
- Whether the search delay also happens on stock firmware.

## Next step

Test a mod that crashes on purpose in the emulator, to see exactly when the update keys still work.
