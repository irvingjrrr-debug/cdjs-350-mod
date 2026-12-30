# Why did the emulated deck lag, and how fast is it now?

**Status:** answered, built into the emulator. **Updated:** 25 December 2026

## Answer

The emulator caused it, not the firmware. The faults were there on stock 1.14 too. The fixes are in `Installers/CDJ-350 Emulator/files/responsive.patch`, which the start files apply by themselves.

| Measured on the Mac (M4 Max), 0.20 running | Before | After |
| --- | --- | --- |
| Sound waiting in the emulator's buffer | about 300 ms | about 40 ms |
| Fader from 0 to the - end, 8 times | +16% twice, -16% six times | -16% every time |
| Time between tempo steps during a fader move | 210 ms | 82 ms |
| Display updates while playing | 11 a second | 24 a second |
| Display updates while the fader moves | 14 a second | 34 a second |
| Paused: new tempo to display, 95% within | 220 ms | 60 ms |
| Gaps in 20 seconds of sound | 0 | 0 |

From key to changed sound inside the emulated deck, without the sound buffer (cloud, instruction-counted time, medians):

| | Stock 1.14 | Bass apart 0.20 |
| --- | --- | --- |
| PLAY/PAUSE, MASTER TEMPO off | 14 to 16 ms | 14 to 16 ms |
| PLAY/PAUSE, MASTER TEMPO on | 4 to 7 ms | 4 to 7 ms |
| Fader, MASTER TEMPO off | 164 ms (491 before) | 158 ms (484 before) |

## What was wrong

- **Fader end.** The emulated panel adds a little noise to the fader. At the - end that overflowed 16 bits to nearly 0, which is the + end.
- **Panel rate.** The player averages the fader over about 16 panel reports, and its display follows the reports too. The emulator sent one every 10 ms or so; now it pauses 2 ms between them. The rate of a real panel is not known, so the emulated fader may be quicker or slower than a real one.
- **Display.** The display connection slowed itself down whenever the picture stood still.
- **Sound.** The emulator kept 300 ms of sound in reserve, plus about 46 ms in the Mac's own buffers (about 17 ms now, calculated from the settings).

## Not known yet

- Fader delay with MASTER TEMPO on: the measurement did not work. The stretch's own queue adds 30 to 46 ms by its design.
- Sound over a long session. The checks lasted 20 seconds each.
- 20 ms of waiting sound also ran without gaps, but is not switched on.

## Measure again

- `bench.py EMULATOR_FOLDER [seconds | sound]`: the window, controls and sound. Opens its own silent deck.
- `latency.py EMULATOR_FOLDER TESTER_FILES FLASH_IMAGE TEST_STICK`: inside the deck.
