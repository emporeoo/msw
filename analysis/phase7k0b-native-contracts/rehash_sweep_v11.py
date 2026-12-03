"""v11: multi-mover captures discriminating the per-Update rehash and its order (REVIEW_v9 R9-1).

Each case registers tie-lattice units with shuffled ids, then issues 3-6 simultaneous MoveTo
commands at frame 0; movers share cells and cross cell boundaries. Every frame queries a
circle, rectangle and fan at the centre. Replays are conditional on native positions (C-PATH
is not part of this contract). Specs and variants are frozen before the session12 capture.
Not owner approved.
"""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
import selection_model_v8 as model
import selection_shapes_v9 as shapes

CAPTURE = HERE / 'private/session12/phase7k0-b-selection-v11.json'
SEED, CASES, FRAMES = 97011, 10, 30
VARIANTS = ['primary', 'registration-order', 'reverse-key-order', 'no-update-rehash']
TRIPLES = [(3, 4), (4, 3), (5, 0), (0, 5), (-3, 4), (-4, -3), (3, -4), (-5, 0), (0, -5), (4, -3)]


def specs():
    grid = v9.terrain().grid
    rng = random.Random(SEED)
    ids = list(range(910000, 912000))
    rng.shuffle(ids)
    out = []
    for i in range(CASES):
        center = v9.clear_point(rng, grid, integer=True)
        units = []
        for _ in range(rng.randint(8, 16)):
            for _ in range(200):
                r = rng.choice([5, 10, 15, 20, 25])
                dx, dz = rng.choice(TRIPLES)
                x, z = center[0] + dx * r / 5, center[1] + dz * r / 5
                if grid.clear(x, z) and [x, z] not in [u[2:] for u in units]:
                    break
            units.append([ids.pop(), 2 if rng.random() < .85 else 1, x, z])
        movers = rng.sample(units, rng.randint(3, 6))
        actions = [['moveto', m[0]] + v9.clear_point(rng, grid, center, 45.) for m in movers]
        frames = []
        for f in range(FRAMES):
            frames.append(dict(actions=actions if f == 0 else [], queries=[
                ['circle', center[0], center[1], 30., 0., 0.],
                ['rectangle', center[0], center[1], 25., 12., round(rng.uniform(-3.14, 3.14), 6)],
                ['fan', center[0], center[1], 35., round(rng.uniform(-3.14, 3.14), 6), 1.2]]))
        out.append(dict(id='rehash-%02d' % i, center=center, moving=True, units=units, frames=frames))
    return out


def rehash(world, positions, order):
    snapshot = dict(world.units)
    for guid, (x, z) in positions.items():
        world.units[guid] = (model.f32(x), model.f32(z), world.units[guid][2])
    for guid in order(world):
        old, new = snapshot[guid], world.units[guid]
        if any(model.changed(a, b) for a, b in zip(old, new)):
            world.unit_hash.remove(guid, *old)
            world.unit_hash.insert(guid, *new)


def replay(spec, observed, variant):
    w = model.World()
    rows = v9.buildings()
    for b in rows:
        m = b['mapper']
        w.add_building(m['id'], m['x'], m['z'], m['model_radius'])
    hostile_buildings = {b['mapper']['id'] for b in rows if b['mapper']['faction'] == 2}
    w.add_unit(900001, *spec['center'])
    side = {}
    for gid, faction, x, z in spec['units']:
        w.add_unit(gid, x, z)
        side[gid] = faction
    out = []
    for index, frame in enumerate(spec['frames']):
        positions = {int(g): tuple(p) for g, p in observed['frames'][index]['positions'].items()}
        if variant == 'primary':
            w.update(positions)
        elif variant == 'registration-order':
            rehash(w, positions, lambda world: list(world.registration))
        elif variant == 'reverse-key-order':
            rehash(w, positions, lambda world: sorted(world.units, reverse=True))
        else:  # positions move, hash entries stay where the units were registered
            rehash(w, positions, lambda world: [])
        hostile = {g for g in w.units if side.get(g) == 2}
        out.append([shapes.aggregate(w, q[0], *q[1:], hostile_units=hostile,
                                     hostile_buildings=hostile_buildings) for q in frame['queries']])
    return out


def frozen_record():
    deps = v9.dependencies()
    deps.update({p.relative_to(v9.ROOT).as_posix(): v9.sha(p)
                 for p in (Path(__file__), HERE / 'selection_probe_v11.py')})
    return dict(specs=specs(), variants=VARIANTS, owner_approved=False, dependencies=deps)


def compare():
    assert json.loads((HERE / 'rehash_frozen_v11.json').read_text()) == frozen_record(), 'drift after freeze'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and not data['errors']
    assert len(data['cases']) == 2 * CASES
    strip = lambda r: {k: v for k, v in r.items() if k != 'repetition'}
    rows = []
    for spec, row in zip(specs(), data['cases'][:CASES]):
        assert row['input'] == spec
        native = [[q['members'] for q in f['queries']] for f in row['frames']]
        moved = sum(1 for i in range(1, len(native)) if row['frames'][i]['positions'] != row['frames'][i - 1]['positions'])
        rows.append(dict(id=spec['id'], queries=sum(len(f) for f in native), frames_with_motion=moved,
                         returns_true=all(v is True for v in row['returns'].values()),
                         exact={v: replay(spec, row, v) == native for v in VARIANTS}))
    summary = {v: sum(r['exact'][v] for r in rows) for v in VARIANTS}
    summary.update(cases=CASES, queries=sum(r['queries'] for r in rows))
    return dict(owner_approved=False, capture_sha256=v9.sha(CAPTURE), cases=rows, summary=summary,
                identical_repetitions=all(strip(a) == strip(b)
                                          for a, b in zip(data['cases'][:CASES], data['cases'][CASES:])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists(), 'freeze before capture'
        with (HERE / 'rehash_frozen_v11.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(frozen_record(), indent=2) + '\n')
        print('Frozen v11 specs and variants')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'rehash_comparison_v11.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(json.dumps(json.loads(result)['summary'], indent=2))
