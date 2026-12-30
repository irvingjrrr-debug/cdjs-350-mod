"""A small FLAC writer for the test track: 16-bit, 44.1 kHz, stereo.

Made here rather than shipped as a file, because programs that tag files put
an ID3 tag in front of a FLAC, and the FLAC mod does not play those.
Predictor and residual coding are the ordinary ones (fixed order 2, Rice).
"""
import hashlib
import struct

import numpy as np

BLOCK, RATE = 4096, 44100


def _crc_table(poly, bits):
    out = []
    for value in range(256):
        value <<= bits - 8
        for _ in range(8):
            value = value << 1 ^ (poly if value >> (bits - 1) else 0)
        out.append(value & (1 << bits) - 1)
    return out


CRC8, CRC16 = _crc_table(0x107, 8), _crc_table(0x18005, 16)


def _crc8(data):
    crc = 0
    for byte in data:
        crc = CRC8[crc ^ byte]
    return crc


def _crc16(data):
    crc = 0
    for byte in data:
        crc = (crc << 8 & 0xFFFF) ^ CRC16[crc >> 8 ^ byte]
    return crc


def _bits(value, width):
    return (np.asarray(value).reshape(-1, 1) >> np.arange(width - 1, -1, -1) & 1).astype('u1').ravel()


def _subframe(x):
    """One channel of one block: two plain samples, then the coded rest."""
    rest = np.diff(x, 2)
    folded = np.where(rest < 0, -2 * rest - 1, 2 * rest)
    k = min(14, max(0, int(np.log2(folded.mean() + 1))))
    high, low = folded >> k, folded & (1 << k) - 1
    ends = np.cumsum(high + 1 + k)
    coded = np.zeros(ends[-1], 'u1')
    stop = ends - k - 1                           # the 1 that ends each run of zeros
    coded[stop] = 1
    for i in range(k):
        coded[stop + 1 + i] = low >> (k - 1 - i) & 1
    return np.concatenate([_bits(0b00010100, 8), _bits(x[:2] & 0xFFFF, 16),
                           _bits(0, 6), _bits(k, 4), coded])


def write(path, samples):
    """samples: one channel of 16-bit integers, written to both sides."""
    samples = np.asarray(samples).astype('i8')
    samples = samples[:len(samples) // BLOCK * BLOCK]
    digest = hashlib.md5(np.repeat(samples, 2).astype('<i2').tobytes()).digest()
    info = struct.pack('>HH', BLOCK, BLOCK) + bytes(6)
    info += (RATE << 44 | 1 << 41 | 15 << 36 | len(samples)).to_bytes(8, 'big') + digest
    with open(path, 'wb') as f:
        f.write(b'fLaC' + b'\x80' + len(info).to_bytes(3, 'big') + info)
        for number in range(len(samples) // BLOCK):
            head = b'\xff\xf8\xc9\x18' + chr(number).encode('utf-8')
            head += bytes([_crc8(head)])
            channel = _subframe(samples[number * BLOCK:(number + 1) * BLOCK])
            frame = head + np.packbits(np.concatenate([channel, channel])).tobytes()
            f.write(frame + _crc16(frame).to_bytes(2, 'big'))
