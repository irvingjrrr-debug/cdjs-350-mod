# Can the CDJ-350's display show a waveform or a phrase counter?

**Status:** answered in the emulator, built into [Wave view 0.30](../../archived-builds/wave-view-0.30/README.md). Not run on a real deck. **Updated:** 29 December 2026

## Answer

Yes, both. The display is not limited to letters: the main processor sends every dot of both text rows, 13 cells of 5 x 7 dots each. That gives 65 columns by 7 dots per row. Earlier notes in this project said "no graphics"; that was wrong.

The four beat blocks fit in the position bar (30 segments, each one free).

| Seen in the owner's clips (CDJ-800MK2, account cdjtool) | On the CDJ-350 |
| --- | --- |
| Moving bars with a fixed line, in the text area | yes, in one text row |
| Four blocks under the position bar, one per beat | yes, in the position bar itself, because this glass has no second row of free segments |
| 3-band waveform in 16 greys with a track overview | no, that is an added OLED screen. The CDJ-350's dots are on or off |

## How the display gets its picture

- MAIN has its own font at `0x0C13EB3A`: 6 bytes per character, 35 dots from the lowest bit, row by row from the bottom, right to left.
- It draws both rows into `0x0C9B89F4` and `0x0C9B8A48` (6 bytes per cell, 13 cells) from the text at `0x0C9B85CC`.
- `0x0C069058`, called every 20 ms from the display task through pool `0x0C0654F4`, packs these dots with the digits and lamps into the six indicator pages. Five bytes per cell go out.
- The position bar is staged at `0x0C9B8188..8B`, last byte first. The top two bits of the last byte are the frame.
- The text itself also goes out, as a seventh message. The emulator drew that one, with letters of its own, and ignored the dots.

## Why the dots should reach a real display

- The icons (note, person, playlist, folder) exist only as dots: the text has blanks in their place. [Pioneer's manual](https://manualslib.mx/manual/71717/Pioneer-Cdj-350.html?page=24) lists these icons for the real display.
- The six pages carry a checksum, the text message does not.

That is a conclusion from the code. **Only a real deck can prove it.** How fast the real panel redraws is not known either.

## What it rests on

- Read in stock 1.14, and tried in the emulator after teaching it to draw the dots (`responsive.patch` in the emulator's `files`). Stock's own screens come out right with it, icons included.
- The clips were looked at as stills only, without sound.
- Phrase tag `PSSI`: scrambled test data made here was read back correctly by [pyrekordbox](https://pyrekordbox.readthedocs.io/en/latest/formats/anlz.html).

## Not known yet

- A real deck: whether the dots show, and how smoothly they move.
- Phrases from the owner's own rekordbox export. Only made-up phrase data was used.

## Next step

The owner tries 0.30 in the emulator and says which view is the useful one.
