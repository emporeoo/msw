"""Verify attempt 4 and derive publishable live records from private evidence.

The 7G-1 R1 closure pass added the review R2-R4 derivations (connected OVER window,
post-OVER input opcode, shutdown path, badge source and second-match screenshot timing).
"""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import struct
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
import msgpack
from server.dev_gateway.protocol import decode


def read(path):
    return json.loads(path.read_text())


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def delta(first, second):
    return round((datetime.fromisoformat(second) - datetime.fromisoformat(first)).total_seconds() * 1000, 3)


def client_json(value):
    # The Python 2 observer serializes wire byte strings as JSON strings.
    if isinstance(value, bytes):
        return value.decode('utf8')
    if isinstance(value, dict):
        return {str(client_json(k)): client_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [client_json(v) for v in value]
    return value


if __name__ == '__main__':
    run = OUT / 'private/attempt-4'
    rows = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    assert rows[-1]['event'] == 'stopped' and rows[-1]['reason'] == 'post_reply_observation_complete'
    assert not any(r['event'] in ('protocol_or_transport_error', 'combat_protocol_or_transport_error') for r in rows)
    inputs = [r for r in rows if r['event'] == 'gameplay_request' and r.get('request', {}).get('opcode') in (511, 512)]
    assert len(inputs) == 1
    request = inputs[0]['request']
    assert (request['opcode'], request['accepted'], request['faction'], request['unit_guid']) == (511, True, 1, 11)
    assert request['tick'] >= 428000
    methods = ('NotifySomeoneSurrender', 'NotifyTeamSurrender', 'NotifyGameOver')
    wire = [r for r in rows if r['event'] == 'combat_response' and r['method'] in methods]
    assert [r['method'] for r in wire] == list(methods)
    values = [msgpack.unpackb(decode(bytes.fromhex(r['plain_frame_hex'])[6:], 'NotifyMessage')['message'],
                             raw=False, strict_map_key=False) for r in wire]
    assert values[0] == [11, True, 1, 236] and values[1] == [1, True, 237]
    assert values[2][0] == 5 and values[2][1] is None and values[2][3] == [1] and values[2][-1] == 230
    assert values[2][2].code == 43 and values[2][2].data == b'27'
    info = values[2][4]
    over = [r for r in rows if r['event'] == 'match_game_over']
    shutdown = [r for r in rows if r['event'] == 'match_shutdown']
    assert len(over) == len(shutdown) == 1
    over, shutdown = over[0], shutdown[0]
    trace = shutdown['trace']
    assert [t['method'] for t in trace] == list(methods) + ['ServerGameOver', 'CombatGameShutdown']
    assert [t['tick'] - request['tick'] for t in trace] == [0, 1000, 6000, 6000, 9000]
    assert over['status'] == 5 and shutdown['shutdown_count'] == 1
    interval = rows[rows.index(over) + 1:rows.index(shutdown)]
    assert not any(r['event'] == 'combat_response' for r in interval)
    rejected = [r['request'] for r in interval if r['event'] == 'gameplay_request']
    assert rejected and all(r.get('method') == 'OVER' and not r['applied'] for r in rejected)
    # Review R2: the post-OVER inputs, connected window and shutdown path come from the capture.
    post_over_opcodes = [msgpack.unpackb(decode(bytes.fromhex(r['frame_hex'])[6:], 'NotifyMessage')['message'],
                                         raw=False, strict_map_key=False)[-1]
                         for r in interval if r['event'] == 'combat_frame']
    assert post_over_opcodes == [1800] and not set(post_over_opcodes) & {489, 297, 511, 512}
    closes = [r for r in interval if r['event'] == 'combat_disconnected']
    assert len(closes) == 1 and (closes[0]['reason'], closes[0]['state']) == ('client_closed', 'OVER')
    assert all(rows.index(r) < rows.index(closes[0]) for r in interval if r['event'] == 'combat_frame')
    leaves = [r for r in rows if r['event'] == 'match_end_request' and r['method'] == 'LeaveCombatGame']
    assert len(leaves) == 1 and leaves[0]['state'] == 'RELEASED'
    queries = [r for r in rows if r['event'] == 'match_end_request' and r['method'] == 'GetCombatGameOverInfo']
    assert not queries
    first, second = [read(run / ('match-%s-fresh.json' % n)) for n in (1, 2)]
    healthy = read(run / 'second-match-healthy.json')
    assert second['generation'] == 2 and second['map_guid'] != first['map_guid']
    assert second['fresh_objects'] and second['old_objects_closed'] and second['cursors'] == [0, 0, 0]
    assert second['combat'] == first['combat'] and second['lifecycle'] == first['lifecycle']
    assert second['match_end'] == dict(first['match_end'], map_guid=second['map_guid'])
    assert not healthy['gateway_restarted'] and healthy['gameplay']['total_tick'] >= 6000
    assert not healthy['gameplay']['match_end']['is_gameover']
    assert healthy['gameplay']['match_end']['event_count'] == 0
    runtime = OUT / 'private/continuation4-final-client-runtime.txt'
    lines = runtime.read_text(errors='replace').splitlines()
    assert not any('Traceback (most recent call last)' in line for line in lines)
    client = {name: [] for name in ('INPUT', 'RECEIVE', 'ORIGINAL_CONTROL')}
    for line in lines:
        for name in client:
            marker = 'PHASE7G1_' + name + ' '
            if marker in line:
                client[name].append(json.loads(line.split(marker, 1)[1]))
    assert len(client['INPUT']) == 1 and client['INPUT'][0]['args'] == [11, 1]
    assert [r['opcode'] for r in client['RECEIVE']] == [236, 237, 230]
    assert all(r['enabled'] and r['enable_time'] == 428000 and r['cooldown'] == 120000
               for r in client['ORIGINAL_CONTROL'])
    assert client['RECEIVE'][2]['args'][4] == client_json(info)
    pre_over = next(r for r in reversed(rows[:rows.index(over)]) if r['event'] == 'gameplay_frame_progress')
    for hero in pre_over['combat']['heroes']:
        result = next(h for h in info['hero_data'].values() if h['hero_guid'] == hero['guid'])
        assert (result['g'], result['md'], result['ksc'], result['lv']) == (
            hero['total_gold'], hero['damage_made'], hero['kill_soldier_cnt'], hero['level'])
        wire_score = struct.unpack('<f', struct.pack('<f', 2.2))[0]
        assert (result['k'], result['d'], result['a'], result['score']) == (0, 0, 0, wire_score)
        assert not result['is_max_g']
        assert all(k not in result for k in ('rl', 'rs', 'ms'))
    assert info['faction_mvp'] == ['', ''] and info.get('real_value', 0) == 0
    before, after = [read(OUT / (name + '-continuation-db.json')) for name in ('before', 'after')]
    stable = lambda row: {k: v for k, v in row.items() if k not in ('timestamp_utc', 'database_start_time')}
    assert stable(before) == stable(after)
    device = read(OUT / 'device_integrity-continuation-2.json')
    environment = read(OUT / 'environment-continuation.json')
    assert device['document_count'] == 113 and all(device[k] for k in (
        'document_hashes_identical', 'neox_identical', 'apk_obb_native_identical', 'npks_identical',
        'guest_unchanged', 'client_stopped', 'generated_overlay_removed'))
    assert environment['postgres_stopped'] and environment['owned_helpers_stopped']
    assert environment['tcp_listeners'] == environment['udp_endpoints'] == 0
    tests = read(OUT / 'tests-continuation.json')
    assert tests['passed'] and tests['tests_run'] == 495 and tests['successful_tests'] == 494
    write('live_proof.json', dict(status='PASSED_ORIGINAL_CLIENT', bounded_complete=True,
        run='private/attempt-4', manually_accepted_by_owner=True, legal_terms_accepted_by_agent=False,
        original_control_used=True, authentic_surrender_rpc=request, source_enable_ms=428000,
        source_cooldown_ms=120000, client_control=client['ORIGINAL_CONTROL'][0],
        duplicate_control_log_count=len(client['ORIGINAL_CONTROL']), client_input_count=1,
        client_received=[dict(opcode=r['opcode'], tick=r['tick']) for r in client['RECEIVE']],
        server_trace=trace, server_wall_timestamps=[dict(method=r['method'], timestamp_utc=r['timestamp_utc']) for r in wire],
        wall_deltas_ms=dict(suggestion_to_237=delta(inputs[0]['timestamp_utc'], wire[1]['timestamp_utc']),
            wire_236_to_237=delta(wire[0]['timestamp_utc'], wire[1]['timestamp_utc']),
            wire_237_to_230=delta(wire[1]['timestamp_utc'], wire[2]['timestamp_utc']),
            game_over_to_shutdown=delta(over['timestamp_utc'], shutdown['timestamp_utc'])),
        reason=5, failed_faction=1, base_guid=27, over_count=1, shutdown_count=1,
        no_post_over_gameplay_output=True, rejected_post_over_input_count=len(rejected),
        post_over_input_opcodes=post_over_opcodes,
        post_over_input_kind='opcode 1800 voice-state notify (gate 7), non-gameplay; recorded OVER/applied=False',
        connected_over_window_ms=dict(over_report_to_client_close=delta(over['timestamp_utc'], closes[0]['timestamp_utc']),
            wire_230_to_client_close=delta(wire[2]['timestamp_utc'], closes[0]['timestamp_utc'])),
        client_closed_combat_state='OVER',
        shutdown_path='socket-closed pending match-end timer (CombatGateway.poll with no current session)',
        gameplay_input_rejection_after_over_tier='CONFIRMED source/tests only; no live movement/attack input after OVER',
        post_over_limit='Live no-output evidence covers only the connected OVER window before the client closed combat TCP; no periodic full combat snapshots were emitted; internal mutation guards are source/test tier.',
        results_ui_rendered=True, results_use_230_directly=True, natural_result_queries=0,
        received_result_matches_wire=True, result_stats_match_authoritative_combat=True,
        neutral_values=dict(kills=0, deaths=0, assists=0, damage=0, soldier_kills=0, gold=300, level=1, score=2.2),
        cosmetic_percentile='46.73% visible; original MVPFakeProto/random fallback, not measured rank or settlement',
        cosmetic_badge='Coin Collector chosen by original game_over_award_new.SetBattleAch contribution ranking (300 gold against 7301.5 average; all other contributions zero)',
        persistent_progression=False, hall_return=True, leave_state='RELEASED',
        second_generation=2, requeue_second_live_match=True, gateway_restart_during_match_loop=False,
        fresh_combat_end_guid_allocator_objects=True, old_objects_closed=True,
        second_initial_combat_and_lifecycle_equal_first=True, second_initial_cursors=[0, 0, 0],
        second_initial_surrender_over_timers_empty=True, second_healthy_tick=healthy['gameplay']['total_tick'],
        old_result_events_replayed=False, paired_live_run=False, paired_tier='CONFIRMED source/tests only',
        client_tracebacks=0, native_probe_run=False, production_changes_during_continuation=False,
        earlier_attempts=dict(attempt_1='Terms screen only', attempt_2='pre-login connection retry',
            attempt_3='inherited production 180 s move-stage capture boundary closed combat before surrender eligibility; restored; phase-local proof duration fixed before attempt 4'),
        production_capture_boundary=dict(stages=['entry', 'sync', 'move'], seconds=180, location='server/combat_gateway/gateway.py',
            stock_gateway_reaches_surrender=False, live_proof_driver='run_live.py 1800-second phase-local proof duration',
            status='carried production limitation; unchanged'),
        capture_sha256=digest(run / 'events.jsonl'), runtime_sha256=digest(runtime)))
    captions = {
        'continuation4-combat-entry': 'Original settings: surrender disabled, 398 seconds remaining',
        'continuation4-before-enable': 'Original settings: surrender disabled, 24 seconds remaining',
        'continuation4-surrender-enabled': 'Original surrender control enabled',
        'continuation4-surrender-confirm': 'Original Surrender / Keep Fighting confirmation',
        'continuation4-end-presentation': 'Original LOSE presentation',
        'continuation4-results-1': 'Original award panel: score 2.2, zero KDA/reward increments, cosmetic percentile and badge',
        'continuation4-results-overview-2': 'Original PvE overview: 0 vs 0, ten level-1 heroes, 300 gold and score 2.2',
        'continuation4-hall-queue': 'Normal returned hall group/queue UI after LeaveCombatGame',
        'continuation4-second-loading': 'Second-combat entry only: original combat UI at visible timer 00:05; filename retained',
    }
    # Review R4: this screenshot was captured after the proof gateway stopped.
    actions = [json.loads(line) for line in (OUT / 'private/ui-actions.jsonl').read_text().splitlines()]
    shot = next(a for a in actions if a['label'] == 'continuation4-second-loading')
    second_shot_after_stop_ms = delta(rows[-1]['timestamp_utc'], shot['timestamp_utc'])
    assert second_shot_after_stop_ms > 0
    write('visual_qa.json', dict(status='PASSED_ORIGINAL_CLIENT', results_ui_verified=True,
        agent_clicked_policy_accept=False, owner_confirmed_policy_accept=True, screenshots_private=True,
        screenshots=[dict(path='private/' + name + '.png', sha256=digest(OUT / ('private/' + name + '.png')),
                          observed=caption) for name, caption in captions.items()],
        historical_setup=dict(path='private/hall-1.png', sha256=digest(OUT / 'private/hall-1.png')),
        second_match_screenshot=dict(proves='second-combat entry', captured_after_gateway_stop_ms=second_shot_after_stop_ms,
            does_not_prove='six seconds of server health', server_health_source='private/attempt-4/second-match-healthy.json',
            server_health_total_tick=healthy['gameplay']['total_tick'])))
    write('db_integrity-continuation.json', dict(status='PASSED', account_count=after['account_count'],
        player_count=after['player_count'], profiles_timestamps_migrations_unchanged=True,
        compared=['before-continuation-db.json', 'after-continuation-db.json'], reset=False))
    print('Verified authentic surrender, direct-230 results, hall return and fresh second combat')
