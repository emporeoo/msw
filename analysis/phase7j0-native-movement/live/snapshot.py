"""Privately preserve a screenshot and real runtime log for a named live attempt."""
from pathlib import Path
import re
import subprocess
import sys

PHASE = Path(__file__).resolve().parents[1]
run, label = sys.argv[1:]
assert re.fullmatch('attempt-[0-9]+', run) and re.fullmatch('[a-z0-9-]+', label)
folder = PHASE / 'private/live' / run
assert folder.is_dir()
image = folder / (label + '.png')
assert not image.exists(), 'fresh screenshot label required'
adb = ['adb', '-s', '127.0.0.1:16384']
image.write_bytes(subprocess.run(adb + ['exec-out', 'screencap', '-p'],
    capture_output=True, check=True).stdout)
subprocess.run(adb + ['pull', '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt',
    str(folder / 'runtime-current.txt')], capture_output=True, check=True)
print(str(image))
