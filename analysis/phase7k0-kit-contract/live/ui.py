"""Record real Android UI input and private screenshots for the research session."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import time
import os

PHASE=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('action',choices=['shot','tap','swipe','back'])
parser.add_argument('label')
parser.add_argument('values',nargs='*',type=int)
args=parser.parse_args()
private=PHASE/'private'/os.environ.get('PHASE7K0_SESSION','session1')/'ui'
private.mkdir(exist_ok=True,parents=True)
adb=['adb','-s','127.0.0.1:16384']
raw=subprocess.run(adb+['exec-out','screencap','-p'],capture_output=True,check=True).stdout
target=private/(args.label+'.png')
assert not target.exists(), 'fresh UI label required'
target.write_bytes(raw)
if args.action!='shot':
    tail=['keyevent','4'] if args.action=='back' else [args.action,*map(str,args.values)]
    subprocess.run(adb+['shell','input',*tail],check=True)
    time.sleep(2)
with (private/'actions.jsonl').open('a') as f:
    f.write(json.dumps(dict(action=args.action,label=args.label,values=args.values,
        timestamp_utc=datetime.now(timezone.utc).isoformat()))+'\n')
print(str(target))
