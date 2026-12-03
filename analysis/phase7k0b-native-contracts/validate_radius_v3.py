"""Verify the discriminating radius capture and its complete provenance graph."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import verify_ties_v3 as prior


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    prior.verify()
    pins = json.loads((HERE / 'tie_radius_provenance_v3.json').read_text())
    for name, digest in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path) == digest, 'dependency drift: ' + name
    preflight = json.loads((HERE / 'tie_preflight_v3.json').read_text())
    assert preflight['native_sha256'] == prior.NATIVE
    for name, digest in preflight['hashes'].items():
        assert sha(ROOT / name) == digest, name
    public = json.loads((HERE / 'native_ties_v3.json').read_text())
    raw_path = (HERE / public['raw_path']).resolve()
    assert raw_path.is_relative_to(HERE / 'private') and sha(raw_path) == public['raw_sha256']
    raw = json.loads(raw_path.read_text())
    assert raw == public['observation']
    assert raw['native_sha256'] == prior.NATIVE and raw['run_env'] == 0 and raw['fps'] == 30 and raw['repetitions'] == 2
    assert not raw['errors'] and len(raw['cases']) == 12
    assert all(prior.prior.without_repeat(a) == prior.prior.without_repeat(b)
               for a,b in zip(raw['cases'][:6], raw['cases'][6:]))
    assert all(value is True for row in raw['cases'] for value in row['returns'].values())
    expected = json.loads((HERE / 'tie_radius_predictions_v3.json').read_text())
    discriminating = 0
    for prediction, actual, spec in zip(expected['cases'], raw['cases'][:6], preflight['cases']):
        assert actual['input'] == spec and prediction['id'] == spec['id']
        assert actual['queries'][1]['members'] == prediction['predicted']
        if prediction['rejected_padding_prediction'] != prediction['predicted']:
            assert actual['queries'][1]['members'] != prediction['rejected_padding_prediction']
            discriminating += 1
    assert discriminating == 2
    private = HERE / 'private/session4'
    build = json.loads((HERE / 'build-tie_probe_v3-session4.json').read_text())
    assert build['native_sha256'] == prior.NATIVE
    assert build['probe_sha256'] == sha(HERE / 'tie_probe_v3.py')
    assert build['overlay_sha256'] == sha(private / 'observer.nxs')
    assert build['buildings_sha256'] == sha(ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == prior.NATIVE
    assert (private / 'neox.xml').read_bytes() == (private / 'neox-restored.xml').read_bytes()
    documents = json.loads((private / 'documents-before.json').read_text())
    for name, digest in documents.items():
        if not name.endswith('.npk'):
            path = (private / 'Documents' / name).resolve()
            assert path.is_relative_to(private / 'Documents') and sha(path) == digest
    restored = json.loads((HERE / 'live/device_integrity-ties-v3.json').read_text())
    assert restored['document_count'] == len(documents) == 113 and restored['native_sha256'] == prior.NATIVE
    for key in ['document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed']:
        assert restored[key]
    return dict(passed=True, unique_cases=6, identical_repetitions=True,
                discriminating_cases=discriminating, restored_documents=113, owner_approved=False,
                remaining='Full ordered-selection scope, terrain height and region transitions remain open.')


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
