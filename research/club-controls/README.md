# Can Club Controls be combined with our Experimental 0.17?

**Status:** answered by reading the code; nothing built or run. **Updated:** 25 December 2026

## Answer

Not as it is, and not together with the rear-port drive (USBdjLink). A combined version without USBdjLink looks possible, with some rework.

**Decided by the owner, 25 December 2026: keep it separate.** It only helps when rekordbox on a computer plays the music, while our builds are about playing from a stick.

## What it does

[Club Controls 0.1.0](https://github.com/ryan-voitiskis/cdj-350-club-controls) changes only PC CONTROL, the mode in which the deck steers rekordbox over the USB cable.

| Button | No loop | In a loop |
| --- | --- | --- |
| BEAT LOOP - | start 4 beats | halve |
| BEAT LOOP + | start 8 beats | double |
| RELOOP/EXIT | recall loop | exit loop |

PLAYLIST and BPM LOCK jump to the previous and next memory cue. It needs rekordbox in Performance mode with MIDI Learn, a mapping file, and on the author's Mac a renamed MIDI device.

It adds a second MIDI port to the deck, through which rekordbox reports whether a loop is active. The author tested it on two real CDJ-350s with rekordbox 7.3.0. Going back to stock on a real deck, and playing from a stick, are untested. Its start-up with rekordbox is not reliable yet: the deck sometimes has to be selected again.

## Overlaps with 0.17

| Area | Finding |
| --- | --- |
| Patched places | One overlap: both use the same old debug code at `0x0C017782`. In our builds the sorting hook sits there. Standard 0.15 has the same overlap. One of them has to move. |
| USB connection | A real conflict with USBdjLink. Both use USB pipe 4 and endpoint 4. USBdjLink also sends its own description of the deck, copied from stock, so the second MIDI port would not appear. The other USB pipes are taken by the deck's audio, MIDI and controls, and by USBdjLink. |
| Memory | No problem. It fits in about 1 KB of old debug code and takes none of the memory our mods use. |
| Loop buttons | No clash found. Club Controls acts in PC CONTROL. Our loop resize and beat jump act when playing from a stick. |
| Version label | Its 1.16 is also used by other mods. The deck skips a file with the same number and still says COMPLETE. Ours start with 0 and are always installed, and stock 1.14 installs over 1.16. |

## What a combined version would need

1. Leave out USBdjLink.
2. Move the shared code to our own memory area.
3. A new 0.xx label and folder, and tests in the emulator for both PC CONTROL and playing from a stick.

Both projects use GPL 2, so the code may be combined.

## What it rests on

Read in the source of both projects and compared with the unpacked firmware of 0.15 and 0.17 using `overlap.py`. The list of Club Controls' patches was copied from its source by hand. Its patcher was not run.

## Not known yet

- Whether any other mod misbehaves in PC CONTROL.

## Next step

None. The notes above are for if this is taken up again.
