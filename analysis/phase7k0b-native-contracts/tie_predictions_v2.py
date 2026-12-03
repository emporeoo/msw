"""Freeze held-out predictions before the device capture; compare without refitting."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import tie_order_v2 as model


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predict():
    points = [(20., 0.), (0., 20.), (-20., 0.), (0., -20.)]
    ids = [901013, 901019, 901037, 901043]
    center = [-320., -350.]
    results = []
    for order in [[1, 0, 3, 2], [0, 2, 1, 3], [3, 1, 2, 0],
                  [2, 3, 0, 1], [1, 2, 0, 3], [0, 3, 2, 1]]:
        registrations = [dict(id=ids[i], x=center[0]+points[i][0], z=center[1]+points[i][1], radius=5.5)
                         for i in order]
        positions = {r['id']: (r['x'], r['z']) for r in registrations}

        def query(regs):
            allowed = {r['id'] for r in regs}
            traversal = model.query_order(regs, center, 40., allowed)
            return model.distance_heap(traversal, positions, center)

        results.append(dict(id='heldout-'+''.join(map(str, order)), initial=query(registrations),
            after_remove=query(registrations[1:]), after_reinsert=query(registrations[1:]+registrations[:1])))
    buildings = json.loads((ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())
    for reverse, radius, cid in [(False, 900., 'heldout-static-900'), (True, 1000., 'heldout-static-reverse')]:
        rows = list(reversed(buildings)) if reverse else buildings
        regs = [dict(id=b['mapper']['id'], x=b['mapper']['x'], z=b['mapper']['z'], radius=b['mapper']['model_radius'])
                for b in rows]
        allowed = {b['mapper']['id'] for b in rows if b['mapper']['faction'] == 2 and
                   ((b['mapper']['x']-center[0])**2+(b['mapper']['z']-center[1])**2)**.5 <= radius+b['mapper']['model_radius']}
        order = model.query_order(regs, center, radius+10., allowed, 100)
        positions = {r['id']: (r['x'], r['z']) for r in regs}
        results.append(dict(id=cid, initial=model.distance_heap(order, positions, center)))
    files = [HERE / 'tie_order_v2.py', HERE / 'tie_probe_v2.py',
             ROOT / 'server/combat_gateway/collision.py',
             ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json']
    files += sorted(HERE.glob('sight-export-spatial-*.json'))
    return dict(predictions=results, pre_capture=True, owner_approved=False,
                dependencies={p.relative_to(ROOT).as_posix(): sha(p) for p in files})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--compare', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = HERE / 'tie_predictions_v2.json'
    if not args.compare and not args.check:
        assert not (HERE / 'private/session3/phase7k0-b-ties-v2.json').exists()
        with path.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(predict(), indent=2) + '\n')
        print('Frozen 8 held-out predictions before capture')
    else:
        provenance = json.loads((HERE / 'tie_provenance_v2.json').read_text())
        for name, digest in provenance['files'].items():
            assert sha(ROOT / name) == digest, 'dependency drift: ' + name
        frozen = json.loads(path.read_text())
        assert frozen == predict(), 'candidate changed after predictions'
        data_path = HERE / 'private/session3/phase7k0-b-ties-v2.json'
        data = json.loads(data_path.read_text())
        assert data['native_sha256'] == '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
        assert not data['errors'] and len(data['cases']) == 16
        rows = data['cases']
        assert all(value is True for row in rows for value in row['returns'].values()), 'unexpected native return'
        assert all({k:v for k,v in a.items() if k!='repetition'} == {k:v for k,v in b.items() if k!='repetition'}
                   for a,b in zip(rows[:8], rows[8:]))
        mismatches = []
        for expected, actual in zip(frozen['predictions'], rows[:8]):
            assert expected['id'] == actual['input']['id']
            for name in ['initial', 'after_remove', 'after_reinsert']:
                if name not in expected:
                    continue
                observed = actual['queries'][1]['members'] if name == 'initial' else actual[name]
                if expected[name] != observed:
                    mismatches.append(dict(id=expected['id'], query=name, predicted=expected[name], native=observed))
        result = dict(unique_cases=8, query_projections=20, identical_repetitions=True,
                      mismatches=mismatches, capture_sha256=sha(data_path), predictions_sha256=sha(path),
                      owner_approved=False, independent_review_pending=True)
        output = (json.dumps(result, indent=2)+'\n').encode()
        if args.check:
            assert (HERE / 'tie_comparison_v2.json').read_text() == output.decode()
        else:
            with (HERE / 'tie_comparison_v2.json').open('xb') as stream:
                stream.write(output)
        print(json.dumps(result, indent=2))
