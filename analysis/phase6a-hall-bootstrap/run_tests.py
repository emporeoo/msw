"""Record gateway regression results before any live promotion."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
with (OUT / 'private/tests.txt').open('w') as log:
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'server/dev_gateway/tests'))
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
record = {'tests_run': result.testsRun, 'passed': result.wasSuccessful(),
          'failures': [str(t) for t, _ in result.failures], 'errors': [str(t) for t, _ in result.errors],
          'existing_phase5b_phase5c_test_sources': {
              name: hashlib.sha256((ROOT / 'server/dev_gateway/tests' / name).read_bytes()).hexdigest()
              for name in ('test_gateway.py', 'test_account_bootstrap.py', 'test_promotion.py')},
          'recovered_game_code_executed': False, 'raw_results': 'private/tests.txt'}
(OUT / 'tests.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record, indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
