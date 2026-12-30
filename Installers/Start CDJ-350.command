#!/bin/bash
# Double-click this. The first run installs everything the CDJ-350 emulator and
# tester need; later runs open the menu straight away.
exec /bin/bash "$(cd "$(dirname "$0")" && pwd)/CDJ-350 Tester/CDJ-350 Tester.command" "$@"
