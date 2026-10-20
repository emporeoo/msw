"""Record the original screen and trigger exactly one server-side path command."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parents[1]
run = Path(sys.argv[1]).resolve()
assert run.is_relative_to(PHASE / 'private/live') and re.fullmatch('attempt-[0-9]+', run.name)
assert not (run / 'MOVE').exists() and not (run / 'command.json').exists()
assert (run / 'server-movement.jsonl').exists()
adb = ['adb', '-s', '127.0.0.1:16384']
remote = '/sdcard/phase7j0-completion-' + run.name + '.mp4'
assert subprocess.run(adb + ['shell', 'test', '-e', remote]).returncode == 1, 'video path exists'
local = run / 'visible-movement.mp4'
assert not local.exists()
record = dict(remote_file_created_by_this_run=True, capture_start_wall=time.time(),
              client_movement_input=False, server_path_command_count=1)
with (run / 'screenrecord-stderr.txt').open('x') as errors:
    video = subprocess.Popen(adb + ['shell', 'screenrecord', '--time-limit', '20',
        '--bit-rate', '6000000', remote], stdout=subprocess.DEVNULL, stderr=errors,
        creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(2)
    assert video.poll() is None, 'screenrecord failed before command'
    assert subprocess.run(adb + ['shell', 'test', '-f', remote]).returncode == 0
    record['command_trigger_wall'] = time.time()
    (run / 'MOVE').write_text('one authorized server-owned scripted path\n')
    assert video.wait(timeout=35) == 0, 'screenrecord failed'
subprocess.run(adb + ['pull', remote, str(local)], check=True, capture_output=True)
remote_hash = subprocess.run(adb + ['shell', 'sha256sum', remote],
    check=True, capture_output=True).stdout.decode().split()[0]
record['video_sha256'] = hashlib.sha256(local.read_bytes()).hexdigest()
assert record['video_sha256'] == remote_hash
subprocess.run(adb + ['shell', 'rm', remote], check=True)
assert subprocess.run(adb + ['shell', 'test', '-e', remote]).returncode == 1
record['own_remote_video_removed_after_verified_pull'] = True
(run / 'video-capture.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record))
