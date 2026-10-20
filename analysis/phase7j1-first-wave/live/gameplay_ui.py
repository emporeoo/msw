"""Observe screen pixels and send genuine Android UI input on the server trace clock."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image

LIVE = Path(__file__).resolve().parent
run = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
assert run.is_relative_to(LIVE.parent / 'private/live') and mode in ('observe', 'fight', 'walk')
adb = ['adb', '-s', '127.0.0.1:16384']
actions = []
video = None
last_attack = 0
walked = False
saved = set()

def action(kind, *values, tick=None):
    subprocess.run(adb + ['shell', 'input', kind, *map(str, values)], check=True)
    actions.append(dict(kind=kind, values=values, server_tick=tick, wall_time=time.time()))
    (run / 'gameplay-ui-actions.json').write_text(json.dumps(actions, indent=2))

def state():
    try:
        with (run / 'server-wave.jsonl').open('rb') as stream:
            stream.seek(0, 2)
            stream.seek(max(0, stream.tell() - 65536))
            lines = stream.read().splitlines()
        return json.loads(lines[-1])
    except (FileNotFoundError, ValueError, IndexError):
        return None

deadline = time.monotonic() + 1200
while time.monotonic() < deadline:
    if (run / 'run.json').exists():
        break
    current = state()
    tick = current['tick'] if current else 0
    if current and video is None:
        video_log = (run / 'video-helper.txt').open('x')
        video = subprocess.Popen([sys.executable, str(LIVE / 'record_wave.py'), str(run), '180'],
            stdout=video_log, stderr=video_log, creationflags=subprocess.CREATE_NO_WINDOW)
    raw = subprocess.run(adb + ['exec-out', 'screencap', '-p'], capture_output=True, check=True).stdout
    screen = Image.open(BytesIO(raw)).convert('RGB')
    white = all(min(screen.getpixel(point)) > 210 for point in ((200, 200), (1400, 200), (900, 650)))
    if white:
        (run / ('policy-seen-%d.png' % len(actions))).write_bytes(raw)
        action('tap', 1155, 766, tick=tick)
    if current:
        for due in (13000, 17000, 35000, 42000, 48000, 60000, 90000):
            if tick >= due and due not in saved:
                (run / ('wave-screen-%d.png' % due)).write_bytes(raw)
                saved.add(due)
        if mode == 'walk' and tick >= 22000 and not walked:
            action('swipe', 220, 720, 320, 620, 12000, tick=tick)
            walked = True
        if mode == 'fight' and 45000 <= tick <= 85000 and time.monotonic() - last_attack >= .5:
            action('tap', 1430, 780, tick=tick)
            last_attack = time.monotonic()
        if tick >= 100000:
            break
    time.sleep(.3)
if video is not None:
    assert video.wait(timeout=210) == 0, 'screen recording failed'
    video_log.close()
print('Original screen observations and UI inputs completed:', mode, len(actions))
