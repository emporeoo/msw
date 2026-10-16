"""Verify the completed 7D-2 package and inventory publishable changes."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


if __name__ == '__main__':
    required = ('REPORT.md', 'REVIEW_PACKAGE.md', 'architecture.md', 'native_remove_callgraph.md',
        'static_building_lifecycle.md', 'runtime_subtype_selection.md', 'runtime_spawn_contract.md',
        'runtime_remove_contract.md', 'trace_invalidation.md', 'replication_order.md', 'tests.json',
        'unresolved.md', 'attempts.json', 'arm64_remove_target.json', 'native_callers.json',
        'native_lifecycle_validation.json', 'geometry_validation.json', 'probe_cleanup.json',
        'db_integrity.json', 'secret_audit.json')
    missing = [name for name in required if not (OUT / name).is_file()]
    assert not missing, missing
    assert sorted(p.name for p in (OUT / 'checkpoints').glob('*.md')) == [
        '01-native-callers.md', '02-static-buildings.md', '03-runtime-subtype.md', '04-spawn-geometry.md',
        '05-release-removal.md', '06-trace-reset.md', '07-runtime-registry.md', '08-live-proof.md']
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 343 and not tests['skipped']
    assert len(tests['expected_failures']) == 1 and 'test_phase7d1_review' in tests['expected_failures'][0]
    assert not tests['unexpected_successes'] and not tests['failures'] and not tests['errors']
    for baseline in (OUT.parent / 'phase7d1-dynamic-collision/baseline_test_hashes.json',
                     OUT.parent / 'phase7c8-sync/historical_test_hashes.json', OUT / 'closure7d1_test_hashes.json'):
        assert all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
                   for path, digest in json.loads(baseline.read_text()).items())
    validation = json.loads((OUT / 'native_lifecycle_validation.json').read_text())
    assert all(validation['cure_invariants'].values())
    assert json.loads((OUT / 'db_integrity.json').read_text())['status'] == 'PASSED'
    assert json.loads((OUT / 'probe_cleanup.json').read_text())['document_hashes_identical']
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
    if not any(r['path'].endswith('changed_files.json') for r in records):
        records.append(dict(path=(OUT / 'changed_files.json').relative_to(ROOT).as_posix(),
                            bytes=None, sha256=None, status='new'))
    value = dict(files=len(records), inventory_self_hash_omitted=True,
        accepted_test_sources_unchanged=True, closure_7d1_test_sources_unchanged=True,
        private_and_native_assets_excluded=True, records=records)
    (OUT / 'changed_files.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Verified package and inventoried', len(records), 'publishable changed/new files')
