"""Launch a fresh dev-controlled collision attempt with current suite evidence."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
name, count = sys.argv[1], int(sys.argv[2])
assert name.replace('-', '').isalnum() and count in (1, 2)
run = OUT / 'private' / name
assert not run.exists() and json.loads((OUT / 'tests.json').read_text())['passed']
for index in range(count):
    device = '127.0.0.1:%d' % (16384 + index * 32)
    subprocess.run(['adb', '-s', device, 'shell', 'am', 'force-stop', 'com.netease.g104na.gb'],
                   check=True, capture_output=True, timeout=15)
    docs = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents/'
    subprocess.run(['adb', '-s', device, 'shell', 'rm', '-f', docs + 'phase7d1-control.json',
                   docs + 'phase7d1-control-ack.json'], check=True, capture_output=True, timeout=15)
with (OUT / 'private' / (name + '-console.log')).open('wb') as stream:
    gateway = subprocess.Popen([sys.executable, str(OUT / 'run_dynamic.py'), '--clients', str(count),
        '--out', str(run)], cwd=ROOT, stdout=stream, stderr=stream, creationflags=subprocess.CREATE_NO_WINDOW)
deadline = time.monotonic() + 20
while not all((run / ('client%d' % index) / 'combat_capture.json').exists() for index in range(count)):
    if gateway.poll() is not None or time.monotonic() > deadline:
        raise RuntimeError('dynamic gateway failed; inspect private console')
    time.sleep(.1)
watchers = []
for index in range(count):
    device = '127.0.0.1:%d' % (16384 + index * 32)
    client = run / ('client%d' % index)
    with (client / 'proof-watcher.log').open('wb') as stream:
        watcher = subprocess.Popen([sys.executable, str(OUT / 'release_promotion.py'),
            name + '/client%d' % index, 'player', device], cwd=ROOT, stdout=stream, stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW)
    watchers.append(watcher.pid)
    (client / 'tests-before-live.json').write_bytes((OUT / 'tests.json').read_bytes())
    subprocess.run(['adb', '-s', device, 'shell', 'am', 'start', '-S', '-W', '-n',
                   'com.netease.g104na.gb/.Launcher'], check=True, capture_output=True, timeout=15)
(run / 'processes.json').write_text(json.dumps(dict(gateway=gateway.pid, watchers=watchers), indent=2) + '\n')
print('Started', name, 'with', count, 'retained real clients')
