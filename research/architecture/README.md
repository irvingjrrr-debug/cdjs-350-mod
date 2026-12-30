# Can the CDJ-350 carry a more modern software base?

**Status:** answered. **Updated:** 25 December 2026

## Answer

A full replacement, such as Linux or a new operating system, is not worth it on this hardware. A modern layer on top of Pioneer's core is, and it is already how the current mods work.

| Option | Possible? | Verdict |
| --- | --- | --- |
| **A. Modern layer on Pioneer's core** | Yes, proven in the emulator | **Recommended** |
| **B. New firmware from scratch** | In principle | Drivers for the disc drive, panel, USB, audio chip and flash would all have to be rewritten before the deck plays a note |
| **C. Linux on the deck** | The kernel once [listed this processor](https://android-kvm.googlesource.com/linux/+/refs/tags/v5.3/arch/sh/Kconfig) | 32 MB of memory, 4 MB of flash and no CDJ drivers; it would add load, not speed |
| **D. Raspberry Pi as the brain, CDJ-350 as controls** | Likely | The route for stems, waveforms and networking |

### Option A in practice

Pioneer's core keeps doing what it does reliably: disc, USB, panel and timing. New code is written in C as separate modules with their own tests, loaded into the free 1.44 MB. Proposed modules in `src/`:

- `platform/`: the only place that knows Pioneer's memory addresses
- `audio/`: time-stretch, mixing, effects
- `library/`: sorting, track info, file systems
- `controls/`: loops, beat jump, button layout
- `tests/`: the same modules compiled for the Mac and tested without a deck

### Would it be faster?

Probably not noticeably. A CDJ-850 profile by the mod author shows about 95% of processor instructions spent idling, so the processor is rarely the bottleneck during normal playback. The likely gains are in waiting: a smaller buffer refill after a jump (400 to 180 sectors) and steadier audio timing from on-chip memory. Both are [ideas from the mod author](https://github.com/FruityLemonade/cdj-850-mods/tree/main/docs/handoffs) for the CDJ-850 and unmeasured on a CDJ-350.

### Option D in practice

[TriMixxx](https://github.com/usr-ein/TriMixxx) already puts a Raspberry Pi 4 inside a CDJ chassis, and [OpenDeck](https://github.com/MrPatben8/OpenDeck) runs a full deck on a Pi. A gentler version leaves the CDJ-350 closed and connects it over USB in PC mode, as [Club Controls](https://github.com/ryan-voitiskis/cdj-350-club-controls) does with a Mac. No one is known to have paired a CDJ-350 with a Pi this way.

## Not known yet

- Real timings on a CDJ-350: loading, seeking, USB speed.
- Whether the CDJ-350's PC mode works with Linux software.

## Next step

Start `src/` with `platform/`, `audio/` and `tests/`, using time-stretch as the first module.
