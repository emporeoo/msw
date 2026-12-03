"""v12: the two fixed recall destinations (faction wells), native IsObstacle/GetNearestPoint2/GetHeight.

Recall teleports to ``well.position`` through ``Action_Teleport``, which snaps an obstacle
point with GetNearestPoint2(radius 100). Both points are fixed, so this is a finite exact
fixture for 7K-1A recall, not a geometry generalization. Forecast frozen before session13.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
from server.combat_gateway import hero_lifecycle

CAPTURE = HERE / 'private/session13/phase7k0-b-wells-v12.json'


def k0_nearest():
    spec = importlib.util.spec_from_file_location('k0_reference', ROOT / 'analysis/phase7k0-kit-contract/reference_models.py')
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / 'analysis/phase7k0-kit-contract'))
    spec.loader.exec_module(module)
    return module.nearest


def specs():
    return [[faction, *hero_lifecycle.well_position(faction)] for faction in (1, 2)]


def forecast():
    terrain = v9.terrain()
    nearest = k0_nearest()
    out = []
    for faction, x, z in specs():
        point = nearest(terrain.grid, x, z, 100.)
        out.append(dict(input=[faction, x, z], height=terrain.sample(x, z),
                        is_obstacle=not terrain.grid.clear(x, z), nearest=point,
                        nearest_height=terrain.sample(point['x'], point['z']) if point else None))
    deps = {p.relative_to(ROOT).as_posix(): v9.sha(p) for p in (
        Path(__file__), HERE / 'wells_probe_v12.py', ROOT / 'server/combat_gateway/hero_lifecycle.py',
        ROOT / 'analysis/phase7k0-kit-contract/reference_models.py')}
    deps.update(v9.dependencies())
    return dict(specs=specs(), forecast=out, owner_approved=False, dependencies=deps)


def compare():
    assert json.loads((HERE / 'wells_frozen_v12.json').read_text()) == forecast(), 'drift after freeze'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and not data['errors']
    rows = data['cases']
    assert len(rows) == 4
    strip = lambda r: {k: v for k, v in r.items() if k != 'repetition'}
    out = []
    for want, got in zip(forecast()['forecast'], rows[:2]):
        assert got['input'] == want['input'] and got['add'] is True
        out.append(dict(input=want['input'], native=strip(got), forecast=want,
                        height_exact=got['height'] == want['height'],
                        is_obstacle_matches=got['is_obstacle'] == want['is_obstacle'],
                        nearest_exact=(got['nearest'] or None) == want['nearest'] if got['is_obstacle'] else None))
    return dict(cases=out, identical_repetitions=all(strip(a) == strip(b) for a, b in zip(rows[:2], rows[2:])),
                capture_sha256=v9.sha(CAPTURE), owner_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists()
        with (HERE / 'wells_frozen_v12.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(forecast(), indent=2) + '\n')
        print(json.dumps(forecast()['forecast'], indent=1))
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'wells_comparison_v12.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(result)
