#!/bin/bash
# CDJ-350 Tester: installs what is missing, then opens the menu.
# Run it again at any time; a finished setup takes a few seconds.
#
#   double-click it, or:  "CDJ-350 Tester.command" [--setup-only | COMMAND ...]
#   COMMAND is play, emulator, library, open, stick, deck or guide.
#
# It changes nothing in your music or in rekordbox. Only "guide" installs firmware
# on a CDJ-350, step by step, with you at the buttons.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
LAUNCHER="$HERE/../CDJ-350 Emulator/CDJ-350 Emulator.command"
export CDJ350_WORK="${CDJ350_WORK:-$HOME/CDJ350-Emulator}"
SRC="$CDJ350_WORK/cdj-850-emulator"
OWN="$CDJ350_WORK/tester"
PY="$OWN/venv/bin/python"

fail() { printf '\nStopped: %s\n' "$*" >&2; [ -t 0 ] && { printf 'Press Return to close. '; read -r _ || true; }; exit 1; }

[ -f "$LAUNCHER" ] || fail "keep this folder next to the \"CDJ-350 Emulator\" folder."

ready=1
for f in qemu-build-eb/qemu-system-sh4eb cdj-850-emulator/.venv/bin/python \
         flash/stock.bin flash/standard.bin flash/experimental.bin; do
    [ -f "$CDJ350_WORK/$f" ] || ready=0
done
# The emulator's own update, when this folder brings a newer one.
cmp -s "$HERE/../CDJ-350 Emulator/files/responsive.patch" "$CDJ350_WORK/responsive.patch" || ready=0
[ ! -e "$CDJ350_WORK/rebuild" ] || ready=0
if [ "$ready" = 0 ]; then
    echo "Setting up the emulator first."
    /bin/bash "$LAUNCHER" --setup-only || exit 1
fi

mkdir -p "$OWN"
[ -x "$PY" ] || "$SRC/.venv/bin/python" -m venv "$OWN/venv" || fail "Python could not be set up."
if ! "$PY" -c 'import numpy, sounddevice, usb, libusb_package, pyrekordbox, mutagen' >/dev/null 2>&1; then
    echo "Installing the tester's Python packages..."
    "$PY" -m pip install -q --disable-pip-version-check -r "$HERE/files/requirements.txt" \
        || fail "the Python packages could not be installed. Check the internet connection and start this again."
fi
if [ ! -x "$OWN/baken/baken" ]; then
    echo "Downloading baken, which writes rekordbox USB exports..."
    "$PY" "$HERE/files/get_baken.py" "$SRC" "$OWN" || fail "baken could not be downloaded."
fi

[ "${1:-}" = --setup-only ] && { echo "Setup is complete."; exit 0; }
code=0
PYTHONPATH="$HERE/files" "$PY" -m cdj350_tester "$@" || code=$?
exit "$code"
