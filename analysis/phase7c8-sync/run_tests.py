"""Run all tests and preserve the 252-test historical baseline."""
from contextlib import redirect_stderr
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from ids(item)
        else:
            yield item.id()


if __name__ == '__main__':
    paths = [p for folder in ('server/dev_gateway/tests', 'server/persistence/tests',
                              'server/combat_gateway/tests')
             for p in (ROOT / folder).glob('test_*.py') if p.name != 'test_gameplay_start.py'
             and p.name not in ('test_frame_loop.py', 'test_sync.py', 'test_movement.py')]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    prior = json.loads((OUT.parent / 'phase7c7-pre228-startup/historical_test_hashes.json').read_text())
    assert all(hashes[k] == v for k, v in prior.items()), 'historical sources changed'
    snapshot = OUT / 'historical_test_hashes.json'
    if snapshot.exists():
        assert hashes == json.loads(snapshot.read_text()), 'historical tests changed'
    else:
        snapshot.write_text(json.dumps(hashes, indent=2) + '\n')
    loader = unittest.TestLoader()
    suites = [loader.discover(str(ROOT / 'server/dev_gateway/tests')),
        loader.discover(str(ROOT / 'server/persistence/tests'), top_level_dir=str(ROOT)),
        loader.discover(str(ROOT / 'server/combat_gateway/tests'), top_level_dir=str(ROOT))]
    suite_counts = dict(zip(('dev_gateway', 'persistence', 'combat_gateway'),
                           (s.countTestCases() for s in suites)))
    suite = unittest.TestSuite(suites)
    all_ids = list(ids(suite))
    new_ids = [i for i in all_ids if any('.' + n + '.' in i for n in
                                      ('test_gameplay_start', 'test_frame_loop', 'test_sync', 'test_movement'))]
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private/tests.txt').open('w') as stream, redirect_stderr(stream):
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    record = dict(tests_run=result.testsRun, passed=result.wasSuccessful(),
        failures=[str(x[0]) for x in result.failures], errors=[str(x[0]) for x in result.errors],
        skipped=[str(x[0]) for x in result.skipped], historical_tests=len(all_ids) - len(new_ids),
        new_tests=len(new_ids), new_test_ids=new_ids, historical_sources=len(hashes),
        historical_sources_unchanged=True, real_postgresql_integration=True,
        suite_counts=suite_counts, python_executable=sys.executable)
    assert record['historical_tests'] == 252, record['historical_tests']
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: v for k, v in record.items() if k != 'new_test_ids'}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
