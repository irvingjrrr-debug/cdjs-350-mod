#!/bin/bash
# Runs the updater on dummy firmware and dummy folders. Touches no real drive:
# diskutil is replaced by a stand-in that only accepts info/unmount/mount/eject.
set -u
export LC_ALL=C
APP="$(cd "$(dirname "$0")/.." && pwd)/CDJ-350 Updater.command"
T=$(mktemp -d "${TMPDIR:-/tmp}/cdj350test.XXXXXX"); trap 'rm -rf "$T"' EXIT
pass=0; bad=0
ok() { if eval "$2"; then pass=$((pass+1)); echo "ok    $1"; else bad=$((bad+1)); echo "FAIL  $1"; sed 's/^/      | /' "$T/out"; fi; }
sha() { shasum -a 256 < "$1" | cut -d' ' -f1; }
oct() { printf "\\$(printf %03o "$1")"; }

# dummy <file> <version> <fill char> [boot char] [checksum error] [model]
dummy() {
  local n=5000 s b
  b=$(printf %d "'$3")
  s=$(( (n/256 + n%256 + n*b + ${5:-0}) % 65536 ))
  { head -c 393216 /dev/zero | tr '\0' "${4:-B}"; printf '%s\0\0\0\0' "${6:-CDJ-350 MAIN}"; printf '%s' "$2"; head -c 12 /dev/zero
    oct 0; oct 0; oct $((n/256)); oct $((n%256)); head -c $n /dev/zero | tr '\0' "$3"; oct $((s/256)); oct $((s%256)); head -c 1000 /dev/zero; } > "$1"
}
mkdir -p "$T/bin" "$T/in put" "$T/vol" "$T/meta"
cat > "$T/bin/diskutil" <<'S'
#!/bin/bash
echo "$*" >> "$T/calls"
case $1 in
  info) k=${3##*/}; for m in "$T/meta/"*; do if [ "${m##*/}" = "$k" ] || grep -q "^DeviceIdentifier=$k\$" "$m"; then cat "$m"; exit 0; fi; done; exit 1 ;;
  unmount) [ -z "${CORRUPT:-}" ] || echo x >> "$T/vol/DJ USB/C350MAIN.UPD" ;;
  mount|eject) ;;
  *) echo "FORBIDDEN $*" >> "$T/forbidden"; exit 1 ;;
esac
S
cat > "$T/bin/pb" <<'S'
#!/bin/bash
k=${2#Print :}; grep "^$k=" "$3" | cut -d= -f2-
S
chmod +x "$T/bin/"*
vol() { mkdir -p "$T/vol/$1"; printf '%s\n' "Internal=$3" "BusProtocol=$4" "FilesystemType=$5" "WritableVolume=true" "DeviceIdentifier=$2" "VolumeUUID=U-$2" "TotalSize=8000000000" "MediaName=" "ParentWholeDisk=${2%s?}" "MountPoint=$T/vol/$1" > "$T/meta/$1"
  printf '%s\n' "DeviceIdentifier=${2%s?}" "MediaName=Dummy ${2%s?}" > "$T/meta/whole-${2%s?}"; }
vol "Backup" disk4s1 false USB apfs
vol "DJ USB" disk5s1 false USB msdos
vol "Exfat" disk6s1 false USB exfat
vol "Mac HD" disk1s1 true "Apple Fabric" apfs
vol "Later FAT" disk5s2 false USB msdos
vol "After exFAT" disk6s2 false USB msdos
U="$T/vol/DJ USB"; echo music > "$U/song.wav"

O="$T/in put/original.UPD"; M="$T/in put/mod115.UPD"
dummy "$O" 1.14 A; dummy "$M" 1.15 C; dummy "$T/in put/mod115b.UPD" 1.15 D; dummy "$T/in put/mod014.UPD" 0.14 E
dummy "$T/in put/trap.UPD" 1.14 C; dummy "$T/in put/boot.UPD" 1.15 C X; dummy "$T/in put/sum.UPD" 1.15 C B 1
dummy "$T/in put/850.UPD" 1.15 C B 0 "CDJ-850 MAIN"; head -c 395000 "$M" > "$T/in put/short.UPD"
STOCK=$(sha "$O"); LIB="$T/lib"
run() { raw "${PV:-1.14}" "$@"; }
raw() { printf '%s\n' "$@" | PATH="$T/bin:$PATH" T="$T" CDJ_LIBRARY="$LIB" CDJ_BUILDS="${CDJ_BUILDS:-$T/none}" CDJ_VOLUMES="$T/vol" CDJ_PLISTBUDDY="$T/bin/pb" CDJ_TEST_STOCK_SHA="$STOCK" /bin/bash "$APP" > "$T/out" 2>&1; }
has() { grep -qF -- "$1" "$T/out"; }
esc() { printf '%s' "$1" | sed 's/ /\\ /g'; }

raw "" 2 1.1 latest q;                ok "won't start without a version" 'has "FIRST: CHECK" && ! has "PICK THE FIRMWARE" && [ ! -e "$LIB" ]'
raw q;                              ok "a menu number is not taken as a version" '! has "PICK THE FIRMWARE"'
raw "V0,17 " q;                     ok "accepts V0,17 and explains it is a mod" 'has "the player shows 0.17 now" && has "That is a mod"'
raw 1.06 q;                         ok "suggests the original first on old firmware" 'has "option 2 first"'
run 2 "$M" q;                       ok "refuses a wrong original" 'has "checksum differs" && [ ! -e "$LIB/original" ]'
run 2 "$O" "" q;                    ok "saves the original; cancel writes nothing" 'cmp -s "$O" "$LIB/original/C350MAIN.UPD" && [ ! -e "$U/C350MAIN.UPD" ]'
                                    ok "offers only the USB FAT drive" 'has "2  DJ USB (8000 MB, Dummy disk5, disk5s1)" && [ "$(grep -c " MB, " "$T/out")" = 2 ]'
                                    ok "refuses a second FAT32 partition, allows one after exFAT" 'has "Later FAT: can'"'"'t be used" && has "1  After exFAT"'
                                    ok "hides the internal disk, explains exFAT" '! has "Mac HD" && has "Exfat: can'"'"'t be used"'
run f "$M" 2 no q;                  ok "anything but yes writes nothing" '[ ! -e "$U/C350MAIN.UPD" ]'
echo earlier > "$U/C350MAIN.UPD"
run f "$(esc "$M") " 2 yes q;       ok "UPDATE: mod is on the drive (dragged path)" 'cmp -s "$M" "$U/C350MAIN.UPD" && has "read back" && has "new version 1.15"'
                                    ok "replaced file was kept" 'grep -rq earlier "$LIB/replaced"'
run 2 2 yes q;                      ok "RESTORE: exact original is on the drive" 'cmp -s "$O" "$U/C350MAIN.UPD" && has "new version 1.14"'
                                    ok "other files untouched, no leftovers" '[ "$(cat "$U/song.wav")" = music ] && [ "$(ls "$U" | wc -l | tr -d " ")" = 2 ]'
for c in "trap|labelled 1.14" "boot|start-up and recovery" "sum|built-in checksum" "850|another player" "short|cut short"; do
  run f "$T/in put/${c%%|*}.UPD" 2 yes q; ok "refuses bad mod: ${c%%|*}" 'has "${c#*|}" && cmp -s "$O" "$U/C350MAIN.UPD"'
done
PV=1.15 run f "$M" 2 yes q;         ok "refuses a mod the player would skip" 'has "already shows 1.15" && cmp -s "$O" "$U/C350MAIN.UPD"'
run f "$O" q;                       ok "refuses the original as a mod" 'has "Use option 2"'
run f "$T/in put/mod115b.UPD" no q; ok "warns about a second mod with the same number" 'has "WARNING" && cmp -s "$O" "$U/C350MAIN.UPD"'
run f "$T/in put/mod014.UPD" 2 yes q; ok "accepts a 0.14 mod" 'cmp -s "$T/in put/mod014.UPD" "$U/C350MAIN.UPD"'
mkdir "$T/in put/emu"; dummy "$T/in put/emu/C350MAIN.UPD" 0.23 F; echo "Do not put this file on a real CDJ-350. Reason." > "$T/in put/emu/README.md"
run f "$T/in put/emu/C350MAIN.UPD" yes q; ok "emulator-only build: yes is not enough" 'has "FOR THE EMULATOR ONLY" && has "Cancelled" && cmp -s "$T/in put/mod014.UPD" "$U/C350MAIN.UPD"'
run f "$T/in put/emu/C350MAIN.UPD" "EMULATOR ONLY" 2 no q; ok "emulator-only build: goes on after the typed words" 'has "Which drive?"'
run f "$T/in put/mod014.UPD" q;     ok "no emulator-only warning for other mods" '! has "FOR THE EMULATOR ONLY"'
run s 2 yes q;                      ok "relabelled original differs in one byte" '[ "$(cmp -l "$O" "$U/C350MAIN.UPD" | wc -l | tr -d " ")" = 1 ] && has "new version 0.14"'
export CORRUPT=1; run 2 2 yes q; unset CORRUPT; ok "catches a bad drive on read-back" 'has "does not match" && ! has "ON THE PLAYER"'
chmod 644 "$LIB/original/C350MAIN.UPD"; echo x >> "$LIB/original/C350MAIN.UPD"
run 2 "" q;                         ok "refuses a damaged saved original" 'has "no longer matches"'
mkdir -p "$T/fake/stock-1.14" "$T/fake/boot-guard-0.24"; dummy "$T/fake/stock-1.14/C350MAIN.UPD" 1.14 A; dummy "$T/fake/boot-guard-0.24/C350MAIN.UPD" 0.24 C
mkdir "$U/PIONEER"
LIB="$T/lib2"; CDJ_BUILDS="$T/fake" run 2 2 yes q; ok "finds the original in the builds folder by itself" '! has "Original file:" && cmp -s "$T/fake/stock-1.14/C350MAIN.UPD" "$U/C350MAIN.UPD"'
                                    ok "points out a rekordbox library on the drive" 'has "disk5s1), holds a rekordbox library" && has "an empty drive is safer"'
CDJ_BUILDS="$T/fake" run 3 q; ok "refuses a listed build that was changed" 'has "is not the one I know" && ! has "Which drive?"'
run 1 q;                            ok "says so when the builds folder is missing" 'has "Keep the Installers folder next to"'
BUILDS="$(dirname "$APP")/../../builds"
if [ -d "$BUILDS" ]; then
  OLD="$BUILDS/../archived-builds"
  LIB="$T/lib4"; mkdir -p "$LIB/original"; cp "$BUILDS/stock-1.14/C350MAIN.UPD" "$LIB/original/"
  STOCK=$(sha "$BUILDS/stock-1.14/C350MAIN.UPD")
  cp "$U/C350MAIN.UPD" "$T/was"
  for b in "$BUILDS"/*/ "$OLD"/*/; do
    [ -f "$b/C350MAIN.UPD" ] || continue
    b=${b%/}; n=${b##*/}; cp "$b/C350MAIN.UPD" "$T/in put/loose.UPD"
    # As a loose file, without the README beside it.
    case $n in
      stock-*|candidate-*|boot-guard-*|standard-*|bass-apart-0.18) ;;
      *) if grep -qsF "exfat-lock.patch" "$b/recipe.txt"; then :; else
           run f "$T/in put/loose.UPD" yes q
           ok "warns about the exFAT fault: $n" 'has "FOR THE EMULATOR ONLY" && has "froze a real CDJ-850" && has "Cancelled" && cmp -s "$T/was" "$U/C350MAIN.UPD"'; fi ;;
    esac
    if grep -qsF "Do not put this file on a real CDJ-350" "$b/README.md"; then
      run f "$b/C350MAIN.UPD" yes q
      ok "warns when the README says emulator only: $n" 'has "FOR THE EMULATOR ONLY" && has "Cancelled" && cmp -s "$T/was" "$U/C350MAIN.UPD"'
    fi
  done
  # The real builds, on the dummy drive.
  STOCK=$(sha "$BUILDS/stock-1.14/C350MAIN.UPD"); LIB="$T/lib3"
  for c in "1 candidate-0.14" "2 stock-1.14" "3 boot-guard-0.24" "4 standard-guarded-0.27"; do
    CDJ_BUILDS="$BUILDS" run "${c%% *}" 2 yes q
    ok "menu ${c%% *} writes ${c#* }" 'cmp -s "$BUILDS/${c#* }/C350MAIN.UPD" "$U/C350MAIN.UPD" && has "new version ${c##*-}" && ! has "FOR THE EMULATOR ONLY"'
    case $c in
      *guard*) ok "menu ${c%% *} explains the way back" 'has "WAY BACK" && has "three times" && ! has "RISK: going"' ;;
      *stock*) ;;
      *) ok "menu ${c%% *} warns that there is no boot guard" 'has "has no boot guard" && ! has "DOESN'"'"'T START"' ;;
    esac
  done
  for k in 5 6; do CDJ_BUILDS="$BUILDS" run $k q; ok "menu $k is gone" '! has "Which drive?" && has "Type 1, 2, 3, 4, f"'; done
fi
ok "never asked diskutil to erase or format" '[ ! -e "$T/forbidden" ]'
echo; echo "$pass passed, $bad failed"; [ $bad -eq 0 ]
