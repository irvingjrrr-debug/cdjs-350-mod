# Making a new build

One folder per firmware file: `builds/<name>-<version>/` with `README.md`, `recipe.txt` and, once made, `C350MAIN.UPD`. A finished build is never changed. Every change is a new version.

## Steps

In AnythingLLM each of these is a task of cdj350-do; the commands do the same in Terminal, from the project folder.

1. **Pick the version.** One higher than the highest here and in `../archived-builds`. Check the main `README.md` and ask the owner: other work may have taken a number already.
2. **Start it.** new-build, or `python3 src/make_firmware.py new slip-mode-0.40 wave-view-0.31`. It copies the recipe of the build you start from.
3. **Change the code.** See `src/AGENTS.md`. Add your mod or patch to `recipe.txt`.
4. **Make it.** make-firmware, or `python3 src/make_firmware.py build slip-mode-0.40`. This also runs the mod project's checks. If it stops, fix the cause; never weaken a check.
5. **Try it.** open-deck, or `Start a player.command` in `Installers`. Start with: does it boot, load a track and play? Then the new feature, then what the change could have broken.
6. **Write it down.** SHA-256, changes, checks and known faults in the build's `README.md`. Then its row in the main `README.md`.

A failed build leaves no file, so you can try again in the same folder. Once there is a `C350MAIN.UPD`, take a new version.

## recipe.txt

One step per line, done from top to bottom. `#` starts a comment.

| Line | Meaning |
| --- | --- |
| `base experimental` or `base standard` | the mods to start from. `base stock` means none, and goes with `guard` only |
| `patch PATH` | a patch on the mod sources |
| `mod PATH` | a mod folder: added, or put in place of the mod with the same name |
| `guard` | always the last line, no value: after three failed starts the deck opens Pioneer's recovery program |

End the recipe of every new build with `guard`. A mod that crashes at start-up can then be replaced from a USB stick. It has been tried in the emulator only, so it lifts none of the rules below.

Recipes keep the paths they were written with: `builds/experimental-0.17/mod-changes.patch` is now in `archived-builds/`, and `make_firmware.py` finds it there. You can also start a new build from an archived one, but any recipe with `base experimental` needs the line `patch src/library/exfat-lock/exfat-lock.patch`, or it gets the exFAT fault again. Wave view 0.31 has it.

Standard 0.15, Experimental 0.16 and 0.17, Bass apart 0.21 and List view 0.22 have recipes. With GCC 13.2 on Linux each of them gives exactly the file in its folder. Another compiler version gives other bytes for the same code, so such a file has to be tested as a new one.

## When a build is replaced or faulty

Move its whole folder to `archived-builds/`, which is just as deep, so its start file still works. Add it to the table there with the reason, take its row out of the main `README.md`, correct the links to it, and take it off the updater's menu. Never delete it.

## Rules

- Never put a new build on a USB stick or a real deck. That is the owner's decision, after `docs/first-real-deck-test.md`.
- Keep the sentence "Do not put this file on a real CDJ-350" in the README of a new build. The updater looks for it and warns.
- Versions start with `0.`. Never label a mod 1.14: the deck would then skip Pioneer's own 1.14.
- The files contain Pioneer's code. Never upload or share them.
