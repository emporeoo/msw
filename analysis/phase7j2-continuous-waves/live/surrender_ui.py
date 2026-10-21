"""Wait for source unlock then press the observed original surrender button."""
import json
from pathlib import Path
import subprocess
import sys
import time
run=Path(sys.argv[1]).resolve();generation=int(sys.argv[2]);phase=Path(__file__).resolve().parents[1]
assert run.is_relative_to((phase/'private/live').resolve())
deadline=time.monotonic()+600
while time.monotonic()<deadline:
 with (run/'server-wave.jsonl').open('rb') as f:
  f.seek(0,2);f.seek(max(0,f.tell()-131072));lines=f.read().splitlines()
 row=json.loads(lines[-1])
 assert not (run/'STOP').exists()
 if row['generation']==generation and row['gameover']:
  raise SystemExit('Match ended before surrender input')
 if row['generation']==generation and row['tick']>=429000:
  subprocess.run([sys.executable,str(phase/'live/ui_action.py'),str(run),'surrender-settings-'+str(generation),'tap','1550','25'],check=True)
  subprocess.run([sys.executable,str(phase/'live/ui_action.py'),str(run),'surrender-unlocked-'+str(generation),'tap','1415','782'],check=True)
  if sys.argv[3:] == ['--confirm']:
   subprocess.run([sys.executable,str(phase/'live/ui_action.py'),str(run),'surrender-confirmed-'+str(generation),'tap','670','574'],check=True)
  print('Original surrender button pressed at server tick',row['tick'],flush=True)
  break
 time.sleep(.3)
else: raise SystemExit('Source unlock not reached')
