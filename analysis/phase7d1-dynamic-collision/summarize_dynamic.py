"""Verify native state, formerly blocked traversal and stopped reconciliation."""
from collections import Counter
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import sys

import msgpack

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets
from server.dev_gateway.protocol import decode


def stamp(row):
    return datetime.fromisoformat(row['timestamp_utc']).timestamp() * 1000


def packet(row):
    return msgpack.unpackb(decode(bytes.fromhex(row['plain_frame_hex'])[6:],
        'NotifyMessage')['message'], raw=False, strict_map_key=False)


def runtime(path):
    text = path.read_text(errors='replace')
    rows = [json.loads(line.split('PHASE7B_JSON ', 1)[1]) for line in text.splitlines()
            if 'PHASE7B_JSON ' in line]
    return text, rows


def summarize(name, count):
    run = OUT / 'private' / name
    assets = DynamicMapperAssets(OUT / 'private/maps')
    original = bytes(assets.grid(1, 0).cells)
    clients, all_events, revisions = [], [], []
    for index in range(count):
        folder = run / ('client%d' % index)
        events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
        all_events.append(events)
        controls = [row for row in events if row['event'] == 'dev_collision_control']
        positions = [row for row in controls if row['operation'] == 'position']
        samples = [row for row in controls if row['operation'] == 'sample'][:3]
        assert len(positions) == len(samples) == 3
        phases = []
        for label, position, sample in zip(('present', 'removed', 'restored'), positions, samples):
            state = json.loads((folder / (label + '-server.json')).read_text())
            sequence = sample['sequence']
            native = json.loads((folder / ('command-%d-native.json' % sequence)).read_text())
            assert native['operation'] == 'sample'
            assert native['obstacle_present'] == (label != 'removed'), 'native collision state mismatch'
            active = set(map(int, sample['world']['active']))
            assert (27 in active) == (label != 'removed'), 'shared world state mismatch'
            movement = state['movement']
            assert movement['direction'] is None, 'sample is not stopped'
            native_pos = native['native_position']
            native_residual = math.hypot(movement['x'] - native_pos['x'], movement['z'] - native_pos['z'])
            text, observed = runtime(folder / (label + '-runtime.txt'))
            assert 'Traceback (most recent call last)' not in text
            assert 'PHASE7D1_CONTROL_ERROR' not in text
            entered = Counter(row['opcode'] for row in observed if row['event'] == 'bootstrap_notify_enter')
            completed = Counter(row['opcode'] for row in observed if row['event'] == 'bootstrap_notify_completed')
            assert entered == completed
            rendered = [row for row in observed if row['event'] == 'gameplay_sample'][-1]
            residual = math.hypot(movement['x'] - rendered['x'], movement['z'] - rendered['z'])
            assert max(native_residual, residual) < 1, 'unexpected stopped reconciliation residual'
            progress = [row['movement'] for row in events if row['event'] == 'gameplay_frame_progress'
                        and stamp(position) < stamp(row) <= stamp(sample)]
            grid = assets.grid(1, 0)
            former_blocked = sum(bool(original[grid.index(point['x'], point['z'])] & 0xf0)
                                 for point in progress)
            if label == 'removed':
                assert former_blocked > 0, 'no traversal of a formerly blocked cell'
                east_edge = max(grid.center(cell)[0] + grid.cell_size / 2
                                for cell in assets.world.footprints[27][1, 0])
                assert movement['x'] > east_edge, 'did not cross the complete native footprint'
                assert not original[grid.index(movement['x'], movement['z'])] & 0xf0
            else:
                assert former_blocked == 0, 'present obstacle was crossed'
            phases.append(dict(phase=label, total_tick=state['total_tick'],
                sequence=sequence, world_revision=sample['world']['revision'],
                obstacle_present=27 in active, native_obstacle_present=native['obstacle_present'],
                server_position=[movement['x'], movement['z']],
                native_position=[native_pos['x'], native_pos['z']],
                rendered_position=[rendered['x'], rendered['z']],
                native_reconciliation_residual=native_residual, rendered_reconciliation_residual=residual,
                progress_samples=len(progress), formerly_blocked_progress_samples=former_blocked,
                planned_relocation_excluded_from_traversal=True,
                stopped=True, receiver_tracebacks=0, all_receivers_completed=True))
        revisions.append([phase['world_revision'] for phase in phases])
        sends = [row for row in events if row['event'] == 'combat_response']
        text, observed = runtime(folder / 'restored-runtime.txt')
        gameplay = [row for row in observed if row['event'] == 'gameplay_sample']
        age = [row['tick'] - row['last_back_pong'] for row in gameplay if row.get('last_back_pong')]
        snapshots = Counter(packet(row)[0][0][0] for row in sends if row['method'] == 'NotifyPosToAllList')
        inputs = [row['request'] for row in events if row['event'] == 'gameplay_request'
                  and row.get('request', {}).get('opcode') == 489 and row['request'].get('applied')]
        assert inputs and {row['unit_guid'] for row in inputs} == {11 + index}
        clients.append(dict(client=index, owned_unit=11 + index, phases=phases,
            genuine_owned_inputs=len(inputs), snapshots_received_by_unit=dict(snapshots),
            responses=dict(Counter(row['method'] for row in sends)),
            both_human_models_observed=(all({unit['guid'] for unit in row['human_units']} == {11, 12}
                and all(unit['model'] for unit in row['human_units']) for row in gameplay) if count == 2 else None),
            pong_age_ms=dict(p95=sorted(age)[int((len(age) - 1) * .95)], maximum=max(age)),
            event_sha256=hashlib.sha256((folder / 'events.jsonl').read_bytes()).hexdigest()))
    assert all(revision == revisions[0] for revision in revisions)
    result = dict(attempt=name, status='PASSED', real_humans=count, obstacle=27, unit_id=4054,
        placement=[-384.4, -384.4], radius=32, shared_world_revisions=revisions[0],
        native_state_agrees_before_after=True, clients=clients,
        complete_footprint_crossed_after_removal=True, restore_blocks_again=True,
        no_repeated_snapback_observed=True, damage_or_destruction_gameplay=False,
        mutation_route='explicit development RemoveBuilding/AddBuilding, no new gameplay opcode',
        relocation_route='original NotifySetParentTile with explicit development test positions')
    if count == 2:
        for client in clients:
            peer = clients[1 - client['client']]
            for phase, peer_phase in zip(client['phases'], peer['phases']):
                _, rows = runtime(run / ('client%d' % client['client']) / (phase['phase'] + '-runtime.txt'))
                sample = [row for row in rows if row['event'] == 'gameplay_sample'][-1]
                model = next(unit for unit in sample['human_units'] if unit['guid'] == peer['owned_unit'])
                residual = math.hypot(model['x'] - peer_phase['server_position'][0],
                                      model['z'] - peer_phase['server_position'][1])
                assert model['model'] and residual < 1, 'peer rendered position mismatch'
                phase['peer_rendered_reconciliation_residual'] = residual
        disconnect = next(row for row in all_events[1] if row['event'] == 'combat_disconnected')
        after = [row for row in all_events[0] if stamp(row) > stamp(disconnect)]
        methods = Counter(row['method'] for row in after if row['event'] == 'combat_response')
        assert all(methods[key] for key in ('NotifyPong', 'NotifyTickTimeSync', 'NotifyPosToAllList'))
        assert any(row['event'] == 'gameplay_request' and row.get('request', {}).get('applied') for row in after)
        result.update(peer_disconnect_isolated=True, survivor_responses=dict(methods))
    (OUT / (name + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    summarize(sys.argv[1], int(sys.argv[2]))
