"""Validate the independent backend guest through the existing one-client path."""
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
name = sys.argv[1]
assert name.replace('-','').isalnum()
run = OUT/'private'/name
assert not run.exists()
assert json.loads((OUT/'tests.json').read_text())['passed']
subprocess.run(['adb','-s','127.0.0.1:16416','shell','am','force-stop','com.netease.g104na.gb'],
    check=True,capture_output=True,timeout=15)
with (OUT/'private'/(name+'-console.log')).open('wb') as stream:
    gateway = subprocess.Popen([sys.executable,'-m','server.combat_gateway.server',
        '--bind','192.168.1.42','--port','22114','--combat-port','22115',
        '--project-guest-device','127.0.0.1:16416','--stage','move',
        '--mapper-assets',str(OUT/'private/maps'),'--out',str(run)],cwd=ROOT,
        stdout=stream,stderr=stream,creationflags=subprocess.CREATE_NO_WINDOW)
deadline = time.monotonic()+15
while not (run/'combat_capture.json').exists():
    if gateway.poll() is not None or time.monotonic()>deadline:
        raise RuntimeError('second-client gateway failed to open; inspect private console')
    time.sleep(.1)
with (run/'proof-watcher.log').open('wb') as stream:
    watcher = subprocess.Popen([sys.executable,str(OUT/'release_promotion.py'),name,'player',
        '127.0.0.1:16416'],cwd=ROOT,stdout=stream,stderr=stream,
        creationflags=subprocess.CREATE_NO_WINDOW)
(run/'processes.json').write_text(json.dumps(dict(gateway=gateway.pid,watcher=watcher.pid),indent=2)+'\n')
(run/'tests-before-live.json').write_bytes((OUT/'tests.json').read_bytes())
subprocess.run(['adb','-s','127.0.0.1:16416','shell','monkey','-p','com.netease.g104na.gb',
    '-c','android.intent.category.LAUNCHER','1'],check=True,capture_output=True,timeout=15)
print('Independent second-client readiness run started')
