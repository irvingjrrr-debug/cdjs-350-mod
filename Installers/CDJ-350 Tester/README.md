# CDJ-350 Tester

**Status:** works in the emulator; not run on a real CDJ-350 yet. **Updated:** 25 December 2026

Double-click `Start CDJ-350.command` in the `Installers` folder, or `CDJ-350 Tester.command` here. The first run installs what is missing, including the emulator if needed; later runs go straight to the menu. If macOS refuses to open it, right-click it and choose Open.

## The menu

| Choice | What it does |
| --- | --- |
| Test all firmwares | Presses the emulated deck's buttons itself, listens to its sound and writes a report per firmware. Also loads your own rekordbox stick, if you made one. |
| Put my rekordbox playlists on the emulator's USB stick | Copies the playlists you pick, with rekordbox's beat grids, to the emulator's virtual stick. It replaces the stick that was there. |
| Play my real USB sticks in the emulator | Copies each connected rekordbox stick to the Mac, plays its first ten tracks on every firmware, then deletes the copy. exFAT sticks are tested on 0.17 only. The sticks are only read. |
| Test installing each firmware | Lets the emulated deck install every firmware from a stick and go back to stock 1.14, and compares the result with the file. |
| Open the clickable deck | Opens the deck on your screen with the firmware you pick and that stick in it. `Open the deck (Experimental 0.17).command` does the same in one step. |
| Make a real test stick | Makes a `Test stick` folder to copy to an empty FAT32 stick. |
| Test a real CDJ-350 | Tells you what to press and judges the result from the deck's sound. |

The test takes about six minutes and stays quiet until the first report. Reports go to `results/`. Your music and rekordbox are only read, and the firmware is never changed.

## Picking a player and music

`Start a player.command` in the `Installers` folder asks for the player (CDJ-350, CDJ-2000NXS2, CDJ-2000 nexus or XDJ-1000MK2), for the CDJ-350's firmware, and for the music, then opens the player.

- **Firmware:** every build in `../../builds` with a `C350MAIN.UPD` is offered, so new builds appear by themselves.
- **Music:** any folder on the Mac or a USB stick. It is only read; the player gets a copy on a virtual FAT32 stick.
- A folder or stick with a rekordbox library (`PIONEER/rekordbox/export.pdb`) is copied as it is. For any other folder a library is made: each subfolder and each `.m3u`/`.m3u8` file becomes a playlist, and tracks that rekordbox has analysed keep their beat grid, hot cues and memory cues.
- The CDJ-350 has its own virtual stick. The other three share one, so only one of them can be open at a time.
- The virtual stick from before the first use is kept and offered as a choice.
- Without questions: `"Start a player.command" --player cdj350 --firmware list-view-0.22 --music FOLDER`, or `--keep` for the music of last time.

## Testing a real deck

- Connect the deck's audio output to an audio input of the Mac. macOS asks once to let Terminal use the microphone.
- No computer can press the CDJ-350's buttons over USB, so you do that part.
- With Experimental 0.17 the Mac can feed the deck a virtual drive through the rear USB port (in the emulator; not tried on a real deck). Version 0.16 lists the drive but cannot open it. Stock and Standard have no such function.
- Firmware is installed from a stick in the top port only (see `../CDJ-350 Updater`).

## Reading the results

`PASS`, `FAIL`, `SKIPPED`, and `KNOWN` for a fault already understood. Experimental 0.16 has one of those here: WIDE tempo beyond about 40%. 0.17 fixes it.

Good to know: Standard and Experimental do not play a FLAC file that has an ID3 tag in front of it. Some tagging programs add one.

Not covered: INFO and SORT screens, 32-beat jumps, and speeds above +16% (the emulator cannot keep up with fast WIDE settings).

## Without the menu

`"CDJ-350 Tester.command" emulator standard`, `library "Playlist name"`, `usb`, `install`, `fill /Volumes/NAME "Playlist name"` (test tracks and playlists for an empty stick), `deck`, `stick`, `open`, or `--setup-only`.

The working copy is in `~/CDJ350-Emulator/tester`. Keep this folder next to `CDJ-350 Emulator`. Code tests: `files/tests`.
