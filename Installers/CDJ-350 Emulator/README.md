# CDJ-350 Emulator

A CDJ-350 on your Mac screen, running real firmware. You can click the buttons, turn the jog wheel and see the display. It never touches a real player or a USB drive.

## Start

Double-click `CDJ-350 Emulator.command`. If macOS blocks it, open Terminal, type `bash ` with a space after it, drag the file in and press Return.

The first start builds the emulator. That usually takes 10 to 40 minutes and about 3 GB. It needs [Homebrew](https://brew.sh) and Apple's Command Line Tools, and asks before it installs anything. The working copy goes in `CDJ350-Emulator` in your home folder.

Then pick a firmware: stock 1.14, Standard 0.15 or Experimental 0.16.

## Play a track

1. Hold **USB** for about a second.
2. Turn **SELECT** to TRACK and push it.
3. Pick a title and push again.
4. Press **PLAY/PAUSE**.

Keys: U for USB, up and down to browse, Return to load, Space to play.

A demo stick with three generated tracks is included. **Use my own music** in the menu swaps in a folder of yours.

## Good to know

- The display shows the dots the firmware sends, with its own letters and icons (since 29 December 2026). The next start updates the emulator once, which takes a minute or two.
- To hear the deck on a Chromecast or Google speaker, use `Cast the CDJ-350.command` one folder up.
- Sound can lag above about +30% tempo. That is the emulator, not the firmware.
- To remove it, delete the `cdj350-emulator` folder in `hq/workspaces` and its hidden link `CDJ350-Emulator` in your home folder.
- Built on [FruityLemonade/cdj-850-emulator](https://github.com/FruityLemonade/cdj-850-emulator).
