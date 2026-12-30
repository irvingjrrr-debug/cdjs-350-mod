# Club Players

A CDJ-2000NXS2, CDJ-2000 nexus or XDJ-1000MK2 on your Mac screen, running Pioneer's own firmware.

**Status:** ready. On the owner's Mac all three players have their sound and played a demo track in real time. **Updated:** 2026-12-25

## Start

Double-click `Club Players.command`. If macOS blocks it, open Terminal, type `bash ` with a space after it, drag the file in and press Return.

The first start downloads the firmware from Pioneer and builds the emulator, which took about 2 minutes on the owner's Mac and can take 40 on a slower one. Each player then offers to build its sound module, once. That took 5 to 10 minutes per player on the owner's Mac; the emulator's own estimate is 20 to 40. Without it the player works but the sound has gaps. Close the CDJ-350 deck first: the sound can't be built while it is open.

## Try one of your sticks

1. Choose **Use one of my USB sticks** and pick the stick.
2. Read the verdict. It says which players accept the stick's format.
3. Let it copy the stick. This needs as much free space as the stick holds.
4. Open a player and click its USB button.

Your stick is only read, never changed. The copy is always FAT32, so step 2 tells you about the format and step 4 about the library and tracks.

## Good to know

- The CDJ-3000 is missing because its firmware is encrypted. See [the research](../research/club-players/README.md).
- To remove everything, delete the three `club-players-` folders in `hq/workspaces` and their hidden links `ClubPlayers-Emulator`, `c14gen` and `build` in your home folder.
- Don't run the emulator's own `./start.sh stop`: it also closes an open CDJ-350 deck.
- Built on [Stijn-Jacobs/cdj-nxs2-qemu](https://github.com/Stijn-Jacobs/cdj-nxs2-qemu).
