"""Publish scrubbed hall catalogs and assertions from preserved live evidence."""
from collections import Counter
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.activities import rpc_index
from server.dev_gateway.protocol import decode
from server.dev_gateway.success_proof import verify_success
from server.dev_gateway.transport import CompressedStream
from server.dev_gateway.framing import FrameParser
import msgpack

spec = importlib.util.spec_from_file_location('descriptor_data', ROOT / 'analysis/protocol-login/extract_descriptors.py')
descriptor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(descriptor)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def records(path, prefix):
    output = []
    for line in path.read_text(errors='replace').splitlines():
        if prefix in line:
            row = json.loads(line.split(prefix, 1)[1])
            row['device_time'] = line.split(']', 1)[0].lstrip('[')
            output.append(row)
    return output


def clean(value):
    if isinstance(value, bytes):
        try:
            return value.decode('utf8')
        except UnicodeDecodeError:
            return {'bytes_hex': value.hex()}
    if isinstance(value, dict):
        return {str(clean(k)): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


RESPONSES = {
    'GetHallActs': ('CONFIRMED', 'GetHallActivityCb', {'_': [[]]}),
    'HallPing': ('CONFIRMED', 'HallPong', {'time': 'exact incoming integer time'}),
    'RequestServerTime': ('CONFIRMED', 'UpdateServerTime', {'t': 'server epoch milliseconds'}),
    'PullFriendData': ('INFERRED', 'PushFriendDataLogic', 'friend list; not sent'),
    'PullInviterData': ('INFERRED', 'RpcUpdataInviteeList', 'invitee/inviter collections; not sent'),
    'PullData_Setup': ('INFERRED', 'PushData_Setup', 'settings message; not sent'),
    'RequestTalentAllInfo': ('INFERRED', 'ResponseTalentAllInfo', 'six typed arguments; not sent'),
    'task_ReqDailyMission': ('INFERRED', 'task_UpdateDailyMission', 'dayno and mission data; not sent'),
    'GetAppChannel': ('INFERRED', 'OnGetAppChannel', 'channel string; not sent'),
    'GetMailList': ('INFERRED', 'RecMailList', 'mail map; not sent'),
    'AF_EventPublished': ('INFERRED', 'AF_EventPublishedCB', 'event/value telemetry state; not sent'),
    'GetHotStoreData': ('CONFIRMED', 'call_method_async_back', 'request_id, (hot_store_data, dayno); not sent'),
}
UPLOADS = {'PushLocalSetupData', 'PushUpdateSetupData', 'badge_UploadData',
           'UpdateShowBlessExchangeInfo', 'UpdateStoreBlessExchangeInfo',
           'SyncCombatServerPingData', 'EventOnClientLoginHall', 'Credit_OnPlayerLogin',
           'action_UploadAction2', 'GmLog', 'ngpush_RegisterService'}
SDK = {'ngpush_RegisterService', 'AF_EventPublished', 'GmLog', 'action_UploadAction2'}
FUTURE = {'RequestTalentAllInfo', 'task_ReqDailyMission', 'RequestBattleAwardInfo',
          'race_RequestRaceDict', 'GetHotStoreData', 'GetSvLimitedHeroList'}


def main():
    source_rows = json.loads((OUT / 'source_evidence.json').read_text())
    candidates = {word for row in source_rows for word in re.findall(
        r'[A-Za-z_][A-Za-z_0-9]*', (ROOT / row['source_path']).read_text(encoding='utf8'))}
    names = {rpc_index(n): n for n in sorted(candidates)}
    all_catalog = []
    for iteration in (2, 3):
        runtime = records(OUT / f'private/live-{iteration}-runtime-final.txt'
                          if (OUT / f'private/live-{iteration}-runtime-final.txt').exists()
                          else OUT / f'private/live-{iteration}-runtime.txt', 'PHASE6A_JSON ')
        observed = {r['index']: r for r in runtime if r['event'] == 'request'}
        names.update({i: r['method'] for i, r in observed.items()})
        raw_rows = json.loads((OUT / f'private/live-{iteration}/hall_requests.json').read_text())
        for row in raw_rows:
            service, actual_index = None, None
            index = row['entity_method_index']
            fields = decode(bytes.fromhex(row['frame_hex'])[6:], 'EntityMessage') if row['gate_index'] == 3 else None
            if row['gate_index'] == 4:
                outer = dict(descriptor.fields(bytes.fromhex(row['frame_hex'])[6:]))
                fields = decode(outer[1], 'EntityMessage')
                service_fields = dict(descriptor.fields(outer[2]))
                service = clean(service_fields[1])
                index = fields['method']['index']
            name = names.get(index)
            parameters = clean(msgpack.unpackb(fields.get('parameters', b'\x80'), raw=True, strict_map_key=False)) if fields else {}
            if name == 'on_client_call_method_async':
                actual_index = parameters['ia'][0]
                name = names.get(actual_index)
            if name is None:
                raise ValueError(f'unresolved captured method {index}')
            if name == 'ngpush_RegisterService':
                parameters['device_token'] = '<redacted original SDK token>'
            source = observed.get(index, {}).get('stack', [])
            module = next((s for s in reversed(source) if '\\components\\player_' in s), None)
            if module is None:
                module = next((s for s in reversed(source) if '\\entities\\player_avatar_class.py' in s), None)
            if service:
                module = 'player_store_logic.UpdateHotStoreData / both.coroutine.client_call_service_method_async' if actual_index else 'player_race_logic.race_OnPlayerLogin'
            category = ('REQUIRED FOR HALL' if name in ('GetHallActs', 'HallPing', 'RequestServerTime') else
                        'SDK/TELEMETRY' if name in SDK else
                        'FUTURE SUBSYSTEM' if name in FUTURE else 'OPTIONAL/BACKGROUND')
            response = RESPONSES.get(name)
            expected = (dict(classification=response[0], callback=response[1], parameters=response[2]) if response else
                        dict(classification='UNKNOWN', callback=None,
                             notes='No direct result awaited by this traced upload/notification' if name in UPLOADS else
                                   'Optional response contract not audited; no implementation or guessed schema'))
            all_catalog.append(dict(iteration=iteration, order=row['order'], timestamp_utc=row['timestamp_utc'],
                gate_index=row['gate_index'], target_entity=fields['id'].hex() if fields else None,
                service=service, method_name=name, method_index=actual_index or index,
                wrapper_index=index if actual_index else None, parameters=parameters,
                source_module=module, category=category, blocks_minimal_hall=name in ('GetHallActs', 'HallPing'),
                expected_response=expected, implementation_status='live validated' if category == 'REQUIRED FOR HALL' else 'deliberately unanswered',
                frame_sha256=hashlib.sha256(bytes.fromhex(row['frame_hex'])).hexdigest()))
    grouped = []
    for name in dict.fromkeys(r['method_name'] for r in all_catalog):
        matching = [r for r in all_catalog if r['method_name'] == name]
        counts = Counter(r['iteration'] for r in matching)
        grouped.append(dict(method_name=name, method_index=matching[0]['method_index'],
            first_orders={str(i): next(r['order'] for r in matching if r['iteration'] == i) for i in counts},
            counts_by_iteration=dict(counts), retry_frequency=(
                'periodic every >10s, each pong completed in live-3; not a data retry' if name == 'HallPing' else
                '120s source timer; one request/callback live-3' if name == 'RequestServerTime' else
                '100ms only until proxy available; one wire request each session' if name == 'GetHallActs' else
                'repeated upload/probe, see timestamps and source; not evidence of a missing required callback' if any(v > 1 for v in counts.values()) else
                'one observed request per session; no hall retry observed'), category=matching[0]['category']))
    save('hall_request_catalog.json', {'classification': 'CONFIRMED captured frames and runtime names',
        'coverage': 'All post-login TCP RPCs in 60s passive and 181s responsive runs; no claim about unvisited feature panels',
        'sdk_token_redacted': True, 'unique_methods': grouped, 'ordered_requests': all_catalog})
    response_rows = [dict(request=n, request_index=rpc_index(n), callback=RESPONSES[n][1],
        callback_index=rpc_index(RESPONSES[n][1]), gate_index=5, target_entity='4d53574c4f47494e30303031',
        parameters=RESPONSES[n][2], reliable='omitted/default true', classification='CONFIRMED source and live callback')
        for n in ('GetHallActs', 'HallPing', 'RequestServerTime')]
    save('response_catalog.json', {'responses': response_rows, 'profile_metadata': {'login_type': 2,
        'enum': 'EPlayerLoginType.LOAD_PLAYER', 'scope': 'existing ephemeral compatibility player, no durable account claim'}})

    log = OUT / 'private/live-3-runtime-final.txt'
    runtime = records(log, 'PHASE6A_JSON ')
    success = records(log, 'PHASE5_LOGIN_SUCCESS_JSON ')
    for r in success:
        r.pop('device_time')
    login_proof = verify_success(success)
    callbacks = Counter(r['method'] for r in runtime if r['event'] == 'callback_completed')
    assert callbacks['GetHallActivityCb'] == 1 and callbacks['HallPong'] >= 16 and callbacks['UpdateServerTime'] == 1
    assert not any(r['event'] == 'sample_error' for r in runtime)
    samples = [r for r in runtime if r['event'] == 'sample' and r['gate_status'] == 5 and r['loaded'] and
               r['activities_count'] == 1 and r['enter_hall_status'] == 'entered' and not r['entering']]
    assert all(r['current_ui'] == 'HallUI' and r['player_id'] == '4d53574c4f47494e30303031' and
               r['con_type'] == 1 and r['status'] == [11, 1, 16, 5] and not r['loading_visible'] and
               not r['entering'] and not r['hall_waiting'] for r in samples)
    duration = (datetime.strptime(samples[-1]['device_time'], '%H:%M:%S.%f') -
                datetime.strptime(samples[0]['device_time'], '%H:%M:%S.%f')).total_seconds()
    assert duration >= 160
    assert samples[-1]['hall_scene_visible']
    assert any('settings.setting_basic' in r['panels'] for r in samples)
    assert 'wait hall_acts fail' not in log.read_text()
    capture = json.loads((OUT / 'private/live-3/post_reply_capture.json').read_text())
    assert capture['observation_seconds'] >= 180 and not capture['client_close_observed']
    save('stable_hall_state.json', dict(phase6a_complete=True, classification='CONFIRMED runtime and packets',
        login_proof=login_proof, callback_completions=dict(callbacks), healthy_samples=len(samples),
        healthy_sample_duration_device_seconds=duration, connection_observation_host_seconds=capture['observation_seconds'],
        final_before_disconnect=samples[-1], settings_open_and_close_proven=True,
        activity_requests_per_session=1, critical_initialization_retries=False,
        connection_healthy_before_planned_close=True, later_disconnect='gateway observation deadline, not client failure',
        raw_stop_reason='next_rpc_captured', raw_stop_reason_note='legacy label retained after every capture; deadline actually ended run. Reporting fixed afterward without another live run.',
        limitations=['optional shop async timeout and SDK product 404', 'absent SDK auth.u',
                    'social/mail/talents/progression services unanswered', 'empty default display name',
                    'combat-server probes unavailable; not part of hall connection health']))
    save('runtime_samples.json', {'records': runtime, 'phase5_success': success})
    transport_checks = []
    for iteration in (2, 3):
        events = [json.loads(l) for l in (OUT / f'private/live-{iteration}/events.jsonl').read_text().splitlines()]
        sent = [e for e in events if e['event'] in ('connect_reply_sent', 'create_entity_sent', 'become_player_sent',
            'player_create_sent', 'player_promotion_sent', 'hall_response')]
        receiver, parser = CompressedStream(), FrameParser()
        got = parser.feed(receiver.decode(b''.join(bytes.fromhex(e['hex']) for e in sent)))
        assert [f.encode().hex() for f in got] == [e['plain_frame_hex'] for e in sent]
        incoming = [e for e in events if e['event'] == 'tcp_bytes' and e['after_reply']]
        receiver, parser = CompressedStream(), FrameParser()
        frames = parser.feed(receiver.decode(b''.join(bytes.fromhex(e['hex']) for e in incoming)))
        expected = [e['frame_hex'] for e in events if e['event'] == 'post_reply_rpc']
        assert [f.encode().hex() for f in frames] == expected and not parser.buffer
        transport_checks.append(dict(iteration=iteration, sent_frames=len(sent), received_frames=len(frames),
            persistent_zlib_both_directions_verified=True))
    for row in source_rows:
        assert hashlib.sha256((ROOT / row['source_path']).read_bytes()).hexdigest() == row['source_sha256']
    save('validation.json', {'source_hashes_verified': len(source_rows), 'transport': transport_checks,
        'recovered_game_python_executed': False, 'native_patch': False, 'database': False})
    table = ['# Captured initial hall requests', '', 'Full timestamps, targets, parameters, source stacks, retries and classifications are in hall_request_catalog.json.', '',
             '| First passive order | Method | Inner index | Category |', '| --- | --- | --- | --- |']
    table.extend(f"| {r['first_orders'].get('2', 'later live-3')} | {r['method_name']} | {r['method_index']} | {r['category']} |" for r in grouped)
    (OUT / 'hall_request_catalog.md').write_text('\n'.join(table) + '\n', encoding='utf8')
    print(json.dumps({'unique_methods': len(grouped), 'captured_requests': len(all_catalog),
        'callback_completions': dict(callbacks), 'healthy_samples': len(samples), 'duration': duration}))


if __name__ == '__main__':
    main()
