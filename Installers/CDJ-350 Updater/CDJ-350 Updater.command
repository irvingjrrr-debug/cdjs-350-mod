#!/bin/bash
# CDJ-350 Updater: puts modded or original firmware on a USB drive.
#
# It never formats, partitions or erases a drive. The only file it replaces on
# a drive is C350MAIN.UPD, after showing the drive and asking.
# Works with the bash 3.2 and command line tools that ship with macOS.

set -u
export LC_ALL=C COPYFILE_DISABLE=1

HERE=$(cd "$(dirname "$0")" && pwd)
LIBRARY=${CDJ_LIBRARY:-$HERE/Firmware library}
BUILDS=${CDJ_BUILDS:-$HERE/../../builds}
VOLUMES=${CDJ_VOLUMES:-/Volumes}
PLISTBUDDY=${CDJ_PLISTBUDDY:-/usr/libexec/PlistBuddy}

FW_NAME=C350MAIN.UPD
STOCK_VERSION=1.14
# SHA-256 of the C350MAIN.UPD inside Pioneer's official CDJ-350v114.zip.
STOCK_SHA=f3ded5970b11037a50041144a8d36bdb7f54534d001da63bdded05b71679c565
if [ -n "${CDJ_TEST_STOCK_SHA:-}" ]; then
  STOCK_SHA=$CDJ_TEST_STOCK_SHA
  echo "*** TEST MODE: accepting a dummy original. Do not use this on a real player. ***"
fi

# Builds offered for a real player: folder in builds, SHA-256.
CANDIDATE="candidate-0.14 2f3c4a6a41c351616f1c1347c26e27373e70856af80991d284a65cb8a212dc8b"
GUARD="boot-guard-0.24 8ac2bc0b5bd3f442edab3920cc59db956c4bc711ecd1effd1f49133d307121e4"
STANDARD="standard-guarded-0.27 c8cdb279f269bb6b92ace5bd0e1c8177902d77def4c6821316cfc242d7337a3a"
# Not offered any more, but it has the boot guard.
LIST_VIEW="list-view-guarded-0.26 04160c2016f1361c2547ab88bc4cdcc8715fe58abcf1e284febd07505899b5bc"
# Builds with the boot guard, which opens Pioneer's recovery program after three failed starts.
GUARDED="$GUARD $STANDARD $LIST_VIEW"

# Builds with the exFAT code that froze a real CDJ-850, by SHA-256: 0.16, 0.17, 0.19 to
# 0.23, 0.25, 0.26, 0.28, 0.29 and 0.30. See research/failed-mods.
EXFAT_FREEZE="
1ba513bb8b01a69a9edbcd2470a9b47ed52b5ae5cdddded98c1aef6ac35b56c3
e3e03fdd021a6ba3b7d82fa74da3015d3b3279e3799c8f8980e7cd4c848d39d8
ef2c924f5ef8bf431ef3524db8ed84f6ee9ded8713e80060429b26a693583ea5
2812d6b78bad2cd20a53b4f88e712d3d8361b9827aff98eabbc824103e15af74
8af92b28cd5f532f47f56652acd977c1a2fa95bbd59edd79b4112bdfa49be9a5
21e893b150b3512bd288ea2d47b4ad7779f99ec3e91b5599bdf6a5879989d31f
2a833bd5969bf934b83555a2c8bc937da76c7b6ccba7eb7715799c95ea0237b3
ffd731448c96f219408182552350ea9b303d3dccfb2af4637cf8f85e391e5fd3
04160c2016f1361c2547ab88bc4cdcc8715fe58abcf1e284febd07505899b5bc
d4a788fe3eb2ae6cba7a7efa3f78f9a141399e96d3619403e34d514c7fa3f036
02fb5fafc4183dfe205fc1a05e860716f4f2c96d33ef6e7429f4435ab1177e1f
e30870863af864d885778e9aefb0a90dff3b4e95743c1513debfe176fd11282b
"
# Other builds made for the emulator only, by SHA-256: Bass apart 0.18, and a file
# noted as In time 0.23 that differs from the one in its folder.
EMULATOR_ONLY="
430cd1295b0c59bd8e3b10465bce46e34583a731fac7a8b2ab7886d4937da778
092b293c1c22b2f3f13ff0b7914d0bd6cfa468f2534a068aacbbd5362875e532
d46701c33e726c5f8e1e85e1991e24730b09d696806bca55d5c22bb405634145
"
# Later builds are recognised by this sentence in the README.md next to the file.
EMULATOR_ONLY_NOTE="Do not put this file on a real CDJ-350"

# Layout of the firmware file.
LABEL_AT=$((0x60000))        # "CDJ-350 MAIN"; everything below is boot code
VERSION_AT=$((0x60010))      # "1.14"
MAIN_AT=$((0x60020))         # 4-byte length, data, 2-byte checksum
MAIN_LIMIT=$((0x3F0000))     # the player does not write past this
MAX_SIZE=$((0x400000))

ORIGINAL=$LIBRARY/original/$FW_NAME
HISTORY=$LIBRARY/history.txt
TMP=$(mktemp -d "${TMPDIR:-/tmp}/cdj350.XXXXXX") || exit 1
trap 'rm -rf "$TMP"' EXIT
trap 'exit 130' INT TERM HUP

say()  { printf '%s\n' "$*"; }
fail() { printf '\nSTOPPED: %s\n' "$*"; return 1; }
ask()  { printf '%s' "$1"; IFS= read -r REPLY || { say; exit 0; }; }

sha() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 < "$1"; else sha256sum < "$1"; fi | cut -d' ' -f1
}
size_of()  { wc -c < "$1" | tr -d ' '; }
bytes()    { tail -c +"$(($2 + 1))" "$1" | head -c "$3"; }          # file offset count
number()   { bytes "$1" "$2" "$3" | od -An -v -tu1 | awk '{for(i=1;i<=NF;i++) n=n*256+$i} END{printf "%.0f", n}'; }
sum16()    { bytes "$1" "$2" "$3" | od -An -v -tu1 | awk '{for(i=1;i<=NF;i++) n+=$i} END{printf "%.0f", n%65536}'; }
version_of() { bytes "$1" "$VERSION_AT" 4 | tr -d '\000'; }

# Copy src to a new library file, check the copy, and make it read-only.
store() {
  mkdir -p "$(dirname "$2")" && cat "$1" > "$2.partial" && cmp -s "$1" "$2.partial" &&
    chmod 444 "$2.partial" && mv -f "$2.partial" "$2"
}

# Reads a path typed or dragged into Terminal (which adds backslashes).
ask_file() {
  ask "$1"
  local p=$REPLY
  p=${p#"${p%%[![:space:]]*}"}; p=${p%"${p##*[![:space:]]}"}
  [ -n "$p" ] || return 1
  if [ ! -e "$p" ]; then
    case $p in
      \'*\') p=${p#\'}; p=${p%\'} ;;
      \"*\") p=${p#\"}; p=${p%\"} ;;
      *) p=$(printf '%s\n' "$p" | sed 's/\\\(.\)/\1/g') ;;
    esac
    case $p in "~/"*) p=$HOME/${p#??} ;; esac
  fi
  [ -d "$p" ] && [ -f "$p/$FW_NAME" ] && p=$p/$FW_NAME
  [ -f "$p" ] || { fail "I can't find a file at: $p"; return 1; }
  case $p in *.zip|*.ZIP) fail "That is a zip. Double-click it in Finder first, then use the $FW_NAME inside."; return 1 ;; esac
  FILE=$p
}

original_ok() { [ -f "$ORIGINAL" ] && [ "$(sha "$ORIGINAL")" = "$STOCK_SHA" ]; }

need_original() {
  local ours=$BUILDS/stock-$STOCK_VERSION/$FW_NAME
  original_ok && return 0
  if [ -e "$ORIGINAL" ]; then
    say; say "Your saved original no longer matches its checksum, so I won't use it."
  fi
  if [ -f "$ours" ] && [ "$(sha "$ours")" = "$STOCK_SHA" ] && store "$ours" "$ORIGINAL" && original_ok; then
    say; say "Saved a checked copy of Pioneer's original v$STOCK_VERSION, so you can go back."
    return 0
  fi
  say
  say "First I need Pioneer's original v$STOCK_VERSION firmware, so you can always go back."
  say "Drag the original $FW_NAME into this window and press Return."
  ask_file "Original file: " || return 1
  if [ "$(sha "$FILE")" != "$STOCK_SHA" ]; then
    fail "This is not Pioneer's untouched v$STOCK_VERSION $FW_NAME (its checksum differs). Nothing was saved."
    return 1
  fi
  store "$FILE" "$ORIGINAL" && original_ok || { fail "I could not save a good copy of the original."; return 1; }
  say "Checksum matches. An untouched copy is saved in:"; say "  $ORIGINAL"
}

# Checks what the player and its boot code depend on. Needs the original.
check_mod() {
  local f=$1 size len end
  size=$(size_of "$f")
  { [ "$size" -gt $((MAIN_AT + 6)) ] && [ "$size" -le $MAX_SIZE ]; } || { fail "The file has the wrong size for CDJ-350 firmware."; return 1; }
  [ "$(bytes "$f" "$LABEL_AT" 12 | tr -d '\000')" = "CDJ-350 MAIN" ] || { fail "This is not CDJ-350 firmware (it may be for another player)."; return 1; }
  bytes "$f" 0 "$LABEL_AT" > "$TMP/boot.new"; bytes "$ORIGINAL" 0 "$LABEL_AT" > "$TMP/boot.old"
  cmp -s "$TMP/boot.new" "$TMP/boot.old" || { fail "The start-up and recovery part differs from the original. I won't use this file."; return 1; }
  len=$(number "$f" "$MAIN_AT" 4); end=$((MAIN_AT + 4 + len))
  { [ "$len" -gt 0 ] && [ $((end + 2)) -le "$size" ] && [ $((end + 2)) -le $MAIN_LIMIT ]; } || { fail "The firmware is cut short or too long."; return 1; }
  [ "$(sum16 "$f" "$MAIN_AT" $((len + 4)))" = "$(number "$f" "$end" 2)" ] || { fail "The firmware's built-in checksum is wrong. The file is damaged."; return 1; }
  VERSION=$(version_of "$f")
  case $VERSION in
    [0-9].[0-9][0-9]) ;;
    *) fail "The version label is not in the form 1.15."; return 1 ;;
  esac
  if [ "$VERSION" = "$STOCK_VERSION" ]; then
    fail "This mod is labelled $STOCK_VERSION, the same as the original. The player would skip it, and would later skip the original too. Make it again in the patcher with another version, such as 0.14 or 1.15."
    return 1
  fi
}

# --- USB drives -------------------------------------------------------------

info() { "$PLISTBUDDY" -c "Print :$1" "$TMP/info.plist" 2>/dev/null; }
# Loads a volume's details. macOS gives the maker's name only for the whole disk.
load_info() {
  diskutil info -plist "$1" > "$TMP/info.plist" 2>/dev/null || return 1
  MODEL=
  diskutil info -plist "$(info ParentWholeDisk)" > "$TMP/disk.plist" 2>/dev/null &&
    MODEL=$("$PLISTBUDDY" -c "Print :MediaName" "$TMP/disk.plist" 2>/dev/null)
  MODEL=${MODEL:-unknown model}
}

# Prints why the loaded volume can't be used, or nothing if it can.
why_not() {
  [ "$(info Internal)" = "false" ] || { echo "not an external drive"; return; }
  [ "$(info BusProtocol)" = "USB" ] || { echo "not a USB drive"; return; }
  [ "$(info FilesystemType)" = "msdos" ] || { echo "not FAT/FAT32 (it is $(info FilesystemType))"; return; }
  [ "$(info WritableVolume)" = "true" ] || { echo "read-only"; return; }
  first_fat || echo "the player installs from the first FAT32 partition, and this is a later one"
}

# In the emulator, the player installs from the first FAT32 partition of a drive.
first_fat() {
  local id disk last i=1
  id=$(info DeviceIdentifier); disk=$(info ParentWholeDisk); last=${id#"$disk"s}
  case $last in ''|*[!0-9]*) return 0 ;; esac          # no partitions
  while [ $i -lt "$last" ]; do
    if diskutil info -plist "${disk}s$i" > "$TMP/part.plist" 2>/dev/null &&
       [ "$("$PLISTBUDDY" -c "Print :Content" "$TMP/part.plist" 2>/dev/null)" != EFI ] &&
       [ "$("$PLISTBUDDY" -c "Print :FilesystemType" "$TMP/part.plist" 2>/dev/null)" = msdos ]; then return 1; fi
    i=$((i + 1))
  done
}

has_library() { [ -d "$1/PIONEER" ]; }

drive_id() { echo "$(info DeviceIdentifier)|$(info VolumeUUID)|$(info TotalSize)|$MODEL"; }

choose_drive() {
  local v reason n=0 seen=0
  DRIVES=()
  say; say "USB drives:"
  for v in "$VOLUMES"/*; do
    { [ -d "$v" ] && [ ! -L "$v" ] && load_info "$v"; } || continue
    reason=$(why_not)
    case $reason in "not an external drive"|"not a USB drive") continue ;; esac
    seen=1
    if [ -n "$reason" ]; then
      say "   -  ${v##*/}: can't be used, $reason"
    else
      n=$((n + 1)); DRIVES[$n]=$v
      say "   $n  ${v##*/} ($(( $(info TotalSize) / 1000000 )) MB, $MODEL, $(info DeviceIdentifier))$(has_library "$v" && echo ", holds a rekordbox library")"
    fi
  done
  if [ $n -eq 0 ]; then
    [ $seen -eq 1 ] || say "   none found"
    say
    say "The player needs a USB drive in FAT or FAT32 format. This tool never formats drives."
    say "To do it yourself, use Disk Utility: Erase, format \"MS-DOS (FAT)\". That deletes"
    say "everything on the drive, so check that you picked the right one."
    return 1
  fi
  ask "Which drive? Type its number, or press Return to cancel: "
  case $REPLY in ''|0*|*[!0-9]*) say "Cancelled. Nothing was changed."; return 1 ;; esac
  { [ ${#REPLY} -le 3 ] && [ "$REPLY" -ge 1 ] && [ "$REPLY" -le $n ]; } || { say "Cancelled. Nothing was changed."; return 1; }
  DRIVE=${DRIVES[$REPLY]}
  load_info "$DRIVE"; DRIVE_ID=$(drive_id)
}

# write_drive file expected-sha description
write_drive() {
  local src=$1 want=$2 what=$3 target old dev mount
  choose_drive || return 1
  target=$DRIVE/$FW_NAME
  say; say "Ready to write:"
  say "   File:   $what"
  say "   Drive:  ${DRIVE##*/} ($MODEL, $(info DeviceIdentifier))"
  if [ -e "$target" ]; then
    say "   The $FW_NAME already on this drive will be replaced. I'll keep a copy of it."
  fi
  if has_library "$DRIVE"; then
    say "   NOTE:   this drive holds a rekordbox library. It stays as it is, but an empty drive is safer."
  fi
  say "   No other file will be touched. The whole drive, with all its partitions, is ejected at the end."
  ask "Type yes to continue: "
  [ "$REPLY" = yes ] || { say "Cancelled. Nothing was changed."; return 1; }

  # The drive may have been swapped while the question was open.
  { load_info "$DRIVE" && [ -z "$(why_not)" ] && [ "$(drive_id)" = "$DRIVE_ID" ]; } ||
    { fail "The drive changed since you picked it. Nothing was written."; return 1; }
  [ "$(sha "$src")" = "$want" ] || { fail "The saved firmware file changed. Nothing was written."; return 1; }
  if [ -e "$target" ]; then
    [ -f "$target" ] || { fail "$FW_NAME on the drive is not a normal file."; return 1; }
    old=$(sha "$target")
    store "$target" "$LIBRARY/replaced/$old/$FW_NAME" || { fail "I could not keep a copy of the file on the drive. Nothing was written."; return 1; }
  fi
  if ! { cat "$src" > "$target.tmp" && sync && [ "$(sha "$target.tmp")" = "$want" ] && mv -f "$target.tmp" "$target" && sync; }; then
    rm -f "$target.tmp"
    fail "Writing to the drive failed (it may be full). Do not use this drive on the player yet."; return 1
  fi

  # Unmount and mount again so that the check reads the drive, not memory.
  dev=$(info DeviceIdentifier)
  if ! { diskutil unmount "$dev" >/dev/null && diskutil mount "$dev" >/dev/null && load_info "$dev"; }; then
    fail "I could not reopen the drive to check it. Close windows that use it, then try again. Do not use it on the player yet."; return 1
  fi
  mount=$(info MountPoint)
  [ -n "$mount" ] && [ -f "$mount/$FW_NAME" ] && [ "$(sha "$mount/$FW_NAME")" = "$want" ] ||
    { fail "The file on the drive does not match. Do not use it on the player. Try another drive."; return 1; }
  printf '%s\t%s\t%s\n' "$(date '+%Y-%m-%d %H:%M')" "$(version_of "$src")" "$want" >> "$HISTORY"
  say; say "Done. The file was read back from the drive and matches."
  if diskutil eject "$dev" >/dev/null 2>&1; then say "The drive is ejected. You can unplug it."
  else say "Eject the drive in Finder before you unplug it."; fi
}

player_steps() {
  cat <<STEPS

ON THE PLAYER
  1. Eject any disc. Turn the player off. Unplug its USB drive and computer cable.
  2. Hold USB and RELOOP/EXIT together and turn the player on. Use the USB button in
     the SOURCE SELECT row, not USB STOP. Let go when the update message appears.
  3. Plug in the USB drive. The update starts by itself.
  4. The screen may show the old and new version. You should then see new version $1.
     In the emulator it showed only DOWNLOAD.
  5. DO NOT turn it off or unplug the drive. It takes about 70 seconds.
  6. At COMPLETE, hold the power switch for over 5 seconds to turn it off.
     Unplug the drive, then turn the player on normally.

  If the old and new version are the same, COMPLETE can mean nothing was written.
  If the update fails or you see E-7024, repeat these steps with the USB drive.
  If it still fails, try another FAT32 drive, then a Pioneer service center.
STEPS
}

guard_steps() {
  cat <<'STEPS'

IF THIS VERSION DOESN'T START (only tried in the emulator)
  1. Turn the player on for 3 seconds, then off for 5 seconds. Do this three times,
     also if the display stays dark.
  2. Plug in a FAT32 drive with Original 1.14.
  3. Hold USB and RELOOP/EXIT and turn the player on. Hold until you see DOWNLOAD,
     then wait for COMPLETE.
  Without the buttons, the fourth start shows E-7024 and waits. To leave that, turn
  the player off and on once.
  After installing, start the player normally and leave it on for 15 seconds.
STEPS
}

# --- Player version ---------------------------------------------------------

# Nothing else runs until this has a valid answer.
ask_player_version() {
  local v
  cat <<'STEPS'

CDJ-350 UPDATER

This puts firmware on a USB drive for your CDJ-350. The player updates from that
drive, not over a cable from the computer.

FIRST: CHECK WHICH FIRMWARE YOUR PLAYER RUNS NOW
  1. Turn the player on normally.
  2. Hold DISPLAY/UTILITY for at least 1 second.
  3. Turn the rotary selector to the right until you see the version (VERSION No.).
  4. Read the number, then press DISPLAY/UTILITY to leave.
  If it shows two numbers, such as V0.17 (1.14), use the first one.

STEPS
  while :; do
    ask "Version on the player (such as 1.14), or q to quit: "
    v=$(printf '%s' "$REPLY" | tr -d ' ' | tr ',' '.')
    v=${v#[vV]}
    case $v in
      q|Q) exit 0 ;;
      [01].[0-9][0-9]) break ;;
      *) say "Please type the number exactly as the player shows it, such as 1.14." ;;
    esac
  done
  PLAYER=$v
  mkdir -p "$LIBRARY" && printf '%s\t%s\n' "$(date '+%Y-%m-%d %H:%M')" "$PLAYER" >> "$LIBRARY/player-versions.txt"
  say
  case $PLAYER in
    "$STOCK_VERSION") say "Player: $PLAYER. That is Pioneer's latest version, though some mods also show it." ;;
    0.*) say "Player: $PLAYER. That is a mod. You can install another mod or go back to the original." ;;
    1.0*|1.1[0-3]) say "Player: $PLAYER. That is an older Pioneer version. I suggest option 2 first, which"
       say "brings it to the original $STOCK_VERSION. Mods here are made from that version." ;;
    *) say "Player: $PLAYER. Pioneer's latest is $STOCK_VERSION, so this is probably a mod." ;;
  esac
}

# --- Menu actions -----------------------------------------------------------

guarded() { case " $GUARDED " in *" $1 "*) return 0 ;; esac; return 1; }

emulator_only() {   # sha file
  case $EMULATOR_ONLY$EXFAT_FREEZE in *"$1"*) return 0 ;; esac
  grep -qsF "$EMULATOR_ONLY_NOTE" "$(dirname "$2")/README.md"
}

# One of the builds offered for a real player.
install_build() {   # folder sha
  FILE=$BUILDS/$1/$FW_NAME
  [ -f "$FILE" ] || { fail "I can't find builds/$1. Keep the Installers folder next to the builds folder."; return 1; }
  [ "$(sha "$FILE")" = "$2" ] || { fail "The file in builds/$1 is not the one I know (its checksum differs). I won't use it."; return 1; }
  need_original && { FILE=$BUILDS/$1/$FW_NAME; install_mod; }
}

install_other() {
  need_original || return 1
  say; say "Drag the modded $FW_NAME into this window and press Return."
  ask_file "Modded file: " && install_mod
}

install_mod() {   # uses FILE
  local h saved last
  h=$(sha "$FILE")
  [ "$h" != "$STOCK_SHA" ] || { fail "That is the original firmware. Use option 2 for it."; return 1; }
  cat "$FILE" > "$TMP/mod" && h=$(sha "$TMP/mod") || { fail "I could not read the file."; return 1; }
  check_mod "$TMP/mod" || return 1
  if [ "$VERSION" = "$PLAYER" ] && [ "${VERSION%%.*}" != 0 ]; then
    fail "Your player already shows $VERSION, so it would skip this file. Make the mod with another version number, or go back to the original first."
    return 1
  fi
  say; say "The file passed the checks. Version label: $VERSION"
  say "SHA-256: $h"
  say "Compare the SHA-256 with the one from where you got the file, if it gives one."
  say
  if guarded "$h"; then
    say "WAY BACK: this version has the boot guard. If the player doesn't start, three failed"
    say "starts should open Pioneer's recovery program. That has only been tried in the emulator."
  else
    say "RISK: going back needs a mod that still starts. This version has no boot guard. If it"
    say "crashes at start-up, no button is known to bring the player back."
  fi
  say "Use a player you can do without."
  if emulator_only "$h" "$FILE"; then
    say
    say "WARNING: THIS BUILD IS FOR THE EMULATOR ONLY. DO NOT PUT IT ON A REAL PLAYER YET."
    say "It makes deep changes that have never run on a real CDJ-350."
    case $EXFAT_FREEZE in *"$h"*)
      say "It has the exFAT code that froze a real CDJ-850 when an exFAT stick was plugged in." ;;
    esac
    say "Boot guard 0.24 and Standard guarded 0.27 must have worked on your player first."
    say "Press Return to cancel, which is what I advise."
    ask "To go on anyway, type EMULATOR ONLY in capitals: "
    [ "$REPLY" = "EMULATOR ONLY" ] || { say "Cancelled. Nothing was changed."; return 1; }
  fi
  last=$(awk -F '\t' -v v="$VERSION" -v h="$h" '$2 == v && $3 != h' "$HISTORY" 2>/dev/null)
  if [ -n "$last" ] && [ "${VERSION%%.*}" != 0 ]; then
    say
    say "WARNING: you already prepared a different mod labelled $VERSION. If that one is on the"
    say "player, it will skip this one. Use another version number, or go back to the original first."
    ask "Type yes to continue anyway: "
    [ "$REPLY" = yes ] || { say "Cancelled. Nothing was changed."; return 1; }
  fi
  saved=$LIBRARY/modded/$VERSION-$(echo "$h" | cut -c1-12)/$FW_NAME
  store "$TMP/mod" "$saved" || { fail "I could not save a copy."; return 1; }
  write_drive "$saved" "$h" "MODDED firmware, version $VERSION" && player_steps "$VERSION" &&
    { ! guarded "$h" || guard_steps; }
}

restore_original() {
  need_original || return 1
  if [ "$PLAYER" = "$STOCK_VERSION" ]; then
    say; say "Your player shows $STOCK_VERSION. If it runs Pioneer's original, it will skip this file, which"
    say "is harmless. If it runs a mod that only shows $STOCK_VERSION, the original will be installed."
  fi
  write_drive "$ORIGINAL" "$STOCK_SHA" "ORIGINAL Pioneer firmware, version $STOCK_VERSION" && player_steps "$STOCK_VERSION"
}

# The original with the version label's first digit set to 0. By the traced
# rule the player always writes such a file. The label is not checksummed.
restore_forced() {
  local out=$TMP/forced
  need_original || return 1
  say
  say "Use this only if a mod is still running but the player showed 1.14 > 1.14."
  say "It makes a copy of the original with one byte changed, so its version reads 0.14."
  say "Afterwards, use option 2 to put the exact original back."
  { bytes "$ORIGINAL" 0 "$VERSION_AT"; printf 0; tail -c +"$((VERSION_AT + 2))" "$ORIGINAL"; } > "$out"
  [ "$(cmp -l "$ORIGINAL" "$out" | wc -l | tr -d ' ')" = 1 ] && check_mod "$out" || { fail "I could not make the copy."; return 1; }
  write_drive "$out" "$(sha "$out")" "ORIGINAL firmware relabelled 0.14" && player_steps 0.14
}

ask_player_version
while :; do
  cat <<MENU

PICK THE FIRMWARE VERSION YOU WANT  (the player shows $PLAYER now)

  For a real CDJ-350. For the first test, go in this order:
   1  Candidate 0.14      First test: 3 bytes changed, no new features
   2  Original 1.14       Go back to Pioneer's firmware, and check that it works
   3  Boot guard 0.24     1.14 plus a way back if a mod doesn't start. Rehearse it here
   4  Standard 0.27       Better loops, FLAC, track info, sorting, with the boot guard.
                          Replaces 0.15

  None of the mods has run on a real CDJ-350 yet. Experimental 0.17 and List view 0.26
  are off this list: they have a fault that can freeze the player with an exFAT stick.

   f  Another firmware file
   s  The player skipped the original (it showed 1.14 > 1.14)
   q  Quit

MENU
  ask "Type 1 to 4, f, s or q: "
  case $REPLY in
    1) install_build $CANDIDATE ;;
    2) restore_original ;;
    3) install_build $GUARD ;;
    4) install_build $STANDARD ;;
    f|F) install_other ;;
    s|S) restore_forced ;;
    q|Q) exit 0 ;;
    *) say "Type 1, 2, 3, 4, f, s or q." ;;
  esac
done
