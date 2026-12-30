# Can the owner's USB sticks be tried on emulated club players?

**Status:** answered in the emulator; all three players run with sound on the owner's Mac. **Updated:** 2026-12-25

## Answer

Yes for the CDJ-2000NXS2, CDJ-2000 nexus and XDJ-1000MK2. [cdj-nxs2-qemu](https://github.com/Stijn-Jacobs/cdj-nxs2-qemu) runs Pioneer's own, unchanged firmware. All three started, opened a rekordbox stick and played a track.

The CDJ-3000 does not work yet. Emulators for it exist, but its firmware is encrypted and they need a key file from a CDJ-3000 you own.

| Player | Emulator | Firmware | Result |
| --- | --- | --- | --- |
| CDJ-2000NXS2 | cdj-nxs2-qemu | 1.87, from Pioneer's site | plays |
| CDJ-2000 nexus | cdj-nxs2-qemu | 1.44, from Pioneer's site | plays |
| XDJ-1000MK2 | cdj-nxs2-qemu | 1.45, from Pioneer's site | plays |
| CDJ-3000 | cdj-nxs2-qemu, [cdj3k-emu](https://github.com/nsaintot/cdj3k-emu) | 3.64 or 3.00 and newer, encrypted | blocked: needs the key |

The same emulator also lists the CDJ-2000, CDJ-900, CDJ-900NXS, XDJ-700 and XDJ-1000 (no key), and the XDJ-RX, RX2, RX3, XZ and AZ and OPUS-QUAD (encrypted). None of those were tried.

## Which sticks open

| Stick | CDJ-2000NXS2 | CDJ-2000 nexus | XDJ-1000MK2 |
| --- | --- | --- | --- |
| FAT32, MBR | plays | plays | plays |
| exFAT, MBR | `NO USB` | `NO USB` | `NO USB` |
| FAT32, GUID/GPT | `NO USB` | `NO USB` | `NO USB` |
| Firmware FAT32, music exFAT, music FAT32 (MBR) | lists the library | lists the library | lists the library |

- **Use FAT32 with a Master Boot Record** for clubs.
- In the last row both music partitions held the same tracks. Since exFAT alone is refused, the players must have used the FAT32 one.
- CDJ-3000, read and not tested: [FAT32, exFAT and HFS+](https://www.savemygig.com/knowledge/usb-compatibility).
- FLAC, read and not tested: the [CDJ-2000 nexus does not play it](https://digwash.app/compatibility/); the other three do.

## What it rests on

- Measured: the [screens](screens/) come from the emulated players. The firmware files match the SHA-256 sums the emulator expects.
- The test stick was the project's demo stick with three MP3 tracks.
- Published lists disagree about exFAT on the NXS2 and XDJ-1000MK2: [one says yes](https://digwash.app/compatibility/), [one says no](https://www.savemygig.com/knowledge/usb-compatibility). Pioneer's firmware said no.

## Not known yet

- Whether real players behave the same.
- HFS+ sticks, FLAC and large libraries on these emulated players.
- How the sound compares with a real player. On the Mac each one played a demo track for about 20 seconds in real time with no gaps logged; nobody has judged the sound.
- MASTER TEMPO and loops on these emulated players.

## Next step

Try copies of the real sticks with [Club Players](../../Club%20Players/README.md).

`tools/` holds the scripts behind the table. Their paths are the cloud machine's.
