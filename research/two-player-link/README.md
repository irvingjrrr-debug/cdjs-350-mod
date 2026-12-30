# Can two CDJ-350s share files without a computer?

**Status:** closed. **Updated:** 25 December 2026

## Answer

Not over a direct cable. Each deck has one USB controller that is switched between the stick port and the PC port, so it cannot read its own stick and serve the other deck at the same time. Firmware cannot add a second controller.

Use two sticks with the same rekordbox export. A small Raspberry Pi running [USBdjLink](https://github.com/FruityLemonade/USBdjLink) might work, but no one is known to have tried it with a CDJ-350.
