"""A pretend Chromecast on this computer: speaks the Cast protocol over TLS,
fetches the stream like the real player and keeps the sound it got."""
import datetime
import json
import os
import socket
import ssl
import struct
import subprocess
import threading
import time
import urllib.request

from pychromecast.generated import cast_channel_pb2

MEDIA, RECEIVER, PING = ('urn:x-cast:com.google.cast.media', 'urn:x-cast:com.google.cast.receiver',
                         'urn:x-cast:com.google.cast.tp.heartbeat')


class FakeSpeaker:
    def __init__(self, folder, prebuffer=2.0, app=None, refuse=False):
        self.prebuffer, self.app, self.refuse = prebuffer, app, refuse
        self.sound, self.header, self.url = bytearray(), b'', None
        self.arrivals = []                       # (time, bytes so far)
        self.state, self.idle_reason, self.started = 'IDLE', None, None
        self.loads = self.quits = 0
        self.cut = threading.Event()
        self.clients = []
        cert, key = os.path.join(folder, 'c.pem'), os.path.join(folder, 'k.pem')
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', key, '-out', cert,
                        '-days', '2', '-subj', '/CN=fake'], check=True, capture_output=True)
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.load_cert_chain(cert, key)
        self.listener = socket.create_server(('127.0.0.1', 0))
        self.port = self.listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            raw, _ = self.listener.accept()
            threading.Thread(target=self._client, args=(raw,), daemon=True).start()

    def _client(self, raw):
        s = self.tls.wrap_socket(raw, server_side=True)
        lock = threading.Lock()
        self.clients.append((s, lock))
        f = s.makefile('rb')
        while True:
            size = f.read(4)
            if len(size) < 4:
                return
            m = cast_channel_pb2.CastMessage()
            m.ParseFromString(f.read(struct.unpack('>I', size)[0]))
            self._handle(s, lock, m, json.loads(m.payload_utf8))

    def _send(self, s, lock, space, data, source='receiver-0', to='*'):
        m = cast_channel_pb2.CastMessage(protocol_version=0, source_id=source, destination_id=to, namespace=space,
                                         payload_type=0, payload_utf8=json.dumps(data))
        raw = m.SerializeToString()
        try:
            with lock:
                s.sendall(struct.pack('>I', len(raw)) + raw)
        except OSError:
            pass

    def _receiver(self, request=0):
        apps = [] if not self.app else [dict(appId=self.app, displayName='App ' + self.app, sessionId='s1',
                                             transportId='t1', statusText='', namespaces=[dict(name=MEDIA)])]
        return dict(type='RECEIVER_STATUS', requestId=request,
                    status=dict(applications=apps, volume=dict(level=0.4, muted=False)))

    def _media(self, request=0):
        status = dict(mediaSessionId=1, playerState=self.state, currentTime=self.position(), playbackRate=1,
                      supportedMediaCommands=15, volume=dict(level=1, muted=False),
                      media=dict(contentId=self.url, contentType='audio/wav', streamType='LIVE'))
        if self.idle_reason:
            status['idleReason'] = self.idle_reason
        return dict(type='MEDIA_STATUS', requestId=request, status=[status])

    def position(self):
        return time.monotonic() - self.started if self.started and self.state == 'PLAYING' else 0

    def tell(self, media=True):
        for s, lock in self.clients:
            self._send(s, lock, MEDIA if media else RECEIVER, self._media() if media else self._receiver(),
                       't1' if media else 'receiver-0')

    def _handle(self, s, lock, m, d):
        kind, request = d.get('type'), d.get('requestId', 0)
        if m.namespace == PING and kind == 'PING':
            self._send(s, lock, PING, dict(type='PONG'))
        elif m.namespace == RECEIVER:
            if kind == 'LAUNCH':
                self.app = d['appId']
            elif kind == 'STOP':
                self.app = None
                self.quits += 1
                self.cut.set()
            self._send(s, lock, RECEIVER, self._receiver(request), to=m.source_id)
        elif m.namespace == MEDIA:
            if kind == 'LOAD':
                self.loads += 1
                if self.refuse:
                    self._send(s, lock, MEDIA, dict(type='LOAD_FAILED', requestId=request, itemId=1,
                                                    detailedErrorCode=104), 't1', m.source_id)
                    return
                self.url, self.state, self.idle_reason, self.started = d['media']['contentId'], 'BUFFERING', None, None
                self.cut = threading.Event()
                threading.Thread(target=self._fetch, args=(self.cut,), daemon=True).start()
            self._send(s, lock, MEDIA, self._media(request), 't1', m.source_id)

    def _fetch(self, cut):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        got = 0
        with opener.open(self.url, timeout=10) as r:
            self.kind, self.length = r.headers['Content-Type'], r.headers['Content-Length']
            self.header = r.read(44)
            while not cut.is_set():
                data = r.read1(8192)
                if not data:
                    break
                got += len(data)
                self.sound += data
                self.arrivals.append((time.monotonic(), got))
                if self.state == 'BUFFERING' and got >= self.prebuffer * 176400:
                    self.state, self.started = 'PLAYING', time.monotonic()
                    self.tell()

    def finish(self, reason):
        """The player stops: FINISHED, ERROR or CANCELLED."""
        self.cut.set()
        self.state, self.idle_reason = 'IDLE', reason
        self.tell()
