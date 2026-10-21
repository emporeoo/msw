"""Wait for the original login panel, then replay the accepted real-UI entry sequence."""
from pathlib import Path
import subprocess
import sys
import time

live=Path(__file__).resolve().parent
run=Path(sys.argv[1]).resolve()
assert run.is_relative_to(live.parent/'private/live')
deadline=time.monotonic()+240
while time.monotonic()<deadline:
    raw=subprocess.run(['adb','-s','127.0.0.1:16384','shell','cat',
        '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'],capture_output=True,check=True).stdout
    if b'[Login PanelBackground] PlayCCvideo Ready callback.' in raw:
        time.sleep(3)
        script='enter_hall.py' if '--hall-only' in sys.argv else 'enter_ui.py'
        raise SystemExit(subprocess.run([sys.executable,str(live/script),str(run)]).returncode)
    time.sleep(2)
raise SystemExit('original login panel not ready')
