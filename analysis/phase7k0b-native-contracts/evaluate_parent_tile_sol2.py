"""Compare frozen parent-tile predictions and require completed device restoration."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
TARGET = HERE / 'parent_tile_comparison_sol2_v1.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate():
    frozen_path = HERE / 'parent_tile_frozen_sol2.json'
    frozen = json.loads(frozen_path.read_text())
    for name, digest in frozen['inputs'].items():
        assert sha(HERE / name) == digest
    private = HERE / 'private/session16'
    capture_path = private / 'phase7k0-b-parent-tile-sol2-v1.json'
    capture = json.loads(capture_path.read_text())
    assert capture['native_sha256'] == EXPECTED
    assert json.loads((private / 'package-hashes-before.json').read_text())[1] == EXPECTED
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == EXPECTED
    build_path = HERE / 'build-parent-tile-sol2-session16.json'
    build = json.loads(build_path.read_text())
    assert build['predictions_sha256'] == sha(frozen_path)
    assert build['probe_sha256'] == sha(HERE / 'parent_tile_probe_sol2.py')
    assert build['overlay_sha256'] == sha(private / 'observer.nxs')
    restore_path = HERE / 'live/device_integrity-parent-tile-sol2-v1.json'
    restored = json.loads(restore_path.read_text())
    for name in ('document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
                 'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed'):
        assert restored[name], name
    assert restored['native_sha256'] == EXPECTED
    cases = capture['cases']
    assert len(cases) == len(frozen['specs']) * frozen['repetitions']
    mismatches = []
    for index, row in enumerate(cases):
        assert row['input'] == frozen['specs'][index % len(frozen['specs'])]
        assert row['repetition'] == index // len(frozen['specs'])
        for key, expected in frozen['expected_tiles'].items():
            if row.get(key) != expected:
                mismatches.append(dict(case=index, field=key, expected=expected, actual=row.get(key)))
        for key, expected in frozen['expected_returns'].items():
            actual = row.get('returns', {}).get(key)
            if type(actual) is not bool or actual != expected:
                mismatches.append(dict(case=index, field=key, expected=expected, actual=actual))
        if not isinstance(row.get('registered_position'), dict) or not row['registered_position']:
            mismatches.append(dict(case=index, field='registered_position', expected='nonempty record'))
    first = [{k: v for k, v in row.items() if k != 'repetition'} for row in cases[:len(frozen['specs'])]]
    second = [{k: v for k, v in row.items() if k != 'repetition'} for row in cases[len(frozen['specs']):]]
    repeated = first == second
    return dict(classification='CONFIRMED finite ARM64 RUN_ENV_SERVER observations; contract approval absent',
                forecast_passed=not mismatches and repeated and not capture['errors'],
                cases=len(cases), repetitions_identical=repeated, error_count=len(capture['errors']),
                mismatches=mismatches,
                false_explanations=frozen['false_explanations'],
                native_sha256=EXPECTED, device_restored=True, restored_documents=restored['document_count'],
                native_contract_approved=False, live_consumer_enabled=False,
                files={path.relative_to(ROOT).as_posix(): sha(path) for path in
                       (capture_path, frozen_path, build_path, restore_path, Path(__file__))})


if __name__ == '__main__':
    value = evaluate()
    data = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print(json.dumps({key: value[key] for key in ('forecast_passed', 'cases', 'repetitions_identical',
                                                'error_count', 'mismatches', 'device_restored')}, indent=2))
