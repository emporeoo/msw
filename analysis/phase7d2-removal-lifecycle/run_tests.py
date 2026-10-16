"""Run every suite for Phase 7D-2 without touching accepted 7D-1/7C-9 evidence.

Pins accepted 7C-9 sources (29 files), historical 7C-8 sources (22 files) and every
test/fixture file as committed at the 7D-1 closure (closure7d1_test_hashes.json).
New 7D-2 test files may be added; every pinned file must stay byte-identical.
Usage: python run_tests.py [label]   (label 'final' writes tests.json)
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def pinned(path):
    hashes = json.loads(path.read_text())
    changed = [name for name, digest in hashes.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    assert not changed, ('pinned test source changed', path.name, changed)
    return len(hashes)


if __name__ == '__main__':
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    accepted = pinned(OUT.parent / 'phase7d1-dynamic-collision/baseline_test_hashes.json')
    historical = pinned(OUT.parent / 'phase7c8-sync/historical_test_hashes.json')
    closure = pinned(OUT / 'closure7d1_test_hashes.json')
    loader = unittest.TestLoader()
    names = ('dev_gateway', 'persistence', 'combat_gateway')
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites.extend(loader.discover(str(ROOT / 'server' / name / 'tests'),
                                  top_level_dir=str(ROOT)) for name in names[1:])
    counts = dict(zip(names, (suite.countTestCases() for suite in suites)))
    label = sys.argv[1] if len(sys.argv) > 1 else 'final'
    with (private / ('tests-%s.txt' % label)).open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    record = dict(label=label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        tests_run=result.testsRun, passed=result.wasSuccessful(), suite_counts=counts,
        failures=[str(case) for case, _ in result.failures],
        errors=[str(case) for case, _ in result.errors],
        skipped=[str(case) for case, _ in result.skipped],
        expected_failures=[str(case) for case, _ in result.expectedFailures],
        unexpected_successes=[str(case) for case in result.unexpectedSuccesses],
        accepted_7c9_source_files_unchanged=accepted,
        historical_7c8_source_files_unchanged=historical,
        closure_7d1_test_files_unchanged=closure, real_postgresql_integration=True)
    name = 'tests.json' if label == 'final' else 'tests-%s.json' % label
    (OUT / name).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
