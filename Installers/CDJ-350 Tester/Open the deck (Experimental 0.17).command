#!/bin/bash
# Opens the clickable CDJ-350 on screen, with Experimental 0.17 and the
# emulator's current USB stick (your playlists, if you put them there).
exec /bin/bash "$(cd "$(dirname "$0")" && pwd)/CDJ-350 Tester.command" open experimental-0.17
