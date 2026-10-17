"""Capture each proof HP state from the original client's screen and runtime log."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
RUN = OUT / 'private' / sys.argv[1]
assert RUN.parent == OUT / 'private'
captured = set()
deadline = time.monotonic() + 600
while time.monotonic() < deadline:
    for path in RUN.glob('damage-state-*.json'):
        if path.name in captured:
            continue
        state = json.loads(path.read_text())
        time.sleep(.5)
        image = subprocess.check_output(['adb', '-s', '127.0.0.1:16384', 'exec-out', 'screencap', '-p'], timeout=20)
        path.with_suffix('.png').write_bytes(image)
        captured.add(path.name)
        print('captured', path.stem, flush=True)
    if (RUN / 'damage-final.json').exists():
        subprocess.run(['adb', '-s', '127.0.0.1:16384', 'pull',
            '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt',
            str(RUN / 'runtime-final.txt')], stdout=subprocess.DEVNULL, check=True)
        break
    if (RUN / 'run.json').exists():
        break
    time.sleep(.2)
