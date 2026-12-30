"""A test stick with music-like tracks whose phrases are known.

usage: stick.py <cdj-850-emulator> <baken> <work folder> <image>
Track 1 (128 BPM) gets rekordbox's phrase tag scrambled, as rekordbox 6 and 7
write it, track 2 (124 BPM) plain, track 3 (100 BPM) none.
"""
import glob, json, os, struct, subprocess, sys, wave
import numpy as np
emu, baken, work, image = sys.argv[1:]
sys.path.insert(0, emu + '/scripts/media')
import make_test_stick as stick

SPEC = {'device_name': 'WAVE', 'playlist': 'Wave', 'tracks': [
    {'title': 'Track One With A Long Title', 'bpm': 128.0, 'first_downbeat': 0.5, 'bars': 64, 'key': 'Am', 'hot_cues': [9, 33]},
    {'title': 'Track Two', 'bpm': 124.0, 'first_downbeat': 0.3, 'bars': 40, 'key': 'Fm', 'hot_cues': [9]},
    {'title': 'Track Three', 'bpm': 100.0, 'first_downbeat': 1.0, 'bars': 40, 'key': 'C', 'hot_cues': [9]}]}
# (first beat, kind) and the beat after the last phrase; mood 1 = high, 2 = mid
PHRASES = {0: (1, [(1, 1), (33, 2), (65, 5), (129, 3), (161, 5), (225, 6)], 257, True),
           1: (2, [(1, 1), (17, 2), (49, 8), (65, 9), (129, 10)], 161, False)}


def render(track, path):
    """Kick, hi-hat between the beats and a bass line; no kick in bars 33 to 40."""
    r = 44100
    t = np.arange(round(stick.track_length(track) * r)) / r
    b = 60 / track['bpm']
    u = t - track['first_downbeat']
    on = u >= 0
    ph, bar = u % b, np.floor(u / b / 4)
    s = 0.7 * np.sin(2 * np.pi * (50 * ph + 6 * (1 - np.exp(-30 * ph)))) * np.exp(-9 * ph) * ~((bar >= 32) & (bar < 40))
    rng = np.random.default_rng(1).normal(size=len(t))
    s += 0.12 * rng * np.exp(-45 * ((u + b / 2) % b)) * (bar >= 8)
    s += 0.18 * np.sin(2 * np.pi * 110 * t) * (ph > b * .3)
    pcm = np.rint(np.clip(s * on, -1, 1) * 32000).astype('<i2')
    with wave.open(path + '.wav', 'wb') as f:
        f.setparams((2, 2, r, 0, 'NONE', 'x'))
        f.writeframes(np.repeat(pcm, 2).tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path + '.wav', '-b:a', '320k', path], check=True)
    os.remove(path + '.wav')
    return True


def pssi(mood, phrases, end, scrambled):
    n = len(phrases)
    body = struct.pack('>H6xH2xBx', mood, end, 0)
    for k, (beat, kind) in enumerate(phrases):
        body += struct.pack('>HHH', k + 1, beat, kind) + bytes(18)
    if scrambled:
        mask = bytes.fromhex('CBE1EEFAE5EEADEEE9D2E9EBE1E9F3E8E9F4E1')
        body = bytes(v ^ (mask[k % 19] + n & 255) for k, v in enumerate(body))
    return b'PSSI' + struct.pack('>IIIH', 32, 18 + len(body), 24, n) + body


stick.have_ffmpeg = lambda: True
stick.render_audio = render
spec = work + '/spec.json'
os.makedirs(work, exist_ok=True)
json.dump(SPEC, open(spec, 'w'))
args = ['--spec', spec, '--out', work + '/s', '--image', image, '--size-mb', '96', '--baken', baken, '--force']
if stick.main(args):
    sys.exit('the stick was not made')
for path in sorted(glob.glob(work + '/s/device/PIONEER/USBANLZ/**/*.EXT', recursive=True)):
    data = open(path, 'rb').read()
    tags, at = [], struct.unpack('>I', data[4:8])[0]
    while at < len(data):
        name, size = data[at:at + 4].decode(), struct.unpack('>I', data[at + 8:at + 12])[0]
        if name == 'PPTH':
            title = data[at + 16:at + size].decode('utf-16-be')
        tags.append(name)
        at += size
    which = 0 if 'One' in title else 1 if 'Two' in title else 2
    if which in PHRASES:
        data += pssi(*PHRASES[which])
        data = data[:8] + struct.pack('>I', len(data)) + data[12:]
        open(path, 'wb').write(data)
    print(title.rstrip('\0'), tags, 'PSSI' if which in PHRASES else '-', path)
if subprocess.run([sys.executable, emu + '/scripts/media/make_usb_image.py', work + '/s/device', image, '96']).returncode:
    sys.exit('the image was not made')
