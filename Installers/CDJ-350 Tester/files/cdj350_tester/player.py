"""Pick a player, pick music, and open the player with it.

  play [--player ID] [--firmware BUILD] [--music FOLDER | --keep]

Music is only read: the players use a copy on a virtual USB stick. A folder or
stick with a rekordbox library is copied as it is. For any other folder a
library is made, with rekordbox's beat grids and cues where it knows a track.
"""
import fcntl
import itertools
import os
import plistlib
import re
import shutil
import subprocess
import sys

from . import cli, fat32, library

INSTALLERS = os.path.dirname(cli.HERE)
BUILDS = os.path.join(os.path.dirname(INSTALLERS), 'builds')
CLUB = os.path.join(os.path.dirname(INSTALLERS), 'Club Players', 'Club Players.command')
PLAYERS = {'cdj350': 'CDJ-350', 'cdj2000nxs2': 'CDJ-2000NXS2', 'cdj2000nxs': 'CDJ-2000 nexus',
           'xdj1000mk2': 'XDJ-1000MK2'}
ASK_ABOVE = 5 << 30                 # copying more than this takes minutes
BEFORE = 'The stick from before I used this start file'
LISTS = ('.m3u', '.m3u8')
MAC = sys.platform == 'darwin'


def dialog(script, *arguments):
    """What an AppleScript returned, or None when the person cancelled."""
    done = subprocess.run(['osascript', '-e', script, *arguments], capture_output=True, text=True)
    return done.stdout.rstrip('\n') if done.returncode == 0 else None


def pick(question, options, default):
    if not MAC:
        return options[cli.choose(question, options, options.index(default) + 1)]
    answer = dialog('on run a\nset c to choose from list (items 3 thru -1 of a) with title "Start a player" '
                    'with prompt (item 1 of a) default items {item 2 of a}\n'
                    'if c is false then error number -128\nreturn item 1 of c\nend run',
                    question, default, *options)
    if answer is None:
        raise SystemExit('Nothing was opened.')
    return answer


def pick_folder(question, start=None):
    if not MAC:
        return input(question + ': ').strip()
    where = ' default location (POSIX file (item 2 of a))' if start else ''
    answer = dialog('on run a\nreturn POSIX path of (choose folder with prompt (item 1 of a)%s)\nend run' % where,
                    question, *([start] if start else []))
    if answer is None:
        raise SystemExit('Nothing was opened.')
    return answer


def confirm(question):
    if not MAC:
        return cli.yes(question)
    return dialog('on run a\ndisplay dialog (item 1 of a) with title "Start a player" '
                  'buttons {"Cancel", "Continue"} default button 2 cancel button 1\nend run', question) is not None


def firmwares():
    """{build folder: name}, oldest first."""
    found = []
    for name in os.listdir(BUILDS):
        match = re.fullmatch(r'(.+)-(\d+)\.(\d+)', name)
        if match and match[1] != 'candidate' and os.path.isfile(os.path.join(BUILDS, name, 'C350MAIN.UPD')):
            title = '%s %s.%s' % (match[1].replace('-', ' ').capitalize(), match[2], match[3])
            found.append((match[1] != 'stock', int(match[2]), int(match[3]), name, title))
    return {name: title for *_, name, title in sorted(found)}


def club_work():
    """The club players' working folder: what their own launcher uses."""
    if os.environ.get('CLUB_WORK'):
        return os.environ['CLUB_WORK']
    with open(CLUB, encoding='utf-8') as f:
        found = re.search(r'^WORK="\$\{CLUB_WORK:-(.+)\}"$', f.read(), re.M)
    if not found:
        raise SystemExit('The club players\' working folder was not found in ' + CLUB)
    return os.path.expandvars(found[1])


def stick_of(player):
    if player == 'cdj350':
        return cli.STICK
    return os.path.join(club_work(), 'cdj-nxs2-qemu', 'extract', 'usbmedia3.img')


def is_open(player):
    """What is using this player's stick now, or None. The three club players
    share one stick, and their windows run from another folder than the CDJ-350's."""
    if player == 'cdj350':
        if cli.deck_open():
            return 'The CDJ-350'
        folder, shown = 'cdj-850-emulator', 'The CDJ-350'
    else:
        try:
            os.kill(int(os.readlink(os.path.join(club_work(), 'launcher.lock'))), 0)
            return 'Club Players'
        except (OSError, ValueError):
            pass
        folder, shown = 'cdj-nxs2-qemu', 'A club player'
    lines = subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout.splitlines()
    return shown if any('/%s/app/virtual_deck.py' % folder in line for line in lines) else None


def songs_in(folder):
    """({folder or playlist name: [files]}, files a player cannot play)."""
    lists, others = {}, 0
    def add(name, files):
        base, n = name, 2
        while name in lists:
            name, n = '%s (%d)' % (base, n), n + 1
        lists[name] = files
    for here, folders, names in os.walk(folder):
        folders[:] = sorted(d for d in folders if not d.startswith('.') and d not in fat32.SYSTEM)
        files = []
        for name in sorted(names):
            kind, path = os.path.splitext(name)[1].lower(), os.path.join(here, name)
            if name.startswith('.'):
                continue
            if kind in library.KINDS:
                files.append(path)
            elif kind in LISTS:
                listed = playlist_file(path)
                if listed:
                    add(os.path.splitext(name)[0], listed)
            elif kind in ('.ogg', '.opus', '.wma', '.aifc', '.alac', '.m4p'):
                others += 1
        if files:
            add(os.path.basename(here.rstrip('/')) or 'Music', files)
    return lists, others


def playlist_file(path):
    """The tracks of an exported .m3u or .m3u8 playlist that are still there."""
    with open(path, 'rb') as f:
        raw = f.read()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('latin-1')
    lines = (line.strip() for line in text.splitlines())
    files = [os.path.normpath(os.path.join(os.path.dirname(path), line))
             for line in lines if line and not line.startswith('#')]
    return [f for f in files if os.path.splitext(f)[1].lower() in library.KINDS and os.path.isfile(f)]


def tags(path):
    """Library fields from the file's own tags, or None for a damaged file."""
    import mutagen
    fields = {'Name': os.path.splitext(os.path.basename(path))[0], 'Artist': '', 'Album': '', 'Genre': '',
              'Kind': library.KINDS[os.path.splitext(path)[1].lower()], 'Size': os.path.getsize(path),
              'Location': library.location(path)}
    try:
        info = mutagen.File(path, easy=True)
    except mutagen.MutagenError:
        info = None
    if info is None or not getattr(info.info, 'length', 0):
        return None
    for field, tag in (('Name', 'title'), ('Artist', 'artist'), ('Album', 'album'), ('Genre', 'genre')):
        try:
            value = (info.tags or {}).get(tag)
        except (KeyError, ValueError):
            value = None
        if value:
            fields[field] = str(value[0])
    fields['TotalTime'] = int(info.info.length)
    fields['BitRate'] = int((getattr(info.info, 'bitrate', 0) or 0) / 1000)
    fields['SampleRate'] = getattr(info.info, 'sample_rate', 0)
    return fields


def known_to_rekordbox(scratch):
    """(rekordbox's collection, {file: track}), or (None, {}) without one."""
    folder = os.environ.get('CDJ350_REKORDBOX', library.HOME)
    if not os.path.isfile(os.path.join(folder, 'master.db')):
        return None, {}
    try:
        lib = library.Library(scratch, folder)
    except SystemExit as error:
        print('%s\nCarrying on without its beat grids.' % error)
        return None, {}
    return lib, {os.path.realpath(t.FolderPath): t for t in lib.db.get_content() if t.FolderPath}


def free_or_stop(size, folder, copies=1):
    if size * copies * 1.05 > shutil.disk_usage(folder).free:
        raise SystemExit('Not enough free space on this Mac: the copy needs %.1f GB.' % (size * copies * 1.05 / 1e9))


def big_or_stop(size, what):
    if size > ASK_ABOVE and not confirm('%s is %.0f GB. Copying it can take several minutes. Continue?' % (what, size / 1e9)):
        raise SystemExit('Nothing was opened.')


def library_size(folder):
    total = 0
    for here, folders, names in os.walk(folder):
        folders[:] = [d for d in folders if d not in fat32.SYSTEM]
        total += sum(os.path.getsize(os.path.join(here, n)) for n in names
                     if not n.startswith('._') and n not in fat32.SYSTEM)
    return total


def put(part, image):
    """Make the new stick the current one. The stick from before this start file
    was first used stays available, since it may hold playlists."""
    if os.path.isfile(image) and not os.path.exists(image + '.name') and not os.path.exists(image + '.before'):
        os.replace(image, image + '.before')
    os.replace(part, image)


def restore(image):
    free_or_stop(os.path.getsize(image + '.before'), os.path.dirname(image))
    part = image + '.part'
    # On a Mac's own disk "cp -c" makes the copy at once and shares the space.
    if not MAC or subprocess.call(['cp', '-c', image + '.before', part], stderr=subprocess.DEVNULL):
        shutil.copyfile(image + '.before', part)
    os.replace(part, image)
    return BEFORE


def build_stick(folder, image, player, firmware=None):
    """Copy the music to the virtual stick; returns one line about it."""
    folder = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(folder):
        raise SystemExit('There is no folder ' + folder)
    name = os.path.basename(folder) or folder
    os.makedirs(os.path.dirname(image), exist_ok=True)
    part = image + '.part'
    if os.path.isfile(os.path.join(folder, 'PIONEER', 'rekordbox', 'export.pdb')):
        size = library_size(folder)
        big_or_stop(size, name)
        free_or_stop(size, os.path.dirname(image))
        print('Copying %s with its rekordbox library (%.1f GB)...' % (name, size / 1e9), flush=True)
        fat32.build(folder, part, progress=percent)
        put(part, image)
        return name + ', with its own rekordbox library'
    lists, others = songs_in(folder)
    files = sorted({f for listed in lists.values() for f in listed})
    if not files:
        raise SystemExit('No music that a player can read was found in %s (MP3, AAC, WAV, AIFF or FLAC).' % folder)
    size = sum(os.path.getsize(f) for f in files)
    big_or_stop(size, '%s with %d tracks' % (name, len(files)))
    os.makedirs(cli.OWN, exist_ok=True)
    free_or_stop(size, os.path.dirname(image), 2)
    scratch = os.path.join(cli.OWN, 'scratch')
    lib, known = known_to_rekordbox(scratch)
    os.makedirs(scratch, exist_ok=True)
    ids, used, tracks, damaged, gridded = {}, set(), [], [], 0
    taken = {str(t.ID) for t in known.values()}
    numbers = (n for n in itertools.count(1) if str(n) not in taken)    # baken wants numbers
    for path in files:
        track = known.get(os.path.realpath(path))
        if track:
            if track.ID not in used:
                used.add(track.ID)
                tracks.append(lib.track_xml(track))
                gridded += '<TEMPO' in tracks[-1]
            ids[path] = track.ID
            continue
        fields = tags(path)
        if fields is None:
            damaged.append(path)
            continue
        ids[path] = next(numbers)
        tracks.append(library.track(dict(TrackID=ids[path], **fields)))
    if not tracks:
        raise SystemExit('None of the music files in %s could be read.' % folder)
    print('Preparing %d tracks (%.1f GB); rekordbox knows the beat grid of %d...' % (len(tracks), size / 1e9, gridded), flush=True)
    try:
        library.write_stick(scratch, part, cli.BAKEN, tracks,
                            [(title, [ids[f] for f in listed if f in ids]) for title, listed in lists.items()],
                            lib.analysis if lib else None)
        put(part, image)
    finally:
        for item in ('stick', 'master.db', 'master.db-wal', 'master.db-shm'):    # the log stays
            left = os.path.join(scratch, item)
            shutil.rmtree(left, ignore_errors=True)
            if os.path.isfile(left):
                os.remove(left)
    flac = sum(f.lower().endswith('.flac') for f in files)
    if flac and (player == 'cdj2000nxs' or firmware == 'stock-1.14'):
        print('FLAC tracks: %d. %s' % (flac, 'Stock 1.14 cannot play them.' if player == 'cdj350' else
                                       'The CDJ-2000 nexus is not known to play them.'))
    if others:
        print('Left out, because no player reads their format: %d.' % others)
    if damaged:
        print('Left out, because they are damaged (%d): %s' % (len(damaged), ', '.join(map(os.path.basename, damaged[:5]))))
    if gridded < len(tracks):
        print('Without a beat grid, because rekordbox has not analysed them: %d. They play, but loops\n'
              'and beat jumps cannot follow their beat.' % (len(tracks) - gridded))
    return '%s, %d tracks' % (name, len(tracks))


def percent(done, total):
    if sys.stdout.isatty():
        print('\r  %d%%' % (100 * done // max(1, total)), end='' if done < total else '\n', flush=True)


def stick_warning(folder, player, firmware):
    """The copy is always FAT32, so say when the stick itself would not open
    on the real player. As tested in the emulators; see research/."""
    try:
        def info(target):
            return plistlib.loads(subprocess.run(['diskutil', 'info', '-plist', target], check=True,
                                                 capture_output=True).stdout)
        volume = info(folder)
        exfat = volume.get('FilesystemType') == 'exfat'
        gpt = 'GUID' in info(volume['ParentWholeDisk']).get('Content', '')
    except (OSError, KeyError, subprocess.CalledProcessError, plistlib.InvalidFileException):
        return
    if player == 'cdj350':
        fails = exfat and firmware in ('stock-1.14', 'boot-guard-0.24', 'standard-guarded-0.27')
    else:
        fails = exfat or gpt
    if fails:
        print('Note: this stick is %s. It opens here because the copy is FAT32, but plugged into a %s\n'
              'with this firmware the stick itself would show NO USB.' % (
                  'exFAT' if exfat else 'partitioned with GUID', PLAYERS[player]))


def choose_music(player):
    """A folder, BEFORE, or None to keep what is on the virtual stick."""
    image = stick_of(player)
    note = image + '.name'
    options = ['A music folder on this Mac', 'A USB stick']
    if os.path.isfile(image + '.before'):
        options.append(BEFORE)
    if os.path.isfile(image):
        last = 'what is on its stick now'
        if os.path.isfile(note):
            with open(note, encoding='utf-8') as f:
                last = f.read().strip()
        options.insert(0, 'The same as last time: ' + last)
    answer = pick('Which music should the %s play?' % PLAYERS[player], options, options[0])
    if answer.startswith('The same'):
        return None
    if answer == BEFORE:
        return BEFORE
    if answer == 'A USB stick':
        return pick_folder('Choose your USB stick. It is only read, never changed.', '/Volumes')
    return pick_folder('Choose a folder with music. It is only read, never changed.')


def play_command(arguments):
    given = {'--player': None, '--firmware': None, '--music': None}
    keep = '--keep' in arguments
    rest = iter([a for a in arguments if a != '--keep'])
    for a in rest:
        if a not in given:
            raise SystemExit('usage: play [--player ID] [--firmware BUILD] [--music FOLDER | --keep]')
        given[a] = next(rest, None)
    player = given['--player']
    if player is None:
        shown = pick('Which player do you want to open?', list(PLAYERS.values()), PLAYERS['cdj350'])
        player = next(k for k, v in PLAYERS.items() if v == shown)
    if player not in PLAYERS:
        raise SystemExit('Players: ' + ', '.join(PLAYERS))
    other = is_open(player)
    if other:
        raise SystemExit('%s is still open. Close its window first, then start this again.' % other)
    firmware = given['--firmware']
    if player == 'cdj350':
        builds = firmwares()
        if firmware is None:
            newest = list(builds.values())[-1]
            shown = pick('Which firmware should it run? None of the changed ones has run on a real CDJ-350.',
                         list(builds.values()), newest)
            firmware = next(k for k, v in builds.items() if v == shown)
        if firmware not in builds:
            raise SystemExit('Firmwares: ' + ', '.join(builds))
        cli.FIRMWARES[firmware] = builds[firmware]
        cli.UPDATES[firmware] = os.path.join(BUILDS, firmware, 'C350MAIN.UPD')
    music = given['--music'] or (None if keep else choose_music(player))
    if music:
        if music != BEFORE:
            stick_warning(music, player, firmware)
        image = stick_of(player)
        os.makedirs(cli.OWN, exist_ok=True)
        lock = open(os.path.join(cli.OWN, 'copying.lock'), 'w')     # freed below, or when this ends
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit('Another start of this file is still copying music. Wait for it, then try again.')
        said = restore(image) if music == BEFORE else build_stick(music, image, player, firmware)
        with open(image + '.name', 'w', encoding='utf-8') as f:
            f.write(said + '\n')
        if player == 'cdj350':
            with open(cli.MINE, 'w', encoding='utf-8') as f:
                f.write(said + '\n')
        print('On the virtual USB stick: ' + said, flush=True)
        lock.close()
    if player == 'cdj350':
        return cli.open_deck([firmware])
    return subprocess.call(['/bin/bash', CLUB, '--player', player])
