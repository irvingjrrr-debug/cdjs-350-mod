# Boot guard

**Status:** in [0.24](../../../builds/boot-guard-0.24/README.md), [0.26](../../../archived-builds/list-view-guarded-0.26/README.md) and [0.27](../../../builds/standard-guarded-0.27/README.md), emulator only. **Updated:** 26 December 2026

Opens Pioneer's recovery program when the deck failed to start three times in a row. Why and how to use it: [research/recovery](../../../research/recovery/README.md).

Put `guard` as the last line of a build's `recipe.txt`.

## How it works

1. `early.c` runs as the very first code of the firmware, before any mod. It writes "started" into an unused part of the flash chip.
2. `tick.c` writes "ended well" next to it after 10 seconds, if the deck has read its power-on keys.
3. If the last three starts have no "ended well", `early.c` jumps to the place in the boot program that handles a wrong checksum. It writes that down first, so the next start is normal.

| Uses | Where |
| --- | --- |
| start notes | flash `0x3D0000` to `0x3EFFFF`; erased by every update; room for 32,768 starts, then the guard stops counting |
| `early.c` | `0x0C360000` in the unpacked image, entered from the word at `0x0C000010` |
| `tick.c` | `0x0C017960` to `0x0C017B0B`, unused debug commands, called from the word at `0x0C0AE44C` |

A mod must leave these alone. The two words may be changed by a mod; the guard goes on to whatever they held.

## Limits

- It can't help if a mod damages the flash chip, or if the guard doesn't run.
- A hang after 10 seconds counts as a good start. Switching off early three times still opens recovery.
- Starting update mode three times without updating also counts as three failed starts.

`tests/` has the emulator scripts; their paths are those of the cloud workspace.
