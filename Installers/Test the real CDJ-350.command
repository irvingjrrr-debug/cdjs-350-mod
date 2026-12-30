#!/bin/bash
# Double-click this at the deck: it says each step, prepares the sticks,
# listens to the deck, and stops when something is wrong.
exec /bin/bash "$(cd "$(dirname "$0")" && pwd)/CDJ-350 Tester/CDJ-350 Tester.command" guide "$@"
