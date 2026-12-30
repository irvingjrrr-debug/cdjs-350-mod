"""Serve a disk image to a CDJ-350 over its rear USB-B port.

This is the computer's side of USBdjLink's wire protocol, for the `usbb_link`
mod in the Experimental firmware. USBdjLink's own bridge only looks for the
CDJ-850 (08e4:0157); a CDJ-350 reports 08e4:0156, so the tester has its own.

The deck's writes go to a temporary copy in memory. The image never changes.
"""
import os
import socket
import struct
import threading
import time

VENDOR, PRODUCT = 0x08E4, 0x0156
INTERFACE = 5
SECTOR = 512
REQUEST, REPLY = 0x25609513, 0x67446698
READ, WRITE, LIST, METADATA = 0, 1, 2, 3
MAX_DRIVES, NAME_UNITS = 8, 32
DRIVE_BYTES = 4 + NAME_UNITS * 2
LIST_BYTES = 4 + MAX_DRIVES * DRIVE_BYTES
EIO = 5


class Detached(Exception):
    """The deck left the bus."""


class Retry(Exception):
    """Something was lost: say hello again."""


class UsbTransport:
    """A real CDJ-350, through libusb."""

    def __init__(self):
        import usb.core
        import libusb_package
        self.core = usb.core
        self.backend = libusb_package.get_libusb1_backend()
        self.dev = None

    def find(self):
        """The deck, or None when it is not in USB LINK mode."""
        dev = self.core.find(idVendor=VENDOR, idProduct=PRODUCT, backend=self.backend)
        if dev is None:
            return False
        import usb.util
        try:
            try:
                config = dev.get_active_configuration()
            except self.core.USBError:
                dev.set_configuration(1)      # macOS leaves the deck unconfigured
                config = dev.get_active_configuration()
            if not any(i.bInterfaceNumber == INTERFACE and i.bInterfaceClass == 0xFF
                       for i in config):
                return False
            usb.util.claim_interface(dev, INTERFACE)
        except self.core.USBError as error:
            self.problem = str(error)
            usb.util.dispose_resources(dev)
            return False
        self.dev = dev
        return True

    problem = None

    def _call(self, fn, *args):
        try:
            return fn(*args)
        except self.core.USBTimeoutError:
            return None
        except self.core.USBError as error:
            if error.errno in (19, 5, 2):     # no device, I/O error, not found
                raise Detached(str(error))
            raise Retry(str(error))

    def control_in(self, request, value, index, length):
        data = self._call(self.dev.ctrl_transfer, 0xC0, request, value, index, length, 2000)
        return None if data is None else bytes(data)

    def packet(self, timeout):
        data = self._call(self.dev.read, 0x85, 64, max(1, int(timeout * 1000)))
        return None if data is None else bytes(data)

    def send(self, data):
        if self._call(self.dev.write, 0x04, data, 5000) != len(data):
            raise Retry('the deck did not take a whole reply')

    def close(self):
        if self.dev is not None:
            import usb.util
            usb.util.dispose_resources(self.dev)
            self.dev = None


class EmulatorTransport:
    """The emulated deck's rear port (CDJ_USBF_HOST=<port>)."""

    problem = None

    def __init__(self, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
        self.sock.bind(('127.0.0.1', port))
        self.peer = None
        self.queue = []

    def _receive(self, deadline):
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return None
            self.sock.settimeout(left)
            try:
                data, peer = self.sock.recvfrom(4096)
            except socket.timeout:
                return None
            if self.peer is None or peer == self.peer:
                if data == b'\0detached':
                    raise Detached('the deck left PC mode')
                return data, peer

    def find(self):
        self.peer = None
        self.queue = []
        got = self._receive(time.monotonic() + 0.5)
        if got and got[0].startswith(b'\0configured vid=08e4 pid=0156') and b'vendor_in=85' in got[0]:
            self.peer = got[1]
            return True
        return False

    def control_in(self, request, value, index, length):
        self.sock.sendto(b'\x80' + struct.pack('<BBHHH', 0xC0, request, value, index, length), self.peer)
        deadline = time.monotonic() + 10
        while True:
            got = self._receive(deadline)
            if got is None:
                return None
            data = got[0]
            if data[0] == 0x80:
                return data[10:] if data[9] == 0 else None
            if data[0] == 0x85:
                self.queue.append(data[9:])

    def packet(self, timeout):
        if self.queue:
            return self.queue.pop(0)
        deadline = time.monotonic() + timeout
        while True:
            got = self._receive(deadline)
            if got is None:
                return None
            if got[0][0] == 0x85:
                return got[0][9:]

    def send(self, data):
        for i in range(0, len(data), 1024):
            self.sock.sendto(b'\x04' + data[i:i + 1024], self.peer)

    def close(self):
        self.sock.close()


def partition_start(sector0):
    """First partition's sector, or 0 when the image is one bare volume."""
    boot = sector0[0] in (0xEB, 0xE9)
    if boot or sector0[510:512] != b'\x55\xaa':
        return 0
    return struct.unpack_from('<I', sector0, 454)[0]


class Drive:
    def __init__(self, name, path):
        self.name = name
        self.file = open(path, 'rb')
        self.base = partition_start(self.file.read(SECTOR)) * SECTOR
        self.size = os.path.getsize(path) - self.base
        self.written = {}

    def read(self, offset, length):
        self.file.seek(self.base + offset)
        data = bytearray(self.file.read(length))
        if self.written:
            first = offset // SECTOR
            for i in range(length // SECTOR):
                if first + i in self.written:
                    data[i * SECTOR:(i + 1) * SECTOR] = self.written[first + i]
        return bytes(data)

    def write(self, offset, data):
        for i in range(0, len(data), SECTOR):
            self.written[(offset + i) // SECTOR] = data[i:i + SECTOR]


def catalogue(drives):
    out = bytearray(LIST_BYTES)
    out[0] = len(drives)
    for i, drive in enumerate(drives):
        at = 4 + i * DRIVE_BYTES
        out[at], out[at + 1] = 1, i + 1
        name = drive.name.encode('utf-16-be')[:NAME_UNITS * 2]
        out[at + 4:at + 4 + len(name)] = name
    return bytes(out)


class Server(threading.Thread):
    """Answers the deck until stop(). Counters are read by the tests."""

    def __init__(self, transport, drives):
        super().__init__(daemon=True)
        self.transport, self.drives = transport, drives[:MAX_DRIVES]
        self.connected = False
        self.hellos = self.reads = self.read_bytes = self.writes = 0
        self.errors = self.retries = 0
        self.opened = set()          # drive numbers the deck has read from
        self.log = []                # (time, drive, byte offset, length, seconds to answer)
        self.failure = None
        self._stop_now = threading.Event()

    def stop(self):
        self._stop_now.set()
        self.join(5)
        self.transport.close()

    def run(self):
        try:
            while not self._stop_now.is_set():
                if not self.transport.find():
                    self._stop_now.wait(0.5)
                    continue
                try:
                    self._session()
                except Detached:
                    pass
                self.connected = False
        except Exception as error:   # shown by the tester, not lost with the thread
            self.failure = '%s: %s' % (type(error).__name__, error)
            self.connected = False

    def _session(self):
        session = struct.unpack('<HH', os.urandom(4))
        while not self._stop_now.is_set():
            hello = self.transport.control_in(0x5B, session[0], session[1], 64)
            if not hello or hello[:4] != b'UDJL':
                time.sleep(0.2)
                continue
            self.hellos += 1
            self.connected = True
            try:
                while not self._stop_now.is_set():
                    packet = self.transport.packet(0.5)
                    if packet is not None:
                        self._answer(packet)
            except Retry:
                self.retries += 1

    def _reply(self, handle, data=b'', error=0):
        if error:
            self.errors += 1
        self.transport.send(struct.pack('>IIQ', REPLY, error, handle) + data)

    def _answer(self, packet):
        if len(packet) != 28 or packet[:4] != struct.pack('>I', REQUEST):
            raise Retry('not a request')
        number, kind, handle, offset, length = struct.unpack('>HHQQI', packet[4:])
        started = time.monotonic()
        payload = b''
        if kind in (WRITE, METADATA):
            while len(payload) < length:
                part = self.transport.packet(0.5)
                if not part:
                    raise Retry('a write stopped short')
                payload += part
        if kind == LIST and length == LIST_BYTES:
            return self._reply(handle, catalogue(self.drives))
        if (not 1 <= number <= len(self.drives) or kind not in (READ, WRITE)
                or offset % SECTOR or length % SECTOR
                or offset + length > self.drives[number - 1].size):
            return self._reply(handle, error=EIO)
        drive = self.drives[number - 1]
        if kind == WRITE:
            self.writes += 1
            drive.write(offset, payload)
            return self._reply(handle)
        self._reply(handle, drive.read(offset, length))
        self.reads += 1
        self.read_bytes += length
        self.opened.add(number)
        self.log.append((started, number, offset, length, time.monotonic() - started))
