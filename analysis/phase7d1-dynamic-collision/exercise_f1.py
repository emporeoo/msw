"""Attempt original joystick movement at startup and record the actual input boundary."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
run = OUT / 'private' / sys.argv[1]
deadline = time.monotonic() + 600
done = set()
while time.monotonic() < deadline:
    for index in (0, 1):
        if index in done:
            continue
        path = run / ('client%d' % index) / 'gameplay.json'
        try:
            value = json.loads(path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            continue
        if value['total_tick'] >= 500:
            device = '127.0.0.1:%d' % (16384 + index * 32)
            with (path.parent / 'intro-gesture.log').open('wb') as stream:
                process = subprocess.Popen(['adb', '-s', device, 'shell', 'input', 'swipe',
                    '204', '706', '350', '706', '4500'], stdout=stream, stderr=stream)
            (path.parent / 'intro-gesture.json').write_text(json.dumps(dict(
                tick_at_launch=value['total_tick'], process=process.pid,
                method='original Android joystick gesture', duration_ms=4500), indent=2))
            done.add(index)
    if len(done) == 2:
        break
    time.sleep(.05)
else:
    raise TimeoutError('pair did not reach gameplay')
