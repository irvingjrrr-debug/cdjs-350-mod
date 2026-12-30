# CDJ-350 Updater

Puts modded or original firmware on a USB drive for a Pioneer CDJ-350, and shows the steps to do on the player. It runs on a Mac and needs nothing installed.

**Not tested on a real player yet.** See the end of this page.

## What you need

- A USB drive in FAT or FAT32 format, preferably an empty USB 2.0 one. The player updates from the drive, not over a cable from the Mac.
- The `builds` folder next to `Installers`. The versions in the list, and Pioneer's original 1.14, come from there. The updater checks each file's checksum.

## Use it

1. Double-click `Update CDJ-350.command` in the `Installers` folder. If macOS blocks it, open Terminal, type `bash ` with a space after it, drag the file in and press Return.
2. Type the firmware version the player shows. The updater explains how to find it, and doesn't go on without it.
3. Pick the version you want:

   | Key | Version | For |
   | --- | --- | --- |
   | 1 | Candidate 0.14 | the first test, with 3 bytes changed |
   | 2 | Original 1.14 | going back to Pioneer's firmware |
   | 3 | Boot guard 0.24 | rehearsing the way back: 1.14 plus the boot guard |
   | 4 | Standard guarded 0.27 | better loops, FLAC, track info, sorting, with the boot guard; replaces 0.15 |
   | 5 | Experimental 0.17 | also beat jump, loop resize, wide tempo and exFAT, once 0.27 has worked for a while; **no boot guard** |
   | 6 | List view guarded 0.26 | **risky, see below:** 0.17 plus BPM or key in lists, key match, a sort button and the new MASTER TEMPO, with the boot guard; replaces 0.22 |
   | f | another file | a mod you made yourself |
   | s | the original, relabelled | when the player skipped the original |

4. Pick the USB drive, check the name and size, and type `yes`.
5. Follow the steps it shows for the player. Never cut the power during the update.

Your answers are kept in `Firmware library/player-versions.txt`.

For the first time on a real player, follow the [first test checklist](../../docs/first-real-deck-test.md).

If you make a mod with the [CDJ-350 patcher](https://fruitylemonade.github.io/cdj-350-mods/), give it a version other than 1.14, such as 0.14 or 1.15, and use **f**.

## Builds for the emulator only

Bass apart 0.18 to 0.21, List view 0.22 and 0.26, and In time 0.23 were made for the emulator and have only been tried there. List view 0.26 is in the list as **6**, because the owner asked for List view in the firmware choice and 0.26 is 0.22 plus the boot guard. For each of these builds, the updater warns you and goes on only if you type `EMULATOR ONLY`. Try 0.24 and 0.27 first. It knows these files by checksum. It also warns about any file whose folder has a `README.md` with the sentence "Do not put this file on a real CDJ-350".

## Version numbers

The player skips a file whose version is the same as the installed one, and still says COMPLETE. That is why the updater refuses mods labelled 1.14: the original could not replace them.

- A mod labelled 0.14 can always be installed again, even over another 0.14 mod.
- For mods labelled 1.15 or higher, use a new number each time.
- If a mod is running and the player shows `1.14 > 1.14`, use **s**.

The update screen shows the real old and new versions. The UTILITY screen may show 1.14 even with a mod installed.

## What it does to your drive

It writes one file, `C350MAIN.UPD`. If one is already there, it keeps a copy in `Firmware library/replaced` first. It never formats or erases a drive. At the end it ejects the whole drive, including any other partitions.

If the drive holds a rekordbox library, the updater points it out. The music stays as it is.

On a drive with several partitions, it uses only the first FAT32 one. In the emulator, the player installs from that one.

After writing, it reopens the drive and checks the file.

Your untouched original is kept in `Firmware library/original`. Do not share that folder, because it contains Pioneer's firmware.

## If an update fails

**A deck that still starts** goes back in the usual way: put Original 1.14 on a drive and update.

**A version with the boot guard (0.24, 0.26, 0.27) that doesn't start** has a way back. It has only been tried in the emulator:

1. Turn the player on for 3 seconds and off for 5 seconds, three times, also if the display stays dark.
2. Plug in a FAT32 drive with Original 1.14.
3. Hold **USB** and **RELOOP/EXIT** and turn the player on. Hold until `DOWNLOAD` shows, then wait for `COMPLETE`.

Without the buttons, the fourth start shows `E-7024` and waits. Turning it off and on once leaves that. [How it works](../../research/recovery/README.md).

**A version without the boot guard that doesn't start** has no known way back by button. The same is true if the guard itself fails. Then only [rewriting the flash chip](../../research/recovery/README.md#rewriting-the-flash-chip) helps, which is work for a repair shop.

If the update itself was interrupted, repeat it with the USB drive. Pioneer's service manual gives the same step for error E-7024, and says that this recovery works only from USB. If it still fails, try another FAT32 drive, then a Pioneer service center.

## Tested so far

- 25 December 2026: the original, the modded builds 0.14 to 0.17 and the original again were written to a real USB stick and read back identical. See the record. The version list later wrote Candidate 0.14 and Original 1.14 to the same stick (first, second). The versions with the boot guard have only been written to a dummy drive.
- In the emulator, the modded builds up to 0.22 installed and stock 1.14 went back over them unchanged. For the boot guard, see the [recovery tests](../../research/recovery/README.md). The [builds](../../builds/) folders have the details.

## Untested and guessed

- Nothing here has been run on a real CDJ-350, for updating or for going back.
- The version rule comes from the mod project's reading of the 1.14 firmware. Pioneer does not document it.
- Option **s** (the original relabelled 0.14) follows from that rule. It is untested.
- The checks catch damaged or wrong files. They cannot tell whether a mod works well.
- If the player does not see a FAT32 drive, my guess is that it needs the Master Boot Record scheme in Disk Utility.

## Tests

`bash tests/run_tests.sh` runs everything on dummy files and folders. It does not touch a real drive.

`bash tests/test_on_drive.sh <partition name> <results file.md>` tests a real drive. It writes the original, every build in `../../builds` that isn't for the emulator only, and the original again, checks each one and saves a record. Give it only an empty FAT32 test partition, such as FIRMWARE on Test Stick. It ejects the drive at the end.
