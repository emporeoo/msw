"""Recover the observed mailbox detour through the original Hall/PvE controls."""
import subprocess
import time

for x, y in ((80, 70), (1428, 621), (1206, 243), (458, 460)):
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'input', 'tap', str(x), str(y)],
                   check=True, capture_output=True, timeout=15)
    time.sleep(2)
