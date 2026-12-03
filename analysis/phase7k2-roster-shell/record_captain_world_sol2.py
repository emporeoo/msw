"""Record the unchanged world scenario and all scoped production hashes for this rotation."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from test_roster_captain_world import CaptainWorld

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'analysis/phase7-autonomous-foundations'))
import successors


if __name__ == '__main__':
    label = sys.argv[1]
    assert re.fullmatch('[a-z0-9-]+', label)
    production = successors.current()
    case = CaptainWorld('test_actor_birth_packets_and_same_world_k0_lifecycle')
    result = unittest.TextTestRunner().run(unittest.TestSuite([case]))
    assert successors.current() == production
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), passed=result.wasSuccessful(),
                 status='CURRENT_PRODUCTION_CANDIDATE_PENDING_REVIEW_OF_SOL2_MODIFICATIONS',
                 accepted_current_production=False, original_client_proof=False,
                 incoming_independent_disposition='analysis/phase7k2-roster-shell/K0_CAPTAIN_INDEPENDENT_SOL2.md',
                 tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                 scenario=getattr(case, 'evidence', None), scoped_production=production,
                 files={path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in (Path(__file__), HERE / 'test_roster_captain_world.py')})
    with (HERE / ('captain-world-' + label + '.json')).open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value[key] for key in ('passed', 'status', 'scenario')}))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
