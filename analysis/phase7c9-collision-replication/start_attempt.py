"""Start a bounded gateway and proof watcher with private console output."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]

if __name__ == '__main__':
    stage, name = sys.argv[1:]
    assert stage in ('entry', 'sync', 'move')
    assert name.replace('-', '').isalnum()
    run = OUT / 'private' / name
    assert not run.exists()
    assert json.loads((OUT / 'tests.json').read_text())['passed']
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'am', 'force-stop',
                    'com.netease.g104na.gb'], check=True, capture_output=True, timeout=15)
    processes = {}
    with (OUT / 'private' / (name + '-console.log')).open('wb') as stream:
        gateway = subprocess.Popen([sys.executable, '-m', 'server.combat_gateway.server',
            '--bind', '192.168.1.42', '--project-guest-device', '127.0.0.1:16384',
            '--stage', stage, '--mapper-assets', str(OUT / 'private/maps'),
            '--out', str(run)], cwd=ROOT, stdout=stream, stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW)
        processes['gateway'] = gateway.pid
    deadline = time.monotonic() + 15
    while not (run / 'combat_capture.json').exists():
        if gateway.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError('gateway failed to open; inspect private console')
        time.sleep(.2)
    with (run / 'proof-watcher.log').open('wb') as stream:
        watcher = subprocess.Popen([sys.executable, str(OUT / 'release_promotion.py'), name, 'player'],
            cwd=ROOT, stdout=stream, stderr=stream, creationflags=subprocess.CREATE_NO_WINDOW)
        processes['watcher'] = watcher.pid
    (run / 'processes.json').write_text(json.dumps(processes, indent=2) + '\n')
    (run / 'tests-before-live.json').write_bytes((OUT / 'tests.json').read_bytes())
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'monkey', '-p',
                    'com.netease.g104na.gb', '-c', 'android.intent.category.LAUNCHER', '1'],
                   check=True, capture_output=True, timeout=15)
    print('Started', name, 'stage', stage)
