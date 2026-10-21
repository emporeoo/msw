"""Apply genuine attack-button inputs and save screens on the server trace clock."""
import argparse
import json
from pathlib import Path
import subprocess
import time

PHASE = Path(__file__).resolve().parents[1]


def state(run):
    try:
        with (run / 'server-wave.jsonl').open('rb') as stream:
            stream.seek(0, 2)
            stream.seek(max(0, stream.tell() - 131072))
            lines = stream.read().splitlines()
        return json.loads(lines[-1])
    except (FileNotFoundError, ValueError, IndexError):
        return None


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run', type=Path)
    cli.add_argument('--until', type=int, default=410000)
    args = cli.parse_args()
    run = args.run.resolve()
    assert run.is_relative_to((PHASE / 'private/live').resolve()) and run.is_dir()
    adb = ['adb', '-s', '127.0.0.1:16384']
    due = (45000, 68000, 80000, 98000, 130000, 168000, 189000, 220000,
           280000, 309000, 312000, 340000, 400000)
    saved, last = set(), 0
    while not (run / 'run.json').exists() and not (run / 'STOP').exists():
        current = state(run)
        tick = current['tick'] if current else 0
        if tick >= args.until or current and current['gameover']:
            break
        if current:
            for threshold in due:
                if tick >= threshold and threshold not in saved:
                    image = run / ('auto-screen-%s.png' % threshold)
                    if not image.exists():
                        image.write_bytes(subprocess.run(adb + ['exec-out', 'screencap', '-p'],
                                          capture_output=True, check=True).stdout)
                    saved.add(threshold)
            if tick >= 45000 and time.monotonic() - last >= .7:
                subprocess.run(adb + ['shell', 'input', 'tap', '1430', '780'], check=True)
                with (run / 'attack-ui-actions.jsonl').open('a') as stream:
                    stream.write(json.dumps(dict(action='tap', x=1430, y=780,
                        tick=tick, wall_time=time.time())) + '\n')
                last = time.monotonic()
        time.sleep(.15)
    print(json.dumps(dict(last_tick=tick, saved_screens=len(saved))))


if __name__ == '__main__':
    main()
