"""Replay the already observed guest/PvE Easy button sequence using real Android input."""
import json
from pathlib import Path
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parents[1]
run = Path(sys.argv[1]).resolve()
assert len(sys.argv) == 2 or sys.argv[2:] == ['guest-confirm']
assert run.is_relative_to(PHASE / 'private/live') and run.is_dir()
adb = ['adb', '-s', '127.0.0.1:16384']
actions = []


def tap(name, x, y, delay=2):
    (run / ('entry-' + name + '.png')).write_bytes(subprocess.run(
        adb + ['exec-out', 'screencap', '-p'], capture_output=True, check=True).stdout)
    subprocess.run(adb + ['shell', 'input', 'tap', str(x), str(y)], check=True)
    actions.append(dict(action=name, x=x, y=y, wall_time=time.time()))
    (run / 'entry-ui-actions.json').write_text(json.dumps(actions, indent=2))
    time.sleep(delay)


if len(sys.argv) == 2:
    subprocess.run(adb + ['shell', 'input', 'keyevent', '4'], check=True)
    time.sleep(2)
tap('guest', 655, 551)
tap('service-notice', 793, 552)
tap('enter', 800, 665)
tap('terms', 960, 594)
deadline = time.monotonic() + 40
while not (run / 'guest-online.json').exists():
    assert not (run / 'run.json').exists(), 'gateway stopped'
    assert time.monotonic() < deadline, 'no real retained guest proof'
    time.sleep(.2)
time.sleep(3)
