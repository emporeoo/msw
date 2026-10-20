"""Evaluate an immutable private first-wave capture without interacting with a device."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

import msgpack

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
from server.dev_gateway.protocol import decode

WAVE = json.loads((ROOT / 'server/combat_gateway/wave_data.json').read_text(encoding='utf-8'))
ECONOMY = json.loads((ROOT / 'server/combat_gateway/economy_data.json').read_text(encoding='utf-8'))
OBSERVED = {6, 127, 128, 143, 245, 248, 249, 252, 253, 255, 258, 296, 472}


def canonical(value):
    if isinstance(value, msgpack.ExtType):
        return int(value.data) if value.code == 43 else ['extension', value.code, value.data.hex()]
    if isinstance(value, bytes):
        return value.decode('ascii')
    if isinstance(value, dict):
        return {str(canonical(key)): canonical(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical(item) for item in value]
    if isinstance(value, str):
        match = re.fullmatch(r"ExtType\(code=43,\s*data=b['\"](\d+)['\"]\)", value)
        if match:
            return int(match.group(1))
    return value


def guid(value):
    value = canonical(value)
    if type(value) is int:
        return value
    if isinstance(value, str):
        match = re.fullmatch(r"(?:b)?['\"]?(\d+)['\"]?", value)
        if match:
            return int(match.group(1))
    return None


def keyed(mapping, key):
    if not isinstance(mapping, dict):
        return None
    return next((value for name, value in mapping.items() if guid(name) == key), None)


def fingerprint(value):
    return json.dumps(canonical(value), sort_keys=True, separators=(',', ':'))


def load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def parse_client(text):
    lines = text.splitlines()
    epochs = [(index, re.search(r'PHASE7J1_EPOCH ([a-f0-9]{32})', line))
              for index, line in enumerate(lines)]
    epochs = [(index, match.group(1)) for index, match in epochs if match]
    if not epochs:
        raise ValueError('no valid observer epoch marker')
    start, epoch = epochs[-1]
    records = []
    malformed = []
    for index in range(start + 1, len(lines)):
        line = lines[index]
        for kind in ('SAMPLE', 'RECV_ENTER', 'RECV_DONE', 'HANDLE_ENTER', 'HANDLE_DONE'):
            marker = 'PHASE7J1_' + kind + ' '
            if marker not in line:
                continue
            try:
                value = canonical(json.loads(line.split(marker, 1)[1]))
                stamp = re.match(r'\[(\d\d):(\d\d):(\d\d\.\d+)\]', line)
                wall = sum(float(v) * scale for v, scale in zip(stamp.groups(), (3600, 60, 1))) if stamp else None
                records.append(dict(kind=kind, line=index + 1, value=value, device_wall_seconds=wall))
            except (ValueError, TypeError):
                malformed.append(dict(line=index + 1, kind=kind))
            break
    wave_lines = [record['line'] for record in records if record['kind'] == 'RECV_ENTER'
                  and record['value'].get('args', [])[-1:] in ([245], [472])]
    wave_line = min(wave_lines) if wave_lines else None
    errors = []
    if wave_line is not None:
        patterns = {'traceback': r'Traceback \(most recent call last\)',
                    'observer': r'PHASE7J1_OBSERVER_ERROR',
                    'receiver': r'(?:RecvNotifyMessage|RunNotify|HandleAIMovement).*(?:Error|Exception)|'
                                r'(?:KeyError|TypeError|AttributeError|ValueError|RuntimeError):'}
        for index, line in enumerate(lines[wave_line - 1:], wave_line):
            for kind, pattern in patterns.items():
                if re.search(pattern, line):
                    errors.append(dict(line=index, kind=kind))
    return dict(records=records, epoch_line=start + 1, epoch_sha256=hashlib.sha256(epoch.encode()).hexdigest(),
                receiver_installed=any('PHASE7J1_RECEIVER_INSTALLED' in line for line in lines[start + 1:]),
                wave_start_line=wave_line, scan_end_line=len(lines), errors=errors,
                malformed=malformed)


def sent_frames(events):
    result = []
    for event in events:
        if event.get('event') != 'combat_response' or not event.get('plain_frame_hex'):
            continue
        raw = bytes.fromhex(event['plain_frame_hex'])
        length, method = struct.unpack_from('<IH', raw)
        if length + 4 != len(raw):
            raise ValueError('invalid captured plain-frame length')
        if method != 8:
            continue
        row = canonical(msgpack.unpackb(decode(raw[6:], 'NotifyMessage')['message'],
                                      raw=False, strict_map_key=False))
        if row[-1] in OBSERVED:
            result.append(dict(args=row, elapsed_ms=event.get('elapsed_ms'), timestamp_utc=event['timestamp_utc']))
    return result


def movement_records(arguments):
    if arguments[-1:] != [6] or not arguments or not isinstance(arguments[0], list):
        return []
    return [row for row in arguments[0] if isinstance(row, list) and len(row) >= 2]


def unit_motion(samples, unit_guid, after_line=0):
    rows = []
    for sample in samples:
        if sample['line'] <= after_line:
            continue
        value = sample['value']
        for unit in value.get('units', []):
            if unit and guid(unit.get('guid')) == unit_guid and unit.get('model_present') and not unit.get('dead'):
                rows.append((value['tick'], unit))
    moving = [(tick, unit) for tick, unit in rows if unit.get('moving')]
    points = {(unit['x'], unit['z']) for _, unit in moving}
    span = moving[-1][0] - moving[0][0] if moving else 0
    animations = sorted({str(unit.get('animation')) for _, unit in rows})
    return dict(guid=unit_guid, moving_samples=len(moving), distinct_positions=len(points),
                moving_span_ms=span, animations=animations,
                moving_and_idle_observed='run' in animations and 'idle' in animations,
                passes_motion=len(points) >= 10 and span >= 3000,
                first_sample_tick=rows[0][0] if rows else None,
                last_sample_tick=rows[-1][0] if rows else None)


def level_ratio(heroes, hero):
    rows = ECONOMY['exp']['level_diff']['rows']
    enemy = [h['level'] for h in heroes if (1 if h['guid'] <= 15 else 2) !=
             (1 if hero['guid'] <= 15 else 2)]
    difference = hero['level'] - sum(enemy) // max(1, len(enemy))
    maximum_difference = max(h['level'] for h in heroes) - hero['level']
    selected = next((row for row in rows if difference <= row['enemy_avg_lv']), rows[-1])
    return next((row['ratio'] for row in selected['lv_max'] if maximum_difference <= row['diff']),
                selected['lv_max'][-1]['ratio'])


def death_reward_check(death, received, unit_info, server, snapshots):
    victim = death['victim']
    info = unit_info.get(victim)
    if info is None:
        return None
    frame = next((row for row in received if row['args'][-1] == 248
                  and (guid(row['args'][0]) or row.get('deleted_caster_source')) == death['attacker'] and guid(row['args'][1]) == victim), None)
    if frame is None:
        return None
    grants = death.get('rewards', [])
    human = next((row for row in grants if row['guid'] == 11), None)
    if human is None:
        return None
    snapshot = next((row for row in server if row['tick'] >= death['tick']), None)
    before = next((row for row in reversed(server) if row['tick'] < death['tick']), snapshot)
    if snapshot is None or before is None:
        return None
    heroes = before['heroes']
    hero = next(row for row in heroes if row['guid'] == 11)
    source = WAVE['rewards'][str(info['unit_id'])]
    ratio = level_ratio(heroes, hero)
    count = len(grants)
    share = 'kill_ratio' if death['attacker'] == 11 else 'share_ratio'
    rows = {row['reward_type']: row for row in WAVE['shares'].values()
            if row['hero_num'] == min(count, 5)}
    expected_gold = int(source['gold'] * rows['gold'][share])
    base_exp = source['exp'] * rows['exp'][share] * ratio
    # Nonzero pool bonuses need the separate integration oracle's full pool/average trace.
    bonus = human.get('exp_pool_bonus', 0)
    pool_independently_verified = bonus == 0
    expected_exp = int(base_exp)
    gold_row = keyed(frame['args'][3], 11)
    exp_row = keyed(frame['args'][4], 11)
    after_hero = next(row for row in snapshot['heroes'] if row['guid'] == 11)
    wire_gold = gold_row[1] if isinstance(gold_row, list) and len(gold_row) == 2 else None
    matching = (wire_gold == expected_gold == human['gold']
        and expected_exp == human['exp'] and human.get('exp_ratio') == ratio
        and exp_row == after_hero['exp'] and pool_independently_verified)
    victim_state = next((row for row in before['units'] if row['guid'] == victim), None)
    distance = math.hypot(hero['x'] - victim_state['x'], hero['z'] - victim_state['z']) if victim_state else None
    return dict(victim=victim, unit_id=info['unit_id'], attacker=death['attacker'],
        killer_kind=death.get('killer_kind'), tick=death['tick'], receiver_line=frame['line'],
        source_gold=source['gold'], source_exp=source['exp'], hero_count=count,
        expected_gold=expected_gold, receiver_gold_delta=wire_gold, expected_exp=expected_exp,
        server_exp_grant=human['exp'], receiver_exp=exp_row, server_post_exp=after_hero['exp'],
        exp_ratio=ratio, exp_pool_bonus=bonus, pool_independently_verified=pool_independently_verified,
        human_distance_previous_frame=distance, exact_source_reward=matching)


def evaluate(runtime_text, event_rows, server, clock=None):
    client = parse_client(runtime_text)
    records = client['records']
    done = [dict(line=r['line'], tick=r['value']['tick'], args=r['value']['args'],
                 device_wall_seconds=r['device_wall_seconds'])
            for r in records if r['kind'] == 'RECV_DONE']
    samples = [r for r in records if r['kind'] == 'SAMPLE']
    creates = {guid(r['args'][0]): r for r in done if r['args'][-1] == 245 and r['args'][1] in
               [int(key) for key in WAVE['units']]}
    units = {key: dict(unit_id=row['args'][1], faction=row['args'][2]) for key, row in creates.items()}
    source_events = {row['event_id']: row for row in WAVE['events']}
    trace = {row['guid']: row for frame in server for row in frame.get('trace', []) if row['event'] == 'create'}
    death_map = {(row['tick'], row['victim']): row for frame in server for row in frame.get('deaths', [])}
    sent = sent_frames(event_rows)
    available = Counter(fingerprint(row['args']) for row in sent)
    absent = []
    deleted_caster_resolutions = []
    for row in done:
        key = fingerprint(row['args'])
        # The observer intentionally truncates 245 after visible_dict.
        if row['args'][-1] == 245:
            matches = [item for item in sent if item['args'][-1] == 245 and item['args'][:7] == row['args'][:7]]
            valid = bool(matches)
        else:
            valid = available[key] > 0
            if valid:
                available[key] -= 1
        if not valid and row['args'][-1] == 248 and row['args'][0] is None:
            for item in sent:
                arguments = item['args']
                if arguments[-1] != 248 or arguments[1:] != row['args'][1:]:
                    continue
                source_guid = guid(arguments[0])
                deleted = next((entry for entry in done if entry['line'] < row['line']
                    and entry['args'][-1] == 249 and guid(entry['args'][0]) == source_guid), None)
                source_key = fingerprint(arguments)
                if source_guid in creates and deleted is not None and available[source_key] > 0:
                    available[source_key] -= 1
                    row['deleted_caster_source'] = source_guid
                    deleted_caster_resolutions.append(dict(receiver_line=row['line'],
                        source_attacker=source_guid, prior_delete_line=deleted['line'],
                        client_attacker_is_none=True))
                    valid = True
                    break
        if not valid:
            absent.append(dict(line=row['line'], opcode=row['args'][-1]))
    own = []
    for unit_guid, create in creates.items():
        if create['args'][2] != 1:
            continue
        row = unit_motion(samples, unit_guid)
        record = trace.get(unit_guid)
        source = source_events.get(record['event_id']) if record else None
        source_position = source is not None and create['args'][3:5] == [float(source['pos'][0]), float(source['pos'][2])]
        timing = None
        emitted = next((r for r in sent if r['args'][-1] == 245 and r['args'][0] == unit_guid), None)
        if clock and emitted and create['device_wall_seconds'] is not None:
            stamp = datetime.fromisoformat(emitted['timestamp_utc'])
            host_local = (stamp.timestamp() + 8 * 3600) % 86400
            raw_ms = ((create['device_wall_seconds'] - host_local + 43200) % 86400 - 43200) * 1000
            low = max(r['device_minus_host_low_ms'] for r in clock['samples'])
            high = min(r['device_minus_host_high_ms'] for r in clock['samples'])
            if low > high:
                raise ValueError('device clock calibration intervals do not intersect')
            timing = dict(receipt_minus_emission_ms=raw_ms,
                device_minus_host_interval_ms=[low, high],
                calibrated_receipt_interval_ms=[raw_ms - high, raw_ms - low],
                within_one_67ms_frame=max(abs(raw_ms - high), abs(raw_ms - low)) <= 67)
        row.update(unit_id=create['args'][1], receiver_create_tick=create['tick'],
            server_create_tick=record['tick'] if record else None, source_due_ms=source['due_ms'] if source else None,
            source_position_matches=source_position,
            source_creation_within_frame=timing is not None and timing['within_one_67ms_frame'],
            wall_receipt_timing=timing,
            lane=source['way_point_id'] if source else None, receiver_create_line=create['line'])
        own.append(row)
    lanes = {}
    for row in own:
        lanes.setdefault(row['lane'], []).append(row)
    l1_lanes = [lane for lane, rows in lanes.items() if lane is not None
        and len(rows) == 4 and all(row['passes_motion'] and row['moving_and_idle_observed']
                                  and row['source_position_matches'] and row['source_creation_within_frame'] for row in rows)]
    reveals = []
    for unit_guid, create in creates.items():
        visible = create['args'][6]
        hidden = visible[0] is False if isinstance(visible, list) and visible else keyed(visible, 1) is False
        if create['args'][2] == 1 or not hidden:
            continue
        enter, refresh = None, None
        for row in done:
            if row['line'] <= create['line']:
                continue
            for move in movement_records(row['args']):
                if guid(move[0]) != unit_guid:
                    continue
                if move[1] == 4 and move[-1] == 1:
                    enter = row['line']
                elif enter is not None and move[1] in (1, 2):
                    refresh = row['line']
                    break
            if refresh is not None:
                break
        motion = unit_motion(samples, unit_guid, enter or 0)
        reveals.append(dict(guid=unit_guid, created_hidden=True, enter_line=enter,
                            refresh_line=refresh, motion=motion,
                            passed=enter is not None and refresh is not None and motion['distinct_positions'] >= 2))
    soldier_deaths = []
    for death in death_map.values():
        if death.get('killer_kind') != 'soldier' or death['victim'] not in units:
            continue
        die = next((row for row in done if row['args'][-1] == 248 and (guid(row['args'][0]) or row.get('deleted_caster_source')) == death['attacker']
                    and guid(row['args'][1]) == death['victim']), None)
        deletion = next((row for row in done if row['args'][-1] == 249 and guid(row['args'][0]) == death['victim']
                         and die is not None and row['line'] > die['line']), None)
        if die and deletion:
            soldier_deaths.append(dict(victim=death['victim'], attacker=death['attacker'],
                                       die_line=die['line'], delete_line=deletion['line']))
    hit_rows = [row for row in done if row['args'][-1] == 252 and any(
        guid(hit[0]) in units and guid(hit[1]) in units and hit[4] > 0
        for hit in row['args'][0] if isinstance(hit, list) and len(hit) > 4)]
    loops = [row for row in done if row['args'][-1] == 127 and guid(row['args'][0]) in units]
    attack_animations = {guid(unit['guid']) for sample in samples for unit in sample['value'].get('units', [])
                         if unit and unit.get('model_present') and unit.get('animation') == 'attack1'}
    rewards = [result for death in death_map.values() if (result := death_reward_check(
               death, done, units, server, None)) is not None]
    last_hits = [row for row in rewards if row['attacker'] == 11 and row['exact_source_reward']]
    shares = [row for row in rewards if row['killer_kind'] in ('soldier', 'tower') and row['exact_source_reward']
              and row['human_distance_previous_frame'] is not None and row['human_distance_previous_frame'] <= 103]
    start_line = client['wave_start_line'] or math.inf
    enters = Counter(fingerprint(row['value']) for row in records if row['kind'] == 'RECV_ENTER' and row['line'] >= start_line)
    completes = Counter(fingerprint(row['value']) for row in records if row['kind'] == 'RECV_DONE' and row['line'] >= start_line)
    handles_in = Counter(fingerprint(row['value']) for row in records if row['kind'] == 'HANDLE_ENTER' and row['line'] >= start_line)
    handles_out = Counter(fingerprint(row['value']) for row in records if row['kind'] == 'HANDLE_DONE' and row['line'] >= start_line)
    pending_recv = sum((enters - completes).values())
    pending_handle = sum((handles_in - handles_out).values())
    gates = dict(
        L1=dict(passed=bool(l1_lanes), observed_own_soldiers=own, complete_observed_lanes=l1_lanes,
                timing='Source trace and exact matching packet; wall receipt calibrated by an independent host/device clock bracket. Device log prefix uses UTC+8. Simulation tick is reported separately, not treated as a receipt clock.',
                visual_claim='Original receiver/model samples only; video review is separate.'),
        L2=dict(passed=any(row['passed'] for row in reveals), reveals=reveals),
        L3=dict(passed=bool(loops and hit_rows and soldier_deaths and attack_animations),
                completed_attack_loops=len(loops), completed_soldier_damage_batches=len(hit_rows),
                sampled_attack_animation_guids=sorted(attack_animations), completed_soldier_deaths=soldier_deaths),
        L4=dict(passed=bool(last_hits), exact_human_last_hits=last_hits, reward_candidates=rewards),
        L5=dict(passed=bool(shares), exact_nearby_nonhero_shares=shares,
                fallback='If absent, integration-tier evidence must be disclosed separately.'),
        L6=dict(passed=client['receiver_installed'] and client['wave_start_line'] is not None
                and not client['errors'] and not client['malformed'] and not pending_recv and not pending_handle,
                observer_epoch_marker_line=client['epoch_line'], observer_epoch_sha256=client['epoch_sha256'],
                wave_start_line=client['wave_start_line'], scan_end_line=client['scan_end_line'],
                error_locations=client['errors'], malformed_records=client['malformed'],
                unmatched_receiver_entries=pending_recv, unmatched_movement_entries=pending_handle),
        L7=dict(passed=None, status='SEPARATE_CLEANUP_AND_INTEGRITY_RECORD_REQUIRED'))
    correspondence = dict(passed=bool(sent and done) and not absent,
                          completed_client_notifications=len(done), captured_server_notifications=len(sent),
                          client_records_missing_from_server_capture=absent,
                          deleted_caster_reference_resolutions=deleted_caster_resolutions)
    required = all(gates[key]['passed'] for key in ('L1', 'L2', 'L3', 'L4', 'L6')) and correspondence['passed']
    return dict(verdict='MEASURED_REQUIRED_GATES_PASS' if required else 'MEASURED_GATES_INCOMPLETE',
        dedicated_server_parity_claimed=False, sight_eligibility='INFERRED',
        capture_correspondence=correspondence, gates=gates,
        all_live_requirements_complete=False,
        remaining_review='Video review and L7 integrity are separate; L5 may require explicit integration fallback.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('label')
    parser.add_argument('--runtime-name', default='client-runtime.txt')
    args = parser.parse_args()
    if not re.fullmatch(r'client-runtime(?:-[a-z0-9-]+)?\.txt', args.runtime_name):
        raise ValueError('phase-local runtime log name required')
    run = args.run.resolve()
    if not run.is_relative_to((PHASE / 'private/live').resolve()) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]*', args.label):
        raise ValueError('phase-local private live run and safe fresh label required')
    target = PHASE / ('live-acceptance-' + args.label + '.json')
    if target.exists():
        raise ValueError('refusing to overwrite accepted or earlier evidence')
    paths = {name: run / name for name in ('client-runtime.txt', 'events.jsonl', 'server-wave.jsonl')}
    paths['client-runtime.txt'] = run / args.runtime_name
    clock_path = run / 'clock-calibration.json'
    clock = json.loads(clock_path.read_text()) if clock_path.exists() else None
    result = evaluate(paths['client-runtime.txt'].read_text(encoding='utf-8', errors='replace'),
                      load_jsonl(paths['events.jsonl']), load_jsonl(paths['server-wave.jsonl']), clock)
    if clock:
        result['clock_calibration_sha256'] = hashlib.sha256(clock_path.read_bytes()).hexdigest()
    result['raw_sha256'] = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}
    result['raw_location'] = 'private/live/' + run.name
    result['runtime_filename'] = args.runtime_name
    with target.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(output=target.name, verdict=result['verdict'],
                         gates={name: row['passed'] for name, row in result['gates'].items()})))


if __name__ == '__main__':
    main()
