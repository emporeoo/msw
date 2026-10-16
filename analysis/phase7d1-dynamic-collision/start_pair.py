"""Start a fresh bounded two-client proof with independent retained guests."""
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
devices = ('127.0.0.1:16384','127.0.0.1:16416')
for device in devices:
    subprocess.run(['adb','-s',device,'shell','am','force-stop','com.netease.g104na.gb'],
                   check=True,capture_output=True,timeout=15)
with (OUT/'private'/(name+'-console.log')).open('wb') as stream:
    gateway = subprocess.Popen([sys.executable,'-m','server.combat_gateway.paired_server',
        '--bind','192.168.1.42','--devices',*devices,
        '--mapper-assets',str(OUT.parent/'phase7c9-collision-replication/private/maps'),'--out',str(run)],cwd=ROOT,
        stdout=stream,stderr=stream,creationflags=subprocess.CREATE_NO_WINDOW)
deadline = time.monotonic()+20
while not all((run/('client%d'%i)/'combat_capture.json').exists() for i in range(2)):
    if gateway.poll() is not None or time.monotonic()>deadline:
        raise RuntimeError('paired gateway failed to open; inspect private console')
    time.sleep(.1)
watchers,drivers = [],[]
for index,device in enumerate(devices):
    client = run/('client%d'%index)
    with (client/'proof-watcher.log').open('wb') as stream:
        watcher = subprocess.Popen([sys.executable,str(OUT/'release_promotion.py'),
            name+'/client%d'%index,'player',device],cwd=ROOT,stdout=stream,stderr=stream,
            creationflags=subprocess.CREATE_NO_WINDOW)
    watchers.append(watcher.pid)
    (client/'tests-before-live.json').write_bytes((OUT/'tests.json').read_bytes())
    subprocess.run(['adb','-s',device,'shell','monkey','-p','com.netease.g104na.gb',
        '-c','android.intent.category.LAUNCHER','1'],check=True,capture_output=True,timeout=15)
    if '--drive' in sys.argv:
        with (client/'driver.log').open('wb') as stream:
            driver = subprocess.Popen([sys.executable,str(OUT/'drive_attempt.py'),
                name+'/client%d'%index,device],cwd=ROOT,stdout=stream,stderr=stream,
                creationflags=subprocess.CREATE_NO_WINDOW)
        drivers.append(driver.pid)
(run/'processes.json').write_text(json.dumps(dict(gateway=gateway.pid,watchers=watchers,
    drivers=drivers),indent=2)+'\n')
print('Two-client match attempt started')
