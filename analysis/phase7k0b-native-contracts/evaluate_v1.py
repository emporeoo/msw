"""Versioned differential report. Unknown projections stay open, never approved."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.mapper import MapperAssets
import reference_models_v1 as models

CAPTURES = [('session0', 'phase7k0-b-shapes-v1.json'),
            ('session1', 'phase7k0-b-force-v1.json'),
            ('session2', 'phase7k0-b-edge-v2.json')]
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def without_repeat(row):
    return {key: value for key, value in row.items() if key != 'repetition'}


def verify_provenance():
    pins = json.loads((HERE / 'provenance_v1.json').read_text())
    for name, expected in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT), name
        assert sha(path) == expected, 'dependency drift: ' + name
    for session, label, probe in [('session0', 'shapes-v1', 'shape_probe_v1'),
                                  ('session1', 'force-v1', 'force_probe_v1'),
                                  ('session2', 'edge-v2', 'edge_probe_v2')]:
        private = HERE / 'private' / session
        build = json.loads((HERE / ('build-' + probe + '-' + session + '.json')).read_text())
        assert build['native_sha256'] == NATIVE
        assert build['probe_sha256'] == sha(HERE / (probe + '.py'))
        assert build['overlay_sha256'] == sha(private / 'observer.nxs')
        assert build['buildings_sha256'] == sha(ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json')
        assert json.loads((private / 'package-hashes-before.json').read_text())[1] == NATIVE
        assert (private / 'neox.xml').read_bytes() == (private / 'neox-restored.xml').read_bytes()
        documents = json.loads((private / 'documents-before.json').read_text())
        for name, digest in documents.items():
            if not name.endswith('.npk'):
                path = (private / 'Documents' / name).resolve()
                assert path.is_relative_to(private / 'Documents') and sha(path) == digest, name
        restored = json.loads((HERE / 'live' / ('device_integrity-' + label + '.json')).read_text())
        assert restored['native_sha256'] == NATIVE and restored['document_count'] == len(documents)
        for key in ['document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                    'npks_identical', 'guest_unchanged', 'generated_overlay_removed', 'client_stopped']:
            assert restored[key], (session, key)
    for name in pins['export_records']:
        record = json.loads((ROOT / name).read_text())
        assert record['native_sha256'] == NATIVE
        assert record['program'] == 'arm64-final:/arm64-mapped.bin'
        assert record['readonly'] and record['noanalysis'] and not record['armv7_used']
        for filename, digest in record['files'].items():
            path = (ROOT / filename).resolve()
            assert path.is_relative_to(ROOT) and sha(path) == digest, filename
            if filename.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in path.read_text()
            elif filename.endswith('.txt') and not filename.endswith('-console.txt'):
                assert path.read_text().startswith(record['mapped_sha256'])


def seal():
    verify_provenance()
    inputs = json.loads((HERE / 'inputs_v1.json').read_text())
    for name, expected in inputs['files'].items():
        assert sha(ROOT / name) == expected, 'input drift: ' + name
    out = dict(native_sha256=NATIVE, captures=[])
    for session, filename in CAPTURES:
        path = HERE / 'private' / session / filename
        data = json.loads(path.read_text())
        assert data['native_sha256'] == NATIVE and data['run_env'] == 0 and data['fps'] == 30
        assert not data['errors'] and len(data['cases']) % 2 == 0
        n = len(data['cases']) // 2
        assert all(without_repeat(a) == without_repeat(b) for a, b in zip(data['cases'][:n], data['cases'][n:]))
        out['captures'].append(dict(raw_path=path.relative_to(HERE).as_posix(), raw_sha256=sha(path),
            unique_cases=n, identical_repetitions=True, observation=data))
    return out


def compare(sealed):
    grid = MapperAssets(ROOT / 'analysis/phase7c9-collision-replication/private/maps').grid(1, 0)
    out = dict(native_sha256=NATIVE, owner_approved=False, cases=[])
    for capture in sealed['captures']:
        rows = capture['observation']['cases'][:capture['unique_cases']]
        for row in rows:
            spec = row['input']
            result = dict(id=spec['id'], kind=spec['kind'], raw_path=capture['raw_path'], owner_approved=False)
            if spec['kind'] in ('fan', 'rectangle'):
                predicted = models.shape_members(row)
                actual = row['queries'][1]['members']
                result.update(membership_exact=sorted(predicted) == sorted(actual),
                    predicted_members=predicted, native_members=actual,
                    proposed_class='GX membership only', order_contract='OPEN: native spatial-hash traversal and min-heap ties',
                    scope='Six headings, fan radius 30/half-angle pi/6 or rectangle 60x20, radius 5.5; no general shape bounds inferred.')
            elif spec['kind'] in ('ties', 'static'):
                result.update(proposed_class='GM candidate, no approval requested yet',
                    native_members=row['queries'][1]['members'],
                    order_contract='OPEN: registration-sensitive native traversal; ID/stable-distance sort is not equivalent.')
            elif spec['kind'] == 'sight':
                mismatches = []
                for frame in row['frames']:
                    # Only probe units are in this visibility projection; static sight is separate.
                    candidates = [gid for gid in frame['without'] if gid in (901001, 901002, 901003)]
                    predicted = [gid for gid in candidates if frame['faction_sight'][str(gid)]]
                    actual = [gid for gid in frame['with_sight'] if gid in (901001, 901002, 901003)]
                    if predicted != actual:
                        mismatches.append(frame['frame'])
                result.update(proposed_class='GX filter projection', mismatch_frames=mismatches,
                    scope='Filter equals native faction-sight cache; this does not independently model visibility/occlusion.')
            elif row['start_obstacle']:
                result.update(proposed_class=None, fixture_defect='Start is inside terrain obstacle; excluded from numerical-bound proposals.')
            else:
                predicted = models.expression(row)
                error = 0.
                frame_mismatches = []
                event_error = 0.
                for a, b in zip(predicted, row['frames']):
                    error = max(error, abs(a['x'] - b['position']['x']), abs(a['z'] - b['position']['z']))
                    actual = [(v['type'], v['speed'], v['x1'], v['z1']) for v in b['records']['1']
                              if v['id'] == 900001 and v['type'] == 5]
                    if [v[:2] for v in a['events']] != [v[:2] for v in actual]:
                        frame_mismatches.append(b['frame'])
                    for event_a, event_b in zip(a['events'], actual):
                        event_error = max(event_error, abs(event_a[2] - event_b[2]), abs(event_a[3] - event_b[3]))
                result.update(expression_max_xz_residual=error, event_max_xz_residual=event_error,
                    event_mismatch_frames=frame_mismatches,
                    proposed_class='GX xz expression projection' if max(error, event_error) == 0 else 'GB xz expression proposal',
                    proposed_xz_bound=__import__('math').ceil(max(error, event_error) * 1000000) / 1000000,
                    proposed_frame_bound=0,
                    scope='Registered 400 ms expression, speed_rate .5, xz trajectory and own-faction TRANS events only; y/terrain-height model remains open.')
                if spec['kind'] == 'force':
                    ray_mismatches = []
                    for i, query in enumerate(row['queries']):
                        if models.ray(grid, query['start'], query['heading']) != query['hit']:
                            ray_mismatches.append(i)
                    destination, branch = models.force_destination(spec, grid)
                    result.update(ray_queries=len(row['queries']), ray_mismatch_indices=ray_mismatches,
                        predicted_destination_xz=destination, predicted_branch=branch,
                        destination_xz_exact=destination == [row['resolved_destination'][0], row['resolved_destination'][2]],
                        branch_exact=branch == row['branch'])
            out['cases'].append(result)
    out['unique_cases'] = len(out['cases'])
    out['classes'] = dict(Counter(str(row['proposed_class']) for row in out['cases']))
    out['ray_queries'] = sum(row.get('ray_queries', 0) for row in out['cases'])
    out['ray_mismatches'] = sum(len(row.get('ray_mismatch_indices', [])) for row in out['cases'])
    out['numerical_bounds_approved'] = False
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    sealed = seal()
    for filename, value in [('native_oracle_v1.json', sealed), ('comparison_v1.json', compare(sealed))]:
        path = HERE / filename
        if args.check:
            assert path.read_bytes() == encoded(value), filename
        else:
            assert not path.exists(), 'versioned output already exists: ' + filename
            path.write_bytes(encoded(value))
    print('Native evidence seal and differential report match' if args.check else 'Wrote versioned native evidence and comparison')


if __name__ == '__main__':
    main()
