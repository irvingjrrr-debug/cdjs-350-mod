"""Put a track with cues from the rekordbox collection on the emulator's stick,
check it in an unseen deck, then open the clickable deck with it loaded.

  "$CDJ350_WORK/tester/venv/bin/python" try_own_track.py list | check [ID] | test [ID] | songs [N] | playlist NAME [N] | open [slow]

list:  the tracks with the most cues. check: make the stick (the best track, or
the one with that rekordbox ID) and read the cue list on an unseen deck.
test:  like check, for a track without cues: puts 8 test cues, A to H, on its beat grid,
on the virtual stick only. Without an ID it takes one from the playlist NYE.
songs: like test, for about N songs (100) of many tempos and keys, in the playlist
"Mixed songs". The first one has many others that fit it in tempo or key.
playlist: like test, for the songs of one rekordbox playlist, in its order (the first N, or all).
open:  wait until an open CDJ-350 window is closed, then open the deck with sound and
load the first song of the first playlist. slow: the deck's processor runs at the slow end of what a real
deck is expected to do (16 ns per instruction, an estimate). Since Wave view 0.30 it also
switches the view to WAVE + PHRASE. rekordbox and the music are only read. The stick that was there is kept beside it, as usbmedia3.img.before.
"""
import os
import re
import shutil
import socket
import struct
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BUILD = os.environ.get('CUES_BUILD', 'wave-view-0.31')
UPDATE = os.path.join(ROOT, 'builds', BUILD, 'C350MAIN.UPD')
sys.path.insert(0, os.path.join(ROOT, 'Installers', 'CDJ-350 Tester', 'files'))
from cdj350_tester import cli, emulator, library, player  # noqa: E402

cli.FIRMWARES[BUILD] = BUILD.rsplit('-', 1)[0].replace('-', ' ').capitalize() + ' ' + BUILD.rsplit('-', 1)[1]
cli.UPDATES[BUILD] = UPDATE
SCRATCH = os.path.join(cli.OWN, 'scratch-cues')
KEYS = '37350'                                      # the window's key port


def candidates():
    lib = library.Library(SCRATCH, os.environ.get('CDJ350_REKORDBOX', library.HOME))
    found = []
    for t in lib.db.get_content():
        if not lib.usable(t) or not lib.tempo_xml(t):
            continue
        path = lib.where(t)
        if path.lower().endswith('.flac'):
            with open(path, 'rb') as f:
                if f.read(3) == b'ID3':             # the deck's FLAC mod can't play these
                    continue
        cues = [c for c in lib.db.get_cue(ContentID=t.ID) if c.InMsec is not None and c.InMsec >= 0]
        hot = sum(1 for c in cues if library.CUES.get(c.Kind, -1) >= 0)
        memory = sum(1 for c in cues if c.Kind == 0)
        if hot + memory:
            found.append((min(8, hot + memory), hot, t.Length or 0, memory, t))
    found.sort(key=lambda x: x[:3], reverse=True)
    return lib, found


def grid(lib, t):
    """[(beat 1 to 4, ms)] from rekordbox's analysis of the track."""
    with open(os.path.join(lib.analysis, t.AnalysisDataPath.split('/USBANLZ/')[-1]), 'rb') as f:
        data = f.read()
    at = data.find(b'PQTZ')
    count = struct.unpack_from('>I', data, at + 20)[0]
    return [struct.unpack_from('>HHI', data, at + 24 + 8 * i)[::2] for i in range(count)]


def test_cues(lib, t):
    """Eight places, 1/8 of the track apart, each on the first beat of a block of 8 bars."""
    bars = [ms for beat, ms in grid(lib, t) if beat == 1][::8]
    picked = [bars[i * len(bars) // 8] for i in range(8)]
    return ''.join('      <POSITION_MARK Name="Test %s" Type="0" Start="%.3f" Num="%d"/>\n' % ('ABCDEFGH'[i], ms / 1000, i)
                   for i, ms in enumerate(picked)), picked


def test(wanted=None):
    lib = library.Library(SCRATCH, os.environ.get('CDJ350_REKORDBOX', library.HOME))
    if wanted:
        songs = [lib.db.get_content(ID=wanted)]
    else:
        songs = [t for p in lib.lists if p.Name == 'NYE' for t in lib.songs(p)[0]] or list(lib.db.get_content())
    for t in songs:
        if lib.usable(t) and lib.where(t).lower().endswith('.mp3') and 240 <= (t.Length or 0) <= 480 \
                and lib.tempo_xml(t) and sum(beat == 1 for beat, _ in grid(lib, t)) >= 64:
            break
    else:
        raise SystemExit('No usable track.')
    marks, picked = test_cues(lib, t)
    print('Track: %s  %s - %s' % (t.ID, t.ArtistName or '', t.Title))
    print('Test cues at', ', '.join('%d:%02d' % divmod(ms // 1000, 60) for ms in picked), flush=True)
    make(lib, t, lib.track_xml(t).replace('    </TRACK>', marks + '    </TRACK>'))


MINOR = dict(zip('Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m Dbm'.split(), range(1, 13)), **{'G#m': 1, 'D#m': 2, 'A#m': 3, 'Gbm': 11, 'C#m': 12})
MAJOR = dict(zip('B F# Db Ab Eb Bb F C G D A E'.split(), range(1, 13)), **{'Cb': 1, 'Gb': 2, 'C#': 3, 'G#': 4, 'D#': 5, 'A#': 6})


def camelot(name):
    """(1 to 12, 'A' or 'B') for rekordbox's Am, Amin, C, 8A; None without a key."""
    name = (name or '').strip().replace('min', 'm').replace('maj', '')
    number = re.fullmatch(r'(\d{1,2})([ABab])', name)
    if number and 1 <= int(number[1]) <= 12:
        return int(number[1]), number[2].upper()
    return (MINOR[name], 'A') if name in MINOR else (MAJOR[name], 'B') if name in MAJOR else None


def key_fits(a, b):
    return a[0] == b[0] or (a[1] == b[1] and (a[0] - b[0]) % 12 in (1, 11))


def tempo_fits(a, b):
    return abs(a - b) <= 0.06 * a                    # the deck's own rule for "fits"


def songs(count=100):
    """A mixed playlist: a first song that many others fit, those others, then
    songs from every key and tempo in turn."""
    lib = library.Library(SCRATCH, os.environ.get('CDJ350_REKORDBOX', library.HOME))
    pool, seen = [], set()
    for t in lib.db.get_content():
        key, bpm, name = camelot(t.KeyName), (t.BPM or 0) / 100, (t.ArtistName or '', t.Title)
        if key and bpm and name not in seen and 150 <= (t.Length or 0) <= 540 and lib.usable(t) \
                and lib.where(t).lower().endswith('.mp3') and lib.tempo_xml(t) \
                and sum(beat == 1 for beat, _ in grid(lib, t)) >= 64:
            seen.add(name)
            pool.append((t, key, bpm))
    if not pool:
        raise SystemExit('No usable songs.')

    def fits(a):
        both = [b for b in pool if b[0].ID != a[0].ID and key_fits(a[1], b[1]) and tempo_fits(a[2], b[2])]
        key = [b for b in pool if key_fits(a[1], b[1]) and not tempo_fits(a[2], b[2])]
        tempo = [b for b in pool if not key_fits(a[1], b[1]) and tempo_fits(a[2], b[2])]
        return both, key, tempo
    first = max(pool, key=lambda a: min(12, len(fits(a)[0])) + min(12, len(fits(a)[1])) + min(12, len(fits(a)[2])))
    chosen = [first] + [b for group in fits(first) for b in group[:count // 8]]
    have = {b[0].ID for b in chosen}
    keys = {}
    for b in sorted(pool, key=lambda b: b[2]):
        if b[0].ID not in have:
            keys.setdefault(b[1], []).append(b)
    turn = 0
    while len(chosen) < count and any(keys.values()):
        for left in keys.values():              # low and high tempos in turn
            if left and len(chosen) < count:
                chosen.append(left.pop(0 if turn % 2 else -1))
        turn += 1
    xml = []
    for t, _, _ in chosen:
        text = lib.track_xml(t)
        xml.append(text if 'POSITION_MARK' in text else text.replace('    </TRACK>', test_cues(lib, t)[0] + '    </TRACK>'))
    both, key, tempo = ([b for b in group if b[0].ID in {c[0].ID for c in chosen}] for group in fits(first))
    print('%d songs, %.0f to %.0f BPM, %d keys' % (len(chosen), min(b[2] for b in chosen), max(b[2] for b in chosen),
                                                   len({b[1] for b in chosen})))
    print('First song: %s - %s, %.1f BPM, %d%s. On the stick, tempo within 6%% and key fit: %d, only key: %d, only tempo: %d'
          % (first[0].ArtistName or '', first[0].Title, first[2], *first[1], len(both), len(key), len(tempo)), flush=True)
    make(lib, first[0], xml, ('Mixed songs', [t.ID for t, _, _ in chosen]))


def has_phrases(lib, t):
    """Whether rekordbox stored a phrase analysis for the track."""
    path = os.path.join(lib.analysis, t.AnalysisDataPath.split('/USBANLZ/')[-1])
    path = os.path.splitext(path)[0] + '.EXT'
    if not os.path.isfile(path):
        return False
    with open(path, 'rb') as f:
        return b'PSSI' in f.read()


def playlist(name, count=None):
    """One of rekordbox's playlists, in its own order."""
    lib = library.Library(SCRATCH, os.environ.get('CDJ350_REKORDBOX', library.HOME))
    found = [p for p in lib.lists if p.Name.strip().lower() == name.strip().lower()]
    if not found:
        raise SystemExit('No playlist %s. There are: %s' % (name, ', '.join(p.Name for p in lib.lists)))
    usable, missing = lib.songs(found[0])
    chosen, xml, marked, left = [], [], 0, ['%s (file not found)' % t.Title for t in missing]
    for t in usable:
        with open(lib.where(t), 'rb') as f:
            tagged = f.read(3) == b'ID3'
        if lib.where(t).lower().endswith('.flac') and tagged:   # the deck's FLAC mod can't play these
            left.append('%s (FLAC with an ID3 tag)' % t.Title)
            continue
        if not lib.tempo_xml(t):
            left.append('%s (no beat grid)' % t.Title)
            continue
        text = lib.track_xml(t)
        if 'POSITION_MARK' not in text and sum(beat == 1 for beat, _ in grid(lib, t)) >= 64:
            text = text.replace('    </TRACK>', test_cues(lib, t)[0] + '    </TRACK>')
            marked += 1
        chosen.append(t)
        xml.append(text)
        if len(chosen) == count:
            break
    if not chosen:
        raise SystemExit('No usable songs.')
    print('Playlist %s: %d songs, %d of them with test cues, %d with rekordbox phrases' % (
        found[0].Name, len(chosen), marked, sum(has_phrases(lib, t) for t in chosen)))
    for number, t in enumerate(chosen[:8], 1):
        print('  %d. %s - %s, %.1f BPM%s' % (number, t.ArtistName or '', t.Title, (t.BPM or 0) / 100,
                                             ', phrases' if has_phrases(lib, t) else ''))
    for text in left:
        print('  left out:', text)
    sys.stdout.flush()
    make(lib, chosen[0], xml, (found[0].Name, [t.ID for t in chosen]))


def show(entry):
    _, hot, length, memory, t = entry
    return '%s  %s - %s  %d:%02d  %d hot, %d memory  %s' % (
        t.ID, t.ArtistName or '', t.Title, length // 60, length % 60, hot, memory, os.path.splitext(t.FolderPath)[1])


def check(wanted=None):
    lib, found = candidates()
    chosen = [e for e in found if wanted is None or str(e[4].ID) == wanted]
    if not chosen:
        raise SystemExit('No usable track with cues.')
    print('Track:', show(chosen[0]), flush=True)
    t = chosen[0][4]
    make(lib, t, lib.track_xml(t))


def make(lib, t, xml, playlist=None):
    """Write the stick beside the current one and check it on an unseen deck."""
    image = cli.STICK + '.cues'
    playlist = playlist or ('Cue test', [t.ID])
    library.write_stick(SCRATCH, image, cli.BAKEN, xml if isinstance(xml, list) else [xml], [playlist], lib.analysis)
    with open(image + '.name', 'w', encoding='utf-8') as f:
        f.write(('one track with cues: %s\n' % t.Title) if len(playlist[1]) == 1 else '%d songs with cues\n' % len(playlist[1]))
    shutil.rmtree(SCRATCH, ignore_errors=True)
    deck = emulator.Emulator(cli.QEMU, cli.SOURCE, cli.flash_image(BUILD), image)
    try:
        deck.start()
        load_first(deck)
        deck.wait(4)
        print('Playing at %.3fx' % deck.track_speed(3))
        deck._button('bpm_lock', 'hold')
        deck.wait(0.3)
        seen = len(deck.text)
        for _ in range(8):
            deck.turn(1)
        for text in dict.fromkeys(x.split('] (')[0] for x in deck.text[seen:]):
            print('  ', text)
        before = deck._peek(emulator.FRAMES)
        deck.key('push', 0.15, 2.5)
        print('Position in seconds: %.1f, after the push %.1f' % (before / 75, deck._peek(emulator.FRAMES) / 75))
        print('  ', deck.text[-1])
        deck._button('bpm_lock', 'rel')
    finally:
        deck.close()


def load_first(deck):
    """The first song of the first playlist."""
    deck.check_open()
    deck.turn(4)
    for pause in (2, 4, 1):
        deck.key('push', 0.2, pause)
    deck._until(deck.playing, 40, 'the track did not play')


def open_deck(slow=False):
    if slow:
        os.environ['MAIN_ARGS'] = '-icount shift=4,align=on,sleep=on'
    os.environ['CDJ_PANEL_KEYSOCK'] = KEYS
    while player.is_open('cdj350'):
        time.sleep(2)
    if os.path.exists(cli.STICK + '.cues'):
        player.put(cli.STICK + '.cues', cli.STICK)
        os.replace(cli.STICK + '.cues.name', cli.STICK + '.name')
        with open(cli.MINE, 'w', encoding='utf-8') as f:
            f.write('Cue test\n')
    threading.Thread(target=press, daemon=True).start()
    return cli.open_deck([BUILD])


def press():
    """USB, PLAYLIST, first playlist, first song: what a person would press, once the deck shows NO DISC."""
    log = os.environ.get('CUES_LOG')

    def send(message):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(message.encode(), ('127.0.0.1', int(KEYS)))

    def shows(word, seconds):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            if log and os.path.exists(log):
                with open(log, errors='replace') as f:
                    if word in f.read():
                        return True
            time.sleep(0.5)
        return False

    if not shows('NO DISC', 60):
        print('Did not see NO DISC; pressing the keys anyway.', flush=True)
    time.sleep(1)
    for message, pause in (('0x16:1:1500:or', 5), ('3:4:0:rot', 1), ('0x0d:1:200:or', 3), ('0x0d:1:200:or', 5), ('0x0d:1:200:or', 1)):
        send(message)
        time.sleep(pause)
    if float(BUILD.rsplit('-', 1)[1]) >= 0.30:          # hold BPM LOCK, tap TIME MODE twice
        time.sleep(4)
        send('0x12:1:2500:or')
        for _ in range(2):
            time.sleep(0.8)
            send('0x15:1:150:or')
    print('Keys sent.', flush=True)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    if what == 'list':
        for entry in candidates()[1][:12]:
            print(show(entry))
        shutil.rmtree(SCRATCH, ignore_errors=True)
    elif what == 'check':
        check(sys.argv[2] if len(sys.argv) > 2 else None)
    elif what == 'test':
        test(sys.argv[2] if len(sys.argv) > 2 else None)
    elif what == 'songs':
        songs(int(sys.argv[2]) if len(sys.argv) > 2 else 100)
    elif what == 'playlist' and len(sys.argv) > 2:
        playlist(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif what == 'open':
        raise SystemExit(open_deck('slow' in sys.argv[2:]))
    else:
        raise SystemExit(__doc__)
