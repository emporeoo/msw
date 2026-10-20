"""Bracket device-minus-host wall offset with adb epoch reads; no clock is adjusted."""
import json
from pathlib import Path
import subprocess
import sys
import time

out = Path(sys.argv[1])
assert not out.exists()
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
print(max(s['device_minus_host_low_ms'] for s in samples), min(s['device_minus_host_high_ms'] for s in samples))
