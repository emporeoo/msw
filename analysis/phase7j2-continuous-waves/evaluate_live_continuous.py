"""Evaluate immutable continuous-wave evidence; never connect to a device or gateway."""
import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('first_wave_capture_helpers',
    PHASE.parent / 'phase7j1-first-wave/evaluate_live_wave.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)
helpers.OBSERVED.update({230, 236, 237, 261, 266, 459, 460, 461, 462, 661, 662, 669, 670})
ORACLE = json.loads((PHASE / 'wave2_research_tables.json').read_text(encoding='utf-8'))
SOURCE = json.loads((PHASE.parent / 'phase7j1-first-wave/wave_research_data.json').read_text(encoding='utf-8'))


def creation_oracle(until):
    """Replay the source queue order independently of the production scheduler."""
    pending = iter(ORACLE['pushes'])
    next_push = next(pending, None)
    queues, lane, rows = [deque() for _ in range(3)], 0, []
    for frame in range(1, until * 15 // 1000 + 2):
        tick = frame * 1000 // 15
        for _ in range(3):
            queue = queues[lane]
            lane = (lane + 1) % 3
            if queue:
                break
        else:
            queue = None
        if queue:
            rows.append(dict(queue.pop(), creation_tick=tick))
            if queue:
                rows.append(dict(queue.popleft(), creation_tick=tick))
        while next_push and next_push['due_ms'] <= tick:
            queue = queues[next_push['way'] - 1]
            (queue.appendleft if next_push['faction'] == 1 else queue.append)(next_push)
            next_push = next(pending, None)
    return rows


def receipt_timing(received, emitted, clock):
    if not clock or received['device_wall_seconds'] is None or not emitted:
        return None
    local = (datetime.fromisoformat(emitted['timestamp_utc']).timestamp() + 8 * 3600) % 86400
    raw = ((received['device_wall_seconds'] - local + 43200) % 86400 - 43200) * 1000
    low = max(row['device_minus_host_low_ms'] for row in clock['samples'])
    high = min(row['device_minus_host_high_ms'] for row in clock['samples'])
    if low > high:
        raise ValueError('clock calibration intervals do not intersect')
    interval = [raw - high, raw - low]
    return dict(calibrated_receipt_interval_ms=interval,
                within_one_67ms_frame=max(map(abs, interval)) <= 67)


def deleted_buff_references(received, emitted, deleted):
    """The original decoder resolves an ExtType for a deleted unit to None."""
    if received[-1] != emitted[-1] or received[-1] not in (662, 670):
        return False
    resolved = list(emitted)
    changed = False
    for index in ((0, 3) if received[-1] == 662 else (0,)):
        if received[index] is None and helpers.guid(emitted[index]) in deleted:
            resolved[index] = None
            changed = True
    return changed and resolved == received


def deleted_caster_match(received, sent, available, deleted):
    """An emitted 248 whose caster this match already deleted, decoded with a None caster."""
    if received[-1] != 248 or received[0] is not None:
        return None
    return next((item for item in sent if item['args'][-1] == 248
                 and item['args'][1:] == received[1:]
                 and available[helpers.fingerprint(item['args'])]
                 and helpers.guid(item['args'][0]) in deleted), None)


def last_hit_wire_matches(gold_wire, exp_wire, after_hero, amount):
    return (isinstance(gold_wire, list) and len(gold_wire) == 2
            and isinstance(gold_wire[0], list) and len(gold_wire[0]) == 2
            and gold_wire[0][0] == after_hero['gold'] and gold_wire[1] == amount
            and exp_wire == after_hero['exp'])



def primary_surrender_events(events, sent):
    ended = next((row for row in sent if row['args'][-1] == 230), None)
    if not ended:
        return []
    end_time = datetime.fromisoformat(ended['timestamp_utc'])
    return [row['request'] for row in events if row.get('event') == 'gameplay_request'
            and row.get('request', {}).get('opcode') == 511
            and row['request'].get('accepted') is True and row['request'].get('tick', 0) >= 428000
            and row.get('timestamp_utc')
            and datetime.fromisoformat(row['timestamp_utc']) <= end_time]


def evaluate(runtime, events, server, clock=None, supplemental=None):
    supplemental = supplemental or {}
    parsed = helpers.parse_client(runtime.replace('PHASE7J2_', 'PHASE7J1_'))
    done = [dict(line=r['line'], tick=r['value']['tick'], args=r['value']['args'],
                 device_wall_seconds=r['device_wall_seconds']) for r in parsed['records']
            if r['kind'] == 'RECV_DONE']
    samples = [r for r in parsed['records'] if r['kind'] == 'SAMPLE']
    sent = helpers.sent_frames(events)
    available = Counter(helpers.fingerprint(row['args']) for row in sent)
    absent, deleted_reference_matches = [], []
    for row in done:
        fingerprint = helpers.fingerprint(row['args'])
        if available[fingerprint]:
            available[fingerprint] -= 1
            continue
        # Deletions count only within this receipt's own match (after its last 230).
        boundary = max((other['line'] for other in done if other['line'] < row['line']
                        and other['args'][-1] == 230), default=-1)
        deleted = {helpers.guid(other['args'][0]) for other in done
                   if boundary < other['line'] < row['line'] and other['args'][-1] == 249}
        caster = deleted_caster_match(row['args'], sent, available, deleted)
        if caster is not None:
            available[helpers.fingerprint(caster['args'])] -= 1
            row['deleted_caster_source'] = helpers.guid(caster['args'][0])
        else:
            match = next((item for item in sent if available[helpers.fingerprint(item['args'])]
                          and deleted_buff_references(row['args'], item['args'], deleted)), None)
            if match is None:
                absent.append(dict(line=row['line'], opcode=row['args'][-1]))
            else:
                available[helpers.fingerprint(match['args'])] -= 1
                deleted_reference_matches.append(dict(line=row['line'], emitted=match['args'],
                    decoded=row['args'], reason='Original decoder resolved already-deleted unit references to None.'))
    all_done = done
    first_over_line = next((r['line'] for r in done if r['args'][-1] == 230), float('inf'))
    done = [r for r in done if r['line'] <= first_over_line]
    samples = [r for r in samples if r['line'] <= first_over_line]
    first_generation = min((frame.get('generation', 1) for frame in server), default=1)
    primary = [frame for frame in server if frame.get('generation', 1) == first_generation]
    traces = [row for frame in primary for row in frame.get('trace', [])]
    creates_trace = {row['guid']: row for row in traces if row['event'] == 'create'}
    creates = {helpers.guid(row['args'][0]): row for row in done if row['args'][-1] == 245
               and str(row['args'][1]) in ORACLE['stats']}
    first_states = {}
    for frame in primary:
        for unit in frame['units']:
            first_states.setdefault(unit['guid'], unit)
    end_tick = max((frame['tick'] for frame in primary), default=0)
    predicted = creation_oracle(end_tick)
    expected = defaultdict(list)
    for row in predicted:
        expected[(row['event_id'], row['creation_tick'])].append(row)
    own = []
    scaling = []
    for unit_guid, create in creates.items():
        trace = creates_trace.get(unit_guid)
        state = first_states.get(unit_guid)
        if not trace or not state:
            continue
        candidates = expected.get((trace['event_id'], trace['tick']), [])
        source = next((r for r in candidates if r['faction'] == state['faction']), None)
        if not source:
            continue
        pos = SOURCE['events'][str(source['event_id'])]['pos']
        emit = next((r for r in sent if r['args'][-1] == 245
                     and helpers.guid(r['args'][0]) == unit_guid), None)
        timing = receipt_timing(create, emit, clock)
        info = dict(guid=unit_guid, unit_id=state['unit_id'], level=state['level'], lane=source['way'],
            source_due_ms=source['due_ms'], scheduled_creation_tick=source['creation_tick'],
            server_creation_tick=trace['tick'], receiver_line=create['line'], receipt_timing=timing,
            source_position_matches=create['args'][3:5] == [float(pos[0]), float(pos[2])],
            packet_bytes_match=emit is not None and create['args'] == emit['args'])
        if state['faction'] == 1:
            own.append(info)
        stats = ORACLE['stats'][str(state['unit_id'])]['levels'][state['level']]
        mods = create['args'][8] if len(create['args']) > 8 else {}
        expected_mods = {'1': stats['atk_damage'] * 1000, '6': stats['max_health'] * 1000,
                         '8': stats['phy_armor'] * 1000, '9': stats['mgc_resist'] * 1000,
                         '14': 22000}
        scaling.append(dict(guid=unit_guid, unit_id=state['unit_id'], level=state['level'],
            receiver_line=create['line'], expected_mods=expected_mods,
            observed_mods={key: mods.get(key) for key in expected_mods},
            exact_245_mods=all(mods.get(key) == value for key, value in expected_mods.items())))
    lane_waves = defaultdict(list)
    for row in own:
        lane_waves[(row['lane'], row['level'])].append(row)
    consecutive = [lane for lane in (1, 2, 3) if all(len(lane_waves[(lane, level)]) == 4
        and all(r['source_position_matches'] and r['packet_bytes_match'] and r['receipt_timing']
                and r['receipt_timing']['within_one_67ms_frame'] for r in lane_waves[(lane, level)])
        for level in (0, 1, 2))]
    unit_ids = set(creates_trace)
    loops = [r for r in done if r['args'][-1] == 127 and helpers.guid(r['args'][0]) in unit_ids]
    loop_lanes = {next((r['lane'] for r in own if r['guid'] == helpers.guid(loop['args'][0])), None)
                  for loop in loops} - {None}
    batches = [r for r in done if r['args'][-1] == 252]
    tower_hits = [r['line'] for r in batches if any(isinstance(hit, list) and len(hit) > 4
        and helpers.guid(hit[1]) in unit_ids and helpers.guid(hit[0]) not in unit_ids
        and (helpers.guid(hit[0]) or 0) > 20 and hit[4] > 0 for hit in r['args'][0])]
    deaths = {(row['tick'], row['victim']): row for frame in primary for row in frame.get('deaths', [])}
    soldier_deaths = [row for row in deaths.values() if row.get('killer_kind') == 'soldier'
        and row['victim'] in unit_ids and any(r['args'][-1] == 249
            and helpers.guid(r['args'][0]) == row['victim'] for r in done)]
    death_waves = sorted({first_states[row['victim']]['level'] for row in soldier_deaths
                         if row['victim'] in first_states})
    walks = [dict(guid=helpers.guid(move[0]), speed=move[-1], line=r['line']) for r in done
             for move in helpers.movement_records(r['args']) if move[1] == 1 and len(move) >= 9]
    notices = Counter(ORACLE['stats'][str(first_states[helpers.guid(r['args'][0])]['unit_id'])]['sub_type']
        for r in done if r['args'][-1] == 472 and helpers.guid(r['args'][0]) in first_states
        and first_states[helpers.guid(r['args'][0])]['faction'] == 1)
    siege = [r for r in scaling if ORACLE['stats'][str(r['unit_id'])]['sub_type'] == 44
             and r['level'] == 10 and r['exact_245_mods']]
    scaled_walks = [r for r in walks if first_states.get(r['guid'], {}).get('level') == 10 and r['speed'] == 2240]
    mod_receipts = [dict(line=r['line'], args=r['args']) for r in done if r['args'][-1] == 261]
    speed_mods = []
    for packet in mod_receipts:
        for unit_guid, mods in packet['args'][0]:
            unit_guid = helpers.guid(unit_guid)
            state = first_states.get(unit_guid)
            if not state or state['level'] <= 9:
                continue
            expected_speed = ORACLE['stats'][str(state['unit_id'])]['levels'][state['level']]['speed']
            for code, value in mods:
                if code == 14:
                    speed_mods.append(dict(guid=unit_guid, line=packet['line'], level=state['level'],
                        observed=value, expected=[22000, int(expected_speed * 1000)],
                        passed=value == [22000, int(expected_speed * 1000)]
                               and packet['line'] > creates[unit_guid]['line']))
    rewards = []
    shares = SOURCE['ExpGoldShareProto']
    for death in deaths.values():
        unit = first_states.get(death['victim'])
        grant = next((r for r in death.get('rewards', []) if r['guid'] == 11), None)
        if not unit or unit['level'] < 1 or death['attacker'] != 11 or not grant:
            continue
        packet = next((r for r in done if r['args'][-1] == 248
                       and helpers.guid(r['args'][0]) == 11
                       and helpers.guid(r['args'][1]) == death['victim']), None)
        before = next((frame for frame in reversed(primary) if frame['tick'] < death['tick']), None)
        after = next((frame for frame in primary if frame['tick'] >= death['tick']), None)
        if not packet or not before or not after:
            continue
        hero = next(r for r in before['heroes'] if r['guid'] == 11)
        after_hero = next(r for r in after['heroes'] if r['guid'] == 11)
        ratio = helpers.level_ratio(before['heroes'], hero)
        row = ORACLE['rewards'][str(unit['unit_id'])][unit['level']]
        count = min(len(death['rewards']), 5)
        share = {r['reward_type']: r['kill_ratio'] for r in shares.values()
                 if r['unit_type'] == 4 and r['hero_num'] == count}
        gold, exp = int(row['gold'] * share['gold']), int(row['exp'] * share['exp'] * ratio)
        gold_wire = helpers.keyed(packet['args'][3], 11)
        exp_wire = helpers.keyed(packet['args'][4], 11)
        exact = last_hit_wire_matches(gold_wire, exp_wire, after_hero, gold)
        rewards.append(dict(victim=unit['guid'], unit_id=unit['unit_id'], level=unit['level'],
            receiver_line=packet['line'], source_gold=row['gold'], source_exp=row['exp'],
            expected_gold=gold, expected_exp=exp, exp_ratio=ratio,
            exp_pool_bonus=grant.get('exp_pool_bonus', 0),
            observed_gold_wire=gold_wire, observed_exp_wire=exp_wire,
            server_before_gold=hero['gold'], server_after_gold=after_hero['gold'],
            server_before_exp=hero['exp'], server_after_exp=after_hero['exp'],
            passed=exact and grant['gold'] == gold and grant['exp'] == exp
                   and grant.get('exp_pool_bonus', 0) == 0))
    supers = [u for u in own if ORACLE['stats'][str(u['unit_id'])]['sub_type'] == 43]
    super_motion = [helpers.unit_motion(samples, u['guid']) for u in supers]
    super_triggers = []
    for staged in supplemental.get('staged', []):
        if staged.get('generation', first_generation) != first_generation:
            continue
        event = next((push for push in predicted if push.get('super_minion_trigger') == staged['unit_id']
                      and push['due_ms'] > staged['tick']), None)
        observed = next((row for row in supers if event and row['lane'] == event['way']
                         and row['source_due_ms'] == event['due_ms']), None)
        premature = [row for row in supers if event and row['lane'] == event['way']
                     and row['source_due_ms'] <= staged['tick']]
        super_triggers.append(dict(staged_tick=staged['tick'], trigger_unit_id=staged['unit_id'],
            next_due_ms=event['due_ms'] if event else None,
            expected_super=event.get('super_minion_id') if event else None,
            observed=observed, premature=premature,
            passed=bool(event and observed and observed['unit_id'] == event['super_minion_id']
                        and not premature)))
    loop_guids = {helpers.guid(r['args'][0]) for r in loops}
    fresh = supplemental.get('fresh', [])
    ended = [r for r in all_done if r['args'][-1] == 230]
    enters = Counter(helpers.fingerprint(r['value']) for r in parsed['records'] if r['kind'] == 'RECV_ENTER')
    completes = Counter(helpers.fingerprint(r['value']) for r in parsed['records'] if r['kind'] == 'RECV_DONE')
    handle_enters = Counter(helpers.fingerprint(r['value']) for r in parsed['records'] if r['kind'] == 'HANDLE_ENTER')
    handle_completes = Counter(helpers.fingerprint(r['value']) for r in parsed['records'] if r['kind'] == 'HANDLE_DONE')
    surrender = primary_surrender_events(events, sent)
    next_generation = first_generation + 1
    fresh_wave = next((frame for frame in server if frame.get('generation', 1) == next_generation
                      and any(t['event'] == 'create' for t in frame.get('trace', []))), None)
    visual = supplemental.get('video_review', {})
    integrity = supplemental.get('integrity', {})
    services = supplemental.get('services', {})
    gates = dict(
        LW1=dict(passed=bool(consecutive), complete_observed_lanes=consecutive, own_creations=own,
                 outliers=[r for r in own if r['receipt_timing'] and not r['receipt_timing']['within_one_67ms_frame']],
                 timing_policy='Calibrated +/-67 ms; no delivery outlier is refitted.'),
        LW2=dict(passed=end_tick >= 340000 and len(loop_lanes) >= 2 and bool(batches and tower_hits)
                 and len(death_waves) >= 2, last_tick=end_tick, active_lanes=sorted(loop_lanes),
                 attack_loops=len(loops), damage_batches=len(batches), tower_hit_lines=tower_hits,
                 soldier_death_waves=death_waves, soldier_deaths=len(soldier_deaths)),
        LW3=dict(passed=len({r['level'] for r in scaling if r['level'] > 1 and r['exact_245_mods']}) >= 2
                 and bool(siege and scaled_walks) and any(r['passed'] for r in speed_mods) and notices[44] == 1
                 and visual.get('siege_rendered') is True, scaling=scaling,
                 level10_walks=scaled_walks, own_type_notices=dict(notices), combined_speed_mods=speed_mods,
                 visual_review_required=True),
        LW4=dict(passed=any(r['passed'] for r in rewards), human_levelled_last_hits=rewards,
                 pool_limit='Nonzero pool bonuses require a separately derived full pool oracle.'),
        LW5=dict(passed=bool(super_triggers) and all(r['passed'] for r in super_triggers) and notices[43] == 1
                 and any(r['passes_motion'] and r['guid'] in loop_guids for r in super_motion)
                 and visual.get('super_rendered') is True, super_creations=supers,
                 motion=super_motion, trigger_checks=super_triggers, staged_tower_death=supplemental.get('staged'),
                 scope='Only tower death is staged; soldier scheduling/stats/rewards remain production.'),
        LW6=dict(passed=bool(ended and surrender) and any(r.get('fresh_objects') and r.get('old_objects_closed')
                 and r['generation'] == next_generation and r['tick'] == 0
                 and r['wave_units'] == 0 and not r['wave_trace'] for r in fresh)
                 and bool(fresh_wave and fresh_wave['units'])
                 and all(u['level'] == 0 for u in fresh_wave['units'])
                 and visual.get('results_rendered') is True and visual.get('hall_return') is True,
                 gameover_receiver_lines=[r['line'] for r in ended], fresh_matches=fresh, surrender=surrender),
        LW7=dict(passed=parsed['receiver_installed'] and parsed['wave_start_line'] is not None
                 and not parsed['errors'] and not parsed['malformed'] and not (enters - completes)
                 and not (handle_enters - handle_completes),
                 wave_start_line=parsed['wave_start_line'], scan_end_line=parsed['scan_end_line'],
                 errors=parsed['errors'], malformed=parsed['malformed'],
                 pending_receivers=sum((enters - completes).values()),
                 pending_movement_handlers=sum((handle_enters - handle_completes).values())),
        LW8=dict(passed=all(integrity.get(k) is True for k in ('document_hashes_identical', 'neox_identical',
                 'apk_obb_native_identical', 'npks_identical', 'guest_unchanged', 'client_stopped'))
                 and all(services.get(k) is True for k in ('db_rows_unchanged', 'db_migrations_unchanged',
                 'db_entry_state_restored', 'gateways_stopped', 'ports_free')), integrity=integrity, services=services))
    correspondence = dict(passed=bool(done and sent) and not absent,
                          received=len(all_done), emitted=len(sent), missing=absent,
                          deleted_reference_matches=deleted_reference_matches)
    return dict(verdict='ALL_LIVE_GATES_PASS' if all(r['passed'] for r in gates.values())
                and correspondence['passed'] else 'LIVE_GATES_INCOMPLETE', gates=gates,
                capture_correspondence=correspondence, dedicated_server_parity_claimed=False,
                sight_and_trigger_edges='INFERRED', native_crowding='UNKNOWN')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run', type=Path)
    cli.add_argument('label')
    cli.add_argument('--integrity', type=Path)
    cli.add_argument('--services', type=Path)
    args = cli.parse_args()
    run = args.run.resolve()
    if not run.is_relative_to((PHASE / 'private/live').resolve()) or not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('phase-local private run and fresh label required')
    target = PHASE / ('live-acceptance-' + args.label + '.json')
    if target.exists():
        raise ValueError('refusing to overwrite evidence')
    inputs = {name: run / name for name in ('client-runtime.txt', 'events.jsonl', 'server-wave.jsonl')}
    optional = {}
    for key, path in (('clock', run / 'clock-calibration.json'), ('video_review', run / 'video-review.json'),
                      ('integrity', args.integrity), ('services', args.services)):
        if path and path.exists():
            optional[key] = json.loads(path.read_text(encoding='utf-8'))
            inputs[key] = path
    for key, pattern in (('fresh', 'proof-*-fresh.json'), ('staged', 'proof-*-staged-tier3.json')):
        paths = sorted(run.glob(pattern))
        optional[key] = []
        for path in paths:
            record = json.loads(path.read_text())
            if key == 'staged':
                record['generation'] = int(path.name.split('-')[1])
            optional[key].append(record)
        inputs.update({path.name: path for path in paths})
    result = evaluate(inputs['client-runtime.txt'].read_text(encoding='utf-8', errors='replace'),
        helpers.load_jsonl(inputs['events.jsonl']), helpers.load_jsonl(inputs['server-wave.jsonl']),
        optional.get('clock'), optional)
    result['raw_sha256'] = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in inputs.items()}
    result['raw_location'] = 'private/live/' + run.name
    with target.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(output=target.name, verdict=result['verdict'],
                         gates={key: row['passed'] for key, row in result['gates'].items()})))


if __name__ == '__main__':
    main()
