"""Seeded random live-domain sweep v9: ordered selection lifecycle and 1001 spl2 force landing.

Purpose: test whether the exact fixture models generalize to arbitrary root-map positions,
headings and unit layouts before any owner decision on a live operational domain.
Specs are generated from fixed seeds; forecasts are frozen before the session10 capture.
Selection cases without MoveTo are fully frozen. MoveTo cases are conditional on native
per-frame positions (C-PATH arrival is not part of this contract). Not owner approved.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import force_forecast_v7 as force_model
import selection_model_v8 as model
import selection_shapes_v9 as shapes

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
SESSION = HERE / 'private/session10'
CAPTURES = dict(selection=SESSION / 'phase7k0-b-selection-v9.json', force=SESSION / 'phase7k0-b-force-v9.json')
BUILDINGS = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'
FORCE_SEED, SELECTION_SEED = 97001, 97002
FORCE_CASES, SELECTION_CASES = 40, 24


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def buildings():
    return json.loads(BUILDINGS.read_text())


def terrain():
    return force_model.terrain(buildings())


def bounds(grid):
    lo = (grid.x_min + 3 * grid.cell_size, grid.z_min + 3 * grid.cell_size)
    hi = (grid.x_min + (grid.width - 3) * grid.cell_size, grid.z_min + (grid.height - 3) * grid.cell_size)
    return lo, hi


def clear_point(rng, grid, near=None, spread=0., integer=False):
    lo, hi = bounds(grid)
    for _ in range(10000):
        if near is None:
            x, z = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
        else:
            x, z = near[0] + rng.uniform(-spread, spread), near[1] + rng.uniform(-spread, spread)
        x, z = (float(round(x)), float(round(z))) if integer else (round(x, 3), round(z, 3))
        if lo[0] <= x <= hi[0] and lo[1] <= z <= hi[1] and grid.clear(x, z):
            return [x, z]
    raise ValueError('no clear point')


def force_specs(grid):
    rng = random.Random(FORCE_SEED)
    out = []
    for i in range(FORCE_CASES):
        out.append(dict(id='domain-force-%02d' % i, kind='force', start=clear_point(rng, grid),
                        heading=round(rng.uniform(-math.pi, math.pi), 6),
                        distance=round(rng.uniform(8., 64.), 3), source_spell=100121, speed_rate=0.5,
                        target_pos_offset=150.0, time_ms=400, yard_to_meter=0.1))
    return out


def selection_specs(grid):
    rng = random.Random(SELECTION_SEED)
    out = []
    ids = list(range(905000, 909000))
    rng.shuffle(ids)
    triples = [(3, 4), (4, 3), (5, 0), (0, 5), (-3, 4), (-4, 3), (3, -4), (4, -3), (-3, -4), (-4, -3),
               (-5, 0), (0, -5)]
    for i in range(SELECTION_CASES):
        center = clear_point(rng, grid, integer=True)
        moving = i % 2 == 1
        units = []

        def place():
            if rng.random() < .5:
                for _ in range(100):
                    k = rng.randint(2, 12)
                    dx, dz = rng.choice(triples)
                    x, z = center[0] + dx * k, center[1] + dz * k
                    if grid.clear(x, z) and [x, z] not in [u[2:] for u in units]:
                        return [x, z]
            return clear_point(rng, grid, center, 80.)

        for _ in range(rng.randint(6, 28)):
            units.append([ids.pop(), 2 if rng.random() < .75 else 1] + place())
        frames = []
        live = [u[0] for u in units]
        for _ in range(rng.randint(3, 8)):
            actions = []
            for _ in range(rng.randint(0, 3)):
                roll = rng.random()
                if roll < .45 and live:
                    actions.append(['transport', rng.choice(live)] + place())
                elif roll < .75 and moving and live:
                    actions.append(['moveto', rng.choice(live)] + clear_point(rng, grid, center, 60.))
                elif roll < .87 and len(live) > 3:
                    gid = rng.choice(live)
                    live.remove(gid)
                    actions.append(['remove', gid])
                else:
                    gid = ids.pop()
                    unit = [gid, 2 if rng.random() < .75 else 1] + place()
                    units.append(unit)
                    live.append(gid)
                    actions.append(['add'] + unit)
            queries = []
            for kind in ['circle', 'rectangle', 'fan']:
                qx, qz = (center if rng.random() < .5 else clear_point(rng, grid, center, 40.))
                if kind == 'circle':
                    args = [qx, qz, round(rng.uniform(20., 120.), 3), 0., 0.]
                elif kind == 'rectangle':
                    args = [qx, qz, round(rng.uniform(5., 60.), 3), round(rng.uniform(5., 40.), 3),
                            round(rng.uniform(-math.pi, math.pi), 6)]
                else:
                    args = [qx, qz, round(rng.uniform(20., 100.), 3), round(rng.uniform(-math.pi, math.pi), 6),
                            round(rng.uniform(.2, 1.6), 6)]
                queries.append([kind] + args)
            frames.append(dict(actions=actions, queries=queries))
        initial = units[:len(units) - sum(1 for f in frames for a in f['actions'] if a[0] == 'add')]
        out.append(dict(id='domain-selection-%02d' % i, center=center, moving=moving,
                        units=initial, frames=frames))
    return out


def replay(spec, observed=None):
    """Model output per frame; observed per-frame positions are required for MoveTo cases."""
    w = model.World()
    rows = buildings()
    for b in rows:
        m = b['mapper']
        w.add_building(m['id'], m['x'], m['z'], m['model_radius'])
    hostile_buildings = {b['mapper']['id'] for b in rows if b['mapper']['faction'] == 2}
    w.add_unit(900001, *spec['center'])
    faction = {}
    for gid, side, x, z in spec['units']:
        w.add_unit(gid, x, z)
        faction[gid] = side
    out = []
    for index, frame in enumerate(spec['frames']):
        for action in frame['actions']:
            if action[0] == 'transport':
                w.transport(action[1], action[2], action[3])
            elif action[0] == 'remove':
                w.remove_unit(action[1])
            elif action[0] == 'add':
                w.add_unit(action[1], action[3], action[4])
                faction[action[1]] = action[2]
        if spec['moving']:
            positions = {int(g): tuple(p) for g, p in observed['frames'][index]['positions'].items()}
            w.update(positions)
        else:
            w.update()
        hostile = {g for g in w.units if faction.get(g) == 2}
        out.append([shapes.aggregate(w, q[0], *q[1:], hostile_units=hostile,
                                     hostile_buildings=hostile_buildings) for q in frame['queries']])
    return out


def dependencies():
    files = [Path(__file__), HERE / 'selection_model_v8.py', HERE / 'selection_shapes_v9.py',
             HERE / 'selection_probe_v9.py', HERE / 'force_probe_v9.py', HERE / 'force_forecast_v7.py',
             HERE / 'force_model_v5.py', HERE / 'terrain_model_v4.py', HERE / 'circle_grid_v6.py',
             HERE / 'reference_models_v1.py', ROOT / 'server/combat_gateway/collision.py', BUILDINGS]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in files}


def predict():
    grid_model = terrain()
    force = [force_model.forecast(spec, grid_model) for spec in force_specs(grid_model.grid)]
    selection = []
    for spec in selection_specs(grid_model.grid):
        selection.append(dict(id=spec['id'], frozen=None if spec['moving'] else replay(spec)))
    return dict(native_sha256=NATIVE, pre_capture=True, owner_approved=False,
                seeds=dict(force=FORCE_SEED, selection=SELECTION_SEED), force=force,
                selection=selection, dependencies=dependencies())


def compare():
    frozen = json.loads((HERE / 'domain_predictions_v9.json').read_text())
    assert frozen['dependencies'] == dependencies(), 'dependency drift'
    assert predict() == frozen, 'candidate changed after freezing'
    grid_model = terrain()
    report = dict(owner_approved=False, capture_sha256={k: sha(v) for k, v in CAPTURES.items()},
                  predictions_sha256=sha(HERE / 'domain_predictions_v9.json'))
    data = json.loads(CAPTURES['force'].read_text())
    n = FORCE_CASES
    assert data['native_sha256'] == NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert not data['errors'] and len(data['cases']) == 2 * n
    strip = lambda row: {k: v for k, v in row.items() if k != 'repetition'}
    force_rows = []
    for row, want in zip(data['cases'][:n], frozen['force']):
        assert row['input'] == want['input']
        xz = y = 0.
        trans_errors = 0
        for actual, predicted in zip(row['frames'], want['frames']):
            pos = actual['position']
            xz = max(xz, abs(pos['x'] - predicted['x']), abs(pos['z'] - predicted['z']))
            y = max(y, abs(pos['y'] - predicted['y']))
            records, expected = actual['records']['1'], predicted['records']
            if len(records) != len(expected):
                trans_errors += 1
                continue
            for got, exp in zip(records, expected):
                trans_errors += set(got) != set(exp)
                trans_errors += sum(1 for k, v in exp.items() if k not in ('x1', 'z1') and got.get(k) != v)
                xz = max([xz] + [abs(got[k] - exp[k]) for k in ('x1', 'z1') if k in got])
        force_rows.append(dict(id=want['input']['id'], start_obstacle=row['start_obstacle'],
                               returns_true=all(v is True for v in row['returns'].values()),
                               branch_native=row['branch'], branch_exact=row['branch'] == want['branch'],
                               requested_exact=row['requested_destination'] == want['requested'],
                               landing_exact=row['resolved_destination'] == want['resolved'],
                               expression_exact=all(row['expression'][k] == v for k, v in want['expression'].items()),
                               frames=len(row['frames']), xz_residual=xz, y_residual=y, trans_errors=trans_errors,
                               within_v7_bounds=xz <= .000031 and y <= .000002 and trans_errors == 0))
    report['force'] = dict(cases=force_rows, identical_repetitions=all(
        strip(a) == strip(b) for a, b in zip(data['cases'][:n], data['cases'][n:])))
    data = json.loads(CAPTURES['selection'].read_text())
    n = SELECTION_CASES
    assert data['native_sha256'] == NATIVE and not data['errors'] and len(data['cases']) == 2 * n
    rows = []
    for spec, want, row in zip(selection_specs(grid_model.grid), frozen['selection'], data['cases'][:n]):
        assert row['input'] == spec
        native = [[q['members'] for q in f['queries']] for f in row['frames']]
        conditional = replay(spec, row)
        rows.append(dict(id=spec['id'], moving=spec['moving'], queries=sum(len(f) for f in native),
                         frozen_exact=None if want['frozen'] is None else want['frozen'] == native,
                         conditional_exact=conditional == native,
                         mismatches=[dict(frame=i, query=j, model=conditional[i][j], native=native[i][j])
                                     for i in range(len(native)) for j in range(len(native[i]))
                                     if conditional[i][j] != native[i][j]],
                         nonempty=sum(1 for f in native for q in f if q),
                         returns_true=all(v is True for v in row['returns'].values())))
    report['selection'] = dict(cases=rows, identical_repetitions=all(
        strip(a) == strip(b) for a, b in zip(data['cases'][:n], data['cases'][n:])))
    f, s = report['force']['cases'], report['selection']['cases']
    report['summary'] = dict(
        force_cases=len(f), force_clear_starts=sum(not r['start_obstacle'] for r in f),
        force_landing_exact=sum(r['landing_exact'] for r in f), force_branch_exact=sum(r['branch_exact'] for r in f),
        force_expression_exact=sum(r['expression_exact'] for r in f),
        force_within_v7_bounds=sum(r['within_v7_bounds'] for r in f),
        force_max_xz=max(r['xz_residual'] for r in f), force_max_y=max(r['y_residual'] for r in f),
        selection_cases=len(s), selection_queries=sum(r['queries'] for r in s),
        selection_nonempty=sum(r['nonempty'] for r in s),
        selection_frozen_exact=sum(1 for r in s if r['frozen_exact']),
        selection_frozen_total=sum(1 for r in s if r['frozen_exact'] is not None),
        selection_conditional_exact=sum(r['conditional_exact'] for r in s))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check', 'specs'])
    args = parser.parse_args()
    if args.mode == 'specs':
        grid = terrain().grid
        print(json.dumps(dict(force=len(force_specs(grid)), selection=len(selection_specs(grid)))))
    elif args.mode == 'freeze':
        assert not any(p.exists() for p in CAPTURES.values()), 'freeze before capture'
        with (HERE / 'domain_predictions_v9.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(predict(), indent=2) + '\n')
        print('Frozen v9 domain forecasts')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'domain_comparison_v9.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(json.dumps(json.loads(result)['summary'], indent=2))
