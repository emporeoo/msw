"""Use original minimap controls at the scheduled source special-wave spawns."""
import json
from pathlib import Path
import subprocess
import sys
import time
run=Path(sys.argv[1]).resolve();phase=Path(__file__).resolve().parents[1]
assert run.is_relative_to((phase/'private/live').resolve())
for tick,label in ((279000,'top-super-spawn'),(310000,'top-siege-spawn')):
 deadline=time.monotonic()+600
 while time.monotonic()<deadline:
  with (run/'server-wave.jsonl').open('rb') as f:
   f.seek(0,2);f.seek(max(0,f.tell()-131072));lines=f.read().splitlines()
  row=json.loads(lines[-1])
  assert row['generation']==1 and not row['gameover']
  if row['tick']>=tick:
   subprocess.run([sys.executable,str(phase/'live/camera_hold.py'),str(run),label,'55','225'],check=True)
   break
  time.sleep(.3)
 else: raise SystemExit('Special spawn camera deadline expired')
