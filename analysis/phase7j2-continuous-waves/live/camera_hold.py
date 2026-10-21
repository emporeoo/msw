"""Hold the original minimap control and capture the displayed camera during real input."""
import json
from pathlib import Path
import subprocess
import sys
import time
run=Path(sys.argv[1]).resolve()
phase=Path(__file__).resolve().parents[1]
assert run.is_relative_to((phase/'private/live').resolve())
label=sys.argv[2]; x,y=map(int,sys.argv[3:5])
assert label.replace('-','').isalnum() and 0<=x<300 and 0<=y<300
image=run/('camera-'+label+'.png')
assert not image.exists()
adb=['adb','-s','127.0.0.1:16384']
p=subprocess.Popen(adb+['shell','input','swipe',str(x),str(y),str(x),str(y),'5000'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
try:
 time.sleep(2)
 image.write_bytes(subprocess.run(adb+['exec-out','screencap','-p'],capture_output=True,check=True).stdout)
finally:
 p.wait(10)
with (run/'camera-actions.jsonl').open('a') as f:
 f.write(json.dumps(dict(label=label,x=x,y=y,wall_time=time.time(),genuine_minimap_hold=True))+'\n')
print(image)
