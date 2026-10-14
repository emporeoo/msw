"""Validate live streams and publish only curated nonsecret practice evidence."""
from collections import Counter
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
from server.dev_gateway.framing import FrameParser
from server.dev_gateway.protocol import decode
from server.dev_gateway.success_proof import verify_success
from server.dev_gateway.transport import CompressedStream
import msgpack

spec = importlib.util.spec_from_file_location('hall_publish', OUT.parent / 'phase6a-hall-bootstrap/publish.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def main():
    sources = json.loads((OUT / 'source_evidence.json').read_text())
    names = {r['method_index']: r['method_name'] for r in
        json.loads((OUT.parent / 'phase6a-hall-bootstrap/hall_request_catalog.json').read_text())['ordered_requests']}
    names[rpc_index('on_client_call_method_async')] = 'on_client_call_method_async'
    previous = {r['method_name']: r for r in
        json.loads((OUT.parent / 'phase6a-hall-bootstrap/hall_request_catalog.json').read_text())['ordered_requests']}
    for source in sources:
        path = ROOT / source['source_path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source['source_sha256']
        for word in re.findall(r'[A-Za-z_]\w*', path.read_text(encoding='utf8')):
            names.setdefault(rpc_index(word), word)
    archives = {r['archive']: r['archive_sha256'] for r in sources}
    for archive, digest in archives.items():
        assert hashlib.sha256((ROOT / archive).read_bytes()).hexdigest() == digest
    catalogue, transport, runtime_all = [], [], {}
    run_logs = {'passive-01': 'hall03', 'passive-02': 'passivefinal',
                'practice-03': 'practice03final', 'practice-05': 'finalproof'}
    for run, log in run_logs.items():
        folder = OUT / 'private' / run
        path = OUT / 'private' / (log + '-runtime.txt')
        runtime = prior.records(path, 'PHASE6A_JSON ')
        observed = {r['index']: r for r in runtime if r['event'] == 'request'}
        names.update({i: r['method'] for i, r in observed.items() if r['method']})
        raw_requests = json.loads((folder / 'hall_requests.json').read_text())
        for row in raw_requests:
            fields, service = None, None
            index = row['entity_method_index']
            if row['gate_index'] == 3:
                fields = decode(bytes.fromhex(row['frame_hex'])[6:], 'EntityMessage')
            elif row['gate_index'] == 4:
                outer = dict(prior.descriptor.fields(bytes.fromhex(row['frame_hex'])[6:]))
                fields = decode(outer[1], 'EntityMessage')
                service = prior.clean(dict(prior.descriptor.fields(outer[2]))[1])
                index = fields['method']['index']
            parameters = prior.clean(msgpack.unpackb(fields.get('parameters', b'\x80'), raw=True,
                strict_map_key=False)) if fields else {}
            name = names.get(index)
            wrapped = None
            if name == 'on_client_call_method_async':
                wrapped, index = index, parameters['ia'][0]
                name = names.get(index)
            assert name, ('unresolved method', run, row['order'], index)
            if name in ('ngpush_RegisterService', 'GmLog', 'AF_EventPublished', 'action_UploadAction2', 'LogPerformanceToServer'):
                parameters = '<redacted optional SDK/device telemetry; exact capture private>'
            local = name in ('StartLocalGame', 'LeaveCombatGame')
            report = name in ('ClientCombatGameOver', 'LogPerformanceToServer')
            expectation = (dict(classification='CONFIRMED', callback=None,
                semantics='one-way local lifecycle/result or diagnostic report; no reply awaited') if local or report else
                dict(classification=prior.RESPONSES.get(name, ('UNKNOWN',))[0],
                     callback=prior.RESPONSES.get(name, (None, None))[1]))
            catalogue.append(dict(run=run, order=row['order'], timestamp_utc=row['timestamp_utc'],
                target_entity_hex=fields.get('id', b'').hex() if fields else None,
                service=service, gate_index=row['gate_index'], inner_method=name, inner_index=index,
                wrapper_index=wrapped, schema='ServiceMessage/EntityMessage' if service else 'EntityMessage',
                parameters=parameters, source_stack=observed.get(wrapped or index, {}).get('stack', []),
                source_module=previous.get(name, {}).get('source_module') if service else
                    observed.get(wrapped or index, {}).get('stack', ['UNKNOWN']),
                subsystem='PRACTICE SESSION' if local else 'COMBAT' if name == 'ClientCombatGameOver' else 'HALL',
                retry_behavior='once at local start/leave/result; no response retry' if local or report else
                    '10-second heartbeat' if name == 'HallPing' else
                    '120-second clock refresh' if name == 'RequestServerTime' else
                    'background behavior unchanged; not a practice preparation dependency',
                blocks_practice=False if local else name in ('HallPing', 'GetHallActs'),
                callback_expectation=expectation,
                response_sent=name in ('HallPing', 'GetHallActs', 'RequestServerTime'),
                frame_sha256=hashlib.sha256(bytes.fromhex(row['frame_hex'])).hexdigest()))
        events = [json.loads(l) for l in (folder / 'events.jsonl').read_text().splitlines()]
        sent = [e for e in events if e['event'] in ('connect_reply_sent', 'create_entity_sent',
            'become_player_sent', 'player_create_sent', 'player_promotion_sent', 'hall_response')]
        reader, parser = CompressedStream(), FrameParser()
        frames = parser.feed(reader.decode(b''.join(bytes.fromhex(e['hex']) for e in sent)))
        assert [f.encode().hex() for f in frames] == [e['plain_frame_hex'] for e in sent]
        reader, parser = CompressedStream(), FrameParser()
        incoming = [e for e in events if e['event'] == 'tcp_bytes' and e['after_reply']]
        frames = parser.feed(reader.decode(b''.join(bytes.fromhex(e['hex']) for e in incoming)))
        assert [f.encode().hex() for f in frames] == [e['frame_hex'] for e in events if e['event'] == 'post_reply_rpc']
        assert not parser.buffer
        transport.append(dict(run=run, sent_frames=len(sent), received_frames=len(frames),
            persistent_zlib_both_directions_verified=True))
        runtime_all[run] = prior.records(path, 'PHASE6C_JSON ')
    raw = runtime_all['practice-05']
    samples = [r for r in raw if r['event'] == 'sample']
    playing = [r for r in samples if r.get('game_status') == 4 and r.get('unit_guid')]
    assert playing and all(r['gate_status'] == 5 and not r['visual_sync'] and r['game_type'] == 2 for r in playing)
    assert all(r['aid'] == 2 and r['hero_id'] == 1001 and r['match_id'] == 301 and r['map_name'] == 'm1' for r in playing)
    first = playing[0]
    moved = next(r for r in playing if r['unit_pos'] != first['unit_pos'])
    assert moved['game_tick'] > first['game_tick']
    final = samples[-1]
    assert final['status'] == [11, 1, 16, 5] and final['gate_status'] == 5 and not final['core_present']
    local_notifies = [r for r in raw if r['event'] == 'notify_server']
    assert all(not r['sync'] for r in local_notifies)
    ownership = [r for r in local_notifies if r['name'] == 'NotifyPlayerData'][0]['args'][1]['avatar_info']['own_heros']
    assert ownership == {}
    curated = [{k: v for k, v in r.items() if k not in ('hero_pool', 'open_heroes', 'open_heroes_valid')}
               for r in samples]
    save('runtime_samples.json', dict(run='practice-05', samples=curated,
        local_notifications=[dict(name=r['name'], sync=r['sync'], device_time=r['device_time'], tick=r['tick'])
                             for r in local_notifies]))
    save('battle_runtime.json', dict(classification='CONFIRMED live original UI and read-only observer',
        battle_scene_loaded=True, controllability_proven=True, hero_id=1001, hero_name='Captain America',
        mode=301, map='m1', game_type=2, visual_sync=False,
        first_playing_sample={k: v for k, v in first.items() if k not in ('hero_pool','open_heroes','open_heroes_valid')},
        first_moved_sample={k: v for k, v in moved.items() if k not in ('hero_pool','open_heroes','open_heroes_valid')},
        playing_sample_count=len(playing), playing_observation_device_ms=playing[-1]['tick'] - first['tick'],
        final_hall_sample=final, owned_heroes=ownership,
        movement_notification='NotifySetInputAction; local sync=false, absent from gateway wire',
        additional_input_observed=['NotifyUpgradeSpell', 'NotifyLeftAutoAttack'],
        separate_combat_connection_observed=False, first_phase7_network_packet=None,
        quit_note='Original Quit Game invokes local NotifyGmForceGameOver; no observer or server forced it',
        screenshots_private=['controlready-screen.png','controlmoved-screen.png','ability-screen.png','finalproof-screen.png']))
    save('practice_request_catalog.json', dict(classification='CONFIRMED wire plus active source',
        ordered_requests=catalogue, total_requests=len(catalogue),
        unique_methods=sorted(set(r['inner_method'] for r in catalogue)), telemetry_redacted=True))
    save('session_state.json', dict(server_owner='ephemeral lifecycle record only',
        aid=2, role_guid=2, mode_map_hero_not_in_request=True,
        local_client_owner=['map ID', 'roster', 'team slots', 'AI', 'hero selection', 'ready', 'loading', 'combat'],
        active_session_at_end=None, duplicate_request_idempotent=True, database_match_tables_added=False))
    login = prior.records(OUT / 'private/finalproof-runtime.txt', 'PHASE5_LOGIN_SUCCESS_JSON ')
    login_end = next(i for i, r in enumerate(login) if r['event'] == 'event_player_login_completed')
    save('validation.json', dict(active_source_hashes_verified=len(sources), transport=transport,
        selected_source_archives_unchanged=True,
        original_login_proof=verify_success(login[:login_end + 1]),
        game_source_executed_on_host=False, native_patch=False, revival_bypass_used=False,
        continuous_combat_networking_implemented=False))
    save('battle_handoff.json', dict(classification='CONFIRMED source and runtime',
        mode=301, map='m1', entry='Panel.OpenHeroesTraining -> visual_main.StartLocalGame(301)',
        game_type='LOCAL=2', core_sync=False, visual_sync=False,
        roster_owner='original client', human_faction=1, human_slot=0,
        bot_owner='CombatGame._InitCombatGame_Template, is_ai_fill',
        game_server_requested=False, endpoint=None, transport=None, token=None,
        first_game_server_packet=None, game_server_handshake=None,
        battle_notifications='NotifyManager runs handlers locally when _is_sync=false',
        hall_notification=dict(method='StartLocalGame', index=351309359, parameters={}, response=None)))
    print(json.dumps(dict(requests=len(catalogue), sources=len(sources), playing_samples=len(playing),
        playing_ms=playing[-1]['tick']-first['tick'], movement_proven=True, final_hall_proven=True)))


if __name__ == '__main__':
    main()
