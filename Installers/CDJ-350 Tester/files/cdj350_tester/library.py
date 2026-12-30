"""Put rekordbox playlists on a virtual USB stick, without opening rekordbox.

rekordbox's files are only read: the database is copied first and the copy is
opened. Beat grids and waveforms are rekordbox's own analysis; baken
(github.com/M-Igashi/baken) writes the player's database from them.
"""
import logging
import os
import shutil
import struct
import subprocess
import xml.sax.saxutils as sax

from . import fat32

HOME = os.path.expanduser('~/Library/Pioneer/rekordbox')
KINDS = {'.mp3': 'MP3 File', '.wav': 'WAV File', '.aif': 'AIFF File', '.aiff': 'AIFF File',
         '.m4a': 'M4A File', '.flac': 'FLAC File'}
# rekordbox's Kind of a cue: its number in the export. -1 is a memory cue, 0 to 7 are hot
# cues A to H. rekordbox leaves Kind 4 out.
CUES = {0: -1, 1: 0, 2: 1, 3: 2, 5: 3, 6: 4, 7: 5, 8: 6, 9: 7}


class Library:
    def __init__(self, scratch, folder=HOME, moved=None):
        """moved: (old, new) when the music is not where rekordbox says (tests)."""
        source = os.path.join(folder, 'master.db')
        if not os.path.exists(source):
            raise SystemExit('No rekordbox collection found in ' + folder)
        self.analysis = os.path.join(folder, 'share', 'PIONEER', 'USBANLZ')
        self.moved = moved
        os.makedirs(scratch, exist_ok=True)
        copy = os.path.join(scratch, 'master.db')
        for tail in ('', '-wal', '-shm'):       # recent edits may still be in the -wal file
            if os.path.exists(copy + tail):
                os.remove(copy + tail)
            if os.path.exists(source + tail):
                shutil.copyfile(source + tail, copy + tail)
        logging.disable(logging.WARNING)
        from pyrekordbox import MasterDatabase
        try:
            self.db = MasterDatabase(copy, db_dir=scratch)
            self.lists = [p for p in self.db.get_playlist() if p.Attribute != 1 and p.Songs]
        except Exception as error:
            raise SystemExit('The rekordbox collection could not be read (%s: %s).\n'
                             'Quit rekordbox and try once more.'
                             % (type(error).__name__, error))

    def where(self, track):
        path = track.FolderPath or ''
        if self.moved and path.startswith(self.moved[0]):
            path = self.moved[1] + path[len(self.moved[0]):]
        return path

    def usable(self, track):
        path = self.where(track)
        return (os.path.splitext(path)[1].lower() in KINDS and '/.Trash/' not in path
                and os.path.isfile(path))

    def songs(self, playlist):
        """(tracks that can go on the stick, tracks that cannot)."""
        songs = [s.Content for s in sorted(playlist.Songs, key=lambda s: s.TrackNo or 0)]
        songs = [s for s in songs if s is not None]
        return [s for s in songs if self.usable(s)], [s for s in songs if not self.usable(s)]

    def track_xml(self, t):
        path = self.where(t)
        fields = {
            'TrackID': t.ID, 'Name': t.Title or os.path.basename(path), 'Artist': t.ArtistName or '',
            'Album': t.AlbumName or '', 'Genre': t.GenreName or '',
            'Kind': KINDS[os.path.splitext(path)[1].lower()], 'Size': os.path.getsize(path),
            'TotalTime': t.Length or 0, 'AverageBpm': '%.2f' % ((t.BPM or 0) / 100),
            'BitRate': t.BitRate or 0, 'SampleRate': t.SampleRate or 0,
            'Location': location(path), 'Tonality': t.KeyName or '',
            'Rating': 51 * min(5, t.Rating or 0),
        }
        marks = self.tempo_xml(t)
        for cue in self.db.get_cue(ContentID=t.ID):
            number = CUES.get(cue.Kind)
            if number is not None and cue.InMsec is not None and cue.InMsec >= 0:
                loop = cue.OutMsec is not None and cue.OutMsec > cue.InMsec
                marks += '      <POSITION_MARK Name=%s Type="%d" Start="%.3f"%s Num="%d"/>\n' % (
                    sax.quoteattr(cue.Comment or ''), 4 if loop else 0, cue.InMsec / 1000,
                    ' End="%.3f"' % (cue.OutMsec / 1000) if loop else '', number)
        return track(fields, marks)


    def tempo_xml(self, t):
        """The first beat of rekordbox's grid. baken uses it to find the
        track's own analysis file, and the whole grid comes from that file."""
        relative = (t.AnalysisDataPath or '').split('/USBANLZ/')[-1]
        path = os.path.join(self.analysis, relative)
        if not relative or not os.path.isfile(path):
            return ''
        with open(path, 'rb') as f:
            data = f.read()
        at = data.find(b'PQTZ')
        if at < 0 or struct.unpack_from('>I', data, at + 20)[0] == 0:
            return ''
        beat, bpm, ms = struct.unpack_from('>HHI', data, at + 24)
        return '      <TEMPO Inizio="%.3f" Bpm="%.2f" Metro="4/4" Battito="%d"/>\n' % (
            ms / 1000, bpm / 100, beat)


def location(path):
    from urllib.parse import quote
    return 'file://localhost' + quote(path, safe='/:-._~')


def track(fields, children=''):
    head = '    <TRACK ' + ' '.join('%s=%s' % (k, sax.quoteattr(str(v))) for k, v in fields.items())
    return head + ('>\n' + children + '    </TRACK>\n' if children else '/>\n')


def document(tracks, playlists):
    out = ('<?xml version="1.0" encoding="UTF-8"?>\n<DJ_PLAYLISTS Version="1.0.0">\n'
           '  <PRODUCT Name="rekordbox" Version="6.0.0" Company="AlphaTheta"/>\n'
           '  <COLLECTION Entries="%d">\n%s  </COLLECTION>\n  <PLAYLISTS>\n'
           '    <NODE Type="0" Name="ROOT" Count="%d">\n' % (len(tracks), ''.join(tracks), len(playlists)))
    for name, ids in playlists:
        out += '      <NODE Name=%s Type="1" KeyType="0" Entries="%d">\n' % (sax.quoteattr(name), len(ids))
        out += ''.join('        <TRACK Key="%s"/>\n' % i for i in ids) + '      </NODE>\n'
    return out + '    </NODE>\n  </PLAYLISTS>\n</DJ_PLAYLISTS>\n'


def export(scratch, device, baken, tracks, playlists, analysis=None):
    """Write a rekordbox export (music, database, analysis) into a new folder."""
    xml = os.path.join(scratch, 'collection.xml')
    with open(xml, 'w', encoding='utf-8') as f:
        f.write(document(tracks, playlists))
    os.makedirs(device)
    command = [baken, 'expressport', xml, '--device', device, '--device-name', 'CDJ350',
               '--no-settings', '--generate-analysis']
    if analysis and os.path.isdir(analysis):
        command += ['--anlz-dir', analysis]
    with open(os.path.join(scratch, 'export.log'), 'w') as log:
        code = subprocess.call(command, stdout=log, stderr=subprocess.STDOUT)
    if code or not os.path.exists(os.path.join(device, 'PIONEER', 'rekordbox', 'export.pdb')):
        shutil.rmtree(device)
        raise SystemExit('The rekordbox export failed; see ' + log.name)


def write_stick(scratch, image, baken, tracks, playlists, analysis=None, say=print):
    """Export the tracks, then image them. Returns the image size."""
    device = os.path.join(scratch, 'stick')
    shutil.rmtree(device, ignore_errors=True)
    export(scratch, device, baken, tracks, playlists, analysis)
    say('Writing the virtual USB stick...')
    size = fat32.build(device, image)
    shutil.rmtree(device)             # the image holds everything now
    return size
