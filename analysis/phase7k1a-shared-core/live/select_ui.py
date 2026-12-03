"""Press original hero-selection controls within the unchanged online selection timer."""
import json
import re
from pathlib import Path
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parents[1]
run = Path(sys.argv[1]).resolve()
prefix = sys.argv[2] if len(sys.argv) == 3 else ''
assert not prefix or re.fullmatch('[a-z0-9-]+', prefix)
assert run.is_relative_to(PHASE / 'private/live')
adb = ['adb', '-s', '127.0.0.1:16384']
actions = []


def snapshot():
    # Reading the append-only log avoids Windows rename locks on the gateway's snapshots.
    try:
        lines = (run / 'events.jsonl').read_text().splitlines()
    except FileNotFoundError:
        return {}
    for line in reversed(lines):
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if 'select_period' in row:
            return row
    return {}


def tap(name, x, y):
    image = run / ('ui-' + prefix + name + '.png')
    image.write_bytes(subprocess.run(adb + ['exec-out', 'screencap', '-p'],
        capture_output=True, check=True).stdout)
    subprocess.run(adb + ['shell', 'input', 'tap', str(x), str(y)], check=True)
    actions.append(dict(action=name, x=x, y=y, wall_time=time.time()))
    (run / (prefix + 'selection-ui-actions.json')).write_text(json.dumps(actions, indent=2))


deadline = time.monotonic() + 14400
while time.monotonic() < deadline:
    if (run / 'run.json').exists():
        raise SystemExit('gateway stopped before selection')
    if snapshot().get('select_period') == 3:
        break
    time.sleep(.2)
else:
    raise SystemExit('selection not reached')
time.sleep(1)
# 7K-1A: a blank notice dialog can cover selection on entry; its Confirm is at (800, 580),
# an empty platform area when no dialog is shown.
tap('dismiss-notice', 800, 580)
time.sleep(1)
for attempt in range(6):
    if snapshot().get('first_request') is not None:
        break
    tap('captain-%d' % attempt, 1265, 75)
    time.sleep(.7)
assert snapshot().get('first_request') is not None, 'original selection RPC not observed'
tap('summoner-menu',914,825)
time.sleep(1)
image=run/'summoner-menu.png'
image.write_bytes(subprocess.run(adb+['exec-out','screencap','-p'],capture_output=True,check=True).stdout)
tap('swap-summoners',510,724)
time.sleep(1)
tap('use-summoners',1290,724)
time.sleep(1)
tap('close-summoners',1499,123)
time.sleep(1)
for attempt in range(6):
    if snapshot().get('confirmation') is not None:
        break
    tap('lock-%d' % attempt, 1395, 839)
    time.sleep(.7)
assert snapshot().get('confirmation') is not None, 'original lock RPC not observed'
print('Original UI selection and lock completed')
