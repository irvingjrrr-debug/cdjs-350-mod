# How do we read the CDJ-350 firmware ourselves?

**Status:** answered, setup works in the cloud. **Updated:** 25 December 2026

## Answer

With Ghidra 12.2 and pyghidra-mcp, on top of the emulator repository. Ghidra finds 3,921 functions in stock 1.14. The emulator repository's notes add 119 function names, 130 labels and 103 comments.

The Reddit tip this comes from was written for the CDJ-400, before the emulator ran it. The CDJ-350 already runs in the emulator, so here the tip means: read the code first, then patch.

## How to work with it

1. Find the function in Ghidra and read it before writing a patch.
2. Watch the same addresses in the emulator.
3. Patch, build and test as in [workflow.md](../../docs/workflow.md).
4. Record new names or addresses in this folder.

## Setup (Linux)

`./setup.sh <work folder> <cdj-850-emulator folder> <C350MAIN.UPD>` installs everything, loads the firmware and starts the server at `http://127.0.0.1:8123/mcp`. It takes about 4 minutes.

| File | What it does |
| --- | --- |
| `setup.sh` | the whole setup |
| `make_project.py` | loads firmware into a Ghidra project; also knows the CDJ-400 files (untested) |
| `name_boot.py` | marks the boot program, which Ghidra cannot find alone |
| `analyze.py` | Ghidra's own analysis |

Things to know:

- Ghidra 12.2 needs Java 25.
- The notes only apply if working memory is added behind the firmware image. `make_project.py` does that.
- "Java slot is null" messages are harmless.
- The project contains Pioneer's code. Keep it private.

## What it has answered so far

Stock 1.14, all read in the code:

| Question | Where | Answer |
| --- | --- | --- |
| When is an update skipped? | `0x0C0856F4` | when the first digit is 1 or higher and the first digit and last two match the installed version |
| When does recovery start? | boot program, `0x10160` | only when the main firmware's checksum is wrong; no buttons are read |
| Bad recovery image too? | same | the deck stops there |

## The CDJ-400 as reference

- Service manual: the emulator repository has a [digest](https://github.com/FruityLemonade/cdj-850-emulator/blob/main/docs/cdj400-service-manual.md). The CDJ-400 has another main processor (ColdFire) but the same audio chip as the CDJ-350.
- That makes it useful for the audio chip, such as the jog effects, and not for the CDJ-350's main program.
- Update file 1.33: not loaded. [Pioneer's page](https://jpn.pioneer/ja/support/download/dj-e/cdj-400/firm_manual.html) asks you to agree to terms first: only for users of a CDJ-400, and no reverse engineering. The owner chose to leave it out (25 December 2026).

## Next step

Use Ghidra for the next CDJ-350 change.
