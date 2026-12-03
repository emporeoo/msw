"""Deep verification of preserved v2 observations, ahead of discriminating v3 probes."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import evaluate_v1 as prior

NATIVE = prior.NATIVE
MAPPED = 'cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    prior.verify_provenance()
    pins = json.loads((HERE / 'tie_provenance_v3.json').read_text())
    for name, digest in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path) == digest, 'dependency drift: ' + name
    for filename in pins['export_records']:
        record = json.loads((ROOT / filename).read_text())
        assert record['native_sha256'] == NATIVE and record['mapped_sha256'] == MAPPED
        assert record['program'] == 'arm64-final:/arm64-mapped.bin'
        assert record['readonly'] and record['noanalysis'] and not record['armv7_used']
        for name, digest in record['files'].items():
            path = (ROOT / name).resolve()
            assert path.is_relative_to(ROOT) and sha(path) == digest, 'export drift: ' + name
            if name.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in path.read_text()
            elif name.endswith('.txt') and not name.endswith('-console.txt'):
                assert path.read_text().startswith(MAPPED)
    public = json.loads((HERE / 'native_ties_v2.json').read_text())
    raw_path = HERE / public['raw_path']
    assert raw_path.resolve().is_relative_to(HERE / 'private')
    assert sha(raw_path) == public['raw_sha256'], 'raw capture drift'
    raw = json.loads(raw_path.read_text())
    assert raw == public['observation'], 'public/raw observations differ'
    assert raw['native_sha256'] == NATIVE and raw['run_env'] == 0 and raw['fps'] == 30 and raw['repetitions'] == 2
    assert not raw['errors'] and len(raw['cases']) == 16
    assert all({k:v for k,v in a.items() if k != 'repetition'} == {k:v for k,v in b.items() if k != 'repetition'}
               for a,b in zip(raw['cases'][:8],raw['cases'][8:]))
    assert all(value is True for row in raw['cases'] for value in row['returns'].values())
    assert all(point['add_return'] is True for row in raw['cases'] for point in row.get('points', []))
    private = HERE / 'private/session3'
    build = json.loads((HERE / 'build-tie_probe_v2-session3.json').read_text())
    assert build['native_sha256'] == NATIVE
    assert build['probe_sha256'] == sha(HERE / 'tie_probe_v2.py')
    assert build['overlay_sha256'] == sha(private / 'observer.nxs')
    assert build['buildings_sha256'] == sha(ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == NATIVE
    assert (private / 'neox.xml').read_bytes() == (private / 'neox-restored.xml').read_bytes()
    documents = json.loads((private / 'documents-before.json').read_text())
    for name, digest in documents.items():
        if not name.endswith('.npk'):
            path = (private / 'Documents' / name).resolve()
            assert path.is_relative_to(private / 'Documents') and sha(path) == digest
    restored = json.loads((HERE / 'live/device_integrity-ties-v2.json').read_text())
    assert restored['native_sha256'] == NATIVE and restored['document_count'] == len(documents)
    for key in ['document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed']:
        assert restored[key]
    return dict(passed=True, nested_exports=len(pins['export_records']), restored_documents=len(documents),
                public_raw_equal=True, runtime_environment_verified=True,
                circle_input_error_resolved=False, v3_device_probe_executed=False)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
