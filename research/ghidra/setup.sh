#!/usr/bin/env bash
# Install Ghidra 12.2 and pyghidra-mcp on Linux, load the CDJ-350 v1.14 firmware
# and start the MCP server on http://127.0.0.1:8123/mcp
#
# usage: setup.sh <work folder> <cdj-850-emulator checkout> <C350MAIN.UPD>
#
# Needs git, curl, unzip, uv, root for apt, 3 GB of disk and about 5 minutes.
set -euo pipefail
work=$(mkdir -p "$1" && cd "$1" && pwd); repo=$(cd "$2" && pwd); update=$(realpath "$3")
here=$(cd "$(dirname "$0")" && pwd)

# Ghidra 12.2 needs Java 25.
export JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64
if [ ! -x "$JAVA_HOME/bin/javac" ]; then
    apt-get update -qq
    apt-get install -y -qq openjdk-25-jdk-headless
fi

export GHIDRA_INSTALL_DIR=$work/ghidra_12.2_PUBLIC
if [ ! -d "$GHIDRA_INSTALL_DIR" ]; then
    curl -fsSL -o "$work/ghidra.zip" https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip
    echo "2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67  $work/ghidra.zip" | sha256sum -c -
    unzip -q "$work/ghidra.zip" -d "$work"
fi

python=$work/venv/bin/python
[ -x "$python" ] || uv venv -q --python 3.12 "$work/venv"
uv pip install -q --python "$python" pyghidra-mcp==0.3.0

[ -f "$repo/extract/cdj350/main_unpacked.bin" ] ||
    "$repo/scripts/firmware/prepare_firmware.sh" --model cdj350 --install "$update"

# PyGhidra prints harmless "Java slot is null" tracebacks; keep them in the log.
log=$work/setup.log
if [ ! -f "$work/project/cdj350.gpr" ]; then
    {
        "$python" "$here/make_project.py" "$work/project" "$repo" cdj350
        "$python" "$repo/scripts/ghidra/apply_cdj850_annotations.py" "$work/project/cdj350.gpr" c350_main_unpacked.bin
        "$python" "$here/name_boot.py" "$work/project"
        "$python" "$here/analyze.py" "$work/project" cdj350 c350_main_unpacked.bin
    } >"$log" 2>&1
    grep -E '^(imported|c350|functions)' "$log"
fi

echo "Starting the MCP server; stop it with Ctrl+C."
exec "$work/venv/bin/pyghidra-mcp" -t streamable-http -p 8123 --project-path "$work/project/cdj350.gpr"
