"""Check immutable live economy evidence against the independent source-row oracle."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import struct
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import msgpack
from server.combat_gateway.tests.economy_oracle import ROWS, SalaryOracle
from server.combat_gateway.hero_select import notify_frame
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.framing import FrameParser

LABELS = ('before-salary', 'first-salary', 'level-2', 'level-3')
NAMES = {'NotifyTickTimeSync', 'NotifyAllUnitSalaryExp', 'NotifyUnitLevel',
         'NotifyUnitHealth', 'NotifyUnitMana', 'NotifySpellLvState'}


def frame(hexadecimal):
    parser = FrameParser()
    rows = parser.feed(bytes.fromhex(hexadecimal))
    parser.finish()
    assert len(rows) == 1
    return rows[0]


def canonical(value):
    if isinstance(value, msgpack.ExtType):
        assert value.code == 43
        return {'unit_guid': int(value.data)}
    if isinstance(value, (list, tuple)):
        return [canonical(item) for item in value]
    if isinstance(value, dict):
        return {str(key): canonical(item) for key, item in value.items()}
    return value


def initial_heroes(members):
    result = {}
    for member in members:
        guid = 10 + member['position']
        row = ROWS['heroes'][str(member['hero'])]
        raw = dict(org=row['attr']['org'], pct=row['attr']['pct'])
        state = dict(guid=guid, unit_id=member['hero'], human=member['type'] == 1,
            faction=member['faction'], gold=300, total_gold=300, exp=0, total_exp=0,
            level=1, spell_point=1)
        for current, name in (('health', 'max_health'), ('max_health', 'max_health'),
            ('mana', 'max_mana'), ('max_mana', 'max_mana'),
            ('attack_damage', 'atk_damage'), ('attack_speed', 'atk_speed')):
            state[current] = SalaryOracle.value(raw, name)
        result[guid] = SimpleNamespace(**state)
    return result


def check(run):
    observations = {label: json.loads((run / ('observation-' + label + '.json')).read_text())
                    for label in LABELS}
    assert all(row['captured'] for row in observations.values())
    members = json.loads((run / 'hero_selection.json').read_text())['members']
    assert len(members) == 10 and sum(row['type'] == 1 for row in members) == 1
    assert next(row for row in members if row['type'] == 1)['hero'] == 1001
    oracle = SalaryOracle(initial_heroes(members))
    expected, growth_frames, states = [], [], {}
    for tick in range(1000, 161001, 1000):
        salary, paid = oracle.grant(1000, tick)
        combined = []
        if paid:
            events, combined = salary
            expected.extend((name, packet.encode().hex(), list(scope)) for scope, name, packet in events)
        rows = [[guid, int(hero['gold']*100), int(hero['total_gold']*100), 0, 0]
                for guid, hero in oracle.heroes.items()]
        expected.append(('NotifyTickTimeSync', notify_frame(tick, rows, False, 1, 235).encode().hex(), ['ALL']))
        if combined:
            growth_frames.append(notify_frame(combined, 261).encode().hex())
        if tick in (38000, 39000, 89000, 161000):
            states[tick] = dict(oracle.heroes[11])
    summaries = []
    for label, due in zip(LABELS, (38000, 39000, 89000, 161000)):
        observation = observations[label]
        state = observation['server_state']
        assert state['tick'] == state['due'] == due
        for key, actual in state['hero'].items():
            assert actual == states[due][key], (label, key, actual, states[due][key])
        assert state['salary_phases'] == max(0, due//1000-38)
        summaries.append(dict(label=label, due_tick=due, actual_tick=state['tick'],
            authoritative={key:state['hero'][key] for key in ('level','gold','exp','total_exp','health','max_health','mana')},
            capture_start_delay_ms=observation['capture_started_monotonic_ms']-state['snapshot_monotonic_ms'],
            capture_duration_ms=observation['capture_finished_monotonic_ms']-observation['capture_started_monotonic_ms']))
    last = observations['level-3']['server_state']
    actual = [(row['name'], row['hex'], row['scope']) for row in last['journal'] if row['name'] in NAMES]
    assert actual == expected, 'independent economy payload/scope/order mismatch'
    mods = [row['hex'] for row in last['journal'] if row['name'] == 'NotifyCombineUnitMod']
    assert len(growth_frames) == 2
    assert all(mods.count(value) == 1 for value in growth_frames), 'growth flush bytes/count mismatch'
    other_mods = [value for value in mods if value not in growth_frames]
    for value in other_mods:
        decoded = unpack(frame(value))
        assert decoded[-1] == 261
        assert all(guid == 11 and all(mod[0] == 14 for mod in values) for guid, values in decoded[0]), 'unexpected non-economy mod'
    delivered = last['delivered']
    journal_packets = [row['hex'] for row in last['journal'] if row['name'] in NAMES or row['name']=='NotifyCombineUnitMod']
    delivered_packets = [row['hex'] for row in delivered]
    initial = unpack(frame(delivered_packets[0]))
    assert initial[-1] == 235 and initial[0] == 0 and initial[2] is True
    assert delivered_packets[1:] == journal_packets, 'journal is not the actual ordered send sequence'
    runtime = run / 'final-runtime.txt'
    epoch = (run.parent / 'device-economy1/epoch.txt').read_text().strip()
    log = runtime.read_text(errors='replace').rsplit('PHASE7G2B_EPOCH '+epoch, 1)[1]
    enters = [json.loads(line.split('PHASE7G2B_RECV_ENTER ', 1)[1]) for line in log.splitlines() if 'PHASE7G2B_RECV_ENTER ' in line]
    completed = [json.loads(line.split('PHASE7G2B_RECV_DONE ', 1)[1]) for line in log.splitlines() if 'PHASE7G2B_RECV_DONE ' in line]
    assert len(enters) == len(completed), 'receiver did not complete every tracked handler'
    assert [row['opcode'] for row in enters] == [row['opcode'] for row in completed]
    sent_args = [canonical(unpack(frame(row['hex']))) for row in delivered]
    assert [row['args'] for row in completed[:len(delivered)]] == sent_args, 'client receipt bytes/order differ from sends'
    assert log.count('PHASE7G2B_OBSERVER_ERROR') == log.count('Traceback (most recent call last)') == 0
    for due, summary in zip((38000,39000,89000,161000), summaries):
        received = [row for row in completed if row['opcode']==235 and row['args'][0]==due]
        assert len(received) == 1
        row = received[0]
        for key in ('level','gold','exp','total_exp'):
            assert row['main'][key] == states[due][key], (due,key,'client state mismatch')
        for key in ('health', 'max_health', 'mana'):
            expected_float32 = struct.unpack('<f', struct.pack('<f', states[due][key]))[0]
            assert row['main'][key] == expected_float32, (due,key,'client float32 mismatch')
        summary['original_handler_completed'] = True
        summary['client_tick_at_handler'] = row['tick']
        summary['client_server_tick_field'] = row['server_tick']
        summary['client_main'] = row['main']
    server_events = [json.loads(line) for line in (run/'events.jsonl').read_text().splitlines()]
    stop = json.loads((run/'run.json').read_text())['stop_reason']
    requests = [row['request'] for row in server_events if row['event']=='gameplay_request']
    assert not any(row.get('opcode') in (489,297,516,124) for row in requests)
    bad = [row['event'] for row in server_events if 'error' in row['event'].lower()]
    assert not bad, bad
    assert stop == 'gameplay_active', stop
    entry = next(row for row in server_events if row['event']=='gameplay_entry_sent')
    closed = next(row for row in server_events if row['event']=='combat_disconnected')
    assert closed['reason'] == 'boundary_close'
    wall_duration = closed['elapsed_ms'] - entry['elapsed_ms']
    gameplay = json.loads((run/'gameplay.json').read_text())
    assert gameplay['total_tick'] == 180000
    assert gameplay['dropped_frames'] == gameplay['dropped_ms'] == 0
    return dict(passed=True, evidence_tier='One original client, ordinary 180 s combat boundary',
        source_oracle='Literal-derived rows and independent SalaryOracle, not production economy methods',
        milestones=summaries, source_exact_economy_packets=len(expected),
        source_exact_growth_flushes=2, preexisting_fountain_speed_mods=len(other_mods),
        original_receiver_completed=len(completed), correlated_delivered_prefix=len(delivered),
        receiver_observer_protocol_reference_errors=0, stop_reason=stop,
        combat_boundary_close_wall_ms=wall_duration, final_logical_tick=gameplay['total_tick'],
        dropped_frames=0, dropped_ms=0,
        no_attack_grant_timejump_or_cutoff_extension=True,
        tracked_client_opcodes=dict(Counter(row['opcode'] for row in completed)),
        client_runtime_sha256=hashlib.sha256(runtime.read_bytes()).hexdigest(),
        limitations=['Regen remains source/test tier.',
            'Still images do not timestamp transient SFX. Owner observations are recorded separately.',
            'Some non-sync handler snapshots have a null sync_server_tick_time; all four 235 handlers contain the expected server tick.',
            'Receiver correlation covers the complete delivered prefix through 161000; later tracked handlers are counted and checked for errors.'])


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label')
    args = cli.parse_args()
    assert args.label.isalnum() or all(ch.isalnum() or ch=='-' for ch in args.label)
    destination = OUT / ('economy-live-'+args.label+'.json')
    assert not destination.exists()
    try:
        result = check(OUT.parent / 'private/continuation/economy1')
    except Exception as error:
        result = dict(passed=False, error=type(error).__name__, detail=str(error))
    result['timestamp_utc'] = datetime.now(timezone.utc).isoformat()
    destination.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
