"""Correlate original commands, completed receivers and authoritative organic hits."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.pregame import client_values
from server.dev_gateway.framing import FrameParser

spec = importlib.util.spec_from_file_location('live_oracle', PHASE / 'combat_oracle.py')
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)


def uid(value):
    return value.get('unit_guid') if isinstance(value, dict) else value


def analyze(label, run, log, backup):
    state = json.loads((run / 'organic-final.json').read_text())
    epoch = (backup / 'epoch.txt').read_text().strip()
    raw = log.read_text(encoding='utf-8', errors='replace')
    marker = 'PHASE7H2_EPOCH ' + epoch
    assert raw.count(marker) == 1, 'wrong or repeated live epoch'
    text = raw.split(marker, 1)[1]
    done = [json.loads(line.split('PHASE7H2_RECV_DONE ', 1)[1])
            for line in text.splitlines() if 'PHASE7H2_RECV_DONE ' in line]
    enters = text.count('PHASE7H2_RECV_ENTER ')
    errors = dict(tracebacks=text.count('Traceback'), observer=text.count('PHASE7H2_OBSERVER_ERROR'),
                  kill_banner=text.count('UIKillHeroEvent failed'))
    events = [json.loads(line) for line in (run / 'events.jsonl').read_text().splitlines()]
    commands = []
    for event in events:
        if event['event'] != 'combat_frame':
            continue
        frame, = FrameParser().feed(bytes.fromhex(event['frame_hex']))
        if frame.method_index != 7:
            continue
        values = client_values(frame)
        if values[-1] == 489 and len(values) >= 5 and values[1] == 3:
            commands.append(dict(unit_code=getattr(values[0], 'code', None),
                unit_data=getattr(values[0], 'data', b'').decode('ascii'),
                slot=values[2][0], target=values[2][1], auto=values[3]))
    engine = state['state']
    hits = [row for row in engine['attacks']['results'] if row['event'] == 'hit' and row.get('applied')]
    checks = dict(original_owned_hero_commands=bool(commands) and all(
            row['unit_code'] == 43 and row['unit_data'] == '11' and row['slot'] == 1
            and row['target'] in (16, 17) for row in commands),
        physical_animation_hits=bool(hits) and all(row['damage_type'] == 1 and
            row['previous_anim_time'] < (201, 202, 195)[next(start['index'] for start in
                engine['attacks']['results'] if start['event'] == 'start' and start['cast_guid'] == row['cast_guid'])]
            <= row['anim_time'] for row in hits),
        secondary_hits=any(len(row['victims']) > 1 and any(v['secondary'] and v['damage_sub_type'] == 7
            for v in row['victims']) for row in hits),
        no_controlled_damage=not engine['results'],
        receiver_completions=enters == len(done) and not any(errors.values()),
        collision_masks_unchanged=state['masks_unchanged'], two_kills=len(engine['deaths']) == 2,
        respawn_registry_empty=not engine['reborn'])
    lifecycle = []
    for index, death in enumerate(engine['deaths']):
        victim = death['victim']
        rows = {}
        for opcode, argument in ((253, 1), (461, 1), (248, 1), (251, 0), (249, 0), (247, 0)):
            selected = [(i, row) for i, row in enumerate(done)
                        if row['opcode'] == opcode and uid(row['args'][argument]) == victim]
            assert len(selected) == 1, ('missing or repeated receiver', victim, opcode, len(selected))
            rows[opcode] = selected[0]
        expected, carried = oracle.rewards(dict(level=death['level']), dict(guid=11),
            [dict(guid=guid) for guid in (12, 13, 14, 15)], first=index == 0)
        checks['reward_oracle_%s' % victim] = death['rewards'] == expected and carried == death['left_shangjin']
        checks['notification_order_%s' % victim] = list(i for i, row in rows.values()) == sorted(i for i, row in rows.values())
        checks['banner_%s' % victim] = rows[461][1]['args'][3]['event'] == death['events']
        reborn = rows[247][1]['args']
        checks['reborn_well_%s' % victim] = (reborn[1], round(reborn[2], 2)) == (501, 500.01)
        lifecycle.append(dict(victim=victim, death_tick=death['tick'], gold=death['gold'], exp=death['exp'],
            events=death['events'], rewards=death['rewards'],
            receiver_sequence=[dict(opcode=op, tick=row['tick']) for op, (_, row) in rows.items()]))
    initial = next(row for row in hits if row['tick'] == min(hit['tick'] for hit in hits))
    expected_damage = {16: oracle.damage(100, 79), 17: oracle.damage(100, 70)}
    checks['initial_damage_oracle'] = all(row['requested'] == expected_damage[row['victim']]
                                           for row in initial['victims'])
    record = dict(label=label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        passed=all(checks.values()), checks=checks, errors=errors,
        commands=commands, hits=len(hits), receivers=dict(entries=enters, completed=len(done)),
        lifecycle=lifecycle, fixture='two existing enemy heroes, source construction, x/z only',
        organic_attack=True, injected_damage=False,
        visual_review='Separate screenshot inspection, if present: visual-' + label + '.json',
        evidence_sha256={name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in (
            ('server_final', run / 'organic-final.json'), ('client_log', log),
            ('position_fixture', run / 'position-fixture.json'))}, persisted=False)
    output = PHASE / 'live' / ('verified-' + label + '.json')
    with output.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(passed=record['passed'], checks=checks, commands=len(commands),
                         hits=len(hits), receivers=record['receivers']), indent=2))
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('label')
    cli.add_argument('run', type=Path)
    cli.add_argument('log', type=Path)
    cli.add_argument('backup', type=Path)
    args = cli.parse_args()
    raise SystemExit(analyze(args.label, args.run, args.log, args.backup))
