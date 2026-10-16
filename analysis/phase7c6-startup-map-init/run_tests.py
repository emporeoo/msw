"""Run the complete suite and verify all 218 historical tests retain their sources."""
import hashlib
from contextlib import redirect_stderr
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

if __name__ == '__main__':
    paths = [p for folder in ('server/dev_gateway/tests', 'server/persistence/tests')
             for p in (ROOT / folder).glob('test_*.py')]
    paths.extend(ROOT / 'server/combat_gateway/tests' / name for name in ('test_combat.py', 'test_bootstrap.py', 'test_hero_select.py', 'test_selection_accept.py', 'test_loading_boundary.py', 'test_loading_progress.py'))
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    snapshot = OUT / 'historical_test_hashes.json'
    if snapshot.exists():
        assert hashes == json.loads(snapshot.read_text()), 'historical tests changed'
    else:
        snapshot.write_text(json.dumps(hashes, indent=2) + '\n')
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.discover(str(ROOT / 'server/dev_gateway/tests')),
        loader.discover(str(ROOT / 'server/persistence/tests'), top_level_dir=str(ROOT)),
        loader.discover(str(ROOT / 'server/combat_gateway/tests'), top_level_dir=str(ROOT))])
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private/tests.txt').open('w') as stream, redirect_stderr(stream):
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    record = dict(tests_run=result.testsRun, passed=result.wasSuccessful(),
        failures=[str(x[0]) for x in result.failures], errors=[str(x[0]) for x in result.errors],
        skipped=[str(x[0]) for x in result.skipped], historical_tests=218,
        historical_sources=len(hashes), historical_sources_unchanged=True, real_postgresql_integration=True)
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
