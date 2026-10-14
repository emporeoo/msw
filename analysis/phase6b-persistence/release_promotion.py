"""Release creation and one promotion only after fresh original runtime proofs."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
RUN = OUT / 'private' / sys.argv[1]
TARGET = OUT / 'private/live-runtime.txt'
deadline = time.monotonic() + 120
account_proven = False


def save(name, data):
    data['verified_at_utc'] = datetime.now(timezone.utc).isoformat()
    data['traffic_origin'] = 'live-client'
    tmp = RUN / (name + '.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n')
    tmp.replace(RUN / (name + '.json'))
    print(name, 'runtime proof verified', flush=True)


while time.monotonic() < deadline:
    subprocess.run(['adb', '-s', '127.0.0.1:16384', 'pull',
        '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt', str(TARGET)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    log = TARGET.read_text(errors='replace')
    records = []
    for line in log.splitlines():
        if 'PHASE5D_JSON ' in line:
            record = json.loads(line.split('PHASE5D_JSON ', 1)[1])
            if record.get('run_tag') == 'PHASE5D_20261014_A':
                records.append(record)
    installed = [r for r in records if r['event'] == 'observer_installed']
    if installed and not (RUN / 'connected.json').exists():
        expected = ["PHASE5C_BUILD class='AccountAvatar' class_index=1222445948 recv_salt='0' registry=[] init_code=8f000006",
            'PHASE5C_STATE after_connect_reply status=5 con_type=1 compressor=True encrypted=False received_seq=0 registry=[] account_present=False player_present=False login_step=3 stage=0',
            "PHASE5C_CONNECTED class_index=1222445948 class_name='AccountAvatar' registry_empty=True received_seq=0"]
        if all(s in log for s in expected) and (RUN / 'live_response.json').exists():
            assert not (RUN / 'run.json').exists(), 'gateway already stopped'
            assert installed[-1]['become_player_index'] == 1487976255 and installed[-1]['recv_salt'] == '0'
            save('connected', {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                'class_index': 1222445948, 'class_name': 'AccountAvatar', 'received_seq': 0, 'registry_empty': True})
    created = [r for r in records if r['event'] == 'account_created' and r['class_name'] == 'AccountAvatar']
    if created and not (RUN / 'created.json').exists():
        assert (RUN / 'live_create_entity.json').exists() and not (RUN / 'run.json').exists()
        value = created[-1]
        assert value['registry'] == ['4d5357354341434330303031']
        save('created', value)
    entered = [r for r in records if r['event'] == 'login_enter']
    completed = [r for r in records if r['event'] == 'original_callback_completed']
    if entered and completed and not account_proven:
        entry = entered[-1]
        assert entry['account_is_entity'] and entry['received_seq'] == 2
        assert completed[-1]['entity_id'] == entry['entity_id']
        save('promoted', {'entity_id': entry['entity_id'], 'received_seq': entry['received_seq'],
            'account_is_entity_at_login': entry['account_is_entity'], 'original_callback_completed': True,
            'login_routine_entered': True, 'runtime_record': entry})
        (OUT / 'private/runtime-records.json').write_text(json.dumps(records, indent=2) + '\n')
        account_proven = True
        if len(sys.argv) < 3 or sys.argv[2] != 'player':
            break
    player_records = []
    for line in log.splitlines():
        if 'LOGIN_COMPLETION_JSON ' in line:
            player_records.append(json.loads(line.split('LOGIN_COMPLETION_JSON ', 1)[1]))
    player_created = [r for r in player_records if r['event'] == 'player_created']
    if player_created and not (RUN / 'player-created.json').exists():
        save('player-created', player_created[-1])
        (OUT / 'private/player-runtime-records.json').write_text(json.dumps(player_records, indent=2) + '\n')
    boundary = [r for r in player_records if r['event'] == 'lobby_boundary']
    if boundary:
        save('lobby-boundary', boundary[-1])
        (OUT / 'private/player-runtime-records.json').write_text(json.dumps(player_records, indent=2) + '\n')
        success_records = [json.loads(line.split('PHASE5_LOGIN_SUCCESS_JSON ', 1)[1])
            for line in log.splitlines() if 'PHASE5_LOGIN_SUCCESS_JSON ' in line]
        (OUT / 'private/success-runtime-records.json').write_text(json.dumps(success_records, indent=2) + '\n')
        break
    if (RUN / 'run.json').exists():
        raise SystemExit('Gateway stopped before promotion proof; inspect preserved runtime log')
    time.sleep(.4)
else:
    raise SystemExit('Runtime proof timeout; no additional promotion released')
