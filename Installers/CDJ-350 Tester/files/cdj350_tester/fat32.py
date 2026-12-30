"""Write a folder into a FAT32 disk image, streaming, any size.

The image looks like an ordinary stick: an MBR with one FAT32 partition and
long file names. (The emulator's own image tool stops at FAT16's 2 GB.)
"""
import os
import struct
import unicodedata

SECTOR = 512
START = 2048            # the partition's first sector
RESERVED = 32
# What macOS and Windows keep on a stick for themselves; some of it is unreadable.
SYSTEM = {'.DS_Store', '.Trashes', '.Spotlight-V100', '.fseventsd', '.TemporaryItems',
          '.DocumentRevisions-V100', 'System Volume Information', '$RECYCLE.BIN'}
DATE = (2026 - 1980) << 9 | 1 << 5 | 1


class _Entry:
    def __init__(self, name, path=None):
        self.name, self.path = name, path
        self.children = []
        self.size = os.path.getsize(path) if path else 0
        self.first = 0


def _scan(folder):
    root = _Entry('')
    def walk(node, path):
        for name in sorted(os.listdir(path)):
            if name.startswith('._') or name in SYSTEM:
                continue
            full = os.path.join(path, name)
            # Macs may store names decomposed; the deck wants them composed.
            shown = unicodedata.normalize('NFC', name)
            if os.path.isdir(full):
                child = _Entry(shown)
                walk(child, full)
            else:
                child = _Entry(shown, full)
                if child.size >= 1 << 32:
                    raise ValueError('too large for FAT32: ' + full)
            node.children.append(child)
    walk(root, folder)
    return root


_KEEP = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&'()-@^_`{}~")


def _short(name, used):
    """(11-byte short name, whether a long name is needed)."""
    base, dot, ext = name.rpartition('.')
    if not dot or not base:
        base, ext = name, ''
    clean = lambda s: ''.join(c for c in s.upper() if c in _KEEP)
    b, e = clean(base), clean(ext)
    if base.upper() == b and ext.upper() == e and 0 < len(b) <= 8 and len(e) <= 3 \
            and (b, e) not in used:
        # Only the case differs: keep EXPORT.PDB, as Windows and macOS do. The
        # deck opens the library by its short name.
        used.add((b, e))
        return b.ljust(8).encode() + e.ljust(3).encode(), name != name.upper()
    n = 1
    while True:
        tail = '~%d' % n
        s = (b[:8 - len(tail)] + tail, e[:3])
        if s not in used:
            used.add(s)
            return s[0].ljust(8).encode() + s[1].ljust(3).encode(), True
        n += 1


def _long(name, short):
    check = 0
    for c in short:
        check = ((check & 1) << 7 | check >> 1) + c & 0xFF
    raw = name.encode('utf-16-le')
    if len(raw) % 26:
        raw += b'\0\0'
        raw += b'\xff' * (-len(raw) % 26)
    parts = [raw[i:i + 26] for i in range(0, len(raw), 26)]
    out = b''
    for i in range(len(parts), 0, -1):
        p = parts[i - 1]
        out += struct.pack('<B10sBBB12sH4s', i | (0x40 if i == len(parts) else 0),
                           p[:10], 0x0F, 0, check, p[10:22], 0, p[22:])
    return out


def _record(short, attr, first, size):
    return struct.pack('<11sBBBHHHHHHHI', short, attr, 0, 0, 0, DATE, DATE,
                       first >> 16, 0, DATE, first & 0xFFFF, size)


def _names(node):
    used = set()
    return [(c,) + _short(c.name, used) for c in node.children]


def _dir_size(node, root):
    n = 1 if root else 2
    for child, short, needs in _names(node):
        n += 1 + (len(_long(child.name, short)) // 32 if needs else 0)
    return n * 32


def build(folder, image, label='CDJ', free_mb=64, progress=lambda done, total: None):
    """Write `folder` into `image` (replaced only once complete)."""
    root = _scan(folder)
    order = []                        # every folder and file, in cluster order
    def visit(node, is_root=False):
        if node.path is None:
            node.size = _dir_size(node, is_root)
        order.append(node)
        for c in node.children:
            visit(c)
    visit(root, True)

    data = sum(n.size for n in order)
    cluster = 4096 if data < 256 << 20 else 32768
    need = sum(max(1 if n.path is None else 0, -(-n.size // cluster)) for n in order)
    # FAT32 needs 65525 clusters or the deck would take it for FAT16.
    clusters = max(need + (free_mb << 20) // cluster, 66000)
    fat_sectors = -(-(clusters + 2) * 4 // SECTOR)
    sectors = RESERVED + 2 * fat_sectors + clusters * (cluster // SECTOR)
    data_at = (START + RESERVED + 2 * fat_sectors) * SECTOR

    fat = bytearray(fat_sectors * SECTOR)
    struct.pack_into('<II', fat, 0, 0x0FFFFFF8, 0x0FFFFFFF)
    following = 2
    for n in order:
        count = max(1 if n.path is None else 0, -(-n.size // cluster))
        if count:
            n.first = following
            chain = list(range(following + 1, following + count)) + [0x0FFFFFFF]
            struct.pack_into('<%dI' % count, fat, following * 4, *chain)
            following += count

    tag = label.upper()[:11].ljust(11).encode('ascii', 'replace')
    boot = bytearray(SECTOR)
    struct.pack_into('<3s8sHBHBHHBHHHII', boot, 0, b'\xeb\x58\x90', b'MSDOS5.0', SECTOR,
                     cluster // SECTOR, RESERVED, 2, 0, 0, 0xF8, 0, 63, 255, START, sectors)
    struct.pack_into('<IHHIHH', boot, 36, fat_sectors, 0, 0, 2, 1, 6)
    struct.pack_into('<BBBI11s8s', boot, 64, 0x80, 0, 0x29, 0x35304344, tag, b'FAT32   ')
    boot[510:] = b'\x55\xaa'
    info = bytearray(SECTOR)
    info[:4], info[484:488], info[508:] = b'RRaA', b'rrAa', b'\0\0\x55\xaa'
    struct.pack_into('<II', info, 488, clusters + 2 - following, following)
    mbr = bytearray(SECTOR)
    struct.pack_into('<B3sB3sII', mbr, 446, 0x80, b'\xfe\xff\xff', 0x0C, b'\xfe\xff\xff', START, sectors)
    mbr[510:] = b'\x55\xaa'

    def directory(node, parent, is_root):
        if is_root:
            out = struct.pack('<11sB20x', tag, 8)
        else:
            up = parent.first if parent is not root else 0
            out = _record(b'.'.ljust(11), 0x10, node.first, 0) + _record(b'..'.ljust(11), 0x10, up, 0)
        for child, short, needs in _names(node):
            if needs:
                out += _long(child.name, short)
            out += _record(short, 0x20 if child.path else 0x10, child.first,
                           child.size if child.path else 0)
        return out

    partial = image + '.partial'
    done = 0
    with open(partial, 'wb') as f:
        f.truncate((START + sectors) * SECTOR)
        f.write(mbr)
        for at, block in ((0, boot), (1, info), (6, boot), (7, info),
                          (RESERVED, fat), (RESERVED + fat_sectors, fat)):
            f.seek((START + at) * SECTOR)
            f.write(block)
        def write(node, parent):
            nonlocal done
            f.seek(data_at + (node.first - 2) * cluster)
            if node.path is None:
                f.write(directory(node, parent, node is root))
            elif node.size:
                with open(node.path, 'rb') as src:
                    left = node.size
                    while left:
                        block = src.read(min(left, 4 << 20))
                        if not block:
                            raise OSError('file became shorter while copying: ' + node.path)
                        f.write(block)
                        left -= len(block)
                done += node.size
                progress(done, data)
            for c in node.children:
                write(c, node)
        write(root, None)
    os.replace(partial, image)
    return (START + sectors) * SECTOR
