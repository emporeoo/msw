"""Operate the previously observed original login and PvE controls within one attempt."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
RUN = OUT / 'private' / sys.argv[1]
ADB = ['adb', '-s', '127.0.0.1:16384']
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'


def adb(*args, **kwargs):
    return subprocess.run([*ADB, *map(str, args)], check=True, timeout=15,
                          stderr=subprocess.DEVNULL, **kwargs)


def log():
    path = RUN / 'drive-runtime.txt'
    adb('pull', RUNTIME, path, stdout=subprocess.DEVNULL)
    return path.read_text(errors='replace')


def capture(name):
    with (RUN / (name + '.png')).open('wb') as stream:
        adb('exec-out', 'screencap', '-p', stdout=stream)


def tap(x, y):
    adb('shell', 'input', 'tap', x, y, stdout=subprocess.DEVNULL)
    time.sleep(2)


def wait_for(predicate, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if predicate(): return
        if (RUN / 'run.json').exists(): raise RuntimeError('gateway stopped during original UI flow')
        time.sleep(2)
    capture('drive-timeout')
    raise RuntimeError('original UI flow timed out')


if __name__ == '__main__':
    time.sleep(15)
    tap(1525, 47)
    wait_for(lambda: 'PHASE5A_SELECTION_HOOK_INSTALLED' in log(), 120)
    tap(1525, 47)
    capture('drive-login')
    tap(795, 666)
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK', stdout=subprocess.DEVNULL)
    time.sleep(2)
    tap(662, 556)
    capture('drive-sdk-notice')
    tap(796, 555)
    wait_for(lambda: 'PHASE5A_SDK_UNBLOCK' in log(), 30)
    tap(795, 666)
    print('Original guest login controls completed', flush=True)
    wait_for(lambda: (RUN / 'lobby-boundary.json').exists(), 90)
    wait_for(lambda: '"current_ui": "HallUI"' in log(), 60)
    capture('drive-hall')
    tap(1162, 769)
    tap(1428, 621)
    tap(1206, 243)
    tap(458, 460)
    capture('drive-team-guide')
    tap(1355, 838)
    tap(1355, 838)
    capture('drive-team')
    print('Original PvE Easy team controls completed', flush=True)
    subprocess.run([sys.executable, str(OUT / 'selection_input.py'), sys.argv[1], 'match'], check=True)
