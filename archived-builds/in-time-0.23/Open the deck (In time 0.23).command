#!/bin/bash
# Opens the clickable CDJ-350 on screen with the In time 0.23 test firmware and
# the emulator's current USB stick. Needs the CDJ-350 Tester, already set up.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TESTER="$HERE/../../Installers/CDJ-350 Tester"
export CDJ350_WORK="${CDJ350_WORK:-$HOME/CDJ350-Emulator}"
export UPDATE="$HERE/C350MAIN.UPD"
/bin/bash "$TESTER/CDJ-350 Tester.command" --setup-only
PYTHONPATH="$TESTER/files" "$CDJ350_WORK/tester/venv/bin/python" - "${1:-open}" <<'PY'
import os, sys
from cdj350_tester import cli
cli.FIRMWARES['in-time-0.23'] = 'In time 0.23'
cli.UPDATES['in-time-0.23'] = os.environ['UPDATE']
if sys.argv[1] == 'install':
    cli.test_stick()
    for name, good, note in cli.install_check('in-time-0.23'):
        print('PASS' if good else 'FAIL', name + ':', note)
else:
    raise SystemExit(cli.open_deck(['in-time-0.23']))
PY
