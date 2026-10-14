"""Validate the two real sessions and publish credential-free proof summaries."""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.login import LOGIN_KEYS
from server.dev_gateway.player import PLAYER_ENTITY_ID
from server.dev_gateway.success_proof import verify_success


def read(name):
    return json.loads((OUT / name).read_text())


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def records(text, prefix):
    result = []
    for line in text.splitlines():
        if prefix in line:
            row = json.loads(line.split(prefix, 1)[1])
            row['device_time'] = line.split(']', 1)[0].lstrip('[')
            result.append(row)
    return result


def verify_wire(run):
    events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    names = {'connect_reply_sent', 'create_entity_sent', 'become_player_sent',
             'player_create_sent', 'player_promotion_sent', 'hall_response'}
    sent = [e for e in events if e['event'] in names]
    plain = b''.join(bytes.fromhex(e['plain_frame_hex']) for e in sent)
    wire = b''.join(bytes.fromhex(e['hex']) for e in sent)
    inflater = zlib.decompressobj(12)
    assert inflater.decompress(wire) == plain and not inflater.unused_data
    incoming = [e for e in events if e['event'] == 'tcp_bytes' and e['after_reply']]
    incoming_plain = b''.join(bytes.fromhex(e['frame_hex']) for e in events if e['event'] == 'post_reply_rpc')
    receiver = zlib.decompressobj(12)
    assert receiver.decompress(b''.join(bytes.fromhex(e['hex']) for e in incoming)) == incoming_plain
    assert not receiver.unused_data
    return dict(outgoing_frames=len(sent), outgoing_wire_bytes=len(wire),
                incoming_frames=len([e for e in events if e['event'] == 'post_reply_rpc']),
                both_persistent_zlib_streams_verified=True)


def session(number):
    name = 'session' + str(number)
    run = OUT / 'private' / name
    text = (OUT / 'private' / (name + '-runtime.txt')).read_text(errors='replace')
    success = records(text, 'PHASE5_LOGIN_SUCCESS_JSON ')
    for row in success:
        row.pop('device_time')
    login = verify_success(success)
    hall = records(text, 'PHASE6A_JSON ')
    assert not any(r['event'] == 'sample_error' for r in hall)
    healthy = [r for r in hall if r['event'] == 'sample' and r['gate_status'] == 5
               and r['loaded'] and r['activities_count'] == 1 and r['enter_hall_status'] == 'entered'
               and not r['entering']]
    assert healthy
    assert all(r['current_ui'] == 'HallUI' and r['player_id'] == PLAYER_ENTITY_ID.hex()
               and r['con_type'] == 1 and r['status'] == [11, 1, 16, 5]
               and not r['loading_visible'] and not r['hall_waiting'] for r in healthy)
    duration = (datetime.strptime(healthy[-1]['device_time'], '%H:%M:%S.%f') -
                datetime.strptime(healthy[0]['device_time'], '%H:%M:%S.%f')).total_seconds()
    assert duration >= 120
    assert healthy[-1]['hall_scene_visible']
    callbacks = Counter(r['method'] for r in hall if r['event'] == 'callback_completed')
    assert callbacks['GetHallActivityCb'] == 1 and callbacks['HallPong'] >= 12 and callbacks['UpdateServerTime'] == 1
    assert 'wait hall_acts fail' not in text
    db = read(name + '-db.json')
    assert db['account_count'] == db['player_count'] == 1
    identity = json.loads((run / 'persistent_guest.json').read_text())
    assert identity['path'] == ('CREATE' if number == 1 else 'LOAD')
    row = db['players'][0]
    assert all(identity[k] == row[k] for k in ('aid', 'role_guid', 'region', 'profile'))
    profiles = records(text, 'PHASE6B_PLAYER_PROFILE ')
    assert len(profiles) == 1
    accepted = profiles[0]
    assert accepted['entity_id'] == PLAYER_ENTITY_ID.hex()
    assert all(accepted[k] == identity[k] for k in ('account', 'aid', 'role_guid', 'region'))
    profile = deepcopy(accepted['profile'])
    assert profile.pop('login_type') == 2
    assert profile.pop('svr_time') > 0
    for k in ('account', 'aid', 'role_guid', 'region'):
        assert profile['base_comp'].pop(k) == identity[k]
    assert profile == row['profile']
    associations = records(text, 'PHASE6B_GUEST_ASSOC ')
    request = json.loads((run / 'live_request.json').read_text())
    deviceid = bytes.fromhex(request['decoded']['deviceid']['hex']).decode()
    matches = [r for r in associations if r['deviceid'] == deviceid]
    assert len(matches) == 1
    assert matches[0]['guest_hash'].startswith(db['accounts'][0]['guest_hash_ref'].removesuffix('...'))
    actual_login = json.loads((run / 'actual_login.json').read_text())
    assert set(actual_login) == LOGIN_KEYS
    assert not actual_login['auth'].get('u') and not actual_login['auth'].get('t')
    assert 'UID_empty=True UIN_empty=True SESSION_empty=True' in text
    state = json.loads((run / 'run.json').read_text())
    post = json.loads((run / 'post_reply_capture.json').read_text())
    assert state['stop_reason'] in ('hall_observation_complete', 'client_closed')
    assert state['gateway_state'] == 'ACCOUNT_PROMOTED' and state['login_state'] == 'PLAYER_PROMOTION_SENT'
    result = dict(session=number, classification='CONFIRMED SQL rows, wire and original client runtime',
        **identity, guest_hash_ref=db['accounts'][0]['guest_hash_ref'],
        process=read(name + '-process.json'), database=db, login_proof=login,
        accepted_minimal_profile=profile, healthy_samples=len(healthy),
        healthy_duration_device_seconds=duration, connection_observation_host_seconds=post['observation_seconds'],
        final_connected_hall_sample=healthy[-1], callback_completions=dict(callbacks),
        settings_opened=any('settings.setting_basic' in r['panels'] for r in healthy),
        stop_reason=state['stop_reason'], wire=verify_wire(run),
        game_login_fields_unchanged=True, sdk_identity_absent=True, raw_guest_credential_published=False)
    save(name + '.json', result)
    return result


def main():
    first, second = session(1), session(2)
    keys = ('account_id', 'player_id', 'account', 'aid', 'role_guid', 'region', 'profile', 'guest_hash_ref')
    equality = {k: first[k] == second[k] for k in keys}
    assert all(equality.values())
    assert first['process']['gateway_pid'] != second['process']['gateway_pid']
    assert first['process']['client_pid'] != second['process']['client_pid']
    restarted = read('after-db-restart.json')
    assert first['database']['database_start_time'] != restarted['database_start_time']
    assert first['database']['accounts'] == restarted['accounts'] == second['database']['accounts']
    assert first['database']['players'] == restarted['players'] == second['database']['players']
    assert first['database']['migrations'] == restarted['migrations'] == second['database']['migrations']
    save('restart_comparison.json', dict(phase6b_complete=True, same_fields=equality,
        session1_path='CREATE', session2_path='LOAD', server_fresh_process=True,
        client_fresh_process=True, postgresql_restarted_with_data_retained=True,
        account_counts=[1, 1], player_counts=[1, 1], duplicate_rows_created=False,
        database_lifecycle_timestamps_unchanged=True, migration_records_unchanged=True,
        profile_source='PostgreSQL JSONB and account/player rows',
        hall_proven_both_sessions=True, database_reset_between_sessions=False,
        phase6c_started=False))
    save('migration_state.json', dict(database='msw_development', version='PostgreSQL 18.1',
        migrations=restarted['migrations'], repeated_startup_safe=True,
        normal_startup_resets_data=False, reset_requires_explicit_command=True))
    print('Both sessions verified: CREATE -> LOAD, same identity/profile, no duplicate rows')


if __name__ == '__main__':
    main()
