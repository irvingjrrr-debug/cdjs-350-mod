# First test on a real CDJ-350

To follow at the deck, use the CDJ-350 update guide (its source is in [update-guide](update-guide/)).

**Status:** not done yet. No build has run on a real CDJ-350. **Updated:** 26 December 2026

Order: check the deck, install Candidate 0.14, go back to stock, rehearse the way back with Boot guard 0.24, then install Standard guarded 0.27.

- **Why 0.14 first:** it changes 3 bytes of Pioneer's firmware and adds no features. That makes it the gentlest way to find out whether installing and going back work on your deck.
- **Why 0.24 second:** it is 1.14 plus the [boot guard](../research/recovery/README.md), which opens Pioneer's recovery program after three failed starts. You try the way back while the deck still works.
- **Why 0.27 third:** it is Standard 0.15 (loops, FLAC, track info) plus the guard. Two owners report that the same kind of mods run on their decks ([reports](../research/community/README.md)). Our file has newer loop code and another compiler, so that is encouraging but no proof.
- **Later:** List view guarded 0.26, once 0.24 and 0.27 have worked. It is 0.22 plus the guard. It adds a new task and changes how the sound is handled.
- **Not needed:** 0.15 and 0.22 without the guard, 0.16, and Bass apart 0.18 to 0.21.

> **The risk:** the guard has only run in the emulator. If a mod without it crashes at start-up, or if the guard itself fails, no button brings the deck back and the flash chip has to be rewritten. Use a deck you can do without.

## 1. Prepare

- [ ] Test Stick with Original 1.14, your way back without a computer. Leave 1.14 on it
- [ ] A second FAT32 stick with one partition for the mods, starting with Candidate 0.14
- [ ] A third FAT32 stick with a rekordbox export: a WAV at a steady 128 BPM, an MP3 and a FLAC, all analysed. Use a copy, not your only stick
- [ ] Power that nobody will switch off

## 2. Check the deck on its own firmware

- [ ] Hold **DISPLAY/UTILITY** for a second, turn the selector to `VERSION No.` and write the number down
- [ ] If it is older than 1.14, install Pioneer's original 1.14 first (2 in the updater)
- [ ] Play each track for a minute. Try the loop buttons, tempo, **MASTER TEMPO** and the jog wheel. Note anything already wrong

## 3. Candidate 0.14, then back to stock

Double-click `Update CDJ-350.command` in `Installers`. This [updater](../Installers/CDJ-350%20Updater/README.md) writes the stick and shows the steps for the deck.

- [ ] Pick **1**, Candidate 0.14. The deck shows new version `0.14`, then `COMPLETE` after about 70 seconds
- [ ] The deck starts normally and plays the WAV, the MP3 and a CD. `VERSION No.` may still say 1.14 with this build
- [ ] Turn it off and on three times. It starts every time
- [ ] Pick **2** to put the original back. The deck shows new version `1.14`, then `COMPLETE`
- [ ] The deck starts and plays as in step 2

Stop here if anything differs. Going on only makes sense once going back has worked.

## 4. Rehearse the way back with Boot guard 0.24

- [ ] Install Boot guard 0.24. Start it and leave it on for 15 seconds
- [ ] Switch on, wait 3 seconds, switch off, wait 5 seconds. Three times in total
- [ ] Switch on: `E-7024` shows. Switch off
- [ ] Switch on and wait: the deck starts normally
- [ ] Do the three short starts again. Put in the stick with Original 1.14, hold **USB** and **RELOOP/EXIT** and switch on. `DOWNLOAD`, then `COMPLETE`
- [ ] The deck starts and plays as in step 2

If the deck starts normally where `E-7024` should show, the guard doesn't work on your deck. Go back to stock the usual way and stop here.

## 5. Standard guarded 0.27

- [ ] Install Standard guarded 0.27
- [ ] `VERSION No.` shows `0.27`, perhaps as `V0.27 (1.14)`
- [ ] The WAV, the MP3 and a CD play without dropouts
- [ ] The FLAC plays. `E-8305` means the file has an ID3 tag in front, which is a known fault
- [ ] A loop set by hand and a 4-beat loop stay on the beat for two minutes. The first pass of a hand-set loop can be slightly off, which is known
- [ ] Track info shows BPM, key and rating. Sorting by BPM and key works, and played tracks get a mark
- [ ] Tempo, **MASTER TEMPO**, cue and the jog wheel behave as in step 2
- [ ] An hour of playing without a freeze
- [ ] Settings are still there after turning it off and on
- [ ] Go back to stock once more, or keep 0.27

## If something goes wrong

- **The update stops or shows E-7024:** leave the stick in, note the message, then repeat the update from USB.
- **`1.14 > 1.14`:** the deck skipped the file. Pick **s** in the updater.
- **The deck stays dark or freezes at start-up:** switch on for 3 seconds and off for 5 seconds, three times, also if nothing shows. Then put in the stick with Original 1.14, hold **USB** and **RELOOP/EXIT** and switch on until `DOWNLOAD` shows. This needs a version with the guard (0.24, 0.26 or 0.27). If it doesn't respond, stop: the flash chip has to be rewritten ([how](../research/recovery/README.md#rewriting-the-flash-chip)).

## Afterwards

Write the date, the deck's first version and the results in the build's `README.md`, and change its status to "real deck".

For 0.17 later, the longer checklist covers beat jump, loop resize, wide tempo and exFAT. It was written for 0.16, so its two known faults (tempo beyond ±40% and exFAT with 128 KB clusters) should be gone in 0.17.
