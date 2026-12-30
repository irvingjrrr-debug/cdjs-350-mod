#!/usr/bin/env python3
"""Run Ghidra's own analysis on one program and save it.

usage: analyze.py <project folder> <model> <program>
"""
import sys
from pathlib import Path

import pyghidra

pyghidra.start()
from ghidra.util.task import TaskMonitor  # noqa: E402

with pyghidra.open_project(Path(sys.argv[1]).resolve(), sys.argv[2]) as project:
    with pyghidra.program_context(project, "/" + sys.argv[3]) as program:
        pyghidra.analyze(program)
        program.getDomainFile().save(TaskMonitor.DUMMY)
        print("functions:", program.getFunctionManager().getFunctionCount())
