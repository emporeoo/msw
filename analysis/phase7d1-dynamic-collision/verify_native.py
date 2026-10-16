"""Report exact errors and path coverage without relaxing the native comparison."""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import MapGrid, StaticMapper
from server.combat_gateway.mapper import MapperAssets, DATA


class MeasuredMapper(StaticMapper):
    def __init__(self, *args):
        super().__init__(*args)
        self.counts = Counter()

    def _correct_position(self, distance):
        self.counts['correction_%d' % distance] += 1
        return super()._correct_position(distance)

    def _step(self, angle, distance):
        before = self.x, self.z
        self.counts['substeps'] += 1
        result = super()._step(angle, distance)
        if before == (self.x, self.z):
            self.counts['stationary_substeps'] += 1
        return result


def compare():
    assets = MapperAssets(OUT.parent / 'phase7c9-collision-replication/private/maps')
    path = OUT / 'private/oracle.json'
    rows = json.loads(path.read_text())
    inputs = json.loads((OUT / 'native_oracle_inputs.json').read_text())
    assert [row['case'] for row in rows] == inputs, 'stale oracle inputs'
    original_path = MapGrid.steering_path
    current = None

    def measured_path(grid, *args):
        result = original_path(grid, *args)
        current.counts['path_searches'] += 1
        current.counts['path_waypoints_%d' % len(result)] += 1
        return result

    MapGrid.steering_path = measured_path
    results, classes = [], defaultdict(Counter)
    for row in rows:
        case = row['case']
        current = mapper = MeasuredMapper(assets.grid(case['faction'], 0), *case['start'], case['speed'])
        errors, first = [], None
        if 'error' in row:
            result = dict(name=case['name'], kind=case['kind'], native_error=row['error'], failed=True)
        else:
            controls = {control['frame']: control['angle'] for control in case.get('controls', [])}
            angle = case['angle']
            replacement_error = None
            for index, expected in enumerate(row['positions']):
                elapsed = (index + 1) * 1000 // 15
                if case.get('layers') and elapsed in (1000, 7000):
                    try:
                        mapper.set_grid(assets.grid(case['faction'], 3 if elapsed == 1000 else 0))
                    except ValueError as error:
                        replacement_error = dict(frame=index, error=str(error))
                        break
                if index in controls:
                    angle = controls[index]
                    if angle is not None:
                        mapper.reset_trace()
                if angle is not None:
                    if case['reset']:
                        mapper.reset_trace()
                    mapper.step(angle, elapsed - index * 1000 // 15)
                error = math.hypot(mapper.x - expected['x'], mapper.z - expected['z'])
                errors.append(error)
                if error and first is None:
                    first = dict(frame=index, expected=expected, actual=dict(x=mapper.x, z=mapper.z), error=error)
            assert len(errors) == case['frames'] or replacement_error is not None
            result = dict(name=case['name'], kind=case['kind'], positions=len(errors),
                maximum_error=max(errors), mismatched_positions=sum(error != 0 for error in errors),
                first_mismatch=first, replacement_error=replacement_error,
                failed=any(errors) or replacement_error is not None, branches=dict(mapper.counts))
        results.append(result)
        key = '%s/f%d/s%s' % (case['kind'], case['faction'], case['speed'])
        classes[key]['cases'] += 1
        classes[key]['failed_cases'] += result['failed']
        classes[key]['positions'] += len(errors)
        classes[key]['mismatched_positions'] += result.get('mismatched_positions', 0)
        classes[key].update(mapper.counts)
    MapGrid.steering_path = original_path
    record = dict(native_sha256=DATA['native_sha256'],
        oracle_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        native_mode='exact client ARM64 RUN_ENV_SERVER', original_dedicated_server_tested=False,
        cases=len(results), positions=sum(row.get('positions', 0) for row in results),
        maximum_position_error=max(row.get('maximum_error', 0) for row in results),
        failed_cases=sum(row['failed'] for row in results), tolerance=0,
        classes=dict(classes), results=results)
    (OUT / 'native_oracle_validation.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({key: value for key, value in record.items() if key not in ('results', 'classes')}))
    return record['failed_cases'] == 0


if __name__ == '__main__':
    raise SystemExit(0 if compare() else 1)
