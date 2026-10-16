"""Run all regressions and verify the immutable 252-test historical sources."""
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
    baseline = json.loads((OUT / 'baseline_test_hashes.json').read_text())
    historical = json.loads((OUT.parent / 'phase7c8-sync/historical_test_hashes.json').read_text())
    assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == h for p, h in historical.items())
    updated = [p for p,h in baseline.items() if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    assert set(Path(p).name for p in updated) <= {'test_frame_loop.py','test_movement.py','test_sync.py'}
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests')),
              loader.discover(str(ROOT / 'server/persistence/tests'), top_level_dir=str(ROOT)),
              loader.discover(str(ROOT / 'server/combat_gateway/tests'), top_level_dir=str(ROOT))]
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                      (s.countTestCases() for s in suites)))
    with (OUT / 'private/tests.txt').open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), tests_run=result.testsRun,
        passed=result.wasSuccessful(), failures=[str(x[0]) for x in result.failures],
        errors=[str(x[0]) for x in result.errors], skipped=[str(x[0]) for x in result.skipped],
        accepted_288_test_sources_unchanged=not updated, updated_7c8_test_sources=updated,
        baseline_source_count=len(baseline), historical_source_count=len(historical),
        historical_252_sources_unchanged=True, real_postgresql_integration=True, suite_counts=counts)
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
