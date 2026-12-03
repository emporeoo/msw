"""Freeze v8 ordered-selection lifecycle predictions before capture; compare without refitting.

Primary candidate (static trace): Update rehash in unit-map key order, SimpleTransport
rehashes immediately, units are pushed before buildings, 256-unit traversal cap.
Alternatives are frozen beside it so the capture can discriminate them.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import selection_model_v8 as model

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
CAPTURE = HERE / 'private/session9/phase7k0-b-selection-v8.json'
BUILDINGS = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'
HYPOTHESES = {
    'primary': dict(update_order='key', transport='immediate', buildings_first=False),
    'registration-update-order': dict(update_order='registration', transport='immediate',
                                      buildings_first=False),
    'deferred-transport': dict(update_order='key', transport='deferred', buildings_first=False),
    'buildings-first': dict(update_order='key', transport='immediate', buildings_first=True),
    'no-unit-cap': dict(update_order='key', transport='immediate', buildings_first=False,
                        unit_cap=10 ** 9),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def specs():
    s = [-325., -325.]
    ties = dict(moveto=[(901043, -300., -325.), (901013, -325., -315.), (901037, -335., -325.),
                        (901019, -325., -350.)],
                transport=[(901013, -325., -315.), (901037, -335., -325.), (901043, -315., -125.),
                           (901019, -325., -525.)])
    moves = [[901043, -315., -325.], [901019, -325., -335.]]
    mixed = [[902003, 111., 201.], [902001, 171., 141.], [902005, 147., 189.], [902004, 111., 111.],
             [902002, 75., 189.]]
    offsets = [8., 13., 18., 23., 28., 33., 38., 43.]
    per_cell = [(dx, dz) for dz in offsets for dx in offsets] + [(44., 7.)]
    cap = []
    for i, (dx, dz) in enumerate(per_cell):
        for sx, sz in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            cap.append([903000 + len(cap), -300. + sx * dx, -300. + sz * dz])
    return [
        dict(id='moveto-key-order', kind='moveto', center=s, radius=40., frames=40,
             units=[list(u) for u in ties['moveto']], moves=moves),
        dict(id='transport-timing', kind='transport', center=s, radius=40.,
             units=[list(u) for u in ties['transport']], moves=moves),
        dict(id='mixed-normal', kind='static', center=[111., 141.], radius=70., units=mixed),
        dict(id='mixed-reverse', kind='static', center=[111., 141.], radius=70., units=mixed,
             reverse=True),
        dict(id='unit-cap-260', kind='static', center=[-300., -300.], radius=200., units=cap),
    ]


def world(spec, hypothesis):
    w = model.World(update_order=hypothesis['update_order'], transport=hypothesis['transport'])
    rows = json.loads(BUILDINGS.read_text())
    for b in (list(reversed(rows)) if spec.get('reverse') else rows):
        m = b['mapper']
        w.add_building(m['id'], m['x'], m['z'], m['model_radius'])
    w.add_unit(900001, *spec['center'])
    for gid, x, z in spec['units']:
        w.add_unit(gid, x, z)
    hostile_buildings = {b['mapper']['id'] for b in rows if b['mapper']['faction'] == 2}
    hostile_units = {u[0] for u in spec['units']}
    query = lambda: w.circle(spec['center'], spec['radius'], hostile_units, hostile_buildings,
                             hypothesis['buildings_first'],
                             hypothesis.get('unit_cap', model.UNIT_CAP))
    return w, query


def predict_case(spec, hypothesis):
    w, query = world(spec, hypothesis)
    if spec['kind'] == 'moveto':
        # Frozen assumption: both movers arrive exactly on the same frame.
        w.update({gid: (x, z) for gid, x, z in spec['moves']})
        return dict(final=query())
    if spec['kind'] == 'transport':
        for gid, x, z in spec['moves']:
            w.transport(gid, x, z)
        before = query()
        w.update()
        return dict(before_update=before, after_update=query())
    return dict(initial=query())


def replay_moveto(spec, observed, hypothesis):
    """Conditional replay: native per-frame mover positions, model hash lifecycle."""
    w, query = world(spec, hypothesis)
    out = []
    for frame in range(spec['frames']):
        w.update({int(g): tuple(p) for g, p in observed['positions'][str(frame)].items()})
        out.append(query())
    return out


def predict():
    files = [HERE / 'selection_model_v8.py', HERE / 'selection_probe_v8.py', Path(__file__),
             ROOT / 'server/combat_gateway/collision.py', BUILDINGS,
             HERE / 'sight-export-spatial-update-v8.json', HERE / 'sight-export-spatial-rehash-v8.json',
             HERE / 'sight-export-aggregate-order.json']
    cases = []
    for spec in specs():
        cases.append(dict(id=spec['id'], hypotheses={name: predict_case(spec, h)
                                                     for name, h in HYPOTHESES.items()}))
    return dict(native_sha256=NATIVE, pre_capture=True, owner_approved=False, cases=cases,
                dependencies={p.relative_to(ROOT).as_posix(): sha(p) for p in files})


def compare():
    frozen = json.loads((HERE / 'selection_predictions_v8.json').read_text())
    for name, digest in frozen['dependencies'].items():
        assert sha(ROOT / name) == digest, 'dependency drift: ' + name
    assert {k: v for k, v in predict().items()} == frozen, 'candidate changed after freezing'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert not data['errors'] and len(data['cases']) == 2 * len(specs())
    n = len(specs())
    strip = lambda row: {k: v for k, v in row.items() if k != 'repetition'}
    identical = all(strip(a) == strip(b) for a, b in zip(data['cases'][:n], data['cases'][n:]))
    returns = sorted({repr(v) for row in data['cases'] for v in row['returns'].values()})
    report = []
    for spec, expected, row in zip(specs(), frozen['cases'], data['cases'][:n]):
        assert row['input'] == spec and expected['id'] == spec['id']
        q = row['queries']
        if spec['kind'] == 'moveto':
            observed = dict(final=q[-1]['sorted'])
            final_positions = row['positions'][str(spec['frames'] - 1)]
            arrived = {str(g): [x, z] for g, x, z in spec['moves']} == final_positions
            conditional = {name: replay_moveto(spec, row, h) == [r['sorted'] for r in q]
                           for name, h in HYPOTHESES.items()}
            extra = dict(exact_arrival=arrived, conditional_all_frames=conditional,
                         arrival_frames={g: min(int(f) for f, p in row['positions'].items()
                                                 if p[g] == final_positions[g]) for g in final_positions})
        elif spec['kind'] == 'transport':
            observed = dict(before_update=q[0]['sorted'], after_update=q[1]['sorted'])
            extra = dict(positions=row['positions'])
        else:
            observed = dict(initial=q[0]['sorted'])
            extra = dict(registered_exact=all(row['positions']['registered'][str(g)] == [x, z]
                                              for g, x, z in spec['units']))
        extra['unsorted_equals_sorted'] = all(r['unsorted'] == r['sorted'] for r in q)
        report.append(dict(id=spec['id'], observed=observed,
                           matches={name: value == observed for name, value in expected['hypotheses'].items()},
                           **extra))
    return dict(unique_cases=n, repetitions=2, identical_repetitions=identical, native_returns=returns,
                capture_sha256=sha(CAPTURE), predictions_sha256=sha(HERE / 'selection_predictions_v8.json'),
                cases=report, owner_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists(), 'predictions must be frozen before capture'
        with (HERE / 'selection_predictions_v8.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(predict(), indent=2) + '\n')
        print('Frozen', len(specs()), 'v8 cases before capture')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'selection_comparison_v8.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(result)
