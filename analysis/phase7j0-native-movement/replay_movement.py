"""Compare production fixture movement to every preserved native trajectory and own record."""
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.mapper import MapperAssets
from server.combat_gateway.tests.test_movement import moving_session

_assets = None


def fixture(x=-442.0, z=-360.0):
    global _assets
    if _assets is None:
        _assets = MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps')
    start, startup, session, hall = moving_session()
    combat = startup.world.combat
    for lane in start.runtime.lanes.values():
        lane.assets = _assets
    target = combat.create_target(combat.context(11), x, z, 0.0)
    return combat, target, start.runtime


def packed(record, guid):
    row = [guid, record['type'], int(100 * record['x1']), int(100 * record['z1'])]
    if record['type'] == 1:
        row += [int(100 * record[k]) for k in ('x2', 'z2', 'x3', 'z3')]
        row.append(record['speed'])
    return row


def replay():
    oracle = json.loads((PHASE / 'native_movement_oracle.json').read_text())
    rows = []
    for entry in oracle['cases']:
        case = entry['case']
        combat, target, runtime = fixture(*case['start'])
        movement = combat.ai_movement
        observed = []
        errors = []
        current_frame = 0
        for kind, original in ((1, movement._walk), (2, movement._stop)):
            def traced(mover, original=original, kind=kind):
                unit = mover.unit
                fields = [unit.x, unit.z]
                if kind == 1:
                    fields += list(mover.points[mover.target])
                    fields += list(mover.points[min(mover.target + 1, len(mover.points) - 1)])
                observed.append((current_frame, kind, struct.pack('<%df' % len(fields), *fields)))
                return original(mover)
            setattr(movement, '_walk' if kind == 1 else '_stop', traced)
        events = {e['frame']: e for e in case['events']}
        expected_raw = []
        expected_records = 0
        for frame in entry['frames']:
            current_frame = frame['frame']
            event = events.get(current_frame)
            if event:
                if event['kind'] in ('move', 'repeat'):
                    assert movement.move_path(target.guid, deepcopy(event['points']))
                elif event['kind'] == 'stop':
                    assert movement.stop(target.guid)
                elif event['kind'] == 'remove':
                    combat.mapper_units.pop(target.guid)
                    movement.remove(target.guid)
            result = dict(movement.step(frame['dt']))
            position = frame['position']
            if position is None:
                actual = None if target.guid not in combat.mapper_units else (target.x, target.z)
                if actual is not None:
                    errors.append([current_frame, 'presence'])
            else:
                expected = struct.pack('<4f', *(position[k] for k in ('x', 'y', 'z', 'o')))
                actual = struct.pack('<4f', target.x, 0.0, target.z, target.yaw)
                if actual != expected:
                    errors.append([current_frame, 'position'])
            native = [r for r in frame['records'].get('2', []) if r['id'] == 900001 and r['type'] in (1, 2)]
            expected_records += len(native)
            if result.get(2, []) != [packed(r, target.guid) for r in native]:
                errors.append([current_frame, 'records'])
            for record in native:
                keys = ('x1', 'z1', 'x2', 'z2', 'x3', 'z3') if record['type'] == 1 else ('x1', 'z1')
                expected_raw.append((current_frame, record['type'], struct.pack('<%df' % len(keys), *(record[k] for k in keys))))
        if observed != expected_raw:
            errors.append(['all', 'raw source-used record floats'])
        rows.append(dict(case=case['name'], frames=len(entry['frames']), own_records=expected_records,
                         exact=not errors, errors=errors))
        combat.close()
    assert len(rows) == 11
    return dict(cases=rows, exact_cases=sum(r['exact'] for r in rows),
                total_cases=len(rows), own_records=sum(r['own_records'] for r in rows),
                complete_sight_parity=False, acceptance='OWNER_DECISIONS_ADDENDUM_v2.md')


if __name__ == '__main__':
    result = replay()
    if len(sys.argv) == 2:
        path = PHASE / ('movement-production-' + sys.argv[1] + '.json')
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['exact_cases'] == 11 else 1)
