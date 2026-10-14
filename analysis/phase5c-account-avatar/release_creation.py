"""Release the single creation only after observed original CONNECTED callback."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
run = OUT / 'private' / sys.argv[1]
target = OUT / 'private/live-runtime.txt'
deadline = time.monotonic() + 50
while time.monotonic() < deadline:
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'pull',
        '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt', str(target)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    log = target.read_text(errors='replace')
    expected = ["PHASE5C_BUILD class='AccountAvatar' class_index=1222445948 recv_salt='0' registry=[] init_code=8f000006",
                'PHASE5C_STATE after_connect_reply status=5 con_type=1 compressor=True encrypted=False received_seq=0 registry=[] account_present=False player_present=False login_step=3 stage=0',
                "PHASE5C_CONNECTED class_index=1222445948 class_name='AccountAvatar' registry_empty=True received_seq=0"]
    if all(value in log for value in expected):
        assert (run / 'live_response.json').exists()
        assert not (run / 'run.json').exists(), 'gateway already stopped'
        proof = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                 'class_index': 1222445948, 'class_name': 'AccountAvatar',
                 'received_seq': 0, 'registry_empty': True, 'traffic_origin': 'live-client',
                 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
                 'runtime_log_evidence': [line for line in log.splitlines() if any(value in line for value in expected)]}
        temporary = run / 'connected.tmp'
        temporary.write_text(json.dumps(proof, indent=2) + '\n')
        temporary.replace(run / 'connected.json')
        print(json.dumps(proof, indent=2))
        break
    time.sleep(.5)
else:
    raise SystemExit('No verified CONNECTED proof; creation not released')
