# CDJ-350 mod

- Start with `README.md`. It is the map and holds the current status. `docs/workflow.md` says how research becomes a build.
- Before you work in `research/`, `builds/` or `src/`, read the `AGENTS.md` in it. They say how to pick up a topic, make a build and change the code.
- Every topic and build has its own folder with a `README.md` that opens with its status. Keep both that and the main table up to date.
- `builds/` holds only the builds in use. Replaced and faulty ones are in `archived-builds/`; its `README.md` says why. Never offer one of those for a real deck.
- No build has run on a real CDJ-350 yet. Never say or imply otherwise.
- The firmware contains Pioneer's code. Never publish, upload or share it.
- Never write to a USB drive, a player or the rekordbox database without the owner's yes for that step.
- The launchers find each other by position. Do not rename or move folders inside `Installers/`.
- Working copies live in `hq/workspaces/` (`cdj350-emulator`, `club-players-*`), because they cannot run from a path with spaces. Hidden links in the home folder (`~/CDJ350-Emulator`, `~/ClubPlayers-Emulator`, `~/c14gen`, `~/build`) point there. Keep those links: builds and scripts use the old paths.
- Builds with "Do not put this file on a real CDJ-350" in their README are for the emulator only. Real decks: follow `docs/first-real-deck-test.md`.
