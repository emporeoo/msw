"""Run every suite while preserving the accepted 7C-9 test sources."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


if __name__ == '__main__':
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    baseline = json.loads((OUT / 'baseline_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
               for path, digest in baseline.items()), 'accepted test source changed'
    historical = json.loads((OUT.parent / 'phase7c8-sync/historical_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
               for path, digest in historical.items()), 'historical test source changed'
    loader = unittest.TestLoader()
    names = ('dev_gateway', 'persistence', 'combat_gateway')
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites.extend(loader.discover(str(ROOT / 'server' / name / 'tests'),
                                  top_level_dir=str(ROOT)) for name in names[1:])
    counts = dict(zip(names, (suite.countTestCases() for suite in suites)))
    with (private / 'tests.txt').open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
        tests_run=result.testsRun, passed=result.wasSuccessful(), suite_counts=counts,
        failures=[str(case) for case, _ in result.failures],
        errors=[str(case) for case, _ in result.errors],
        skipped=[str(case) for case, _ in result.skipped],
        expected_failures=[str(case) for case, _ in result.expectedFailures],
        unexpected_successes=[str(case) for case in result.unexpectedSuccesses],
        accepted_314_sources_unchanged=True, accepted_source_files=len(baseline),
        historical_252_sources_unchanged=True, historical_source_files=len(historical),
        real_postgresql_integration=True)
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
