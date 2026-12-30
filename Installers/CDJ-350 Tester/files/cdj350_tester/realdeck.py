"""A real CDJ-350: you press the buttons, the computer listens."""
import queue
import time

import numpy as np


def inputs():
    import sounddevice
    return [(i, d['name']) for i, d in enumerate(sounddevice.query_devices()) if d['max_input_channels']]


class RealDeck:
    name = 'real deck'

    def __init__(self, device):
        import sounddevice
        self.blocks = queue.Queue()
        channels = min(2, sounddevice.query_devices(device)['max_input_channels'])
        self.stream = sounddevice.InputStream(
            device=device, samplerate=44100, channels=channels, dtype='float32',
            callback=lambda data, *_: self.blocks.put(data[:, 0].copy()))
        self.stream.start()

    def wait(self, seconds):
        time.sleep(seconds)

    def audio(self):
        out = []
        while not self.blocks.empty():
            out.append(self.blocks.get())
        return np.concatenate(out) if out else np.zeros(0, 'f4')

    def press(self, action):
        pass                                     # the person does it

    def close(self):
        self.stream.close()
