"""python emulator_run.py <qemu> <emulator source> <firmware> <flash> <stick> [cable port]"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from cdj350_tester import emulator, link, runner, signal
qemu, source, firmware, flash, stick = sys.argv[1:6]
port = int(sys.argv[6]) if len(sys.argv) > 6 else None
server = None
if port:
    server = link.Server(link.EmulatorTransport(port), [link.Drive('TEST', stick)]); server.start()
d = emulator.Emulator(qemu, source, flash, None if port else stick, port)
try:
    d.start()
    if port:
        d.cable_drive()
    d.load_first()
    runner.run(d, firmware, signal.Matcher())
finally:
    d.close()
if server:
    print('cable: %d reads, %d errors, %d retries, %s' % (server.reads, server.errors, server.retries, server.failure))
