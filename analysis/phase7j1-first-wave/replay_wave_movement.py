"""Exact comparisons and measured residuals for the new movement primitives."""
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('j1_fixture_pattern', ROOT / 'analysis/phase7j0-native-movement/replay_movement.py')
pattern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pattern)


def replay():
    oracle = json.loads((PHASE / 'native_wave_oracle.json').read_text())
    rows = []
    for entry in oracle['cases']:
        case = entry['case']
        combat, unit, runtime = pattern.fixture(*case['start'])
        unit.faction = case['mover_faction']
        unit.speed = case['speed']
        combat.wave_units[unit.guid] = unit
        combat.wave_sight = SimpleNamespace(masks={})
        combat.wave_sight.masks[unit.guid] = {unit.faction}
        observer = case.get('observer')
        other = None
        if observer:
            other = deepcopy(unit)
            other.guid += 1
            other.faction = observer['faction']
            other.x, other.z = observer['start']
            combat.units[other.guid] = other
            combat.wave_units[other.guid] = other
            combat.mapper_units[other.guid] = dict(x=other.x, z=other.z)
            combat.wave_sight.masks[other.guid] = {other.faction}
        move = combat.ai_movement
        events = {e['frame']: e for e in case['events']}
        errors, record_errors, worst, refused = [], [], 0., []
        previous_observer = None
        for frame in entry['frames']:
            if other is not None and previous_observer is not None and not case['name'].startswith('M5'):
                other.x, other.z = previous_observer['x'], previous_observer['z']
            event = events.get(frame['frame'])
            if event:
                kind = event['kind']
                if kind == 'move':
                    assert move.move_path(unit.guid, deepcopy(event['points'])), case['name']
                elif kind == 'target':
                    assert move.set_target(unit.guid, other.guid)
                elif kind == 'location':
                    assert move.move_to(unit.guid, event['x'], event['z'], event['distance'])
                elif kind == 'observer_move':
                    pass
                elif kind == 'two_move':
                    pair = [unit, other] if event['order'] == 'forward' else [other, unit]
                    for selected in pair:
                        assert move.move_path(selected.guid, [dict(x=30., z=selected.z)])
            records = dict(move.step(frame['dt']))
            native = frame['position']
            error = math.hypot(unit.x - native['x'], unit.z - native['z'])
            worst = max(worst, error)
            if error or unit.yaw != native['o']:
                errors.append(frame['frame'])
            expected = [pattern.packed(r, unit.guid if r['id'] == 900001 else other.guid)
                        for r in frame['records'].get(str(unit.faction), [])
                        if r['type'] in (1, 2) and (r['id'] == 900001 or
                            (case['name'].startswith('M5') and r['id'] == 900002))]
            actual = [r for r in records.get(unit.faction, []) if r[1] in (1, 2)]
            if actual != expected:
                record_errors.append(frame['frame'])
            previous_observer = frame.get('observer')
        rows.append(dict(case=case['name'], exact=not errors and not record_errors,
            position_mismatch_frames=errors, record_mismatch_frames=record_errors,
            max_position_error=worst, frames=len(entry['frames'])))
        rows[-1]['refused_observer_commands'] = refused
        combat.close()
    return dict(cases=rows, exact=sum(r['exact'] for r in rows), total=len(rows))


if __name__ == '__main__':
    result = replay()
    (PHASE / 'wave_movement_replay.json').write_text(json.dumps(result, indent=2) + '\n')
    for row in result['cases']:
        print(row['case'], row['exact'], row['max_position_error'],
              row['position_mismatch_frames'][:4], row['record_mismatch_frames'][:4])
