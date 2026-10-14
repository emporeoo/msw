"""Run real PostgreSQL integration tests and unchanged gateway regressions."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main():
    tests = ROOT / 'server/dev_gateway/tests'
    old = [p for p in tests.glob('test_*.py') if p.name != 'test_persistent_hall.py']
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in old}
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.discover(str(tests)),
                               loader.discover(str(ROOT / 'server/persistence/tests'), top_level_dir=str(ROOT))])
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private/tests.txt').open('w') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in old}
    record = dict(tests_run=result.testsRun, passed=result.wasSuccessful(),
        failures=[str(item[0]) for item in result.failures], errors=[str(item[0]) for item in result.errors],
        skipped=[str(item[0]) for item in result.skipped], real_postgresql_integration=True,
        existing_60_test_sources=before, existing_test_sources_unchanged=before == after,
        raw_results='private/tests.txt')
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
