"""Time original joystick input and a bounded worker pause within gameplay."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
name = sys.argv[1]
run = OUT / 'private' / name
deadline = time.monotonic() + 600
steered = False
while time.monotonic() < deadline:
    if (run / 'run.json').exists():
        raise RuntimeError('attempt ended before startup exercise')
    try:
        state = json.loads((run / 'gameplay.json').read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        time.sleep(.1)
        continue
    elapsed = state['total_tick']
    if not steered and elapsed >= 1000:
        subprocess.run(['adb','-s','127.0.0.1:16384','shell','input','swipe',
            '204','706','350','706','900'], check=True, capture_output=True, timeout=10)
        steered = True
        print('Original startup joystick gesture completed', flush=True)
    if elapsed >= 10000:
        launcher = json.loads((run / 'processes.json').read_text())['gateway']
        candidates = json.loads(subprocess.run(['powershell','-NoProfile','-Command',
            "Get-CimInstance Win32_Process -Filter 'ParentProcessId = %d' | "
            "Where-Object { $_.Name -eq 'python.exe' } | Select-Object ProcessId,CommandLine | ConvertTo-Json" % launcher],
            check=True, capture_output=True, timeout=15).stdout)
        if isinstance(candidates,dict):
            candidates = [candidates]
        workers = [p for p in candidates if str(run) in p['CommandLine']]
        assert len(workers) == 1
        sys.argv = ['stall_gateway.py',name,str(workers[0]['ProcessId'])]
        runpy.run_path(str(OUT/'stall_gateway.py'),run_name='__main__')
        break
    time.sleep(.1)
else:
    raise TimeoutError('gameplay exercise did not reach the active clock')
