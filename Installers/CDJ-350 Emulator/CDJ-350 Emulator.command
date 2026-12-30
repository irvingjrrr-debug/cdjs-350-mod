#!/bin/bash
# CDJ-350 Emulator: builds the open-source CDJ-350 emulator on this Mac once,
# then opens a clickable deck running the firmware you pick.
#
#   double-click it, or:  "CDJ-350 Emulator.command" [--setup-only | --build NAME]
#   NAME is stock, standard or experimental.
#
# Nothing here touches a real CDJ-350 or a USB drive.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
FILES="$HERE/files"
# QEMU cannot be built in a path with spaces, so the working copy lives here.
WORK="${CDJ350_WORK:-$HOME/CDJ350-Emulator}"
REPO="https://github.com/FruityLemonade/cdj-850-emulator"
COMMIT="7cad408816cdd9e27da144aacf739bd5dc8690f3"
SRC="$WORK/cdj-850-emulator"
BUILD="$WORK/qemu-build-eb"
QEMU="$BUILD/qemu-system-sh4eb"
PY="$SRC/.venv/bin/python"
FLASH="$SRC/extract/cdj350/flash_cdj350.bin"
STICK="$SRC/extract/usbmedia3.img"

say()  { printf '\n%s\n' "$*"; }
fail() { printf '\nStopped: %s\n' "$*" >&2; [ -t 0 ] && { printf 'Press Return to close. '; read -r _ || true; }; exit 1; }
yes_no() { local a; printf '%s [y/N] ' "$1"; read -r a || a=n; case "$a" in y|Y|yes|Yes) return 0;; *) return 1;; esac; }

setup_only=0; pick=""
while [ $# -gt 0 ]; do
    case "$1" in
        --setup-only) setup_only=1 ;;
        --build) shift; pick="${1:-}" ;;
        *) fail "unknown option $1" ;;
    esac
    shift
done
case "$pick" in ""|stock|standard|experimental) ;; *) fail "--build takes stock, standard or experimental" ;; esac
case "$WORK" in *" "*) fail "the working folder may not contain spaces: $WORK" ;; esac

prerequisites() {
    [ "$(uname -s)" = Darwin ] || return 0
    export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
    if ! xcode-select -p >/dev/null 2>&1; then
        xcode-select --install || true
        fail "Apple's Command Line Tools are needed. Finish the installer that opened, then start this again."
    fi
    command -v brew >/dev/null || fail "Homebrew is needed. Install it from https://brew.sh, then start this again."
    local missing="" p
    for p in bash ninja meson pkgconf glib pixman python; do
        brew list --versions "$p" >/dev/null 2>&1 || missing="$missing $p"
    done
    [ -z "$missing" ] && return 0
    say "These free build tools are missing:$missing"
    yes_no "Install them with Homebrew now?" || fail "the tools were not installed."
    # shellcheck disable=SC2086
    brew install $missing
}

# Two launchers at once would build in the same folder and stop each other's
# deck. The lock is a link that names the process holding it.
one_at_a_time() {
    local lock="$WORK/launcher.lock" pid
    mkdir -p "$WORK"
    if ! ln -s "$$" "$lock" 2>/dev/null; then
        pid="$(readlink "$lock" || true)"
        case "$(ps -o command= -p "${pid:-0}" 2>/dev/null)" in
            *"CDJ-350 Emulator"*) fail "the CDJ-350 Emulator is already open. Use that window, or quit it first." ;;
        esac
        rm -f "$lock"
        ln -s "$$" "$lock" 2>/dev/null || fail "another CDJ-350 Emulator just started."
    fi
    trap 'rm -f "$WORK/launcher.lock"' EXIT
}

get_source() {
    mkdir -p "$WORK"
    if [ ! -d "$SRC/.git" ]; then
        say "Downloading the emulator source..."
        git clone -q "$REPO" "$SRC"
    fi
    if [ "$(git -C "$SRC" rev-parse HEAD)" != "$COMMIT" ]; then
        git -C "$SRC" cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C "$SRC" fetch -q origin
        git -C "$SRC" checkout -q "$COMMIT"
    fi
}

# Our own changes to the emulator, so that its controls, display and sound
# follow at once. A changed patch replaces the one applied before.
improve_source() {
    local patch="$FILES/responsive.patch" applied="$WORK/responsive.patch"
    cmp -s "$patch" "$applied" && return 0
    if [ -f "$applied" ]; then git -C "$SRC" apply --whitespace=nowarn -R "$applied" || true; fi
    if git -C "$SRC" apply --whitespace=nowarn "$patch"; then
        cp "$patch" "$applied"
        touch "$WORK/rebuild"
    else
        rm -f "$applied"
        echo "The faster controls and sound could not be added; the emulator runs without them." >&2
    fi
}

python_packages() {
    if [ ! -x "$PY" ]; then
        python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || fail "Python 3.11 or newer is needed."
        python3 -m venv "$SRC/.venv"
    fi
    if ! "$PY" -c 'import pygame, PIL, pyfatfs, mutagen, numpy' >/dev/null 2>&1; then
        say "Installing the Python packages for the deck window..."
        "$PY" -m pip install -q "Pillow>=9" "pygame-ce>=2.5" "pyfatfs>=1.0" "setuptools<81" "mutagen>=1.45" "numpy>=1.24"
    fi
}

build_emulator() {
    [ -x "$QEMU" ] && [ ! -e "$WORK/rebuild" ] && return 0
    if [ -x "$QEMU" ]; then
        say "Updating the emulator. This takes a minute or two."
    else
        say "Building the emulator. This happens once and usually takes 10 to 40 minutes."
    fi
    echo "Progress is logged in $WORK/build.log"
    if ! ( cd "$SRC" && QEMU_EB_BUILD="$BUILD" ./build.sh display ) >"$WORK/build.log" 2>&1; then
        tail -n 25 "$WORK/build.log" >&2
        [ -x "$QEMU" ] && { echo "The update failed, so the earlier emulator is used. The log is $WORK/build.log" >&2; return 0; }
        fail "the build failed. The full log is $WORK/build.log"
    fi
    [ -x "$QEMU" ] || fail "the build ended without an emulator. See $WORK/build.log"
    # When libxkbcommon is installed, QEMU generates its keyboard maps in a
    # separate step that build.sh leaves out, and the deck window needs one.
    if ninja -C "$BUILD" -t targets all 2>/dev/null | grep -q '^pc-bios/keymaps/en-us:'; then
        ninja -C "$BUILD" pc-bios/keymaps/en-us >>"$WORK/build.log" 2>&1 \
            || { rm -f "$QEMU"; fail "the keyboard map could not be built. See $WORK/build.log"; }
    fi
    rm -f "$WORK/rebuild"
}

prepare_images() {
    if [ ! -f "$WORK/flash/stock.bin" ]; then
        say "Preparing the firmware images..."
        ( cd "$SRC" && scripts/firmware/prepare_firmware.sh --model cdj350 --install --force \
            "$FILES/firmware/stock/C350MAIN.UPD" ) >"$WORK/firmware.log" 2>&1 \
            || fail "the stock firmware could not be prepared. See $WORK/firmware.log"
        mkdir -p "$WORK/flash"
        cp "$FLASH" "$WORK/flash/stock.tmp" && mv "$WORK/flash/stock.tmp" "$WORK/flash/stock.bin"
    fi
    "$PY" -I "$FILES/make_flash.py" "$WORK/flash/stock.bin" "$FILES/firmware" "$WORK/flash"
    if [ ! -f "$STICK" ]; then
        say "Adding the demo USB stick..."
        gunzip -c "$FILES/demo-stick.img.gz" >"$STICK.tmp" && mv "$STICK.tmp" "$STICK"
    fi
    cat >"$SRC/cdj.conf" <<CONF
CDJ_MODEL=cdj350
CDJ_DECKS=1
CDJ_NAME=show
CDJ_DJLINK=0
CDJ_AUDIO=${CDJ350_AUDIO:-1}
CDJ_APP=1
CDJ_APP_PYTHON=$PY
CDJ_TOOLS_PYTHON=$PY
QEMU_EB_BUILD=$BUILD
CONF
}

play() {
    cp "$WORK/flash/$1.bin" "$FLASH"
    say "Opening the deck with the $1 firmware. Hold USB for about a second to open the library."
    echo "Close the deck window to stop."
    ( cd "$SRC" && CDJ_PYTHON="$PY" ./start.sh --app ) || echo "The deck stopped with an error; see the lines above."
}

own_music() {
    local dir
    dir="$(osascript -e 'POSIX path of (choose folder with prompt "Choose a small folder of music, or a rekordbox USB export")' 2>/dev/null)" || return 0
    local kind=--tracks
    [ -d "$dir/PIONEER" ] && kind=--music
    ( cd "$SRC" && CDJ_PYTHON="$PY" ./setup.sh --yes --skip-build --model cdj350 $kind "$dir" ) \
        || echo "Those tracks could not be added; the earlier stick is still in place."
}

menu() {
    local a
    while :; do
        a="$(osascript -e 'set c to choose from list {"Stock 1.14", "Standard 0.15 (loops, FLAC, track info)", "Experimental 0.16 (adds beat jump, exFAT and more)", "Use my own music", "Quit"} with title "CDJ-350 Emulator" with prompt "Which firmware should the deck run?" default items {"Standard 0.15 (loops, FLAC, track info)"}' -e 'if c is false then return "Quit"' -e 'item 1 of c')" || a=Quit
        case "$a" in
            Stock*) play stock ;;
            Standard*) play standard ;;
            Experimental*) play experimental ;;
            Use*) own_music ;;
            *) return 0 ;;
        esac
    done
}

prerequisites
one_at_a_time
get_source
improve_source
python_packages
build_emulator
prepare_images
[ "$setup_only" = 1 ] && { say "Setup is complete."; exit 0; }
if [ -n "$pick" ]; then play "$pick"; else menu; fi
