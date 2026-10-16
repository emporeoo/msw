"""Verify the completed bounded package and inventory publishable changes."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    required = ('REPORT.md', 'REVIEW_PACKAGE.md', 'architecture.md', 'f1_peer_layer_fix.md',
        'native_oracle_expansion.md', 'dynamic_collision_model.md', 'building_obstacle_contract.md',
        'movement_after_mutation.md', 'two_client_dynamic_collision.md', 'message_order.json',
        'tests.json', 'unresolved.md', 'attempts.json', 'runtime_evidence.json', 'cleanup.json',
        'db_integrity.json', 'secret_audit.json', 'phase7d2_readiness.md')
    assert all((OUT / name).is_file() for name in required)
    assert len(list((OUT / 'checkpoints').glob('*.md'))) == 6
    for name in ('f1_live_validation.json', 'dynamic-one-05.json', 'dynamic-pair-08.json',
                 'cleanup.json', 'db_integrity.json'):
        assert json.loads((OUT / name).read_text())['status'] == 'PASSED'
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 332 and not tests['skipped']
    assert len(tests['expected_failures']) == 1 and 'test_phase7d1_review' in tests['expected_failures'][0]
    assert not tests['unexpected_successes']
    assert (OUT / 'CLOSURE.md').is_file() and (OUT / 'OPUS_REVIEW.md').is_file()
    for baseline in (OUT / 'baseline_test_hashes.json', OUT.parent / 'phase7c8-sync/historical_test_hashes.json'):
        assert all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
                   for path, digest in json.loads(baseline.read_text()).items())
    for name, field in (('native_oracle_validation.json', 'failed_cases'),
                        ('native_mutation_movement_validation.json', 'failed_cases'),
                        ('native_update_validation.json', 'mismatches')):
        assert json.loads((OUT / name).read_text())[field] == 0
    assert not json.loads((OUT / 'secret_audit.json').read_text())['raw_secret_matches']
    tracked = subprocess.run(['git', 'diff', '--name-only', '-z'], cwd=ROOT,
        check=True, capture_output=True).stdout
    added = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '-z'], cwd=ROOT,
        check=True, capture_output=True).stdout
    files = sorted({name.decode() for raw in (tracked, added) for name in raw.split(b'\0') if name})
    records = []
    for name in files:
        assert '/private/' not in name and not name.endswith(('.so', '.npk', '.png', '.nxs'))
        path = ROOT / name
        raw = path.read_bytes()
        if path.suffix == '.py':
            ast.parse(raw, filename=name)
        self_record = path == OUT / 'changed_files.json'
        records.append(dict(path=name, bytes=None if self_record else len(raw),
            sha256=None if self_record else hashlib.sha256(raw).hexdigest(),
            status='modified' if name.encode() in tracked.split(b'\0') else 'new'))
    value = dict(files=len(records), inventory_self_hash_omitted=True,
        accepted_test_sources_unchanged=True, private_and_native_assets_excluded=True,
        records=records)
    (OUT / 'changed_files.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Verified package and inventoried', len(records), 'publishable changed/new files')
