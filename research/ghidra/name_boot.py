#!/usr/bin/env python3
"""Mark the CDJ-350 boot loader's entry points and analyse it.

usage: name_boot.py <project folder>

Stage 1 copies stage 2 (0x10000) to memory and jumps there, so Ghidra cannot
find stage 2 by itself.
"""
import sys
from pathlib import Path

import pyghidra

ENTRIES = {0x100: "boot_reset", 0x100B2: "boot_sum_image", 0x10160: "boot_stage2_main"}

pyghidra.start()
from ghidra.program.flatapi import FlatProgramAPI  # noqa: E402
from ghidra.util.task import TaskMonitor  # noqa: E402

with pyghidra.open_project(Path(sys.argv[1]).resolve(), "cdj350") as project:
    with pyghidra.program_context(project, "/c350_boot.bin") as program:
        api = FlatProgramAPI(program)
        with pyghidra.transaction(program, "Boot entries"):
            for offset, name in ENTRIES.items():
                address = api.toAddr(offset)
                api.disassemble(address)
                if api.getFunctionAt(address) is None:
                    api.createFunction(address, name)
        pyghidra.analyze(program)
        program.getDomainFile().save(TaskMonitor.DUMMY)
        print("functions:", program.getFunctionManager().getFunctionCount())
