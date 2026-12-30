# First test on a real CDJ-350

To follow at the deck, use the CDJ-350 update schedule (its source is in [update-guide](update-guide/)).

**Status:** not done yet. No build has run on a real CDJ-350. **Updated:** 30 December 2026

`Installers/Test the real CDJ-350.command` leads through this list on the Mac: it says each step, writes the stick, asks what you see and hear, and stops when something is wrong. It records no sound unless you start it with `guide record` ([details](../Installers/CDJ-350%20Tester/README.md#first-test-of-a-real-deck-step-by-step)). It has run on the emulated deck only. It doesn't ask about saved settings or the hour of playing, so tick those off here.

Order: check the deck, install Candidate 0.14, go back to stock, rehearse the way back with Boot guard 0.24, then install Standard guarded 0.27.

- **Why 0.14 first:** it changes 3 bytes of Pioneer's firmware and adds no features. That makes it the gentlest way to find out whether installing and going back work on your deck.
- **Why 0.24 second:** it is 1.14 plus the [boot guard](../research/recovery/README.md), which opens Pioneer's recovery program after three failed starts. You try the way back while the deck still works.
- **Why 0.27 third:** it is Standard 0.15 (loops, FLAC, track info) plus the guard. Two owners report that the same kind of mods run on their decks ([reports](../research/community/README.md)). Our file has newer loop code and another compiler, so that is encouraging but no proof.
- **Not needed:** everything in [archived-builds](../archived-builds/README.md). List view guarded 0.26 and Experimental 0.17 were meant for later, but have the exFAT fault described below. A later build with the fix takes their place.

> **The risk:** the guard has only run in the emulator. If a mod without it crashes at start-up, or if the guard itself fails, no button brings the deck back and the flash chip has to be rewritten. Use a deck you can do without.

> **No exFAT sticks** in the deck with any build that contains the Experimental mods (0.16 to 0.23, 0.25, 0.26, 0.28 to 0.30). The same code [froze a real CDJ-850](../research/failed-mods/README.md). 0.14, 0.24 and 0.27 don't contain it.

## 1. Prepare

- [ ] Test Stick: Original 1.14 at the top level, all four versions in `OTHER VERSIONS`, and two test tracks (a WAV at 128 BPM and a FLAC)
- [ ] The Mac beside the deck. With one stick it writes the next version before each update, and 1.14 before each way back
- [ ] Better, not required: a second empty FAT32 stick for the mods. Then 1.14 stays on Test Stick all the time
- [ ] A FAT32 stick with a copy of your own music, with an MP3
- [ ] Power that nobody will switch off

## 2. Check the deck on its own firmware

- [ ] Hold **DISPLAY/UTILITY** for a second, turn the selector to `Ver` (`VERSION No.` in Pioneer's manual) and write the number down
- [ ] If it is older than 1.14, install Pioneer's original 1.14 first (2 in the updater)
- [ ] Play each track for a minute. Try the loop buttons, tempo, **MASTER TEMPO** and the jog wheel. Note anything already wrong

## 3. Candidate 0.14, then back to stock

Double-click `Update CDJ-350.command` in `Installers`. This [updater](../Installers/CDJ-350%20Updater/README.md) writes the stick and shows the steps for the deck.

- [ ] Pick **1**, Candidate 0.14. The deck shows new version `0.14`, then `COMPLETE` after about 70 seconds
- [ ] The deck starts normally and plays the WAV, the MP3 and a CD. It shows `Ver 0.14`; if it still shows 1.14, the file was probably not written
- [ ] Turn it off and on three times. It starts every time
- [ ] Pick **2** to put the original back. The deck shows new version `1.14`, then `COMPLETE`
- [ ] The deck starts and plays as in step 2

Stop here if anything differs. Going on only makes sense once going back has worked.

## 4. Rehearse the way back with Boot guard 0.24

- [ ] Install Boot guard 0.24. Start it and leave it on for 15 seconds
- [ ] Switch on, wait 3 seconds, switch off, wait 5 seconds. Three times in total
- [ ] Switch on: `E-7024` shows. Switch off
- [ ] Switch on and wait: the deck starts normally
- [ ] With one stick, put 1.14 back on it. Do the three short starts again. Put in the stick with Original 1.14, hold **USB** and **RELOOP/EXIT** and switch on. `DOWNLOAD`, then `COMPLETE`
- [ ] The deck starts and plays as in step 2

If the deck starts normally where `E-7024` should show, the guard doesn't work on your deck. Go back to stock the usual way and stop here.

## 5. Standard guarded 0.27

- [ ] Install Standard guarded 0.27
- [ ] It shows `Ver 0.27`
- [ ] The WAV, the MP3 and a CD play without dropouts
- [ ] The FLAC plays. `E-8305` means the file has an ID3 tag in front, which is a known fault
- [ ] A loop set by hand and a 4-beat loop stay on the beat for two minutes. The first pass of a hand-set loop can be slightly off, which is known
- [ ] Track info shows BPM, key and rating. Sorting by BPM and key works (change it only while no track is loaded, or the next track can be the wrong one), and played tracks get a mark
- [ ] Tempo, **MASTER TEMPO**, cue and the jog wheel behave as in step 2
- [ ] An hour of playing without a freeze
- [ ] Settings are still there after turning it off and on
- [ ] Go back to stock once more, or keep 0.27

## If something goes wrong

- **The update stops or shows E-7024:** leave the stick in, note the message, then repeat the update from USB.
- **`1.14 > 1.14`:** the deck skipped the file. Pick **s** in the updater.
- **The deck stays dark or freezes at start-up:** switch on for 3 seconds and off for 5 seconds, three times, also if nothing shows. Then put in the stick with Original 1.14, hold **USB** and **RELOOP/EXIT** and switch on until `DOWNLOAD` shows. This needs a version with the guard (0.24 or 0.27). If it doesn't respond, stop: the flash chip has to be rewritten ([how](../research/recovery/README.md#rewriting-the-flash-chip)).

## Afterwards

Write the date, the deck's first version and the results in the build's `README.md`, and change its status to "real deck".

For beat jump, loop resize, wide tempo and exFAT in a later build, there is a longer checklist. It was written for 0.16. Its two known faults (tempo beyond ±40% and exFAT with 128 KB clusters) were fixed in 0.17, but not the exFAT freeze.
