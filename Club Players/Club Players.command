#!/bin/bash
# Club Players: a CDJ-2000NXS2, CDJ-2000NXS or XDJ-1000MK2 on this Mac's screen,
# running Pioneer's own firmware in the open-source cdj-nxs2-qemu emulator.
#
#   double-click it, or:  "Club Players.command" [--setup-only [--with-sound] | --player ID]
#   ID is cdj2000nxs2, cdj2000nxs or xdj1000mk2.
#
# A USB stick is only ever read: the emulator plays from a copy.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
FILES="$HERE/files"
# QEMU cannot be built in a path with spaces, so the working copy lives here.
WORK="${CLUB_WORK:-$HOME/ClubPlayers-Emulator}"
REPO="https://github.com/Stijn-Jacobs/cdj-nxs2-qemu"
COMMIT="ce2169e6cebb625658393117c2025a92be4d87cc"
FIRMWARE="https://downloads.support.alphatheta.com/firmwares/dj-players"
SRC="$WORK/cdj-nxs2-qemu"
BUILDS="$WORK/builds"
PY="$SRC/.venv/bin/python"
STICK="$SRC/extract/usbmedia3.img"
ALL="cdj2000nxs2 cdj2000nxs xdj1000mk2"

say()  { printf '\n%s\n' "$*"; }
fail() { printf '\nStopped: %s\n' "$*" >&2; [ -t 0 ] && { printf 'Press Return to close. '; read -r _ || true; }; exit 1; }
yes_no() { local a; printf '%s [y/N] ' "$1"; read -r a || a=n; case "$a" in y|Y|yes|Yes) return 0;; *) return 1;; esac; }

setup_only=0; with_sound=0; player=""
while [ $# -gt 0 ]; do
    case "$1" in
        --setup-only) setup_only=1 ;;
        --with-sound) with_sound=1 ;;
        --player) shift; player="${1:-}" ;;
        *) fail "unknown option $1" ;;
    esac
    shift
done
case "$player" in ""|cdj2000nxs2|cdj2000nxs|xdj1000mk2) ;; *) fail "--player takes cdj2000nxs2, cdj2000nxs or xdj1000mk2" ;; esac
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
    for p in bash ninja meson pkgconf glib pixman libslirp python; do
        brew list --versions "$p" >/dev/null 2>&1 || missing="$missing $p"
    done
    [ -z "$missing" ] && return 0
    say "These free build tools are missing:$missing"
    yes_no "Install them with Homebrew now?" || fail "the tools were not installed."
    # shellcheck disable=SC2086
    brew install $missing
}

one_at_a_time() {
    local lock="$WORK/launcher.lock" pid
    mkdir -p "$WORK"
    if ! ln -s "$$" "$lock" 2>/dev/null; then
        pid="$(readlink "$lock" || true)"
        case "$(ps -o command= -p "${pid:-0}" 2>/dev/null)" in
            *"Club Players"*) fail "Club Players is already open. Use that window, or quit it first." ;;
        esac
        rm -f "$lock"
        ln -s "$$" "$lock" 2>/dev/null || fail "another Club Players just started."
    fi
    trap 'rm -f "$WORK/launcher.lock"' EXIT
}

get_source() {
    if [ ! -d "$SRC/.git" ]; then
        say "Downloading the emulator source..."
        git clone -q "$REPO" "$SRC"
    fi
    if [ "$(git -C "$SRC" rev-parse HEAD)" != "$COMMIT" ]; then
        git -C "$SRC" cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C "$SRC" fetch -q origin
        git -C "$SRC" checkout -q "$COMMIT"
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

# Pioneer's download; the emulator's setup checks its SHA-256 before using it.
firmware() {
    local zip upd
    case "$1" in
        cdj2000nxs2) zip=CDJ-2000NXS2/CDJ2000NXS2_v187.zip; upd=C2KNXS2.UPD ;;
        cdj2000nxs)  zip=CDJ-2000NXS/CDJ2000NXS_v144.zip;   upd=C2KNXS.UPD ;;
        xdj1000mk2)  zip=XDJ-1000MK2/XDJ1000MK2_v145.zip;   upd=XDJ1KMK2.UPD ;;
    esac
    UPD="$WORK/firmware/$1/$upd"
    [ -f "$UPD" ] && return 0
    mkdir -p "$WORK/firmware/$1"
    curl -fsSL -o "$WORK/firmware/$1.zip" "$FIRMWARE/$zip" || fail "Pioneer's firmware for $1 could not be downloaded."
    unzip -qoj "$WORK/firmware/$1.zip" "*$upd" -d "$WORK/firmware/$1" || fail "Pioneer's firmware for $1 could not be unpacked."
}

run_setup() { ( cd "$SRC" && CDJ_PYTHON="$PY" ./setup.sh --yes --build-dir "$BUILDS" "$@" ); }

prepare() {
    if [ ! -f "$STICK" ]; then
        mkdir -p "$SRC/extract"
        gunzip -c "$FILES/demo-stick.img.gz" >"$STICK.tmp" && mv "$STICK.tmp" "$STICK"
    fi
    local m log
    for m in $ALL; do
        [ -f "$WORK/$m.ready" ] && continue
        log="$WORK/setup-$m.log"
        firmware "$m"
        say "Setting up the $m. The first player takes longest, 10 to 40 minutes."
        echo "Progress is logged in $log"
        run_setup --skip-dsp --model "$m" --firmware "$UPD" >"$log" 2>&1 || { tail -n 25 "$log" >&2; fail "setup of the $m failed. The full log is $log"; }
        touch "$WORK/$m.ready"
    done
}

# Without its sound module a player runs, but the sound has gaps.
sound_module() {
    [ -f "$WORK/$1.sound" ] && return 0
    if [ "$with_sound" = 0 ]; then
        say "The $1 has no sound module yet. Without it the player works, but the sound has gaps."
        yes_no "Build it now? It takes 20 to 40 minutes, once." || return 0
    fi
    if pgrep qemu-system >/dev/null; then echo "Close any open player or CDJ-350 deck first; the sound cannot be built beside one."; return 0; fi
    if run_setup --skip-build --model "$1"; then touch "$WORK/$1.sound"; else echo "The sound module could not be built; the player still opens."; fi
}

play() {
    sound_module "$1"
    say "Opening the $1. It takes about a minute to start. Click the USB button to open the stick."
    echo "Close the player's window to stop."
    # Ports of its own, so a player can run beside an open CDJ-350 deck.
    ( cd "$SRC" && CDJ_PYTHON="$PY" CDJ_APP_VNC_BASE=5930 CDJ_PANEL_KEYSOCK=41124 CDJ_PANEL_STATESOCK=41024 ./start.sh --model "$1" --app ) || echo "The player stopped with an error; see the lines above."
}

use_stick() {
    local dir
    dir="$(osascript -e 'POSIX path of (choose folder with prompt "Choose your USB stick" default location (POSIX file "/Volumes"))' 2>/dev/null)" || return 0
    say "Checking the stick. It is only read, never changed."
    "$PY" "$FILES/stick.py" check "$dir" || { echo "That is not a stick I can check."; return 0; }
    echo "The copy is always FAT32, so a stick that says NO above still opens in the emulator."
    yes_no "Copy it so the players can open it?" || return 0
    "$PY" "$FILES/stick.py" image "$dir" "$STICK" || echo "The stick was not copied; the earlier one is still in place."
}

menu() {
    local a
    while :; do
        a="$(osascript -e 'set c to choose from list {"CDJ-2000NXS2", "CDJ-2000 nexus", "XDJ-1000MK2", "Use one of my USB sticks", "Quit"} with title "Club Players" with prompt "Which player should open?" default items {"CDJ-2000NXS2"}' -e 'if c is false then return "Quit"' -e 'item 1 of c')" || a=Quit
        case "$a" in
            CDJ-2000NXS2) play cdj2000nxs2 ;;
            "CDJ-2000 nexus") play cdj2000nxs ;;
            XDJ*) play xdj1000mk2 ;;
            Use*) use_stick ;;
            *) return 0 ;;
        esac
    done
}

prerequisites
one_at_a_time
get_source
python_packages
prepare
if [ "$setup_only$with_sound" = 11 ]; then for m in $ALL; do sound_module "$m"; done; fi
[ "$setup_only" = 1 ] && { say "Setup is complete."; exit 0; }
if [ -n "$player" ]; then play "$player"; else menu; fi
