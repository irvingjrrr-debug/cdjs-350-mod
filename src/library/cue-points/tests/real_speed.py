"""Does the emulator keep up when the deck's processor is slowed down to a real
deck's speed? Prints the deck's clock against real time, on an unseen deck.

  "$CDJ350_WORK/tester/venv/bin/python" real_speed.py [SHIFT ...]     (default 4 3)

SHIFT is QEMU's: 2 to the power of it is nanoseconds per instruction, so 4 is
16 ns. 1.00x means that the clickable deck can run at that speed.
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import try_own_track as own  # noqa: E402

real = subprocess.Popen


def slowed(shift):
    def start(command, *a, **k):
        if isinstance(command, list):
            command = ['shift=%s,align=on,sleep=on' % shift if x == 'shift=2,align=off,sleep=off' else x for x in command]
        return real(command, *a, **k)
    return start


for shift in sys.argv[1:] or ('4', '3'):
    subprocess.Popen = slowed(shift)
    deck = own.emulator.Emulator(own.cli.QEMU, own.cli.SOURCE, own.cli.flash_image(own.BUILD), own.cli.STICK)
    subprocess.Popen = real
    try:
        subprocess.Popen = slowed(shift)
        deck.start()
        subprocess.Popen = real
        own.load_first(deck)
        for _ in range(3):
            before, at = deck._peek(own.emulator.MILLISECONDS), time.monotonic()
            time.sleep(5)
            print('shift %s: deck clock %.2fx of real time' % (
                shift, (deck._peek(own.emulator.MILLISECONDS) - before) / 1000 / (time.monotonic() - at)), flush=True)
    finally:
        subprocess.Popen = real
        deck.close()
