"""Record genuine Android UI inputs and their resulting original-client screenshot."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import time

PHASE = Path(__file__).resolve().parents[1]
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument('run', type=Path)
cli.add_argument('label')
cli.add_argument('action', choices=('tap', 'swipe', 'key', 'screen'))
cli.add_argument('values', type=int, nargs='*')
cli.add_argument('--wait', type=float, default=1)
args = cli.parse_args()
run = args.run.resolve()
assert run.is_relative_to(PHASE / 'private/live') and run.is_dir()
assert re.fullmatch('[a-z0-9-]+', args.label) and 0 <= args.wait <= 5
image = run / ('screen-' + args.label + '.png')
assert not image.exists()
adb = ['adb', '-s', '127.0.0.1:16384']
expected = dict(tap=2, swipe=5, key=1, screen=0)
assert len(args.values) == expected[args.action]
record = dict(label=args.label, action=args.action, values=args.values, wall_time=time.time())
if args.action != 'screen':
    kind = 'keyevent' if args.action == 'key' else args.action
    subprocess.run(adb + ['shell', 'input', kind, *map(str, args.values)], check=True)
time.sleep(args.wait)
image.write_bytes(subprocess.run(adb + ['exec-out', 'screencap', '-p'],
                                capture_output=True, check=True).stdout)
with (run / 'manual-ui-actions.jsonl').open('a') as stream:
    stream.write(json.dumps(record) + '\n')
print(image)
