#!/usr/bin/env python3
"""Make a Ghidra project of the CDJ firmware, named with FruityLemonade's notes.

usage: make_project.py <project folder> <cdj-850-emulator checkout> <model>...

Models: cdj350, cdj400. Run the checkout's scripts/firmware/prepare_firmware.sh
--install for each model first. GHIDRA_INSTALL_DIR must point to Ghidra.
"""
import sys
from pathlib import Path

import pyghidra

SH2A, COLDFIRE = "SuperH:BE:32:SH-2A", "68000:BE:32:Coldfire"
IMAGES = {
    # model: [(file in extract/<model>, program name, language, base address)]
    "cdj350": [
        ("main_unpacked.bin", "c350_main_unpacked.bin", SH2A, 0x0C000000),
        ("boot.bin", "c350_boot.bin", SH2A, 0x0),
    ],
    "cdj400": [
        ("main_unpacked.bin", "main_unpacked.bin", COLDFIRE, 0x31000000),
        ("flash_cdj400.bin", "flash_cdj400.bin", COLDFIRE, 0x0),
    ],
}

RAM_END = {("cdj350", 0x0C000000): 0x0E000000, ("cdj400", 0x31000000): 0x33000000}


def main():
    folder, repo, models = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3:]
    pyghidra.start()
    from ghidra.app.util.opinion import BinaryLoader
    from ghidra.util.task import TaskMonitor
    from java.io import File

    folder.mkdir(parents=True, exist_ok=True)
    for model in models:
        with pyghidra.open_project(folder, model, create=True) as project:
            for file, name, lang, base in IMAGES[model]:
                loader = (pyghidra.program_loader().project(project)
                          .source(File(str(repo / "extract" / model / file)))
                          .name(name).language(lang)
                          .loaders(BinaryLoader).addLoaderArg("-loader-baseAddr", f"{base:x}"))
                with loader.load() as results:
                    program = results.getPrimaryDomainObject()
                    if (model, base) in RAM_END:
                        # The working memory behind the image: one of the bundled
                        # comments sits there, and references into it resolve.
                        with pyghidra.transaction(program, "Add RAM"):
                            start = program.getMaxAddress().add(1)
                            size = RAM_END[model, base] - start.getOffset()
                            program.getMemory().createUninitializedBlock("ram", start, size, False)
                    results.save(TaskMonitor.DUMMY)
                print("imported", model, name, flush=True)


if __name__ == "__main__":
    main()
