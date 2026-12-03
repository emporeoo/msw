"""Phase 7J-2 copy of the accepted 7G-2B guest proof watcher (same predicates).

Only the run root (7J-2 private/live) and the epoch marker (PHASE7K0_EPOCH) differ.
It writes the connected/created/promoted/guest-online proofs the hall gateway waits for,
only from the original client runtime log; it never injects identity or fabricates a proof.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

PHASE = Path(__file__).resolve().parent.parent
PRIVATE = PHASE / 'private/live'
DEVICE = '127.0.0.1:16384'
RUNTIME_LOG = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/log.txt'
# The expected original account-registry value is retained guest material, never published:
# read it from the phase-local private evidence directory at run time.
SESSION = os.environ.get('PHASE7K0_SESSION', 'session0')
assert re.fullmatch('session[0-9]+', SESSION)
ACCOUNT = (PHASE / 'private' / SESSION / 'account-registry.txt').read_text().strip()


def derive(run, log, epoch):
    run = run.resolve()
    if not run.is_relative_to(PRIVATE.resolve()) or run == PRIVATE.resolve():
        raise ValueError('proof root must be a fresh 7K-1A live run')
    if not re.fullmatch('[a-f0-9]{32}', epoch):
        raise ValueError('invalid observer epoch')
    marker = 'PHASE7K0_EPOCH ' + epoch
    epochs = re.findall(r'PHASE7K0_EPOCH ([a-f0-9]{32})', log)
    if not epochs or epochs[-1] != epoch or not (run / 'live_response.json').exists():
        return {}
    if (run / 'run.json').exists():
        raise ValueError('gateway already stopped')
    lines = log.rsplit(marker, 1)[1].splitlines()
    starts = [i for i, line in enumerate(lines)
              if 'PHASE5D_JSON ' in line and '"event": "observer_installed"' in line]
    if not starts:
        return {}
    builds = [i for i, line in enumerate(lines[:starts[-1]]) if 'PHASE5C_BUILD ' in line]
    if not builds:
        return {}
    fresh = lines[builds[-1]:]

    def records(prefix):
        return [json.loads(line.split(prefix, 1)[1]) for line in fresh if prefix in line]

    records5d = [row for row in records('PHASE5D_JSON ') if row.get('run_tag') == 'PHASE5D_20261014_A']
    installed = [row for row in records5d if row['event'] == 'observer_installed'][-1]
    if installed['become_player_index'] != 1487976255 or installed['recv_salt'] != '0':
        raise ValueError('unexpected promotion schema')
    result = {}
    needles = ["PHASE5C_BUILD class='AccountAvatar' class_index=1222445948 recv_salt='0' registry=[] init_code=8f000006",
        'PHASE5C_STATE after_connect_reply status=5 con_type=1 compressor=True encrypted=False received_seq=0 registry=[] account_present=False player_present=False login_step=3 stage=0',
        "PHASE5C_CONNECTED class_index=1222445948 class_name='AccountAvatar' registry_empty=True received_seq=0"]
    if all(any(needle in line for line in fresh) for needle in needles):
        result['connected'] = dict(status=5, con_type=1, compressor=True, encrypted=False,
            class_index=1222445948, class_name='AccountAvatar', received_seq=0, registry_empty=True)
    created = [row for row in records5d if row['event'] == 'account_created'
               and row.get('class_name') == 'AccountAvatar']
    if created and (run / 'live_create_entity.json').exists():
        row = created[-1]
        if row['class_name'] != 'AccountAvatar' or row['registry'] != [ACCOUNT]:
            raise ValueError('unexpected created account registry')
        result['created'] = row
    entered = [row for row in records5d if row['event'] == 'login_enter']
    completed = [row for row in records5d if row['event'] == 'original_callback_completed']
    if entered and completed and (run / 'live_become_player.json').exists():
        row = entered[-1]
        if (not row['account_is_entity'] or row['received_seq'] != 2
                or completed[-1]['entity_id'] != row['entity_id']):
            raise ValueError('original account promotion not established')
        result['promoted'] = dict(entity_id=row['entity_id'], received_seq=2,
            account_is_entity_at_login=True, original_callback_completed=True,
            login_routine_entered=True)
    inputs = [row for row in records5d if row['event'] == 'login_inputs']
    if inputs:
        fields = ('sdk_uid_empty', 'sdk_uin_empty', 'sdk_session_empty', 'auth_uid_empty', 'auth_token_empty')
        if not all(inputs[-1].get(key) is True for key in fields):
            raise ValueError('identity is present; stop guest-only investigation')
    successes = records('PHASE5_LOGIN_SUCCESS_JSON ')
    online = [row for row in successes if row['event'] == 'event_player_login_completed'
              and row['online'] and row['player_present'] and not row['auth_uid_present']]
    hall = [row for row in successes if row['event'] == 'hall_start_completed']
    if online and hall and inputs and 'promoted' in result:
        result['guest-online'] = dict(original_player_online=True, original_hall_started=True,
                                      sdk_identity_absent=True, personal_account_selected=False)
    return result


def watch(run, epoch):
    target = run / 'proof-runtime.txt'
    deadline = time.monotonic() + 14400
    while time.monotonic() < deadline:
        if run.exists():
            pull = subprocess.run(['adb', '-s', DEVICE, 'pull', RUNTIME_LOG, str(target)],
                                  capture_output=True, timeout=10)
            if pull.returncode == 0:
                for name, value in derive(run, target.read_text(errors='replace'), epoch).items():
                    path = run / (name + '.json')
                    if not path.exists():
                        value = dict(value, verified_at_utc=datetime.now(timezone.utc).isoformat(),
                                     traffic_origin='live-client')
                        temp = run / (name + '.tmp')
                        temp.write_text(json.dumps(value, indent=2) + '\n')
                        temp.replace(path)
                        print(name, 'fresh runtime proof verified', flush=True)
                if (run / 'guest-online.json').exists():
                    return
        time.sleep(.4)
    raise ValueError('guest proof timeout; no extra login/promotion released')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: guest_proofs.py RUN EPOCH')
    watch(Path(sys.argv[1]).resolve(), sys.argv[2])
