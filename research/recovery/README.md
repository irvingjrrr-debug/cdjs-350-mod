# Can a CDJ-350 come back from a mod that stops it starting?

**Status:** answered in the emulator, real deck open. **Updated:** 26 December 2026

## Answer

Yes, with a [boot guard](../../src/boot/boot-guard/README.md) in the mod. The flash chip holds a second, separate program from Pioneer: a small recovery program that installs `C350MAIN.UPD` from a USB stick. An update never erases it. Pioneer only opens it when the main firmware's checksum is wrong, which a mod that crashes doesn't trigger. The guard opens it after three failed starts.

| Situation | Way back |
| --- | --- |
| The deck starts, any firmware | USB + RELOOP/EXIT at power-on, as usual |
| An update was cut off (E-7024) | the same keys and stick; Pioneer's recovery program answers |
| A mod **with** the guard doesn't start | three failed starts, then the same keys and stick |
| A mod **without** the guard doesn't start | only the flash chip, see below |
| The guard itself fails | only the flash chip |

## The steps on a guarded deck

1. Switch on, wait about 3 seconds, switch off, wait about 5 seconds. Three times in total. This also works when nothing shows on the display.
2. Put in a FAT32 stick with Original 1.14.
3. Hold **USB** and **RELOOP/EXIT** and switch on. Hold until `DOWNLOAD` shows, then wait for `COMPLETE`.
4. Switch off and on.

Without the keys, the fourth start shows `E-7024` and waits. That is the recovery program, not a new fault. Switching off and on once leaves it, and then the count starts again.

## What was tested, all in the emulator

| Test | Result |
| --- | --- |
| Six deliberately broken builds (four of 0.22, one each of 0.24 and 0.27): hang or illegal instruction at the first step, hang in the system start, hang of the player task | each opened recovery on the fourth start and installed 1.14, identical to Pioneer's file; 1.14 then started |
| Normal starts of 0.24, 0.26 and 0.27 | noted as good after 10 seconds, no false alarm |
| Three quick switch-offs, then nothing | `E-7024`, and the next start is normal |
| Power lost while the guard writes its note; note area full; note area overwritten | the deck starts |
| Cache model of the main processor | nothing found, on normal starts and on the jump to recovery |
| Pioneer's recovery with a damaged checksum, no guard | installs from USB with the keys held; shows `E-7024` without them |

## What 0.22 does at start-up

0.22 was rebuilt from source, identical to its file, and every routine it ran was listed.

- **From power-on to `NO DISC`:** 13 small mod routines, 5 of them only gates. Most read the keys, count milliseconds or ask whether a computer drive is there, and then go back to Pioneer's code. The new stretch only builds its usual speed message here.
- **The new stretch's own task** starts when USB is chosen as the source, not at power-on. So if it crashes, a start without USB still works.
- **In update mode:** only gates ran, 9 in all. They check for update mode and go to Pioneer's code.
- **Memory:** the mod ends at `0x0DE85CA8`. The nearest thing the firmware uses above it is the CD buffer at `0x0DF79F50`. No overlap found.
- **Processor caches:** the model found no conflict, with and without a USB stick.

No fault that would stop a real deck was found. What the emulator can't show: the real timing of memory, flash and the panel. That is what the guard is for.

## Rewriting the flash chip

IC101 is a Spansion S29GL032N90TFI030: 4 MB, 48 pins. This needs an open deck and is work for a repair shop.

- **Chip programmer:** take the chip off, write it, put it back. `make_chip_image.py` makes the complete image from Pioneer's 1.14. That image starts in the emulator. Mind the byte order, see the script.
- **Through the processor's debug pins:** the chip's manual lists no boundary scan, so ordinary JTAG tools can't write the flash. It takes Renesas' own E10A emulator.
- **Replacing the MAIN board** (DWX3105): the service manual's way.

## Sources

- The boot program and recovery program inside the 1.14 update file, read as code
- [CDJ-350 service manual digest](https://github.com/FruityLemonade/cdj-850-emulator/blob/main/docs/cdj350-service-manual.md), section 7
- [SH7263 manual](https://www.renesas.cn/zh/document/mah/sh7263-group-users-manual-hardware?r=1054961), chapter 33 (Chinese)
- [S29GL-N data sheet](https://docs.rs-online.com/d071/0900766b81512569.pdf)

## Next step

Rehearse on the real deck with [Boot guard 0.24](../../builds/boot-guard-0.24/README.md).
