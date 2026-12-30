# Which partition of a USB stick does the CDJ-350 use?

**Status:** answered in the emulator. **Updated:** 25 December 2026

## Answer

| Task | Stock 1.14 | Experimental 0.17 |
| --- | --- | --- |
| Play music | the first FAT32 partition | the exFAT partition, wherever it is; without one, the first FAT32 partition |
| Install firmware | the first FAT32 partition | not tried with an exFAT partition in front; worked with FAT32 first and exFAT second |

The deck never shows a second partition. If the first FAT32 partition holds only firmware, stock shows `NO DATA`, even when another partition has music.

So a stick that keeps firmware and music apart needs the FAT32 firmware partition first and the music on exFAT, and only 0.17 can play that music.

## What it rests on

Measured in the emulator with MBR images of two partitions (FW = FAT32 with only a firmware file, FAT = FAT32 with music, EX = exFAT with music, 128 KB clusters):

| Layout | Stock plays | 0.17 plays | Stock installs firmware |
| --- | --- | --- | --- |
| FW, EX | nothing, `NO DATA` | EX | yes |
| EX, FW | nothing, `NO DATA` | EX | yes |
| FW, FAT | nothing, `NO DATA` | nothing, `NO DATA` | yes |
| FAT, FW | FAT | FAT | no, `ERROR` |
| FAT, EX | FAT | EX | not tried |
| EX, FAT | FAT | EX | not tried |

0.17 also installed stock 1.14 from the layout FW, EX. Every completed install matched the update file byte for byte.

## Not known yet

- Whether a real deck behaves the same.
- GPT sticks with several partitions, and which of two exFAT partitions 0.17 opens.

## Test Stick

**Since 26 December 2026** it has one FAT32 partition (MBR, TEST STICK) with Original 1.14 (record). The layout below no longer exists on it.

Partitioned on 25 December 2026 (4 GB, MBR). It held none of the owner's files before.

| Partition | Format | Size | Clusters | Holds |
| --- | --- | --- | --- | --- |
| 1 FIRMWARE | FAT32 | 500 MB | 4 KB | Candidate 0.14 `C350MAIN.UPD`, a read me and three versions to swap in (record) |
| 2 MUSICEXFAT | exFAT | 1.83 GB | 32 KB | two test tracks, NYE playlist |
| 3 MUSICFAT | FAT32 | 1.70 GB | 4 KB | the same music |

Expected on a deck: firmware installs from FIRMWARE, 0.17 plays MUSICEXFAT, and stock shows `NO DATA`. No deck opens MUSICFAT while FIRMWARE comes first; it is for the emulator.

Played from copies of the files in the emulator on the Mac (first ten tracks): MUSICFAT passed on all four firmwares, MUSICEXFAT passed on 0.17. An image with the same three partitions and files installed 0.14, 1.14, 0.15 and 1.14 again on an emulated deck. The stick itself was not booted, and its 32 KB clusters do not exercise the 128 KB fix.

## Next step

Try a stick with several partitions on a real deck. Test Stick no longer has them.
