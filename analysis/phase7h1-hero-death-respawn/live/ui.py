"""Record ordinary ADB gestures and immutable screenshots/log snapshots (7H-1 copy of 7G-2B ui.py)."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

OUT = Path(__file__).resolve().parents[1] / 'private/ui'
DEVICE = '127.0.0.1:16384'
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'
mode, label, *args = sys.argv[1:]
assert re.fullmatch('[a-z0-9-]+', label)
OUT.mkdir(parents=True, exist_ok=True)
stamp = datetime.now(timezone.utc).isoformat()
if mode == 'screen':
    target = OUT / (label + '.png')
    with target.open('xb') as stream:
        subprocess.run(['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p'], stdout=stream,
                       stderr=subprocess.PIPE, check=True, timeout=20)
    subprocess.run(['adb', '-s', DEVICE, 'pull', RUNTIME, str(OUT / (label + '-runtime.txt'))],
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True, timeout=30)
else:
    assert mode in ('tap', 'swipe', 'keyevent') and all(a.isdigit() for a in args)
    subprocess.run(['adb', '-s', DEVICE, 'shell', 'input', mode, *args], check=True, timeout=60,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
with (OUT / 'ui-actions.jsonl').open('a') as stream:
    stream.write(json.dumps(dict(timestamp_utc=stamp, action=mode, label=label, args=args)) + '\n')
print(label)
