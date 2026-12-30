"""Plays the emulated CDJ-350's sound on a Google Cast speaker.

The emulator writes its sound to a named pipe instead of to the Mac's speakers.
This program keeps that sound in real time, serves it as an endless WAV file on
the home network, and tells the speaker to play it.
"""
import argparse
import collections
import http.server
import json
import os
import queue
import re
import secrets
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

RATE, FRAME = 44100, 4                       # 16-bit stereo, as the deck plays
HERE = os.path.dirname(os.path.abspath(__file__))
INSTALLERS = os.path.dirname(os.path.dirname(HERE))
BUILDS = os.path.join(os.path.dirname(INSTALLERS), 'builds')
WORK = os.environ.get('CDJ350_WORK', os.path.expanduser('~/CDJ350-Emulator'))
LAST = os.path.join(WORK, 'cast', 'last.json')
RECEIVER = 'CC1AD845'                        # Google's own media player on the speaker
HOME_SCREEN = 'E8C28D3C'                     # the picture a Chromecast shows when idle


class Stream:
    """The deck's sound, paced by the clock: silence while the deck gives none."""
    READY = RATE // 10 * FRAME               # sound kept in hand against uneven delivery
    MOST = RATE // 2 * FRAME                 # more than this in hand only adds delay

    def __init__(self, pipe):
        self.pipe = pipe
        os.mkfifo(pipe, 0o600)
        # Both ends stay open here, so the emulator never has to wait for a
        # reader and its exit does not end the stream.
        self.read_end = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK)
        self.write_end = os.open(pipe, os.O_WRONLY)
        self.lock = threading.Lock()
        self.sound = bytearray()
        self.header = bytearray()
        self.listeners = []
        self.gaps = self.skips = 0
        self.stopping = threading.Event()
        for work in (self._read, self._pace):
            threading.Thread(target=work, daemon=True).start()

    def _read(self):
        while not self.stopping.is_set():
            if not select.select([self.read_end], [], [], 0.2)[0]:
                continue
            try:
                data = os.read(self.read_end, 65536)
            except BlockingIOError:
                continue
            if len(self.header) < 44:            # the emulator starts with a WAV header
                need = 44 - len(self.header)
                self.header += data[:need]
                data = data[need:]
            with self.lock:
                self.sound += data

    def _pace(self):
        start, sent, primed = time.monotonic(), 0, False
        while not self.stopping.wait(0.02):
            due = int((time.monotonic() - start) * RATE) - sent
            if due > RATE:                       # the computer slept
                start, sent, due = time.monotonic(), 0, 0
            need = due * FRAME
            with self.lock:
                if len(self.sound) > self.MOST:
                    extra = (len(self.sound) - self.READY) // FRAME * FRAME
                    del self.sound[:extra]
                    self.skips += 1
                primed = primed or len(self.sound) >= self.READY
                data = b''
                if primed:
                    take = min(need, len(self.sound) // FRAME * FRAME)
                    data = bytes(self.sound[:take])
                    del self.sound[:take]
                    if take < need:
                        primed = False
                        self.gaps += 1
            data += bytes(need - len(data))
            sent += due
            for listener in list(self.listeners):
                listener.give(data)

    def close(self):
        self.stopping.set()
        for listener in list(self.listeners):
            listener.end()


class Listener:
    """One connection from the speaker."""

    def __init__(self):
        self.queue = queue.Queue(1500)           # about 30 seconds
        self.bytes = 0
        self.lost = False

    def give(self, data):
        self.bytes += len(data)
        try:
            self.queue.put_nowait(data)
        except queue.Full:                       # it stopped listening
            self.lost = True

    def end(self):
        self.lost = True

    def chunks(self):
        while not self.lost:
            try:
                yield self.queue.get(timeout=1)
            except queue.Empty:
                pass


def wav_header():
    """A WAV file without an end."""
    endless = 0xFFFFFFFF
    return struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', endless, b'WAVE', b'fmt ', 16, 1, 2, RATE,
                       RATE * FRAME, FRAME, 16, b'data', endless)


def serve(stream, address):
    """Serve the stream on this one address, under a name nobody can guess."""
    path = '/%s/cdj350.wav' % secrets.token_urlsafe(12)

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        timeout = 20

        def log_message(self, *_):
            pass

        def _head(self):
            self.close_connection = True
            if self.path != path:
                self.send_error(404)
                return False
            self.send_response(200)
            for name, value in (('Content-Type', 'audio/wav'), ('Cache-Control', 'no-store'),
                                ('Access-Control-Allow-Origin', '*'), ('Connection', 'close')):
                self.send_header(name, value)
            self.end_headers()
            return True

        def do_HEAD(self):
            self._head()

        def do_GET(self):
            if not self._head():
                return
            listener = Listener()
            stream.listeners.append(listener)
            try:
                self.wfile.write(wav_header())
                for data in listener.chunks():
                    self.wfile.write(data)
            except OSError:
                pass
            finally:
                stream.listeners.remove(listener)

    server = http.server.ThreadingHTTPServer((address, 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, 'http://%s:%d%s' % (address, server.server_port, path)


def own_address(host):
    """This computer's address on the network the speaker is on."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect((host, 9))
        return s.getsockname()[0]


class Speaker:
    def __init__(self, cast, stream, url):
        self.cast, self.stream, self.url = cast, stream, url
        self.media = cast.media_controller
        self.failed = None
        self.reloads = 0
        self.media.register_status_listener(self)

    # pychromecast calls these two.
    def new_media_status(self, status):
        pass

    def load_media_failed(self, _item, code):
        self.failed = code

    def play(self):
        self.failed = None
        self.media.play_media(self.url, 'audio/wav', title='CDJ-350', stream_type='LIVE')

    def wait(self, seconds=25):
        """True once the speaker plays."""
        end = time.monotonic() + seconds
        while time.monotonic() < end and self.failed is None:
            if self.media.status.player_state == 'PLAYING' and self.stream.listeners:
                return True
            time.sleep(0.2)
        return False

    def ours(self):
        return self.cast.app_id == RECEIVER

    def delay(self):
        """Seconds between the deck and the speaker, by the speaker's own count."""
        try:
            self.media.update_status()
            time.sleep(0.5)
            at = self.media.status.adjusted_current_time
            listener = self.stream.listeners[-1]
        except Exception:                        # not connected just now
            return None
        if not at or self.media.status.player_state != 'PLAYING':
            return None
        found = listener.bytes / (RATE * FRAME) - at + Stream.READY / (RATE * FRAME)
        return found if 0 < found < 60 else None

    def look_after(self):
        """Called every second or so. Returns a line to print, or None."""
        if not self.cast.socket_client.is_connected or not self.cast.status:
            return None                          # pychromecast reconnects by itself
        idle = self.media.status.player_state == 'IDLE' and self.media.status.idle_reason
        if not self.ours() or idle in ('CANCELLED', 'INTERRUPTED'):
            return 'The speaker was stopped or is playing something else, so the deck is silent now.'
        if idle:                                 # an error, or the connection was cut
            if self.reloads >= 5:
                return 'The speaker keeps stopping, so the deck is silent now.'
            self.reloads += 1
            try:
                self.play()
                self.wait(10)
            except Exception as e:
                print('The speaker did not start again: %s' % e)
        return None

    def stop(self):
        try:
            if self.ours():
                self.cast.quit_app()
            self.cast.disconnect(timeout=5)
        except Exception:
            pass


def decks(builds=BUILDS, installers=INSTALLERS):
    """(name, command) of every deck that can be opened, the newest first."""
    found = []
    emulator = os.path.join(installers, 'CDJ-350 Emulator', 'CDJ-350 Emulator.command')
    try:
        names = os.listdir(builds)
    except OSError:
        names = []
    for build in names:
        folder = os.path.join(builds, build)
        if os.path.isdir(folder):
            for f in os.listdir(folder):
                m = re.fullmatch(r'Open the deck( at real deck speed)? \((.*?(\d+)\.(\d+))\)\.command', f)
                if m:
                    found.append(((int(m[3]), int(m[4]), not m[1]), m[2] + (', at real deck speed' if m[1] else ''),
                                  [os.path.join(folder, f)]))
    found.sort(reverse=True)
    return [(name, command) for _, name, command in found] + [
        ('Standard 0.15', [emulator, '--build', 'standard']), ('Stock 1.14', [emulator, '--build', 'stock'])]


def choose(question, options, default=1):
    print('\n' + question)
    for i, option in enumerate(options, 1):
        print('  %d  %s' % (i, option))
    while True:
        answer = input('Number [%d]: ' % default).strip() or str(default)
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1


def deck_open():
    lines = subprocess.run(['ps', '-axo', 'command='], capture_output=True, text=True).stdout.splitlines()
    return any('qemu-system-sh4eb' in line.split(' -', 1)[0] for line in lines)


def find_speakers(seconds):
    import pychromecast
    print('Looking for speakers on your network...', flush=True)
    casts, browser = pychromecast.get_chromecasts(timeout=seconds)
    casts = [c for c in casts if c.name]
    return sorted(casts, key=lambda c: c.name.lower()), browser


def by_address(address):
    import pychromecast
    host, _, port = address.strip().partition(':')
    return pychromecast.get_chromecast_from_host((host, int(port or 8009), None, None, address.strip()))


def pick_speaker():
    casts, browser = find_speakers(6)
    try:
        with open(LAST) as f:
            last = json.load(f)
    except (OSError, ValueError):
        last = None
    if not casts:
        print('\nNo Chromecast or Google speaker answered. Check that:\n'
              '- it is on and on the same Wi-Fi as this Mac, not a guest network;\n'
              '- System Settings > Privacy & Security > Local Network is on for Terminal.')
    options = ['%s (%s)' % (c.name, 'speaker group' if c.cast_type == 'group' else c.model_name) for c in casts]
    default = next((i for i, c in enumerate(casts, 1) if str(c.uuid) == last), 1)
    picked = choose('Where should the deck play?', options + ['Type the speaker\'s IP address'], default)
    if picked < len(casts):
        os.makedirs(os.path.dirname(LAST), exist_ok=True)
        with open(LAST, 'w') as f:
            json.dump(str(casts[picked].uuid), f)
        return casts[picked], browser
    return by_address(input('IP address (Google Home app > speaker > Settings > Device information): ')), browser


def connect(cast):
    try:
        cast.wait(timeout=15)
    except Exception:
        raise SystemExit('The speaker "%s" did not answer.' % cast.name)
    if cast.app_id not in (None, HOME_SCREEN, RECEIVER):
        if input('%s is playing %s. Stop that and play the deck? [y/N] ' % (cast.name, cast.app_display_name)
                 ).strip().lower() not in ('y', 'yes'):
            raise SystemExit('Left as it was.')


def main():
    parser = argparse.ArgumentParser(description='Play the CDJ-350 emulator on a Google Cast speaker.')
    parser.add_argument('--speaker', metavar='IP[:PORT]', help='skip the search')
    parser.add_argument('--deck', nargs=argparse.REMAINDER, help='the command that opens the deck')
    options = parser.parse_args()
    if deck_open():
        raise SystemExit('A deck is already open. Close its window first, then start this again.')
    if options.deck:
        command = options.deck
    else:
        found = decks()
        command = found[choose('Which firmware should the deck run?', [n for n, _ in found])][1]
    browser = None
    if options.speaker:
        cast = by_address(options.speaker)
    else:
        cast, browser = pick_speaker()
    folder = tempfile.mkdtemp(prefix='cdj350-cast-')
    speaker = stream = server = None
    # A closed Terminal window ends the cast as Ctrl-C does.
    for name in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(name, signal.default_int_handler)
    try:
        connect(cast)
        stream = Stream(os.path.join(folder, 'sound'))
        server, url = serve(stream, own_address(cast.socket_client.host))
        speaker = Speaker(cast, stream, url)
        print('\nStarting the sound on %s (volume %d%%)...' % (cast.name, round(cast.status.volume_level * 100)), flush=True)
        try:
            speaker.play()
            playing = speaker.wait()
        except Exception as e:
            playing, speaker.failed = False, e
        if not playing:
            raise SystemExit('The speaker did not start playing%s.\nIf macOS asked whether Python may accept incoming '
                             'connections, choose Allow and start this again.'
                             % (' (error %s)' % speaker.failed if speaker.failed is not None else ''))
        print('The speaker is ready. The deck plays there, not on this Mac.\n', flush=True)
        run_deck(command, stream, speaker)
    except KeyboardInterrupt:
        pass
    finally:
        if speaker:
            speaker.stop()
        if stream:
            stream.close()
        if server:
            server.shutdown()
        if browser:
            browser.stop_discovery()
        shutil.rmtree(folder, ignore_errors=True)
        print('The cast has ended.')


def run_deck(command, stream, speaker):
    env = dict(os.environ, AUDIODEV='wav,path=' + stream.pipe)
    # Playing through the Mac's speakers keeps it awake; a cast does not.
    awake = subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())]) if sys.platform == 'darwin' else None
    deck = subprocess.Popen(['/bin/bash'] + command, env=env)
    told, gave_up, heard = 0, False, None
    try:
        while deck.poll() is None:
            time.sleep(1)
            if gave_up:
                continue
            line = speaker.look_after()
            if line:
                print(line, flush=True)
                gave_up = True
                continue
            if len(stream.header) >= 44:
                heard = heard or time.monotonic()
                if told < 2 and time.monotonic() - heard > (10, 120)[told]:
                    told += 1
                    delay = speaker.delay()
                    if delay:
                        print('The speaker is about %.1f seconds behind the deck.' % delay, flush=True)
    except KeyboardInterrupt:
        # Ctrl-C reached the deck too; it closes itself.
        try:
            deck.wait(15)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            deck.terminate()
    finally:
        if awake:
            awake.terminate()


if __name__ == '__main__':
    main()
