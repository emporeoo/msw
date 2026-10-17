"""Launch the bounded proof gateway and existing account-proof watcher hidden."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    name = sys.argv[1]
    assert name.replace('-', '').isalnum()
    run = OUT / 'private' / name
    assert not run.exists()
    assert json.loads((OUT / 'tests.json').read_text())['passed']
    with (OUT / 'private' / (name + '-console.log')).open('wb') as stream:
        gateway = subprocess.Popen([sys.executable, str(OUT / 'run_live.py'),
            '--prove-lifecycle', '--out', str(run)], cwd=ROOT, stdout=stream, stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW)
    deadline = time.monotonic() + 15
    while not (run / 'combat_capture.json').exists():
        if gateway.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError('gateway failed; inspect private console')
        time.sleep(.2)
    with (run / 'proof-watcher.log').open('wb') as stream:
        watcher = subprocess.Popen([sys.executable, str(OUT / 'release_promotion.py'), name, 'player'],
            cwd=ROOT, stdout=stream, stderr=stream, creationflags=subprocess.CREATE_NO_WINDOW)
    (run / 'processes.json').write_text(json.dumps(dict(gateway=gateway.pid, watcher=watcher.pid), indent=2) + '\n')
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'monkey', '-p',
        'com.netease.g104na.gb', '-c', 'android.intent.category.LAUNCHER', '1'],
        check=True, capture_output=True, timeout=15)
    print('Started bounded lifecycle mechanism proof', name)
