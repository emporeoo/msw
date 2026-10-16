"""Build sanitized review artifacts from private captures and read-only runtime logs."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys

import msgpack

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def values(event, key):
    raw = bytes.fromhex(event[key])
    return msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'], raw=False, strict_map_key=False)


def runtime(name, until_ms):
    path = OUT / 'private' / (name + '-runtime.txt')
    rows = []
    text = path.read_text(errors='replace')
    for line in text.splitlines():
        if 'PHASE7B_JSON ' not in line:
            continue
        try:
            rows.append(json.loads(line.split('PHASE7B_JSON ', 1)[1]))
        except ValueError:
            pass
    playing = [r for r in rows if r['event'] == 'gameplay_sample' and r['tick'] < until_ms]
    bootstrap = [r for r in rows if r['event'] == 'bootstrap_sample' and r.get('client_step') == 6
                 and r['tick'] < until_ms]
    entered = Counter(r['opcode'] for r in rows if r['event'] == 'bootstrap_notify_enter')
    completed = Counter(r['opcode'] for r in rows if r['event'] == 'bootstrap_notify_completed')
    age = [r['tick'] - r['last_back_pong'] for r in playing if r.get('last_back_pong')]
    return dict(file=str(path.relative_to(ROOT)), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        tracebacks=text.count('Traceback (most recent call last)'), receiver_enter=entered,
        receiver_completed=completed, all_entered_receivers_completed=entered == completed,
        playing_samples=len(bootstrap), gameplay_samples=len(playing),
        gameplay_sample_span_ms=playing[-1]['tick'] - playing[0]['tick'] if playing else None,
        first=playing[0] if playing else None, last=playing[-1] if playing else None,
        pong_age_ms=dict(median=statistics.median(age), max=max(age),
                         p95=sorted(age)[int((len(age)-1)*.95)]) if age else None)


if __name__ == '__main__':
    names = ('entry-01', 'sync-02', 'move-03', 'move-04')
    runtime_names = ('entryfinal', 'syncfinal', 'move03final', 'move04final')
    enabled = ('228 only; all post-start requests captured unanswered; no recurring frames',
               '228/388; internal loaded marker; 15Hz clock; 1Hz235; 801/802; input captured only',
               'same plus human movement/full12; unbounded capture rewrite overhead',
               'same movement; capture snapshot at most1Hz; drain elapsed frames before input')
    attempts, evidence, raw_events = [], {}, {}
    for name, log_name, behavior in zip(names, runtime_names, enabled):
        run = OUT / 'private' / name
        events = json.loads((run / 'combat_capture.json').read_text())['records']
        raw_events[name] = events
        responses = [e for e in events if e['event'] == 'combat_response']
        incoming = [values(e, 'frame_hex') for e in events
                    if e['event'] == 'combat_frame' and e['method_index'] == 7]
        start = next(e for e in responses if e['method'] == 'NotifyStartGameGo')
        disconnected = [e for e in events if e['event'] == 'combat_disconnected']
        result = json.loads((run / 'run.json').read_text())
        until_ms = datetime.fromisoformat(disconnected[0]['timestamp_utc']).timestamp()*1000
        evidence[name] = runtime(log_name, until_ms)
        hall_pongs = []
        for line in (run / 'events.jsonl').read_text().splitlines():
            event = json.loads(line)
            if (event['event'] == 'hall_response' and event.get('request_name') == 'HallPing'
                    and start['timestamp_utc'] <= event['timestamp_utc'] <= disconnected[0]['timestamp_utc']):
                hall_pongs.append(event['timestamp_utc'])
        attempts.append(dict(name=name, enabled_behavior=behavior,
            assumptions=['single retained human; nine static temporary AI', 'no SQL gameplay state'],
            start_228_utc=start['timestamp_utc'], sent_counts=Counter(e['method'] for e in responses),
            received_opcode_counts=Counter(v[-1] for v in incoming),
            disconnects=[{k:e.get(k) for k in ('timestamp_utc','reason','state')} for e in disconnected],
            stop_reason=result['stop_reason'],
            conclusion=('entry proven, not movement' if name == 'entry-01' else
                        'sync accepted, first genuine input captured but unapplied' if name == 'sync-02' else
                        'visible movement, failed healthy timing criterion; superseded' if name == 'move-03' else
                        'healthy bounded free-space movement proof'),
            blocker='capture serialization caused timing backlog' if name == 'move-03' else None,
            expected='battlefield entry and bounded observation; staged capabilities only',
            actual_runtime_summary=evidence[name],
            independent_hall_pongs_during_gameplay=len(hall_pongs),
            capture_sha256=hashlib.sha256((run / 'combat_capture.json').read_bytes()).hexdigest()))
    save('attempts.json', attempts)
    save('runtime_evidence.json', evidence)
    entry_events = raw_events['entry-01']
    entry_start = next(e['timestamp_utc'] for e in entry_events
                       if e['event']=='combat_response' and e['method']=='NotifyStartGameGo')
    post_input, counts = [], Counter()
    method_names = {546:'NotifySetRecommendEquipments',515:'NotifyBattleSettingChange',574:'NotifyServerShoppingStatus',
                    801:'NotifyPing',804:'NotifyClientUseSightPlugin'}
    for event in entry_events:
        if (event['event'] != 'combat_frame' or event['method_index'] != 7
                or event['timestamp_utc'] < entry_start):
            continue
        packet = values(event, 'frame_hex')
        opcode = packet[-1]
        counts[opcode] += 1
        if counts[opcode] == 1:
            post_input.append(dict(timestamp_utc=event['timestamp_utc'],gate=7,opcode=opcode,
                method=method_names.get(opcode,'unclassified'),
                shape={546:'[EXT43(main),six equipment IDs,546]',515:'[EXT43(main),BIN setting,BOOL,515]',
                       574:'[EXT43(main),BOOL shopping,574]',
                       801:'[BIN allocated human GUID,client_wall_ms,0,801]',804:'[EXT43(main),804]'}.get(opcode),
                applied=False,reply_sent=False))
    save('post228_client_traffic.json',dict(attempt='entry-01',first_per_opcode=post_input,counts=counts,
        gate4='also captured SetRedundancyCnt/CombatPing service traffic; raw identities remain private',
        opcode574=dict(name='NotifyServerShoppingStatus',source='equipment panel Hide/Open',
                       original_handler='NotifyFaction NotifyClientShoppingStatus575(unit,in_shopping)',
                       replacement='captured unanswered; faction shopping UI replication deferred'),
        opcode804=dict(name='NotifyClientUseSightPlugin',cause='SightPluginCheck sees enemy model visible outside native faction sight ten times',
                       original_handler='increments actor-owned open_sight_cheat_cnt; logging at50; no reply',
                       replacement='captured only; all-visible startup mask/AOI parity unresolved')))
    events = raw_events['move-04']
    responses = [e for e in events if e['event'] == 'combat_response']
    packets = []
    for e in responses:
        if e['gate_index'] == 8:
            packet = values(e, 'plain_frame_hex')
            if packet[-1] in (228, 388, 235, 12):
                packets.append(dict(timestamp_utc=e['timestamp_utc'], method=e['method'], opcode=packet[-1],
                    values=packet, plain_frame_hex=e['plain_frame_hex']))
    save('gameplay_start_228.json', next(p for p in packets if p['opcode'] == 228))
    save('post228_388.json', dict(**next(p for p in packets if p['opcode'] == 388),
         direction='S->C', gate=8, original_intro_buffs_deferred=[100043,100045,100044],
         guid_order='replacement roster position order; receiver online ignores list ordering'))
    sync = [p for p in packets if p['opcode'] == 235 and p['values'][2] is False]
    tick_steps = [b['values'][0]-a['values'][0] for a,b in zip(sync, sync[1:])]
    wire_steps = [(datetime.fromisoformat(b['timestamp_utc'])-datetime.fromisoformat(a['timestamp_utc'])).total_seconds()*1000
                  for a,b in zip(sync,sync[1:])]
    save('recurring_235.json', dict(first=sync[0], last=sync[-1], count=len(sync),
         server_tick_interval_ms=sorted(set(tick_steps)), wall_interval_ms=dict(
             min=min(wire_steps), median=statistics.median(wire_steps), max=max(wire_steps)),
         sync_list_fields=['unit_guid','gold_x100','total_gold_x100','bounty_x100','enemy_bounty_x100'],
         initial_force_true_different=True, client_reply=False, economy_frozen=True))
    movement = [p for p in packets if p['opcode'] == 12]
    final = json.loads((OUT / 'private/move-04/gameplay.json').read_text())
    first_position, last_position = movement[0]['values'][0][0][2], movement[-1]['values'][0][0][2]
    changes = [p for a,p in zip(movement,movement[1:]) if a['values'][0][0][2] != p['values'][0][0][2]]
    source_wall_steps = [b['values'][0][0][3]-a['values'][0][0][3] for a,b in zip(movement,movement[1:])]
    save('frame_cadence.json', dict(replacement_hz=15, unit='milliseconds', final_frame=final['frame_index'],
         final_tick=final['total_tick'], original_default_frame_type=15, original_scheduler='UNKNOWN',
         movement_wall_step_ms=sorted(set(source_wall_steps)), multi_tick_times=1,
         world_movement_schedulers_combined_in_replacement=True))
    client_last = evidence['move-04']['last']
    server_state = final['movement']
    distance = math.hypot(client_last['x']+495, client_last['z']+519)
    reconciliation_error = math.hypot(client_last['x']-server_state['x'], client_last['z']-server_state['z'])
    assert evidence['move-04']['tracebacks'] == 0
    assert evidence['move-04']['all_entered_receivers_completed']
    assert evidence['move-04']['pong_age_ms']['p95'] < 300
    assert 0 < distance < 40 and reconciliation_error < .2
    assert 180000 <= final['total_tick'] <= 180200
    assert server_state['input_count'] == 14 and server_state['direction'] is None
    save('movement_contract.json', dict(input_opcode=489, output_opcode=12, input_gate=7, output_gate=8,
        direction_scale=10000, snapshot_direction_scale=100, position_scale=10, full_marker=1,
        snapshot_fields=['unit_guid','heading_radians_x100_or_null','[x_x10,z_x10,FULL1]','wall_ms','client_time0'],
        first_snapshot=movement[0], first_changed_snapshot=changes[0], last_snapshot=movement[-1],
        changed_position_snapshots=len(changes), state=server_state, client_final_position=[client_last['x'],client_last['z']],
        displacement=distance, client_server_error=reconciliation_error, visible_free_space_movement=True,
        healthy_connection=True, wire_input_sequence=None, actual_transport='ordered compressed TCP',
        original_transport_hint='NotifyPosToAllList sets use_udp=True in original server adapter',
        original_collision_parity=False, additional_human_clients_tested=False))
    save('send_game_loaded.json', dict(source='CombatSystem.StartServerGame -> core_env.SendGameLoaded(core_env.map_guid)',
        direction='internal original combat-server callback, not client RPC', parameters=['map_guid'],
        order='after388; before is_game_start_go=True; synchronous call; return ignored',
        external_service_route='UNKNOWN', downstream_state='UNKNOWN', reply_wait_in_python=False,
        replacement='in-memory invocation boundary/start flag; external_callback_implemented=False',
        source_definition_available=False, compatibility_gap=True, blocks_bounded_7c8=False,
        blocks_7c9_collision_movement=False,
        regate_before=['results/game-over', 'reconnect', 'hall match lifecycle']))
    start_i = next(i for i,e in enumerate(responses) if e['method']=='NotifyStartGameGo')
    save('message_order.json', dict(startup_tail=[{k:e[k] for k in ('timestamp_utc','method','gate_index')}
         for e in responses[max(0,start_i-9):start_i+8]], recurring='12 at15Hz;235 at1000ms accumulator;802 per801',
         post228_one_shots=['228','388','internal SendGameLoaded boundary','is_game_start_go=True'],
         start_228_count=sum(e['method']=='NotifyStartGameGo' for e in responses)))
    save('sync_contracts.json', dict(start='gameplay_start_228.json', intro='post228_388.json',
         loaded='send_game_loaded.json', clock_gold='recurring_235.json', input='first_gameplay_input.json',
         movement='movement_contract.json', ping=dict(request=801,response=802,
         request_shape='[BIN allocated human GUID,client_wall_ms,ping_data,801]',
         response_shape='[client_wall_ms,ping_data,802]', cadence='client sends when >100ms elapsed'),
         authority='server authority with state snapshots and client interpolation/extrapolation'))
    save('native_boundary.json', dict(reason='original mapper.MoveOneStep is native; no Python collision implementation',
         ghidra_program='libclient.so ARM32', sha256='08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9',
         live_client='ARM64', matching_program=False, movement_name_search_hits=0,
         native_transform_claimed=False, server_callback_implementation_present=False,
         normalized_literal_hits=['916b9d2b.pyc: known callsite only'],
         arm64_library_literal_search_hits=0,
         literal_search_limits='no name hit does not prove absence of encoded or unnamed native implementation',
         broad_native_analysis_performed=False))
    listed = subprocess.run(['git','ls-files','--modified','--others','--exclude-standard','-z'],
        cwd=ROOT,capture_output=True,check=True).stdout.decode().split('\0')
    files = []
    for name in sorted(set(n for n in listed if n and n != '.gitignore')):
        path = ROOT / name
        if not path.is_file():
            continue
        files.append(dict(path=name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()
                          if name != 'analysis/phase7c8-sync/changed_files.json' else None))
    save('changed_files.json', dict(files=files, preexisting_user_change_preserved=['.gitignore']))
    print(json.dumps(dict(attempts=len(attempts), movement_snapshots=len(movement),
        recurring_sync=len(sync), displacement=distance, client_server_error=reconciliation_error,
        final_frame=final['frame_index'], final_tick=final['total_tick'], runtime=evidence['move-04']['pong_age_ms'])))
