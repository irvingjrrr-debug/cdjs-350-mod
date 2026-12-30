"""The CDJ-350 Tester's commands; run without one for a menu.

  emulator [stock standard experimental experimental-0.17]
                                           run every check, and your own music
  library [playlist ...]                   put rekordbox playlists on the emulator's stick
  usb [/Volumes/NAME ...]                  play tracks from a copy of your real USB sticks
  install                                  install each firmware in the emulator, and go back
  fill /Volumes/NAME [playlist ...]        put the test tracks and playlists on an empty stick
  deck                                     check a real CDJ-350, with you at the buttons
  guide [status | simulate]                first test of a real CDJ-350, step by step, installs included
  play                                     pick a player and music, and open it
  open [firmware]                          the clickable deck, on your screen
  stick                                    make the files for a real test stick
"""
import concurrent.futures
import math
import multiprocessing
import os
import plistlib
import select
import shutil
import subprocess
import sys

from . import runner

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.environ.get('CDJ350_WORK', os.path.expanduser('~/CDJ350-Emulator'))
SOURCE = os.path.join(WORK, 'cdj-850-emulator')
QEMU = os.path.join(WORK, 'qemu-build-eb', 'qemu-system-sh4eb')
OWN = os.path.join(WORK, 'tester')
BAKEN = os.path.join(OWN, 'baken', 'baken')
STICK = os.path.join(SOURCE, 'extract', 'usbmedia3.img')
TEST_STICK = os.path.join(OWN, 'test-stick.img')
MINE = os.path.join(OWN, 'my-library')           # its presence says the stick holds playlists
RESULTS = os.path.join(HERE, 'results')
FIRMWARES = {'stock': 'Stock 1.14', 'standard': 'Standard 0.15', 'experimental': 'Experimental 0.16',
             'experimental-0.17': 'Experimental 0.17'}
UPDATES = {'experimental-0.17': os.path.join(os.path.dirname(os.path.dirname(HERE)), 'archived-builds', 'experimental-0.17', 'C350MAIN.UPD')}
EXFAT = ('experimental-0.17',)                   # these open exFAT with any cluster size
CABLE = ('experimental-0.17',)                   # these can open a drive over the rear port
# Known and not fixed in that version: (firmware, check) -> why.
KNOWN = {('experimental', 'WIDE tempo -50%'):
         'Known fault in Experimental 0.16: beyond about 40% the display is right but the speed is wrong.'}
LIMIT = 3 << 30                                  # a stick bigger than this is slow to build


def yes(question):
    return input(question + ' [y/N] ').strip().lower() in ('y', 'yes')


def choose(question, options, default=1):
    print('\n' + question)
    for i, option in enumerate(options, 1):
        print('  %d  %s' % (i, option))
    while True:
        answer = input('Number [%d]: ' % default).strip() or str(default)
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1


def test_files(folder):
    """The two test tracks, as (tracks for the export, playlists)."""
    from . import flac as encoder, library, signal
    os.makedirs(folder, exist_ok=True)
    wav, flac = os.path.join(folder, 'TEST 1.wav'), os.path.join(folder, 'TEST 2.flac')
    signal.write_wav(wav)
    encoder.write(flac, signal.pcm16(30))
    tempo = '      <TEMPO Inizio="%.3f" Bpm="%.2f" Metro="4/4" Battito="1"/>\n' % (signal.FIRST_BEAT, signal.BPM)
    tracks = [library.track({'TrackID': i, 'Name': name, 'Artist': 'CDJ-350 Tester', 'Kind': kind,
                             'Size': os.path.getsize(path), 'TotalTime': seconds,
                             'AverageBpm': '%.2f' % signal.BPM, 'BitRate': 1411, 'SampleRate': 44100,
                             'Location': library.location(path)}, tempo)
              for i, name, kind, path, seconds in ((1, 'TEST 1', 'WAV File', wav, 180),
                                                   (2, 'TEST 2', 'FLAC File', flac, 30))]
    return tracks, [('CDJ-350 Tester', [1, 2])]


def test_stick():
    from . import library
    if not os.path.exists(TEST_STICK):
        print('Making the test stick...')
        scratch = os.path.join(OWN, 'scratch')
        part = TEST_STICK + '.part'
        library.write_stick(scratch, part, BAKEN, *test_files(scratch), say=lambda text: None)
        os.replace(part, TEST_STICK)
        shutil.rmtree(scratch)
    return TEST_STICK


def deck_open():
    """Is the clickable emulator running? It reads the stick we would replace."""
    try:
        pid = os.readlink(os.path.join(WORK, 'launcher.lock'))
        return 'CDJ-350 Emulator' in subprocess.run(['ps', '-o', 'command=', '-p', pid],
                                                    capture_output=True, text=True).stdout
    except OSError:
        return False


def library_command(names):
    from . import library
    if deck_open():
        raise SystemExit('The CDJ-350 Emulator is open. Quit it first, then try again.')
    scratch = os.path.join(OWN, 'scratch')
    lib = library.Library(scratch, os.environ.get('CDJ350_REKORDBOX', library.HOME))
    lists = []
    for p in lib.lists:
        good, bad = lib.songs(p)
        if good:
            lists.append((p.Name, good, bad, sum(os.path.getsize(lib.where(t)) for t in good)))
    if not lists:
        raise SystemExit('No playlist has tracks that are still on this Mac.')
    if names:
        unknown = set(names) - {l[0] for l in lists}
        if unknown:
            raise SystemExit('No playlist called ' + ', '.join(sorted(unknown)))
        picked = [l for l in lists if l[0] in names]
    else:
        whole = [l for l in lists if not l[2] and l[3] < LIMIT] or [min(lists, key=lambda l: l[3])]
        default = lists.index(max(whole, key=lambda l: len(l[1]))) + 1
        print('\nYour rekordbox playlists:')
        for i, (name, good, bad, size) in enumerate(lists, 1):
            print('  %d  %s: %d tracks, %d MB%s' % (i, name, len(good), size >> 20,
                  ', %d missing or in the Trash' % len(bad) if bad else ''))
        while True:
            answer = input('Which ones? Numbers with spaces between [%d]: ' % default).split() or [str(default)]
            if all(a.isdigit() and 1 <= int(a) <= len(lists) for a in answer):
                break
        picked = [lists[i - 1] for i in sorted({int(a) for a in answer})]
    tracks = {t.ID: t for _, good, _, _ in picked for t in good}
    size = sum(os.path.getsize(lib.where(t)) for t in tracks.values())
    if size * 2.2 > shutil.disk_usage(OWN).free:
        raise SystemExit('Not enough free disk space for %d MB of music.' % (size >> 20))
    print('Exporting %d tracks (%d MB). Your music and rekordbox are only read.' % (len(tracks), size >> 20))
    part = STICK + '.part'
    library.write_stick(scratch, part, BAKEN, [lib.track_xml(t) for t in tracks.values()],
                        [(name, [t.ID for t in good]) for name, good, _, _ in picked], lib.analysis)
    os.replace(part, STICK)
    shutil.rmtree(scratch)
    with open(MINE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(l[0] for l in picked) + '\n')
    print('The emulator\'s USB stick now holds: ' + ', '.join(l[0] for l in picked))


def flash_image(firmware):
    """The emulator's flash for a firmware. The launcher makes the first three;
    the others are the stock image with the update's main area, as the deck's
    own updater would leave it."""
    if firmware not in UPDATES:
        return os.path.join(WORK, 'flash', firmware + '.bin')
    start, end = 0x60000, 0x3F0000
    with open(os.path.join(WORK, 'flash', 'stock.bin'), 'rb') as f:
        stock = f.read()
    with open(UPDATES[firmware], 'rb') as f:
        update = f.read()
    if update[start:start + 12] != b'CDJ-350 MAIN' or len(update) > end or update[:0x40000] != stock[:0x40000]:
        raise RuntimeError('not a CDJ-350 update: ' + UPDATES[firmware])
    path = os.path.join(OWN, firmware + '.bin')
    with open(path, 'wb') as f:
        f.write(stock[:start] + update[start:].ljust(end - start, b'\xff') + stock[end:])
    return path


def cable_check(flash, log):
    """Serve the test tracks as a virtual drive on the rear port and play one."""
    import random
    from . import emulator, link
    port = random.randrange(20000, 40000)
    server, deck = link.Server(link.EmulatorTransport(port), [link.Drive('CDJ-350 Tester', TEST_STICK)]), None
    server.start()
    try:
        deck = emulator.Emulator(QEMU, SOURCE, flash, cable=port, log=log)
        deck.start()
        deck.cable_drive()
        deck.load_first()
        deck.wait(2)
        speed = deck.track_speed()
        return (abs(speed - 1) < 0.01 and not server.errors,
                'virtual drive opens, plays at %.3fx, %d reads, %d errors' % (speed, server.reads, server.errors))
    finally:
        if deck:
            deck.close()
        server.stop()


def one_firmware(firmware):
    """Every check on one emulated deck, then the first track of your own."""
    from . import emulator, signal
    log = os.path.join(OWN, firmware + '.log')
    lines, results = [], []
    deck = None
    try:
        flash = flash_image(firmware)
        deck = emulator.Emulator(QEMU, SOURCE, flash, TEST_STICK, log=log)
        deck.start()
        deck.load_first()
        results = runner.run(deck, firmware, signal.Matcher(), lines.append)
    except Exception as error:
        return results + [('Start and load', False, str(error))]
    finally:
        if deck:
            deck.close()
    if firmware in CABLE:
        name = 'Rear USB cable'
        try:
            results.append((name,) + cable_check(flash, log + '3'))
        except Exception as error:
            results.append((name, False, str(error)))
    if os.path.exists(MINE) and not deck_open():
        deck = None
        name = 'Your rekordbox stick'
        try:
            deck = emulator.Emulator(QEMU, SOURCE, flash, STICK, log=log + '2')
            deck.start()
            deck.load_first()
            deck.wait(2)
            speed = deck.track_speed()
            results.append((name, abs(speed - 1) < 0.01, 'opens, first track plays at %.3fx' % speed))
        except Exception as error:
            results.append((name, False, str(error)))
        finally:
            if deck:
                deck.close()
    return results


def real_sticks():
    """Mounted volumes with a rekordbox library."""
    out = []
    for name in sorted(os.listdir('/Volumes')) if os.path.isdir('/Volumes') else []:
        path = os.path.join('/Volumes', name)
        if not os.path.islink(path) and os.path.isfile(os.path.join(path, 'PIONEER', 'rekordbox', 'export.pdb')):
            out.append(path)
    return out


def exfat_cluster(path):
    """The cluster size in KB of an exFAT volume, or None for any other."""
    try:
        info = plistlib.loads(subprocess.run(['diskutil', 'info', '-plist', path],
                                             capture_output=True, check=True).stdout)
    except (OSError, subprocess.CalledProcessError, plistlib.InvalidFileException):
        return None
    if info.get('FilesystemType') != 'exfat':
        return None
    # diskutil reports sectors here, so take it from the space that files use:
    # always whole clusters.
    size, seen = 0, 0
    for folder, _, names in os.walk(path):
        for name in names:
            size, seen = math.gcd(size, os.stat(os.path.join(folder, name)).st_blocks * 512), seen + 1
        if seen > 500:
            break
    return size >> 10 if size >= 4096 else 128


def copy_stick(path, image, used, cluster):
    """An image with the same files and the same kind of file system."""
    from . import fat32
    if not cluster:
        fat32.build(path, image, label='CDJ350')
        return
    size = (used >> 20) * 11 // 10 + 256
    # macOS locks its own folders on a stick, so hand over only the others.
    visible = image + '.files'
    shutil.rmtree(visible, ignore_errors=True)
    os.makedirs(visible)
    for name in os.listdir(path):
        if name not in fat32.SYSTEM and not name.startswith('._'):
            os.symlink(os.path.join(path, name), os.path.join(visible, name))
    subprocess.run([os.path.join(SOURCE, '.venv', 'bin', 'python'),
                    os.path.join(SOURCE, 'scripts', 'media', 'make_usb_image.py'), visible, image, str(size),
                    '--fs', 'exfat', '--exfat-cluster-kb', str(cluster)], check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(visible)


def play_stick(firmware, image, tracks):
    """Open the library on an image and play its first tracks."""
    from . import emulator
    results, deck = [], None
    try:
        deck = emulator.Emulator(QEMU, SOURCE, flash_image(firmware), image,
                                 log=os.path.join(OWN, 'usb-%s.log' % firmware))
        deck.start()
        deck.check_open()
        results.append(('Library opens', True, 'the deck shows its menu'))
        try:
            deck.load_first()
            speed = deck.track_speed()
            results.append(('Track 1', abs(speed - 1) < 0.01, '%.3fx' % speed))
        except RuntimeError as error:
            results.append(('Track 1', False, str(error)))
        for number in range(2, tracks + 1):
            try:
                title, speed = deck.next_track()
                results.append(('Track %d' % number, abs(speed - 1) < 0.01, '%s: %.3fx' % (title, speed)))
            except RuntimeError as error:
                results.append(('Track %d' % number, False, str(error)))
                if deck.process.poll() is not None:
                    break
    except Exception as error:
        results.append(('Library opens', False, str(error)))
    finally:
        if deck:
            deck.close()
    return results


def usb_command(paths):
    """The sticks are only read: the decks use a copy, deleted afterwards."""
    paths = paths or real_sticks()
    if not paths:
        raise SystemExit('No USB stick with a rekordbox library is connected.')
    new = 0
    for path in paths:
        name = os.path.basename(path.rstrip('/'))
        used = shutil.disk_usage(path).used
        if used * 1.1 > shutil.disk_usage(OWN).free:
            print('%s: not enough free space on this Mac for a copy (%d GB).' % (name, used >> 30))
            continue
        image = os.path.join(OWN, 'usb-copy.img')
        cluster = exfat_cluster(path)
        print('\nCopying %s (%.1f GB, %s). The stick is only read.' % (
            name, used / 1e9, 'exFAT with %d KB clusters' % cluster if cluster else 'FAT32'), flush=True)
        firmwares = FIRMWARES if not cluster else [n for n in FIRMWARES if n in EXFAT]
        try:
            copy_stick(path, image, used, cluster)
            with concurrent.futures.ProcessPoolExecutor(
                    max(1, min(4, (os.cpu_count() or 2) - 1)),
                    multiprocessing.get_context('spawn')) as pool:
                jobs = {n: pool.submit(play_stick, n, image, 10) for n in firmwares}
                for firmware, job in jobs.items():
                    print('\n%s on %s' % (name, FIRMWARES[firmware]))
                    results = job.result()
                    new += show(firmware, results)
                    print('  Saved: ' + runner.report(
                        RESULTS, '%s on %s in the emulator' % (name, FIRMWARES[firmware]), results))
        finally:
            for left in (image, image + '.partial'):
                if os.path.exists(left):
                    os.remove(left)
    print('\nNothing unexpected.' if not new else '\n%d unexpected failure(s).' % new)
    return new


def show(firmware, results):
    """Print the results; returns how many failed without a known reason."""
    new = 0
    for name, ok, text in results:
        known = ok is False and (firmware, name) in KNOWN
        new += ok is False and not known
        print('  %-8s %-24s %s' % ('KNOWN' if known else runner.MARK[ok], name, text))
    return new


def notes(firmware, results):
    return '\n\n'.join(KNOWN[firmware, name] for name, ok, _ in results
                       if ok is False and (firmware, name) in KNOWN)


def emulator_command(names):
    names = names or list(FIRMWARES)
    if set(names) - set(FIRMWARES):
        raise SystemExit('Firmwares: ' + ', '.join(FIRMWARES))
    test_stick()
    print('Testing %s in the emulator, by itself. This takes a few minutes.' % ', '.join(FIRMWARES[n] for n in names))
    new = 0
    with concurrent.futures.ProcessPoolExecutor(max(1, min(3, (os.cpu_count() or 2) - 1)),
                                                multiprocessing.get_context('spawn')) as pool:
        jobs = {pool.submit(one_firmware, name): name for name in names}
        for job in concurrent.futures.as_completed(jobs):
            name, results = jobs[job], job.result()
            print('\n' + FIRMWARES[name])
            new += show(name, results)
            path = runner.report(RESULTS, FIRMWARES[name] + ' in the emulator', results, notes(name, results))
            print('  Saved: ' + path)
    print('\nNothing unexpected.' if not new else '\n%d unexpected failure(s).' % new)
    return new


def update_file(firmware):
    if firmware in UPDATES:
        return UPDATES[firmware]
    return os.path.join(os.path.dirname(HERE), 'CDJ-350 Emulator', 'files', 'firmware', firmware, 'C350MAIN.UPD')


def install_check(firmware):
    """Install over stock from a firmware stick, start, then go back to stock."""
    from . import emulator, fat32
    results, flash = [], os.path.join(OWN, 'install-%s.bin' % firmware)
    image, folder = flash + '.img', flash + '.folder'
    shutil.copyfile(os.path.join(WORK, 'flash', 'stock.bin'), flash)
    try:
        for name, source in (('Install over stock', firmware), ('Go back to stock 1.14', 'stock')):
            shutil.rmtree(folder, ignore_errors=True)
            os.makedirs(folder)
            shutil.copyfile(update_file(source), os.path.join(folder, 'C350MAIN.UPD'))
            fat32.build(folder, image, label='FIRMWARE', free_mb=8)
            deck = emulator.Emulator(QEMU, SOURCE, flash, image, install=True)
            try:
                left, shown = deck.install()
            finally:
                deck.close()
            with open(update_file(source), 'rb') as f:
                update = f.read()
            same = left[0x60000:len(update)] == update[0x60000:]
            results.append((name, same, '%s, %s the file' % (shown, 'identical to' if same else 'differs from')))
            with open(flash, 'wb') as f:
                f.write(left)
            deck = emulator.Emulator(QEMU, SOURCE, flash, TEST_STICK)
            try:
                deck.start()
                deck.load_first()
                speed = deck.track_speed()
                results.append(('Starts and plays', abs(speed - 1) < 0.01, '%.3fx' % speed))
            finally:
                deck.close()
    except Exception as error:
        results.append(('Install', False, str(error)))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        for left in (flash, image):
            if os.path.exists(left):
                os.remove(left)
    return results


def install_command(_):
    test_stick()
    names, new = [n for n in FIRMWARES if n != 'stock'], 0
    print('Installing each firmware on an emulated stock deck, and going back.', flush=True)
    with concurrent.futures.ProcessPoolExecutor(max(1, min(3, (os.cpu_count() or 2) - 1)),
                                                multiprocessing.get_context('spawn')) as pool:
        jobs = {n: pool.submit(install_check, n) for n in names}
        for firmware, job in jobs.items():
            print('\n' + FIRMWARES[firmware])
            results = job.result()
            new += show(firmware, results)
            print('  Saved: ' + runner.report(RESULTS, FIRMWARES[firmware] + ' installed in the emulator', results))
    return new


def fill_command(arguments):
    """Put the test tracks and playlists on an empty, mounted volume."""
    from . import library
    if len(arguments) < 1 or not os.path.ismount(arguments[0]):
        raise SystemExit('usage: fill /Volumes/NAME [playlist ...]')
    volume, names = arguments[0], arguments[1:]
    if [n for n in os.listdir(volume) if not n.startswith('.')]:
        raise SystemExit(volume + ' is not empty. Nothing was changed.')
    scratch = os.path.join(OWN, 'scratch')
    tracks, playlists = test_files(scratch)
    analysis = None
    if names:
        lib = library.Library(scratch, os.environ.get('CDJ350_REKORDBOX', library.HOME))
        analysis, seen = lib.analysis, set()
        for playlist in lib.lists:
            if playlist.Name in names:
                good = lib.songs(playlist)[0]
                playlists.append((playlist.Name, [t.ID for t in good]))
                tracks += [lib.track_xml(t) for t in good if t.ID not in seen]
                seen.update(t.ID for t in good)
    made = os.path.join(scratch, 'export')
    shutil.rmtree(made, ignore_errors=True)
    library.export(scratch, made, BAKEN, tracks, playlists, analysis)
    if used_space(made) > shutil.disk_usage(volume).free:
        shutil.rmtree(scratch)
        raise SystemExit('That does not fit on ' + volume)
    shutil.copytree(made, volume, dirs_exist_ok=True, copy_function=shutil.copyfile)
    shutil.rmtree(scratch)
    print('%s now holds: %s' % (volume, ', '.join(name for name, _ in playlists)))


def used_space(folder):
    return sum(os.path.getsize(os.path.join(d, n)) for d, _, names in os.walk(folder) for n in names)


def stick_command(_):
    from . import library
    scratch, target = os.path.join(OWN, 'scratch'), os.path.join(HERE, 'Test stick')
    if os.path.exists(target):
        print('Already made: ' + target)
    else:
        library.export(scratch, target, BAKEN, *test_files(scratch))
        shutil.rmtree(scratch)
        print('Made: ' + target)
    print('Copy what is inside that folder to an empty USB stick formatted as MS-DOS (FAT32).')


def pressed_return():
    if select.select([sys.stdin], [], [], 0)[0]:
        sys.stdin.readline()
        return True
    return False


def deck_command(_):
    from . import link, realdeck, signal
    print('\nThis checks a real CDJ-350. The computer cannot press its buttons, so it tells you\n'
          'what to press and listens to the result. It never changes the firmware.\n'
          'You need: the deck\'s audio output connected to an audio input of this Mac.')
    firmware = list(FIRMWARES)[choose('Which firmware is on the deck?', FIRMWARES.values())]
    sources = ['A USB stick in the top port (choose "Make a real test stick" in the menu first)']
    if firmware in CABLE:
        sources.append('This Mac, by USB cable to the rear port')
    cable = choose('Where do the test tracks come from?', sources) == 1
    devices = realdeck.inputs()
    if not devices:
        raise SystemExit('No audio input found.')
    device = devices[choose('Which audio input is the deck connected to?', [n for _, n in devices])][0]
    server, note = None, ''
    try:
        if cable:
            server = link.Server(link.UsbTransport(), [link.Drive('CDJ-350 Tester', test_stick())])
            server.start()
            print('\nConnect the cable. On the deck, hold USB and press PC, then choose CDJ-350 Tester.')
        input('\nLoad TEST 1, then press Return here. ')
        if server and server.failure:
            raise SystemExit('The USB cable link failed: ' + server.failure)
        deck = realdeck.RealDeck(device)
        try:
            print('Press Return during a check to skip it.')
            results = runner.run(deck, firmware, signal.Matcher(), skip=pressed_return)
        finally:
            deck.close()
    finally:
        if server:
            server.stop()
            note = 'USB cable: %d reads, %d errors, %d retries.' % (server.reads, server.errors, server.retries)
    print()
    show(firmware, results)
    note = '\n\n'.join(filter(None, [notes(firmware, results), note]))
    print('Saved: ' + runner.report(RESULTS, FIRMWARES[firmware] + ' on a real deck', results, note))


def open_deck(names):
    """The clickable deck, with sound and the emulator's current stick."""
    if names and names[0] not in FIRMWARES:
        raise SystemExit('Firmwares: ' + ', '.join(FIRMWARES))
    name = names[0] if names else list(FIRMWARES)[
        choose('Which firmware should the deck run?', FIRMWARES.values(), len(FIRMWARES))]
    if deck_open():
        raise SystemExit('The CDJ-350 Emulator is already open. Quit it first.')
    if name not in UPDATES:
        launcher = os.path.join(os.path.dirname(HERE), 'CDJ-350 Emulator', 'CDJ-350 Emulator.command')
        return subprocess.call(['/bin/bash', launcher, '--build', name])
    # As the launcher's play() does, for a firmware that it does not know.
    shutil.copyfile(flash_image(name), os.path.join(SOURCE, 'extract', 'cdj350', 'flash_cdj350.bin'))
    print('Opening the deck with %s. Hold USB for about a second to open the library.\n'
          'Close the deck window to stop. The note below that this firmware is "not the supported\n'
          'update" is normal: the emulator only knows stock 1.14.' % FIRMWARES[name], flush=True)
    env = dict(os.environ, CDJ_PYTHON=os.path.join(SOURCE, '.venv', 'bin', 'python'),
               PATH='/opt/homebrew/bin:/usr/local/bin:' + os.environ.get('PATH', ''))
    return subprocess.call(['./start.sh', '--app'], cwd=SOURCE, env=env)


def play_command(arguments):
    from . import player
    return player.play_command(arguments)


def guide_command(arguments):
    from . import guide
    return guide.command(arguments)


COMMANDS = {'guide': guide_command, 'play': play_command, 'emulator': emulator_command, 'library': library_command, 'open': open_deck,
            'usb': usb_command, 'install': install_command, 'fill': fill_command, 'stick': stick_command, 'deck': deck_command}


def menu():
    entries = [('Test all firmwares in the emulator, by itself', 'emulator'),
               ('Put my rekordbox playlists on the emulator\'s USB stick', 'library'),
               ('Play my real USB sticks in the emulator, from a copy', 'usb'),
               ('Test installing each firmware and going back to stock', 'install'),
               ('Open the clickable deck', 'open'),
               ('Make a real test stick', 'stick'),
               ('Test a real CDJ-350, with me at the buttons', 'deck'),
               ('First test of a real CDJ-350, step by step, with installing and going back', 'guide')]
    while True:
        i = choose('CDJ-350 Tester', [e[0] for e in entries] + ['Quit'])
        if i == len(entries):
            return
        try:
            COMMANDS[entries[i][1]]([])
        except SystemExit as stop:
            print(stop)
        except Exception as error:
            print('That did not work (%s: %s).' % (type(error).__name__, error))


def main():
    os.makedirs(OWN, exist_ok=True)
    if len(sys.argv) < 2:
        return menu()
    if sys.argv[1] not in COMMANDS:
        raise SystemExit(__doc__)
    return COMMANDS[sys.argv[1]](sys.argv[2:])
