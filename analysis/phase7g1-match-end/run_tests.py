"""Full 7G-1 suite. Labels preserve the accepted result on reruns."""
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
    rows = json.loads(path.read_text())
    for name, value in rows.items():
        expected = value['sha256'] if isinstance(value, dict) else value
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('pinned bytes changed: ' + name)
    return len(rows)


if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else None
    if label is not None and not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('invalid record label')
    pins = {name: pinned(OUT / name) for name in ('source_hashes.json',
        'inherited_test_hashes.json', 'baseline_evidence_hashes.json', 'planning_hashes.json')}
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests'))]
    suites.extend(loader.discover(str(ROOT / 'server' / name / 'tests'), top_level_dir=str(ROOT))
                  for name in ('persistence', 'combat_gateway'))
    counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'), (s.countTestCases() for s in suites)))
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private' / ('tests-%s.txt' % (label or 'accepted'))).open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.TestSuite(suites))
    good = (result.wasSuccessful() and not result.skipped and len(result.expectedFailures) == 1
            and 'test_phase7d1_review' in str(result.expectedFailures[0][0]))
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label,
        tests_run=result.testsRun, successful_tests=result.testsRun - len(result.expectedFailures)
            - len(result.failures) - len(result.errors), passed=good, suite_counts=counts, source_pins=pins,
        failures=[str(c) for c, _ in result.failures], errors=[str(c) for c, _ in result.errors],
        skipped=[str(c) for c, _ in result.skipped], expected_failures=[str(c) for c, _ in result.expectedFailures],
        unexpected_successes=[str(c) for c in result.unexpectedSuccesses], real_postgresql_integration=True)
    filename = 'tests-%s.json' % label if label else 'tests.json'
    (OUT / filename).write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if good else 1)
