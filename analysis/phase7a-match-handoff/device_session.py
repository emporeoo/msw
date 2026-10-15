"""Reuse the proven reversible device workflow with a fresh Phase 7A backup."""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase6c_device', OUT.parent / 'phase6c-practice/device_session.py')
phase6c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phase6c)
device = phase6c.device
device.OUT = OUT
device.PRIVATE = OUT / 'private'
SCREEN = '/sdcard/phase7a.png'


if __name__ == '__main__':
    if sys.argv[1] == 'stage':
        build = json.loads((device.ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'match-observe'
        now = device.prior.remote_inventory()
        assert 'server_list' not in now and not any(n.startswith('dev-phase5a/') for n in now)
        assert hashlib.sha256((device.PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        device.adb('shell', 'mkdir', '-p', device.DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in [('script/game_hall/__init__.nxs', device.DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                              ('neox.xml', device.RUNTIME + '/neox.xml'), ('server_list', device.DOCS + '/server_list')]:
            device.adb('push', device.ROOT / 'dev-overrides/generated' / local, remote)
        print('Read-only match observer and proven persisted login staged')
    elif sys.argv[1] == 'capture':
        name = sys.argv[2]
        assert name.replace('-', '').isalnum()
        device.adb('pull', device.RUNTIME + '/log.txt', device.PRIVATE / (name + '-runtime.txt'))
        device.adb('shell', 'screencap', '-p', SCREEN)
        device.adb('pull', SCREEN, device.PRIVATE / (name + '-screen.png'))
    elif sys.argv[1] == 'screen':
        device.adb('shell', 'screencap', '-p', SCREEN)
        device.adb('pull', SCREEN, device.PRIVATE / 'screen.png')
    elif sys.argv[1] == 'cleanup':
        device.adb('shell', 'rm', '-f', SCREEN)
        phase6c.cleanup()
    else:
        device.main()
