"""Reuse the verified device backup/restore workflow for this evidence cycle."""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase7a_device', OUT.parent / 'phase7a-match-handoff/device_session.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
device = previous.device
device.OUT = OUT
device.PRIVATE = OUT / 'private'
SCREEN = '/sdcard/phase7c9.png'

if __name__ == '__main__':
    if sys.argv[1] == 'restage':
        build = json.loads((device.ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'combat-observe'
        assert (device.PRIVATE / 'documents-before.json').exists()
        now = device.prior.remote_inventory()
        assert 'dev-phase5a/script/game_hall/__init__.nxs' in now and 'server_list' in now
        device.adb('shell', 'am', 'force-stop', device.APP)
        device.adb('push', device.ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs',
                   device.DOCS + '/dev-phase5a/script/game_hall/__init__.nxs')
        print('Updated only the backed-up read-only observer for this evidence cycle')
    elif sys.argv[1] == 'stage':
        build = json.loads((device.ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'combat-observe'
        now = device.prior.remote_inventory()
        assert 'server_list' not in now and not any(n.startswith('dev-phase5a/') for n in now)
        assert hashlib.sha256((device.PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        device.adb('shell', 'mkdir', '-p', device.DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in [('script/game_hall/__init__.nxs', device.DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                              ('neox.xml', device.RUNTIME + '/neox.xml'), ('server_list', device.DOCS + '/server_list')]:
            device.adb('push', device.ROOT / 'dev-overrides/generated' / local, remote)
        print('Read-only combat observer and proven persisted login staged')
    elif sys.argv[1] in ('capture', 'screen'):
        name = sys.argv[2] if len(sys.argv) > 2 else 'screen'
        assert name.replace('-', '').isalnum()
        device.adb('pull', device.RUNTIME + '/log.txt', device.PRIVATE / (name + '-runtime.txt'))
        device.adb('shell', 'screencap', '-p', SCREEN)
        device.adb('pull', SCREEN, device.PRIVATE / (name + '-screen.png'))
    elif sys.argv[1] == 'cleanup':
        device.adb('shell', 'rm', '-f', SCREEN)
        import inspect
        source = inspect.getsource(previous.phase6c.cleanup)
        # Loading created this file after the original backup; preserve it in private/after.
        source = source.replace("allowed = {", "allowed = {'99b766a309271b72.dat', 'phase7c9-oracle.json', 'phase7c9-mask-1-0.bin', 'phase7c9-mask-1-3.bin', 'phase7c9-mask-2-0.bin', 'phase7c9-mask-2-3.bin', 'phase7c9-5v5_marvel.map', 'phase7c9-5v5_marvel_inquanshui.map', 'phase7c9-5v5_marvel_wuzhudang.map', ")
        namespace = dict(previous.phase6c.__dict__)
        exec(compile(source, __file__, 'exec'), namespace)
        namespace['cleanup']()
    else:
        device.main()

