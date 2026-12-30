# Testing and contributing

## Test a build

1. Build it from your own copy of firmware 1.14, as the [README](README.md) describes.
2. Open it in the emulator. Please don't put it on a real CDJ-350 yet.
3. Open an issue with the build's name, what you did, what you expected and what happened. A short screen recording helps.

## Send a change

1. Fork the repository, or make a branch if you were invited.
2. Read [src/AGENTS.md](src/AGENTS.md) and [builds/AGENTS.md](builds/AGENTS.md). A finished build is never changed: a change gets a new version and a new folder in `builds/`.
3. Keep it to one change, and say in the build's `README.md` what you tested and what you did not.
4. Open a pull request.

## Never add

- `C350MAIN.UPD` or any other file with Pioneer's code, original or modded
- music, or a rekordbox library

By sending a change you agree to share it under GPL-2.0-or-later.
