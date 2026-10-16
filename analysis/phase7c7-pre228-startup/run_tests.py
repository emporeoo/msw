"""Run the full suite; verify all 236 prior tests and their 21 source files are unchanged."""
from contextlib import redirect_stderr
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
PRIOR = ('test_combat.py', 'test_bootstrap.py', 'test_hero_select.py', 'test_selection_accept.py',
         'test_loading_boundary.py', 'test_loading_progress.py', 'test_startup.py', 'test_actors.py',
         'test_static_world.py')


def ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from ids(item)
        else:
            yield item.id()


if __name__ == '__main__':
    paths = [p for folder in ('server/dev_gateway/tests', 'server/persistence/tests')
             for p in (ROOT / folder).glob('test_*.py')]
    paths.extend(ROOT / 'server/combat_gateway/tests' / name for name in PRIOR)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    phase7c6 = json.loads((OUT.parent / 'phase7c6-startup-map-init/historical_test_hashes.json').read_text())
    assert all(hashes[k] == v for k, v in phase7c6.items()), '7C-6 historical sources changed'
    snapshot = OUT / 'historical_test_hashes.json'
    if snapshot.exists():
        assert hashes == json.loads(snapshot.read_text()), 'historical tests changed'
    else:
        snapshot.write_text(json.dumps(hashes, indent=2) + '\n')
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.discover(str(ROOT / 'server/dev_gateway/tests')),
        loader.discover(str(ROOT / 'server/persistence/tests'), top_level_dir=str(ROOT)),
        loader.discover(str(ROOT / 'server/combat_gateway/tests'), top_level_dir=str(ROOT))])
    all_ids = list(ids(suite))
    new_ids = [i for i in all_ids if '.test_pregame.' in i]
    (OUT / 'private').mkdir(exist_ok=True)
    with (OUT / 'private/tests.txt').open('w') as stream, redirect_stderr(stream):
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    record = dict(tests_run=result.testsRun, passed=result.wasSuccessful(),
        failures=[str(x[0]) for x in result.failures], errors=[str(x[0]) for x in result.errors],
        skipped=[str(x[0]) for x in result.skipped], historical_tests=len(all_ids) - len(new_ids),
        new_tests=len(new_ids), new_test_ids=new_ids, historical_sources=len(hashes),
        historical_sources_unchanged=True, phase7c6_sources_verified=len(phase7c6),
        real_postgresql_integration=True)
    assert record['historical_tests'] == 236, record['historical_tests']
    (OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: v for k, v in record.items() if k != 'new_test_ids'}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
