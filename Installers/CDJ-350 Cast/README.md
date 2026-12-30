# CDJ-350 Cast

**Status:** works with a simulated speaker, not yet tried on a real one. **Updated:** 29 December 2026

Plays the emulated CDJ-350 on a Chromecast, a Google or Nest speaker, or a speaker group on your Wi-Fi, instead of on the Mac.

## Start

1. Close any open deck window.
2. Double-click `Cast the CDJ-350.command` in `Installers`.
3. Pick the firmware, then the speaker.

The first start installs [PyChromecast](https://github.com/home-assistant-libs/pychromecast). macOS may ask whether Terminal may find devices on your network and whether Python may accept incoming connections. Allow both.

Closing the deck window ends the cast.

## Good to know

- **The speaker is seconds behind the deck.** Cast speakers collect sound before they play it. Other tools report about 2 to 5 seconds. The Terminal window shows an estimate about 10 seconds after the deck opens. It is fine for listening, not for beatmatching or judging button lag.
- The Mac itself stays silent while casting, or you would hear everything twice.
- Volume is the speaker's own. The start shows it.
- If something else starts playing on the speaker, or you stop it from your phone, the cast stays off. Open the deck again to go back.
- The sound is sent uncompressed (16-bit, 44.1 kHz) and stays on your home network.

## How it works

The emulator writes its sound to a named pipe (`AUDIODEV=wav,path=...`), so the emulator itself is unchanged. `files/cast.py` keeps it in real time, fills pauses with silence, and serves it as an endless WAV file under a random address. The speaker's own media player fetches it.

## Test

`~/CDJ350-Emulator/cast/venv/bin/python tests/test_cast.py`, after `pip install numpy` in that venv. It uses a simulated speaker and a tone instead of a deck.

Also run in the cloud with stock 1.14 in the real emulator: all 41 beats of the demo track arrived with the deck's own spacing, to within 7 samples (0.2 ms).
