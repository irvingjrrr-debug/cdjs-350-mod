#!/bin/bash
# Double-click this: the emulated CDJ-350 opens and plays on a Chromecast or
# Google speaker on your Wi-Fi instead of on this Mac.
exec /bin/bash "$(cd "$(dirname "$0")" && pwd)/CDJ-350 Cast/Cast the CDJ-350.command" "$@"
