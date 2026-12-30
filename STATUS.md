# Map and status

Start here. Every research topic and every build has its own folder, and each folder's `README.md` opens with its status.

**Before the first test on a real deck:** follow [this checklist](docs/first-real-deck-test.md). It starts with Candidate 0.14, then rehearses the way back with Boot guard 0.24, then installs Standard guarded 0.27.

```
.
├── STATUS.md             this map
├── AGENTS.md             rules for Claude and other agents working here
├── docs/
│   ├── templates/        blank README for a topic and for a build
│   ├── first-real-deck-test.md  checklist for the first test on a real CDJ-350
│   ├── workflow.md       how a research topic becomes a build, and the templates
│   └── hardware.md       what is inside the CDJ-350, with numbers
├── research/             one folder per question; `AGENTS.md` says how to pick one up
│   ├── architecture/     can the deck carry a more modern software base?
│   ├── time-stretch/     how good is MASTER TEMPO, and can it be better?
│   ├── listening-test/   the owner's ratings of the stretch and stem versions
│   ├── stems/            stem separation and stem playback
│   ├── mod-ideas/        decks4all and other recent CDJ mods
│   ├── xdj-ideas/        display and browsing ideas from Pioneer's XDJ players
│   ├── cue-points/       up to 8 rekordbox cues on the browse knob
│   ├── display-dots/     waveform and phrase counter on the display
│   ├── stress-test/      do both processors keep up with everything on?
│   ├── testing-ground/   where and how to test
│   ├── two-player-link/  sharing files between two decks
│   ├── usb-link-fix/     opening the Mac's virtual drive over the rear USB port
│   ├── usb-partitions/   which partition of a stick the deck uses
│   ├── emulator-speed/   why the emulated deck lagged, and the fix
│   ├── community/        what other owners report
│   ├── club-controls/    loop and cue buttons for rekordbox over USB
│   ├── recovery/         bringing back a deck that a mod stops from starting
│   ├── ghidra/           reading the firmware with Ghidra
│   └── club-players/     trying sticks on an emulated NXS2, nexus and XDJ-1000MK2
├── src/                  the new software base; `audio/bass-apart/` is the new MASTER TEMPO, `library/list-view/` the track lists, `library/cue-points/` the rekordbox cues, `display/wave-view/` the waveform and phrase counter, `boot/boot-guard/` the way back after a failed start
├── builds/               one folder per firmware file; `AGENTS.md` says how to make one
├── Club Players/         other players on your Mac screen, to try sticks for clubs
└── Installers/           the CDJ-350 programs to double-click
    ├── Start a player.command  pick a player, firmware and music, and open it
    ├── Start CDJ-350.command  installs and opens the emulator and tester
    ├── Cast the CDJ-350.command  plays the emulated deck on a Chromecast or Google speaker
    ├── Update CDJ-350.command  puts the version you pick on a USB stick for the real deck
    ├── CDJ-350 Emulator/ the deck on your Mac screen
    ├── CDJ-350 Cast/    the program behind the casting, and its limits
    ├── CDJ-350 Tester/   tests every firmware by itself; puts your playlists in the emulator
    └── CDJ-350 Updater/  puts firmware on a USB drive; `results/` has the write tests
```

## Status, 25 December 2026

| Topic | Status | Short answer |
| --- | --- | --- |
| [Architecture](research/architecture/README.md) | answered | Keep Pioneer's core and add a modern layer on top. A Raspberry Pi is the route for anything bigger. |
| [Time-stretch](research/time-stretch/README.md) | in a test firmware, emulator only | Yes. "Bass apart" won the listening test and runs inside [Bass apart 0.21](builds/bass-apart-0.21/README.md). It needs about 19 to 24% of the deck's processor, estimated. |
| [Your own tracks](research/listening-test/README.md) | both rounds rated | "Bass apart" got 4.3 stars at 6% slower, level with Bungee; Pioneer got 3.3. Gabox FV4 works for most of the six tracks. |
| [Stems](research/stems/README.md) | answered on paper | Not on the deck itself. Playing stems made on the Mac looks possible, split with [Gabox FV4](research/stems/gabox-fv4.md). |
| [Mod ideas](research/mod-ideas/README.md) | first round done | Prepared stems and a better key lock stand out. |
| [XDJ ideas](research/xdj-ideas/README.md) | first three built, emulator only | BPM or key in the track list, key match and a sort button are in [List view 0.22](builds/list-view-0.22/README.md). |
| [Cue points](research/cue-points/README.md) | answered in the emulator | Yes: up to 8 rekordbox cues on the browse knob with BPM LOCK held, without a gap. In [Cue points 0.29](builds/cue-points-0.29/README.md). |
| [Display dots](research/display-dots/README.md) | answered in the emulator | Yes: a small moving waveform and a phrase counter fit in the text rows. In [Wave view 0.30](builds/wave-view-0.30/README.md). |
| [Stress test](research/stress-test/README.md) | answered in the emulator | No gaps in the sound. The main processor keeps an estimated 17 to 40% free in the worst case, the audio processor about 60%. |
| [Testing ground](research/testing-ground/README.md) | proposed | Emulator, then timing model, then a spare deck. |
| [Two-player link](research/two-player-link/README.md) | closed | Not possible over a direct cable. |
| [USB link fix](research/usb-link-fix/README.md) | answered in the emulator | Experimental 0.16 lists the Mac's drive but cannot open it. 0.17 can. |
| [Emulator speed](research/emulator-speed/README.md) | answered, built into the emulator | The -16% jump and the button lag came from the emulator, not the firmware. Sound now waits about 40 ms instead of 300. |
| [USB partitions](research/usb-partitions/README.md) | answered in the emulator | Firmware installs from the first FAT32 partition. 0.17 plays from the exFAT one. |
| [Community reports](research/community/README.md) | answered | The Standard mods work on two owners' real decks. Our own files are still untested on one. |
| [Recovery](research/recovery/README.md) | answered in the emulator | A mod with the boot guard can be replaced from a USB stick even if it stops the deck from starting. Rehearse with [Boot guard 0.24](builds/boot-guard-0.24/README.md) first. |
| [Ghidra](research/ghidra/README.md) | answered | The firmware can be read as code, from one setup script. |
| [Club Controls](research/club-controls/README.md) | answered on paper | Kept separate: it clashes with the rear-port drive in 0.17. |
| [Club players](research/club-players/README.md) | answered in the emulator | Sticks need FAT32 with MBR. The CDJ-3000 needs a key from a real one. |

| Build | Status |
| --- | --- |
| [stock-1.14](builds/stock-1.14/README.md) | Pioneer's original |
| [boot-guard-0.24](builds/boot-guard-0.24/README.md) | emulator only, 1.14 plus the boot guard, to rehearse the way back |
| [standard-guarded-0.27](builds/standard-guarded-0.27/README.md) | emulator only, 0.15 plus the boot guard |
| [list-view-guarded-0.26](builds/list-view-guarded-0.26/README.md) | emulator only, 0.22 plus the boot guard |
| [candidate-0.14](builds/candidate-0.14/README.md) | emulator only |
| [standard-0.15](builds/standard-0.15/README.md) | emulator only, one known fault |
| [experimental-0.16](builds/experimental-0.16/README.md) | emulator only, four known faults, replaced by 0.17 |
| [experimental-0.17](builds/experimental-0.17/README.md) | emulator only, fixes three faults of 0.16 |
| [wave-view-0.30](builds/wave-view-0.30/README.md) | emulator only, 0.29 with a moving waveform and a phrase counter |
| [cue-points-0.29](builds/cue-points-0.29/README.md) | emulator only, 0.28 with faster cue loading, BPM match and a track filter |
| [cue-points-0.28](builds/cue-points-0.28/README.md) | emulator only, 0.25 with a clean display while a long title scrolls |
| [cue-points-0.25](builds/cue-points-0.25/README.md) | emulator only, 0.23 plus 8 rekordbox cues on the browse knob |
| [in-time-0.23](builds/in-time-0.23/README.md) | emulator only, 0.22 with jumps and loops that stay on the beat, plus the boot guard |
| [list-view-0.22](builds/list-view-0.22/README.md) | emulator only, 0.21 with BPM or key in track lists, key match and a sort button |
| [bass-apart-0.21](builds/bass-apart-0.21/README.md) | emulator only, 0.20 with the new MASTER TEMPO down to -40% |
| [bass-apart-0.20](builds/bass-apart-0.20/README.md) | emulator only, 0.19 with the new MASTER TEMPO inside loops too |
| [bass-apart-0.19](builds/bass-apart-0.19/README.md) | emulator only, all features: Experimental 0.17, the new MASTER TEMPO and a fix for loops set by hand |
| [bass-apart-0.18](builds/bass-apart-0.18/README.md) | emulator only, Standard plus the new MASTER TEMPO |

The [updater](Installers/CDJ-350%20Updater/README.md) has written the first five files to a real USB stick and read them back correctly (record). Builds 0.18 to 0.22 were made for the emulator only. The updater offers List view guarded 0.26 in place of 0.22, separately and after a warning.

No build in this project has been run on a real CDJ-350 yet.

The firmware files contain Pioneer's code. Keep them private.
