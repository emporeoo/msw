"""A bounded pause of this attempt's own server to measure catch-up behavior."""
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
name = sys.argv[1]
assert name.replace('-', '').isalnum()
run = OUT / 'private' / name
pid = json.loads((run / 'processes.json').read_text())['gateway']
if len(sys.argv) > 2:
    pid = int(sys.argv[2])
command = subprocess.run(['powershell', '-NoProfile', '-Command',
    '(Get-CimInstance Win32_Process -Filter "ProcessId = %d").CommandLine' % pid],
    check=True, capture_output=True, timeout=15).stdout.decode()
assert 'server.combat_gateway.server' in command and str(run) in command
kernel, native = ctypes.windll.kernel32, ctypes.windll.ntdll
kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel.OpenProcess.restype = wintypes.HANDLE
kernel.CloseHandle.argtypes = [wintypes.HANDLE]
native.NtSuspendProcess.argtypes = native.NtResumeProcess.argtypes = [wintypes.HANDLE]
native.NtSuspendProcess.restype = native.NtResumeProcess.restype = wintypes.LONG
handle = kernel.OpenProcess(0x800, False, pid)
assert handle
gesture = None
if len(sys.argv) > 3 and sys.argv[3] == 'gesture':
    gesture = subprocess.Popen(['adb','-s','127.0.0.1:16384','shell','input','swipe',
        '204','706','350','706','4000'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(.6)
started = datetime.now(timezone.utc).isoformat()
before = time.monotonic()
try:
    assert native.NtSuspendProcess(handle) == 0
    try:
        time.sleep(1.3)
    finally:
        assert native.NtResumeProcess(handle) == 0
        pause_ms = (time.monotonic()-before)*1000
finally:
    kernel.CloseHandle(handle)
    if gesture is not None:
        assert gesture.wait(timeout=10) == 0
record = dict(attempt=name, pause_start_utc=started, actual_pause_ms=pause_ms,
              scope='only this attempt gateway process', resumed=True)
record['pid'] = pid
record['original_joystick_during_pause'] = gesture is not None
path = OUT / 'stall_runtime.json'
prior = json.loads(path.read_text()) if path.exists() else []
if isinstance(prior, dict):
    prior = [prior]
path.write_text(json.dumps(prior+[record], indent=2)+'\n')
print(json.dumps(record))
