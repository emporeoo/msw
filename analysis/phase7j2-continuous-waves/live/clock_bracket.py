"""Bracket the device clock without adjusting it."""
import json
from pathlib import Path
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
assert out.is_relative_to((PHASE / 'private/live').resolve()) and not out.exists()
samples = []
for _ in range(7):
    before = time.time()
    device = float(subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'date', '+%s.%N'],
        capture_output=True, check=True, text=True).stdout.strip())
    after = time.time()
    samples.append(dict(roundtrip_ms=(after - before) * 1000,
        device_minus_host_low_ms=(device - after) * 1000,
        device_minus_host_high_ms=(device - before) * 1000))
    time.sleep(.3)
out.write_text(json.dumps(dict(samples=samples,
    method='Host epoch bracket around actual adb device epoch; no clock adjustment.'), indent=2) + '\n')
print(json.dumps(dict(low_ms=max(r['device_minus_host_low_ms'] for r in samples),
                      high_ms=min(r['device_minus_host_high_ms'] for r in samples))))
