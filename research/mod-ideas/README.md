# What are other people building?

**Status:** first round done. **Updated:** 25 December 2026

## decks4all

[decks4all](https://github.com/kimschultzdev/decks4all) (GPL 3) is a DJ player in plain C for small handhelds. It needs a far stronger processor than the CDJ-350, so its code cannot simply be moved over, but several ideas fit.

| Idea | Fits the CDJ-350? |
| --- | --- |
| Prepared stems, found by file name and lined up automatically | Yes, with two parts ([stems](../stems/README.md)) |
| WSOLA key lock in short C code | Yes, after tuning ([time-stretch](../time-stretch/README.md)) |
| "Not played" sorting and played marks | Played marks are already in Standard; sorting by them would be new |
| Automatic volume levelling | Yes, if the level is worked out on the Mac |
| Beat-synced echo, roll and filter | Partly: the CDJ-850's audio program has hidden jog effects |
| Sync with a phase-locked loop | Not between decks, which have no network |
| Waveforms, skins, Wi-Fi control | No: wrong display, no network |

Copying its code would put the result under GPL 3.

## Other recent projects

| Project | Worth borrowing |
| --- | --- |
| [CDJ-2000NXS mods](https://lennartpas.nl/mods/cdj-2000nxs/), 23 December 2026 | Prepared stems with levels, SEARCH as beat jump, beat numbers |
| [CDJ-2000NXS2 mods](https://lennartpas.nl/mods/cdj-2000nxs2/), 4 December 2026 | Key shift, preview a cue while held |
| [XDJ Mod Studio](https://inter55.github.io/xdj-mod-studio/), XDJ-700 | Loads mods into memory only, so switching off returns to stock |
| [CDJ-900NXS firmware](https://github.com/arnoldasr/cdj900nxs) | Two-decimal BPM |
| [CDJ-2000NXS firmware in Rust](https://beatform.com/tracked/edition-10/) | A from-scratch rewrite; so far it runs only the screen board |
| [OpenDeck](https://github.com/MrPatben8/OpenDeck) and [TriMixxx](https://github.com/usr-ein/TriMixxx) | A Raspberry Pi as the deck's brain |

Some of these features are the authors' own claims, and not all say they were tested on a real deck.

## Suggested order

1. **Load mods into memory only.** It would make real-deck testing much safer, if the CDJ-350 allows it. Nobody has shown this yet.
2. Better MASTER TEMPO.
3. Two-part stems.
4. Key shift, which can share the time-stretch code.
