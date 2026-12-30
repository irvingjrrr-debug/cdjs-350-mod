"""The USB sticks for the guided test. Only a stick that is empty, or that this
program filled before, is ever written, and only after the person typed yes."""
import hashlib
import os
import plistlib
import shutil
import subprocess

FIRMWARE = 'C350MAIN.UPD'
MARKER = 'CDJ-350 GUIDED TEST.txt'
IGNORED = ('System Volume Information', 'desktop.ini')


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def info(what):
    done = subprocess.run(['diskutil', 'info', '-plist', what], capture_output=True)
    return plistlib.loads(done.stdout) if done.returncode == 0 else {}


def why_not(d):
    """Why this volume can't be used, or None."""
    if d.get('Internal') is not False or d.get('BusProtocol') != 'USB':
        return 'it is not a USB stick'
    if d.get('FilesystemType') != 'msdos' or 'FAT32' not in (d.get('FilesystemName') or d.get('FilesystemUserVisibleName') or ''):
        return 'it is not FAT32'
    if not d.get('WritableVolume', d.get('Writable')):
        return 'it is read-only'
    disk = d.get('ParentWholeDisk', '')
    last = d.get('DeviceIdentifier', '')[len(disk) + 1:]
    for i in range(1, int(last) if last.isdigit() else 1):
        before = info('%ss%d' % (disk, i))
        if before and before.get('Content') != 'EFI':
            return 'it is not the first partition, and the player installs from the first one'
    return None


def contents(folder):
    return [n for n in os.listdir(folder) if not n.startswith('.') and n not in IGNORED]


def ours(folder, role):
    """Empty, or filled by this program for the same role."""
    names = contents(folder)
    if not names:
        return True
    try:
        with open(os.path.join(folder, MARKER), encoding='utf-8') as f:
            return f.readline().strip() == role
    except OSError:
        return False


def ready(folder, role, expected):
    """True when the stick already holds this firmware, and the test tracks."""
    firmware = os.path.join(folder, FIRMWARE)
    return bool(contents(folder)) and ours(folder, role) and os.path.isdir(os.path.join(folder, 'PIONEER')) \
        and os.path.isfile(firmware) and sha(firmware) == expected


def identity(d):
    return d.get('DeviceIdentifier'), d.get('VolumeUUID'), d.get('TotalSize', d.get('Size'))


def usable(role, volumes='/Volumes'):
    """([(path, info)], [(name, reason)])"""
    good, bad = [], []
    for name in sorted(os.listdir(volumes)):
        path = os.path.join(volumes, name)
        if os.path.islink(path) or not os.path.ismount(path):
            continue
        d = info(path)
        reason = why_not(d)
        if reason == 'it is not a USB stick':
            continue
        if not reason and not ours(path, role):
            reason = 'it holds other files, and I only write to an empty stick'
        (bad.append((name, reason)) if reason else good.append((path, d)))
    return good, bad


def write(folder, role, firmware, expected, music=None):
    """Put the firmware (and once the test tracks) on a stick's folder."""
    if not ours(folder, role):
        raise RuntimeError('the stick holds other files')
    if sha(firmware) != expected:
        raise RuntimeError('the firmware file is not the one that was tested')
    target = os.path.join(folder, FIRMWARE)
    with open(os.path.join(folder, MARKER), 'w', encoding='utf-8') as f:
        f.write(role + '\nMade by the CDJ-350 Tester. It replaces C350MAIN.UPD on this stick.\n')
    if music and not os.path.exists(os.path.join(folder, 'PIONEER')):
        shutil.copytree(music, folder, dirs_exist_ok=True, copy_function=shutil.copyfile)
    shutil.copyfile(firmware, target + '.tmp')
    if sha(target + '.tmp') != expected:
        os.remove(target + '.tmp')
        raise RuntimeError('the copy on the stick is damaged')
    os.replace(target + '.tmp', target)
    os.sync()


def reread_and_eject(d, expected):
    """Unmount and mount again, so that the check reads the stick, not memory."""
    device = d['DeviceIdentifier']
    for what in ('unmount', 'mount'):
        if subprocess.run(['diskutil', what, device], capture_output=True).returncode:
            raise RuntimeError('the stick could not be reopened for the check')
    mount = info(device).get('MountPoint')
    if not mount or sha(os.path.join(mount, FIRMWARE)) != expected:
        raise RuntimeError('the firmware on the stick does not match')
    return subprocess.run(['diskutil', 'eject', device], capture_output=True).returncode == 0
