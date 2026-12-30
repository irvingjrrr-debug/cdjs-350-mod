#!/bin/bash
# Tests the updater on a REAL drive: writes the original, every mod in the builds
# folder that isn't marked emulator only, and the original again, and checks each file on the drive.
# Use an empty test partition only. Needs macOS.
# Usage: bash test_on_drive.sh <volume name> <results file.md>
set -u
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
APP="$HERE/../CDJ-350 Updater.command"
NAME=$1; OUT=$2; V=/Volumes/$NAME
STOCK=$ROOT/builds/stock-1.14/C350MAIN.UPD
die() { echo "NOT RUN: $*"; exit 2; }
get() { diskutil info -plist "$1" > "$T/i.plist" 2>/dev/null && /usr/libexec/PlistBuddy -c "Print :$2" "$T/i.plist" 2>/dev/null; }
sha() { shasum -a 256 < "$1" | cut -d' ' -f1; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT

[ -d "$V" ] || die "$V is not mounted"
[ "$(get "$V" Internal)" = false ] && [ "$(get "$V" BusProtocol)" = USB ] || die "not a USB drive"
extra=$(ls "$V" | grep -v '^C350MAIN\.UPD$'); [ -z "$extra" ] || die "$NAME is not an empty test partition: $extra"
DEV=$(get "$V" DeviceIdentifier); DISK=$(get "$V" ParentWholeDisk); MODEL=$(get "$DISK" MediaName); SIZE=$(get "$V" TotalSize)

# Names, sizes and dates of everything visible on the other partitions and drives.
others() {
  local p
  for p in /Volumes/*; do
    { [ "$p" != "$V" ] && [ ! -L "$p" ] && [ "$(get "$p" BusProtocol)" = USB ]; } || continue
    echo "$p"; find "$p" -name '.?*' -prune -o -type f -exec stat -f '%N %z %m' {} + | sort
  done
}
others > "$T/before"

# Ejecting would need the drive replugged each time, so all runs but the last
# only unmount. The last run uses the real eject.
mkdir "$T/bin"
printf '%s\n' '#!/bin/bash' 'if [ "$1" = eject ] && [ -z "${REAL_EJECT:-}" ]; then exec /usr/sbin/diskutil unmount "$2"; fi' 'exec /usr/sbin/diskutil "$@"' > "$T/bin/diskutil"
chmod +x "$T/bin/diskutil"

{ echo "# Updater on a real USB drive"; echo; date '+%-d %B %Y, %H:%M'; echo
  echo "- Drive: $NAME ($MODEL, $((SIZE / 1000000)) MB, FAT32), macOS $(sw_vers -productVersion)"
  echo "- Updater: SHA-256 \`$(sha "$APP")\`"; echo
  echo "| Step | Written | Result | Seconds |"; echo "| --- | --- | --- | --- |"; } > "$T/md"

fails=0; step=0
run() {   # label file [mod]
  local label=$1 file=$2 start=$SECONDS rc result
  step=$((step + 1))
  PATH="$T/bin:$PATH" CDJ_LIBRARY="$T/lib" expect "$HERE/drive_run.exp" "$APP" "$NAME" "$DEV" "$STOCK" ${3+"$3"} > "$T/log" 2>&1; rc=$?
  if [ $rc -ne 0 ]; then result="FAIL: $(grep -E 'STOPPED' "$T/log" | head -2 | tr '\r\n' '  ')"; sed 's/^/    | /' "$T/log"
  elif [ -n "${REAL_EJECT:-}" ]; then
    if diskutil info "$DEV" >/dev/null 2>&1; then result="PASS, but the drive was still attached after the eject"; else result="PASS, read back by the updater, then ejected"; fi
  else
    diskutil mount "$DEV" >/dev/null
    if cmp -s "$file" "$V/C350MAIN.UPD" && [ "$(ls "$V")" = C350MAIN.UPD ]; then result="PASS, identical after reopening the drive"; else result="FAIL: the file on the drive differs"; fi
  fi
  case $result in PASS*) ;; *) fails=$((fails + 1)) ;; esac
  echo "| $step | $label | $result | $((SECONDS - start)) |" | tee -a "$T/md"
}

run "stock-1.14" "$STOCK"
for b in "$ROOT"/builds/*/; do
  b=${b%/}; [ "${b##*/}" = stock-1.14 ] || [ ! -f "$b/C350MAIN.UPD" ] || grep -qsF "Do not put this file on a real CDJ-350" "$b/README.md" || run "${b##*/}" "$b/C350MAIN.UPD" "$b/C350MAIN.UPD"
done
others > "$T/after"
if cmp -s "$T/before" "$T/after"; then same="PASS, nothing changed ($(grep -c . "$T/before") lines compared)"; else same="FAIL: something changed"; fails=$((fails + 1)); diff "$T/before" "$T/after" | head -20; fi
export REAL_EJECT=1
run "stock-1.14 (going back)" "$STOCK"
{ echo; echo "Files on the other partitions and USB drives (names, sizes, dates): $same."; echo
  echo "This tests the USB drive only. Nothing was installed on a CDJ-350."; } >> "$T/md"
mkdir -p "$(dirname "$OUT")" && cp "$T/md" "$OUT"; echo; cat "$OUT"; echo; echo "$fails failed"; [ $fails -eq 0 ]
