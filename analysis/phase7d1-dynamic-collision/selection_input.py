"""Use previously verified original tile/lock controls inside the normal deadline."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
RUN = OUT / 'private' / sys.argv[1]
DEVICE = sys.argv[3] if len(sys.argv)>3 else '127.0.0.1:16384'
assert DEVICE in ('127.0.0.1:16384','127.0.0.1:16416')
ADB = ['adb', '-s', DEVICE]
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'


def adb(*args, **kwargs):
    return subprocess.run([*ADB, *args], check=True, timeout=15,
                          stderr=subprocess.DEVNULL, **kwargs)


def capture(name):
    with (RUN / (name + '.png')).open('wb') as stream:
        adb('exec-out', 'screencap', '-p', stdout=stream)
    adb('pull', RUNTIME, str(RUN / (name + '-runtime.txt')), stdout=subprocess.DEVNULL)


def events():
    return [json.loads(line) for line in (RUN / 'events.jsonl').read_text().splitlines()
            if line.endswith('}')]


if __name__ == '__main__':
    deadline = time.monotonic() + 600
    picked = locked = loading = False
    combat_start = len(events())
    accept_match = len(sys.argv) > 2 and sys.argv[2] in ('match', 'resume')
    if accept_match:
        hall_start = 0 if sys.argv[2] == 'resume' else len((RUN / 'events.jsonl').read_text().splitlines())
        if sys.argv[2] == 'match':
            adb('shell', 'input', 'swipe', '798', '790', '798', '790', '200', stdout=subprocess.DEVNULL)
    while time.monotonic() < deadline:
        if accept_match:
            lines = (RUN / 'events.jsonl').read_text().splitlines()[hall_start:]
            hall_events = [json.loads(line) for line in lines if line.endswith('}')]
            if any(r['event'] == 'match_response' and r.get('response') == 'MatchSuccess' for r in hall_events):
                time.sleep(2)
                capture('match-found')
                adb('shell', 'input', 'swipe', '798', '771', '798', '771', '200', stdout=subprocess.DEVNULL)
                accept_match = False
                print('Original Accept control tapped after MatchSuccess', flush=True)
        try:
            current = events()[combat_start:]
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(.2)
            continue
        names = {r['event'] for r in current}
        if 'selection_period_activated' in names and not picked:
            time.sleep(3)
            capture('catalogue')
            tile_x = '1414' if DEVICE.endswith(':16416') else '1264'
            adb('shell', 'input', 'swipe', tile_x, '74', tile_x, '74', '200', stdout=subprocess.DEVNULL)
            picked = True
            print('Original hero tile tapped', flush=True)
        if 'human_selection_received' in names and not locked:
            time.sleep(1)
            capture('picked')
            adb('shell', 'input', 'swipe', '1380', '838', '1380', '838', '200', stdout=subprocess.DEVNULL)
            locked = True
            print('Original Lock Hero control tapped after1405', flush=True)
        if 'loading_started' in names and not loading:
            time.sleep(2)
            capture('loading')
            loading = True
            print('Original loading UI captured', flush=True)
        if names & {'loading_completion_captured', 'map_init_dependency_captured', 'initial_tick_sync_sent', 'startup_actors_sent', 'map_visual_init_sent', 'pregame_boundary_reached'}:
            time.sleep(2)
            capture('boundary')
            print('Pre-228 boundary and runtime captured', flush=True)
            break
        if 'combat_disconnected' in names or (RUN / 'run.json').exists():
            capture('stopped')
            raise SystemExit('Run ended before the loading completion boundary')
        time.sleep(.2)
    else:
        raise SystemExit('Original-control helper timed out')
