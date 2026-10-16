"""Compare exact native before/after movement with one shared dynamic registry."""
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import StaticMapper
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets


if __name__ == '__main__':
    assets = DynamicMapperAssets(OUT / 'private/maps')
    path = OUT / 'private/mutation-oracle.json'
    rows = json.loads(path.read_text())
    assert [row['case'] for row in rows] == json.loads((OUT / 'mutation_oracle_inputs.json').read_text())
    results = []
    for row in rows:
        case = row['case']
        assets.world.remove(27)
        if case['state'] != 'removed':
            assets.world.add(27)
        mapper = StaticMapper(assets.grid(case['faction'], 0), *case['start'], case['speed'])
        errors, first = [], None
        if 'error' in row:
            results.append(dict(name=case['name'], native_error=row['error'], failed=True))
            continue
        for index, expected in enumerate(row['positions']):
            for mutation in case.get('mutations', []):
                if mutation['frame'] == index:
                    if mutation['operation'] == 'remove':
                        assets.world.remove(27)
                    else:
                        assets.world.add(27)
            mapper.step(case['angle'], (index + 1) * 1000 // 15 - index * 1000 // 15)
            error = math.hypot(mapper.x - expected['x'], mapper.z - expected['z'])
            errors.append(error)
            if error and first is None:
                first = dict(frame=index, expected=expected, actual=[mapper.x, mapper.z])
        results.append(dict(name=case['name'], state=case['state'], kind=case['kind'],
            faction=case['faction'], speed=case['speed'], positions=len(errors),
            maximum_error=max(errors), first_mismatch=first, failed=any(errors),
            final=[mapper.x, mapper.z], final_trace_length=len(mapper.path)))
    result = dict(cases=len(rows), positions=sum(row.get('positions', 0) for row in results),
        maximum_error=max(row.get('maximum_error', 0) for row in results),
        failed_cases=sum(row['failed'] for row in results), tolerance=0, obstacle=27,
        native_sha256=assets.buildings and json.loads((OUT / 'arm64_dynamic_obstacle_target.json').read_text())['source_sha256'],
        oracle_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        mutation_boundary='RemoveBuilding/AddBuilding plus explicit InitUnitTrace on mutation',
        states=['present', 'removed', 'restored', 'midrun remove/restore'], results=results)
    (OUT / 'native_mutation_movement_validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'results'}))
    raise SystemExit(1 if result['failed_cases'] else 0)
