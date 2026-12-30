# CDJ-350 mods and tools

Extra features for the Pioneer CDJ-350, as source code and recipes on top of Pioneer's firmware 1.14, with an emulator launcher, an automatic tester and a USB updater for the Mac.

> **Not safe for a real deck yet.** Nothing here has run on a real CDJ-350. Everything was tried in an emulator only. A bad firmware can leave a deck that no longer starts, and the only sure repair is then to rewrite a chip inside it. Please test in the emulator, and wait with a real deck until this notice is gone.

## What it adds

- up to 8 rekordbox cue points on the browse knob, without a gap
- loops and beat jumps that stay on the beat grid
- "Bass apart", another MASTER TEMPO
- BPM or key in the track list, key match, BPM match and sorting on a button
- a moving waveform with three zooms on the display, made by FruityLemonade
- a boot guard that opens Pioneer's own recovery program after three failed starts

[STATUS.md](STATUS.md) lists every topic and build. The `README.md` in each folder of `builds/` says what was tested, what was not, and the known faults. `archived-builds/` has the faulty and replaced ones; don't use those on a player.

## No firmware included

The firmware is Pioneer's, so no `C350MAIN.UPD` is in this repository, neither the original nor a modded one. Please don't add one to an issue or a pull request. To build or emulate, bring your own:

1. Download the CDJ-350 firmware 1.14 from [AlphaTheta's support pages](https://support.alphatheta.com/) and unpack it.
2. Copy `C350MAIN.UPD` to `builds/stock-1.14/`. Its SHA-256 must be `f3ded5970b11037a50041144a8d36bdb7f54534d001da63bdded05b71679c565`.
3. Run `python3 src/make_firmware.py setup`, then for example `python3 src/make_firmware.py build wave-view-0.33`.

Building needs an `sh-elf` compiler. On Ubuntu 24.04 that is `apt install gcc-sh-elf binutils-sh-elf`. Set `CDJ350_BUILD` to a folder without spaces in its path if you don't want the working copy two folders above this one.

The Mac programs in `Installers/` expect three firmware files that you put there yourself: `Installers/CDJ-350 Emulator/files/firmware/` with `stock/`, `standard/` (`archived-builds/standard-0.15`) and `experimental/` (`archived-builds/experimental-0.16`), each holding a `C350MAIN.UPD`.

## Help test, or change something

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits and licence

GPL-2.0-or-later, see [LICENSE](LICENSE). The mods build on [cdj-850-mods](https://github.com/FruityLemonade/cdj-850-mods), [cdj-350-mods](https://github.com/FruityLemonade/cdj-350-mods) and [cdj-850-emulator](https://github.com/FruityLemonade/cdj-850-emulator) by FruityLemonade, which carry the same licence. The waveform in Wave view 0.33 is FruityLemonade's from cdj-350-mods, with [small changes](src/display/scroll-wave/README.md).

This is a hobby project. It has no connection to Pioneer DJ or AlphaTheta, and it comes without any warranty.
