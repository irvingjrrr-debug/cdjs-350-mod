#!/bin/bash
# Double-click this: pick a player, pick your music, and the player opens.
# Your music and your USB sticks are only read; the player uses a copy.
exec /bin/bash "$(cd "$(dirname "$0")" && pwd)/CDJ-350 Tester/CDJ-350 Tester.command" play "$@"
