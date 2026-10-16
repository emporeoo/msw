"""Run the already observed original guest/PvE controls without analysis pauses."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
name = sys.argv[1]
RUN = OUT / 'private' / name


def enter(index):
    device = '127.0.0.1:%d' % (16384 + index * 32)
    folder = RUN / ('client%d' % index)

    def adb(*args):
        return subprocess.run(['adb', '-s', device, *map(str, args)],
            check=True, capture_output=True, timeout=15).stdout

    def tap(x, y, pause=2):
        adb('shell', 'input', 'tap', x, y)
        time.sleep(pause)

    def capture(label):
        (folder / ('entry-' + label + '.png')).write_bytes(adb('exec-out', 'screencap', '-p'))

    time.sleep(45)
    tap(1525, 47)
    time.sleep(15)
    capture('sdk')
    adb('shell', 'input', 'keyevent', 'KEYCODE_BACK')
    time.sleep(2)
    capture('guest')
    tap(660, 556, 3)
    tap(795, 556, 3)
    tap(795, 666)
    time.sleep(20)
    capture('hall-overlay')
    tap(1160, 770)
    capture('hall')
    tap(1420, 625)
    tap(1210, 238)
    tap(458, 460, 3)
    tap(1355, 838)
    tap(1355, 838)
    capture('team')
    with (folder / 'selection-input.log').open('wb') as stream:
        subprocess.run([sys.executable, str(OUT / 'selection_input.py'),
            name + '/client%d' % index, 'match', device],
            check=True, stdout=stream, stderr=stream, timeout=600)


if __name__ == '__main__':
    with ThreadPoolExecutor(2) as executor:
        list(executor.map(enter, range(2)))
