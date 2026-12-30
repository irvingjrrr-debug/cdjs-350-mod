#!/bin/bash
# Opens the emulated CDJ-350 and plays its sound on a Chromecast or Google
# speaker on your Wi-Fi. Double-click it. The first run installs one small
# Python package. Nothing here touches a real CDJ-350 or a USB drive.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
export CDJ350_WORK="${CDJ350_WORK:-$HOME/CDJ350-Emulator}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
BASE="$CDJ350_WORK/cdj-850-emulator/.venv/bin/python"
OWN="$CDJ350_WORK/cast"
PY="$OWN/venv/bin/python"

fail() { printf '\nStopped: %s\n' "$*" >&2; [ -t 0 ] && { printf 'Press Return to close. '; read -r _ || true; }; exit 1; }

if [ ! -x "$BASE" ]; then
    echo "Setting up the emulator first."
    /bin/bash "$HERE/../CDJ-350 Emulator/CDJ-350 Emulator.command" --setup-only || exit 1
fi
mkdir -p "$OWN"
[ -x "$PY" ] || "$BASE" -m venv "$OWN/venv" || fail "Python could not be set up."
if ! "$PY" -c 'import pychromecast' >/dev/null 2>&1; then
    echo "Installing PyChromecast, which talks to the speaker..."
    "$PY" -m pip install -q --disable-pip-version-check "PyChromecast==14.1.1" \
        || fail "PyChromecast could not be installed. Check the internet connection and start this again."
fi
code=0
"$PY" "$HERE/files/cast.py" "$@" || code=$?
[ "$code" = 0 ] || { [ -t 0 ] && { printf '\nPress Return to close. '; read -r _ || true; }; }
exit "$code"
