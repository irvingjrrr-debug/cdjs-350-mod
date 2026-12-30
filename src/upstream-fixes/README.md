# Fixes for FruityLemonade's CDJ-350 mods

**Status:** checked in the emulator only, not sent to FruityLemonade. **Updated:** 30 December 2026

`cdj350-usb-link-and-wide-tempo.patch` fits [cdj-350-mods](https://github.com/FruityLemonade/cdj-350-mods) at commit `e08bc08` (Standard 1.22, Experimental 1.23). Our own builds have both fixes since 0.17, through `mod-changes.patch`, so they don't need this file.

| In the emulator, all Experimental mods on | 1.23 | With the patch |
| --- | --- | --- |
| Open a computer's drive over the rear USB port | `NO USB` | opens, plays at 1.00x |
| WIDE tempo at -45% (expected 0.55x) | 1.14x | 0.55x |
| WIDE tempo at -50% (expected 0.50x) | 1.26x | 0.50x |

- **Rear USB:** three wrong addresses, a "disc mounted" test that could never pass, and a drive list that Pioneer's own text wrote over.
- **WIDE tempo:** a second place in the pitch code needed the same change as the first, and `mod.conf` has to list it.
- **Tests:** the project's whole suite passes with it (273 passed, 19 skipped), including the new `test_cdj350_tempo_wide.py`.
- **Not tested:** a real deck, the USBdjLink bridge itself, exFAT drives over the rear port.

To use it, run `git am cdj350-usb-link-and-wide-tempo.patch` in a copy of cdj-350-mods.
