"""v10: FRIENDLY and BOTH faction flags over the frozen v9 random selection layouts.

Static candidate (a3266c/a318d0/a324a0 and building callbacks): flag mode 0x200 keeps
entries whose faction differs from the caster's, 0x100 keeps equal factions (the caster
itself included), any other mode keeps all. Frozen before the session11 capture.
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
import domain_sweep_v9 as v9
import selection_model_v8 as model
import selection_shapes_v9 as shapes

CAPTURE = HERE / 'private/session11/phase7k0-b-selection-v10.json'
MODES = ['friendly', 'both']


def replay(spec, observed=None):
    w = model.World()
    rows = v9.buildings()
    side = {}
    for b in rows:
        m = b['mapper']
        w.add_building(m['id'], m['x'], m['z'], m['model_radius'])
        side[('b', m['id'])] = m['faction']
    w.add_unit(900001, *spec['center'])
    side[('u', 900001)] = 1
    for gid, faction, x, z in spec['units']:
        w.add_unit(gid, x, z)
        side[('u', gid)] = faction
    out = []
    for index, frame in enumerate(spec['frames']):
        for action in frame['actions']:
            if action[0] == 'transport':
                w.transport(action[1], action[2], action[3])
            elif action[0] == 'remove':
                w.remove_unit(action[1])
            elif action[0] == 'add':
                w.add_unit(action[1], action[3], action[4])
                side[('u', action[1])] = action[2]
        if spec['moving']:
            w.update({int(g): tuple(p) for g, p in observed['frames'][index]['positions'].items()})
        else:
            w.update()
        row = []
        for q in frame['queries']:
            for mode in MODES:
                keep = (lambda f: f == 1) if mode == 'friendly' else (lambda f: True)
                units = {g for g in w.units if keep(side[('u', g)])}
                buildings = {g for g in w.buildings if keep(side[('b', g)])}
                row.append(shapes.aggregate(w, q[0], *q[1:], hostile_units=units, hostile_buildings=buildings))
        out.append(row)
    return out


def dependencies():
    files = [Path(__file__), HERE / 'selection_probe_v10.py', HERE / 'domain_predictions_v9.json']
    return {p.relative_to(ROOT).as_posix(): v9.sha(p) for p in files} | v9.dependencies()


def specs():
    return v9.selection_specs(v9.terrain().grid)


def predict():
    return dict(native_sha256=v9.NATIVE, pre_capture=True, owner_approved=False, modes=MODES,
                selection=[dict(id=s['id'], frozen=None if s['moving'] else replay(s)) for s in specs()],
                dependencies=dependencies())


def compare():
    frozen = json.loads((HERE / 'domain_predictions_v10.json').read_text())
    assert frozen == predict(), 'candidate or dependency changed after freezing'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and not data['errors']
    n = len(specs())
    assert len(data['cases']) == 2 * n
    strip = lambda row: {k: v for k, v in row.items() if k != 'repetition'}
    rows = []
    for spec, want, row in zip(specs(), frozen['selection'], data['cases'][:n]):
        assert row['input'] == spec
        native = [[q['members'] for q in f['queries']] for f in row['frames']]
        conditional = replay(spec, row)
        rows.append(dict(id=spec['id'], moving=spec['moving'], queries=sum(len(f) for f in native),
                         nonempty=sum(1 for f in native for q in f if q),
                         caster_selected=sum(1 for f in native for q in f if 900001 in q),
                         frozen_exact=None if want['frozen'] is None else want['frozen'] == native,
                         conditional_exact=conditional == native))
    return dict(owner_approved=False, capture_sha256=v9.sha(CAPTURE),
                predictions_sha256=v9.sha(HERE / 'domain_predictions_v10.json'), cases=rows,
                identical_repetitions=all(strip(a) == strip(b) for a, b in zip(data['cases'][:n], data['cases'][n:])),
                summary=dict(cases=n, queries=sum(r['queries'] for r in rows), nonempty=sum(r['nonempty'] for r in rows),
                             caster_selected=sum(r['caster_selected'] for r in rows),
                             frozen_exact=sum(1 for r in rows if r['frozen_exact']),
                             frozen_total=sum(1 for r in rows if r['frozen_exact'] is not None),
                             conditional_exact=sum(r['conditional_exact'] for r in rows)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists()
        with (HERE / 'domain_predictions_v10.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(predict(), indent=2) + '\n')
        print('Frozen v10 faction-mode forecasts')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'domain_comparison_v10.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(json.dumps(json.loads(result)['summary'], indent=2))
