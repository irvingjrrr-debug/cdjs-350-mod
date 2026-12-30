# Changing the code

The firmware is Pioneer's 1.14 plus mods. The mods come from two public projects, fetched to `hq/workspaces/cdj350-firmware` at a fixed version. This folder holds only what we add or change.

| Here | What it is |
| --- | --- |
| `audio/bass-apart/` | our MASTER TEMPO, a complete mod in `mods/bass_apart/` |
| `audio/in-time/` | the next version of `bass_apart`, and a patch on quant_loops and beat_jump. New builds start from this one |
| `library/list-view/` | our track lists, a patch on the browse, beat_jump and info_order mods |
| `library/cue-points/` | our rekordbox cues, a complete mod in `mods/cue_points/` plus a small patch on shared code |
| `upstream-fixes/` | two fixes for the public CDJ-350 mods themselves, as a patch; our builds already have them |
| `mods/<build>/` | mods taken over for that build, to edit as whole files |
| `make_firmware.py` | makes a firmware file from a build's recipe |

## Two ways to change something

- **Change an existing mod.** Start a build, then take the mod: cdj350-do with task take-mod, or `python3 src/make_firmware.py take slip-mode-0.40 quant_loops`. It copies the mod, with the changes of that build's recipe, to `src/mods/slip-mode-0.40/quant_loops/` and adds it to the recipe. Edit it there. This beats editing a `.patch` file by hand.
- **Write a new mod.** Make `src/<area>/<name>/mods/<mod_name>/` and add `mod` with that path to the recipe. Copy the shape of `audio/bass-apart/mods/bass_apart/`: `mod.conf`, `cdj350/patch.py` (which places in 1.14 change) and `cdj350/payload/` (the C code).

## Rules

- Don't change a mod or patch that a finished build's recipe names: that build could not be made again. For the next build, take the mod again; it comes with the earlier changes in it.
- Before you change a place in Pioneer's code, read what is there: `research/ghidra`. `patch.py` names the bytes it expects, and the build stops when they differ.
- One small change per build. Then a fault has one possible cause.
- Code in the audio interrupt or at start-up can hang the deck. Say so in the build's README.
- Don't edit the public projects in `hq/workspaces`. Changes there are lost.
- `audio/` and `library/` may be in use by other work. Ask the owner before you change them.

## Compiler

Firmware needs the `sh-elf` compiler. Check with `python3 src/make_firmware.py setup`. If it is missing: cdj350-do with task install-compiler, or `setup --compiler`. That takes 30 to 90 minutes, once, and needs Homebrew's `gnupg`. It has not been tried on a Mac yet.
