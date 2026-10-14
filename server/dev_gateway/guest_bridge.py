"""Trusted ADB association for one bounded development client, outside game RPCs."""
import json
import re
import subprocess

from server.persistence.db import PersistenceError
from server.persistence.guests import credential_hash, new_credential

RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb'
CREDENTIAL_PATH = RUNTIME + '/Documents/project-guest-v1'
MARKER = 'PHASE6B_GUEST_ASSOC '


class GuestBridge:
    def __init__(self, device):
        if re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', device) is None:
            raise PersistenceError('Invalid ADB device selector')
        self.device = device
        self.adb('get-state')
        package = self.adb('shell', 'pm', 'path', 'com.netease.g104na.gb')
        if not package.stdout.startswith(b'package:'):
            raise PersistenceError('MSW not installed on selected ADB device')
        result = self.adb('shell', 'test', '-f', CREDENTIAL_PATH, check=False)
        if result.returncode == 1:
            credential = new_credential()
            # noclobber prevents concurrent startup from replacing an existing guest.
            self.adb('shell', 'set -C; cat > ' + CREDENTIAL_PATH, input=credential.encode(), check=False)
        elif result.returncode != 0:
            raise PersistenceError('Cannot inspect client project guest file')
        raw = self.adb('shell', 'cat', CREDENTIAL_PATH).stdout
        try:
            self.credential = raw.decode('ascii')
        except UnicodeError:
            raise PersistenceError('Malformed client project guest file') from None
        self.digest = credential_hash(self.credential)

    def adb(self, *args, input=None, check=True):
        try:
            result = subprocess.run(['adb', '-s', self.device, *args], input=input,
                                    capture_output=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            raise PersistenceError('Selected ADB device unavailable') from None
        if check and result.returncode:
            raise PersistenceError('ADB project guest operation failed')
        return result

    def verify(self, deviceid):
        log = self.adb('shell', 'cat', RUNTIME + '/log.txt').stdout.decode(errors='replace')
        for line in reversed(log.splitlines()):
            if MARKER not in line:
                continue
            try:
                record = json.loads(line.split(MARKER, 1)[1])
            except ValueError:
                continue
            if (record.get('deviceid') == deviceid.decode('ascii')
                    and record.get('guest_hash') == self.digest.hex()):
                return
        raise PersistenceError('Current transport has no matching project guest association on selected device')
