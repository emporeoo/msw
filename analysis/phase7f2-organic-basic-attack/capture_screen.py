"""Capture the retained client's screen privately, without changing client state."""
from pathlib import Path
import re
import subprocess
import sys

OUT = Path(__file__).resolve().parent
attempt, label = sys.argv[1:]
assert re.fullmatch(r'attempt[1-9][0-9]*', attempt) and re.fullmatch(r'[a-z0-9-]+', label)
target = OUT / 'private' / attempt / (label + '.png')
target.write_bytes(subprocess.check_output(['adb', '-s', '127.0.0.1:16384',
                                          'exec-out', 'screencap', '-p'], timeout=20))
print(target.name)
