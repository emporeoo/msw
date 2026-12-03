"""Verify later captures, frozen inputs, nested ARM64 exports and restoration graph."""
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import validate_radius_v3 as radius
import terrain_model_v4 as terrain


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    radius.verify()
    manifest = json.loads((HERE / 'capture_provenance_v4.json').read_text())
    for name, digest in manifest['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path) == digest, 'dependency drift: ' + name
    for name in manifest['exports']:
        record = json.loads((ROOT / name).read_text())
        assert record['native_sha256'] == radius.prior.NATIVE and record['mapped_sha256'] == radius.prior.MAPPED
        assert record['program'] == 'arm64-final:/arm64-mapped.bin'
        assert record['readonly'] and record['noanalysis'] and not record['armv7_used']
        for filename, digest in record['files'].items():
            path = (ROOT / filename).resolve()
            assert path.is_relative_to(ROOT) and sha(path) == digest, 'export drift: ' + filename
            if filename.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in path.read_text()
            elif filename.endswith('.txt') and not filename.endswith('-console.txt'):
                assert path.read_text().startswith(radius.prior.MAPPED)
    preflight = json.loads((HERE / 'height_preflight_v4.json').read_text())
    assert preflight['native_sha256'] == radius.prior.NATIVE
    for name, digest in preflight['hashes'].items():
        assert sha(ROOT / name) == digest, name
    public = json.loads((HERE / 'native_height_v4.json').read_text())
    path = (HERE / public['raw_path']).resolve()
    assert path.is_relative_to(HERE / 'private') and sha(path) == public['raw_sha256']
    data = json.loads(path.read_text())
    assert data == public['observation']
    assert data['native_sha256'] == radius.prior.NATIVE and data['run_env'] == 0 and data['fps'] == 30 and data['repetitions'] == 2
    assert not data['errors'] and len(data['cases']) == 80
    assert all(radius.prior.prior.without_repeat(a) == radius.prior.prior.without_repeat(b)
               for a,b in zip(data['cases'][:40], data['cases'][40:]))
    expected = json.loads((HERE / 'height_predictions_v4.json').read_text())
    model = terrain.RootTerrain()
    for row, captured in zip(expected['cases'], data['cases'][:40]):
        assert captured['input'] == {key:value for key,value in row.items() if key != 'expected'}
        assert math.isfinite(captured['height'])
        assert row['expected'] == model.sample(row['x'], row['z']) == captured['height']
    private = HERE / 'private/session5'
    build = json.loads((HERE / 'build-height_probe_v4-session5.json').read_text())
    assert build['native_sha256'] == radius.prior.NATIVE
    assert build['probe_sha256'] == sha(HERE / 'height_probe_v4.py')
    assert build['overlay_sha256'] == sha(private / 'observer.nxs')
    assert build['buildings_sha256'] == sha(ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == radius.prior.NATIVE
    assert (private / 'neox.xml').read_bytes() == (private / 'neox-restored.xml').read_bytes()
    documents = json.loads((private / 'documents-before.json').read_text())
    for name, digest in documents.items():
        if not name.endswith('.npk'):
            path = (private / 'Documents' / name).resolve()
            assert path.is_relative_to(private / 'Documents') and sha(path) == digest
    restored = json.loads((HERE / 'live/device_integrity-height-v4.json').read_text())
    assert restored['document_count'] == len(documents) == 113 and restored['native_sha256'] == radius.prior.NATIVE
    for key in ['document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed']:
        assert restored[key]
    return dict(passed=True, circle_cases=6, discriminating_circle_cases=2, height_cases=40,
                height_exact=True, restorations_verified=6, owner_approved=False,
                full_force_move_contract_complete=False)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
