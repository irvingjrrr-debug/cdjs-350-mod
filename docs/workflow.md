# Workflow

The steps in detail are in the `AGENTS.md` of [research](../research/AGENTS.md), [src](../src/AGENTS.md) and [builds](../builds/AGENTS.md).

## From question to deck

1. **Research.** Make `research/<topic>/README.md` from the template below. Keep raw results and scripts in the same folder.
2. **Read the firmware.** Before patching, find the function in [Ghidra](../research/ghidra/README.md) and check it in the emulator.
3. **Source.** When a topic is worth building, its code goes in `src/<module>/`.
4. **Build.** Every firmware file gets its own folder, `builds/<name>-<version>/`. Never overwrite one: a change means a new version and a new folder.
5. **Emulator.** Boot, play, use the new feature, then install stock over it and compare with Pioneer's file.
6. **Real deck.** Only after step 5, and only with a way back (see [testing ground](../research/testing-ground/README.md)). Follow the [first test checklist](first-real-deck-test.md).

After each step, update the status line in that folder and the table in the main [README](../README.md).

## Names

- Lower case with hyphens: `time-stretch`, `standard-0.15`.
- Build versions start with `0.` and go up by one. The deck always accepts these. Never label a mod `1.14`: the deck would then skip Pioneer's own 1.14.

## Emulator-only builds

If a build must not go on a real deck, its `README.md` contains the sentence "Do not put this file on a real CDJ-350". The updater looks for it and warns. Add the file's SHA-256 to `EMULATOR_ONLY` in the updater too, so the warning also works when the file is moved.

## Status words

| Research | Build |
| --- | --- |
| open, answered, closed | built, emulator only, real deck, withdrawn |

## Templates

[Research topic](templates/research.md) and [build](templates/build.md).
