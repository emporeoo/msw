"""Full 7E-1 suite; a label writes a separate rerun record."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def pinned(path):
    hashes = json.loads(path.read_text())
    changed = [name for name, value in hashes.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != (
                   value['sha256'] if isinstance(value, dict) else value)]
    if changed:
        raise ValueError(('pinned source changed', path.name, changed))
    return len(hashes)


if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else None
    if label is not None and not re.fullmatch(r'[a-z0-9-]+', label):
        raise ValueError('invalid record label')
    pins = {str(path.relative_to(OUT.parent)).replace('\\', '/'): pinned(path) for path in (
        OUT.parent / 'phase7d1-dynamic-collision/baseline_test_hashes.json',
        OUT.parent / 'phase7c8-sync/historical_test_hashes.json',
        OUT.parent / 'phase7d2-removal-lifecycle/closure7d1_test_hashes.json',
        OUT / 'closure7d2_test_hashes.json', OUT / 'source_hashes.json', OUT / 'data_hashes.json')}
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites.extend(loader.discover(str(ROOT / 'server' / name / 'tests'), top_level_dir=str(ROOT))
                  for name in ('persistence', 'combat_gateway'))
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                      (s.countTestCases() for s in suites)))
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    with (private / ('tests-%s.txt' % (label or 'accepted'))).open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    good = (result.wasSuccessful() and not result.skipped and len(result.expectedFailures) == 1
            and 'test_phase7d1_review' in str(result.expectedFailures[0][0]))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label,
        tests_run=result.testsRun, passed=good, suite_counts=counts, source_pins=pins,
        successful_tests=result.testsRun - len(result.expectedFailures) - len(result.failures) - len(result.errors),
        failures=[str(c) for c, _ in result.failures], errors=[str(c) for c, _ in result.errors],
        skipped=[str(c) for c, _ in result.skipped],
        expected_failures=[str(c) for c, _ in result.expectedFailures],
        unexpected_successes=[str(c) for c in result.unexpectedSuccesses], real_postgresql_integration=True)
    (OUT / ('tests-%s.json' % label if label else 'tests.json')).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if good else 1)
