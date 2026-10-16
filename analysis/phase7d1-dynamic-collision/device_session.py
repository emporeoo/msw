"""Fresh per-device backups and reversible development overlays for 7D-1."""
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DEVICES = ('127.0.0.1:16384', '127.0.0.1:16416')
spec = importlib.util.spec_from_file_location('previous_device',
    OUT.parent / 'phase7c9-collision-replication/device_session.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
device = previous.device


def select(index):
    device.OUT = OUT / ('client%d' % index)
    device.PRIVATE = device.OUT / 'private'
    device.PRIVATE.mkdir(parents=True, exist_ok=True)
    device.prior.DEVICE = DEVICES[index]
    return device


if __name__ == '__main__':
    mode, index = sys.argv[1], int(sys.argv[2])
    device = select(index)
    if mode == 'backup':
        sys.argv = [sys.argv[0], 'backup']
        device.main()
    elif mode == 'stage':
        assert (device.PRIVATE / 'documents-before.json').exists()
        device.adb('shell', 'am', 'force-stop', device.APP)
        generated = ROOT / 'dev-overrides/generated'
        server_list = (generated / 'server_list').read_bytes().replace(b':22104',
            (':%d' % (22104 + index * 10)).encode())
        (device.PRIVATE / 'staged-server_list').write_bytes(server_list)
        device.adb('shell', 'mkdir', '-p', device.DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in ((device.PRIVATE / 'observer.nxs',
                device.DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                (generated / 'neox.xml', device.RUNTIME + '/neox.xml'),
                (device.PRIVATE / 'staged-server_list', device.DOCS + '/server_list')):
            device.adb('push', local, remote)
        print('Staged retained client', index)
    elif mode == 'capture':
        name = sys.argv[3]
        assert name.replace('-', '').isalnum()
        device.adb('pull', device.RUNTIME + '/log.txt', device.PRIVATE / (name + '-runtime.txt'))
        device.adb('shell', 'screencap', '-p', '/sdcard/phase7d1.png')
        device.adb('pull', '/sdcard/phase7d1.png', device.PRIVATE / (name + '-screen.png'))
    elif mode == 'cleanup':
        device.adb('shell', 'am', 'force-stop', device.APP)
        before = json.loads((device.PRIVATE / 'documents-before.json').read_text())
        after = device.prior.remote_inventory()
        additions = set(after) - set(before)
        allowed = {'server_list', 'combat_not_patch', 'localdata.before_login', 'config', 'lang_config',
                   'localdata.2', 'localdata.3', '4d53574c4f47494e30303031.mq',
                   '4d53574c4f47494e30303032.mq', '99b766a309271b72.dat',
                   '58218a352b4b8c9c.dat', 'dev-phase5a/script/game_hall/__init__.nxs'}
        assert all(name in allowed or name.startswith('phase7d1-') for name in additions), additions
        assert after['project-guest-v1'] == before['project-guest-v1']
        for name in set(before) | additions:
            if before.get(name) == after.get(name):
                continue
            assert not name.endswith('.npk'), 'original archive changed'
            saved = device.PRIVATE / 'after' / name
            saved.parent.mkdir(parents=True, exist_ok=True)
            if name in after:
                device.adb('pull', device.DOCS + '/' + name, saved)
            if name in before:
                device.adb('push', device.PRIVATE / 'Documents' / name, device.DOCS + '/' + name)
            else:
                device.adb('shell', 'rm', device.DOCS + '/' + name)
        device.adb('push', device.PRIVATE / 'neox.xml', device.RUNTIME + '/neox.xml')
        if 'dev-phase5a/script/game_hall/__init__.nxs' in after:
            device.adb('shell', 'rmdir', device.DOCS + '/dev-phase5a/script/game_hall',
                       device.DOCS + '/dev-phase5a/script', device.DOCS + '/dev-phase5a')
        device.adb('shell', 'rm', '-f', '/sdcard/phase7d1.png')
        restored = device.prior.remote_inventory()
        assert restored == before, 'document restoration mismatch'
        device.adb('pull', device.RUNTIME + '/neox.xml', device.PRIVATE / 'neox-restored.xml')
        assert (device.PRIVATE / 'neox-restored.xml').read_bytes() == (device.PRIVATE / 'neox.xml').read_bytes()
        packages = device.prior.package_hashes()
        assert packages.split() == (device.PRIVATE / 'package-hashes-before.txt').read_text().split()
        device.save('cleanup.json', dict(client_stopped=True, original_document_count=len(before),
            all_document_hashes_restored=True, config_restored=True, package_hashes_restored=True,
            guest_retained=True, accepted_7c9_backups_untouched=True))
        print('Restored client', index, 'and', len(before), 'original document hashes')
    else:
        raise ValueError(mode)
