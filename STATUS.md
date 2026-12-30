# Map and status

Start here. Every research topic and every build has its own folder, and each folder's `README.md` opens with its status.

**Before the first test on a real deck:** follow [this checklist](docs/first-real-deck-test.md) and the update schedule. It starts with Candidate 0.14, then rehearses the way back with Boot guard 0.24, then installs Standard guarded 0.27.

```
.
├── STATUS.md             this map
├── AGENTS.md             rules for Claude and other agents working here
├── docs/
│   ├── templates/        blank README for a topic and for a build
│   ├── manual/           the CDJ-350 modding manual: PDF, page and source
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
│   ├── failed-mods/      what went wrong for others, and what brought it back
│   ├── club-controls/    loop and cue buttons for rekordbox over USB
│   ├── recovery/         bringing back a deck that a mod stops from starting
│   ├── ghidra/           reading the firmware with Ghidra
│   └── club-players/     trying sticks on an emulated NXS2, nexus and XDJ-1000MK2
├── src/                  the new software base; `audio/bass-apart/` is the new MASTER TEMPO, `library/list-view/` the track lists, `library/cue-points/` the rekordbox cues, `display/wave-view/` the waveform and phrase counter, `boot/boot-guard/` the way back after a failed start
├── builds/               one folder per firmware file; `AGENTS.md` says how to make one
├── archived-builds/      faulty and replaced builds, with the reason; not for a real deck
├── Club Players/         other players on your Mac screen, to try sticks for clubs
└── Installers/           the CDJ-350 programs to double-click
    ├── Start a player.command  pick a player, firmware and music, and open it
    ├── Start CDJ-350.command  installs and opens the emulator and tester
    ├── Cast the CDJ-350.command  plays the emulated deck on a Chromecast or Google speaker
    ├── Test the real CDJ-350.command  first test at the real deck, step by step; you listen, it leads; tried in the emulator only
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
| [Time-stretch](research/time-stretch/README.md) | in a test firmware, emulator only | Yes. "Bass apart" won the listening test and runs inside [Wave view 0.31](builds/wave-view-0.31/README.md). It needs about 19 to 24% of the deck's processor, estimated. |
| [Your own tracks](research/listening-test/README.md) | both rounds rated | "Bass apart" got 4.3 stars at 6% slower, level with Bungee; Pioneer got 3.3. Gabox FV4 works for most of the six tracks. |
| [Stems](research/stems/README.md) | answered on paper | Not on the deck itself. Playing stems made on the Mac looks possible, split with [Gabox FV4](research/stems/gabox-fv4.md). |
| [Mod ideas](research/mod-ideas/README.md) | first round done | Prepared stems and a better key lock stand out. |
| [XDJ ideas](research/xdj-ideas/README.md) | first three built, emulator only | BPM or key in the track list, key match and a sort button are in [Wave view 0.31](builds/wave-view-0.31/README.md). |
| [Cue points](research/cue-points/README.md) | answered in the emulator | Yes: up to 8 rekordbox cues on the browse knob with BPM LOCK held, without a gap. In [Wave view 0.31](builds/wave-view-0.31/README.md). |
| [Display dots](research/display-dots/README.md) | answered in the emulator | Yes: a small moving waveform and a phrase counter fit in the text rows. [FruityLemonade's waveform](research/display-dots/waveform-comparison.md) is the better one, in [0.33](builds/wave-view-0.33/README.md). In [Wave view 0.31](builds/wave-view-0.31/README.md). |
| [Stress test](research/stress-test/README.md) | answered in the emulator | No gaps in the sound. The main processor keeps an estimated 17 to 40% free in the worst case, the audio processor about 60%. |
| [Testing ground](research/testing-ground/README.md) | proposed | Emulator, then timing model, then a spare deck. |
| [Two-player link](research/two-player-link/README.md) | closed | Not possible over a direct cable. |
| [USB link fix](research/usb-link-fix/README.md) | answered in the emulator | Experimental 0.16 lists the Mac's drive but cannot open it. 0.17 can. |
| [Emulator speed](research/emulator-speed/README.md) | answered, built into the emulator | The -16% jump and the button lag came from the emulator, not the firmware. Sound now waits about 40 ms instead of 300. |
| [USB partitions](research/usb-partitions/README.md) | answered in the emulator | Firmware installs from the first FAT32 partition. 0.17 plays from the exFAT one. |
| [Community reports](research/community/README.md) | answered | The Standard mods work on two owners' real decks. Our own files are still untested on one. |
| [Failed mods](research/failed-mods/README.md) | answered | No deck killed by these mods was found. An exFAT stick froze a real CDJ-850, and our builds with the Experimental mods up to 0.30 have the same fault. Fixed in 0.31. |
| [Recovery](research/recovery/README.md) | answered in the emulator | A mod with the boot guard can be replaced from a USB stick even if it stops the deck from starting. Rehearse with [Boot guard 0.24](builds/boot-guard-0.24/README.md) first. |
| [Ghidra](research/ghidra/README.md) | answered | The firmware can be read as code, from one setup script. |
| [Club Controls](research/club-controls/README.md) | answered on paper | Kept separate: it clashes with the rear-port drive in 0.17. |
| [Club players](research/club-players/README.md) | answered in the emulator | Sticks need FAT32 with MBR. The CDJ-3000 needs a key from a real one. |

## Builds

**For the first test on a real deck, in this order.** The updater's menu has exactly these four.

| Step | Build | What it is for |
| --- | --- | --- |
| 1 | [candidate-0.14](builds/candidate-0.14/README.md) | 3 bytes changed, no new features: does installing work? |
| 2 | [stock-1.14](builds/stock-1.14/README.md) | Pioneer's original: does going back work? |
| 3 | [boot-guard-0.24](builds/boot-guard-0.24/README.md) | 1.14 plus the boot guard, to rehearse the way back |
| 4 | [standard-guarded-0.27](builds/standard-guarded-0.27/README.md) | better loops, FLAC, track info and sorting, plus the boot guard |

All of them have only run in the emulator so far, except Pioneer's own.

**Newest features, for the emulator only.**

| Build | Status |
| --- | --- |
| [wave-view-0.33](builds/wave-view-0.33/README.md) | emulator only, 0.32 with FruityLemonade's waveform and without the bar counter |
| [wave-view-0.32](builds/wave-view-0.32/README.md) | emulator only, 0.31 with less load on the processor and the right song after SORT |
| [wave-view-0.31](builds/wave-view-0.31/README.md) | emulator only, 0.30 with the exFAT freeze fixed |

**Archived.** The other builds are in [archived-builds](archived-builds/README.md). Most have the exFAT code that froze a real CDJ-850, and all are replaced by the ones above.

The [updater](Installers/CDJ-350%20Updater/README.md) has written the files 0.14 to 0.17 and 1.14 to a real USB stick and read them back correctly (record). 0.24 and 0.27 have only been written to a dummy drive.

No build in this project has been run on a real CDJ-350 yet.

The firmware files contain Pioneer's code. Keep them private.
