"""Record actual UI actions and screenshots privately."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

PRIVATE = Path(__file__).resolve().parents[1] / 'private/client0'
mode, *args = sys.argv[1:]
command = ['adb', '-s', '127.0.0.1:16384']
if mode == 'screen':
    path = PRIVATE / (args[0] + '.png')
    path.write_bytes(subprocess.check_output(command + ['exec-out', 'screencap', '-p']))
    print(path)
else:
    if mode not in ('tap', 'swipe', 'keyevent') or not all(a.isdigit() for a in args):
        raise ValueError('invalid UI action')
    subprocess.run(command + ['shell', 'input', mode, *args], check=True)
    with (PRIVATE / 'ui-actions.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(), action=mode, args=args)) + '\n')
