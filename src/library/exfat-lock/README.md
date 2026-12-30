# exFAT lock fix

**Status:** in [Wave view 0.31](../../../builds/wave-view-0.31/README.md), emulator only. **Updated:** 30 December 2026

The exFAT code kept a "busy" byte that it changed past the processor's cache, while other data in the same cache line went through it. An old "busy" could come back and stay, and the deck waited for ever. That froze a real CDJ-850 when an exFAT stick was inserted ([failed mods](../../../research/failed-mods/README.md)).

`exfat-lock.patch` is the CDJ-350 part of FruityLemonade's fix, [commit 39934c5](https://github.com/FruityLemonade/cdj-850-mods/commit/39934c5), unchanged. The author tested the CDJ-850 version on a real deck, not the CDJ-350 one. The author's second exFAT fix, for clusters over 64 KB, isn't needed here: Experimental 0.17's changes already do the same.

Put `patch src/library/exfat-lock/exfat-lock.patch` in the recipe of every new build with `base experimental`, before `guard`.

`tests/cache_check.py BUILD` runs a build's exFAT code behind a model of the cache. It says PASS or HANG and needs the compiler and the emulator's source (`CDJ_EMULATOR`). The normal emulator can't show this fault, because it has no cache.
