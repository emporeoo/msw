"""Record the world-backed K0 candidate; independent acceptance stays separate."""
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


if __name__ == '__main__':
    label = sys.argv[1]
    assert re.fullmatch('[a-z0-9-]+', label)
    case = CaptainWorld('test_actor_birth_packets_and_same_world_k0_lifecycle')
    result = unittest.TextTestRunner().run(unittest.TestSuite([case]))
    names = ['analysis/phase7k2-roster-shell/test_roster_captain_world.py',
             'server/combat_gateway/static_world.py', 'server/combat_gateway/roster_birth.py',
             'server/combat_gateway/roster_birth_data.json', 'server/combat_gateway/combat_damage.py',
             'server/combat_gateway/kit_core.py', 'server/combat_gateway/tower_combat.py']
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), passed=result.wasSuccessful(),
                 status='K0_WORLD_CANDIDATE_PENDING_INDEPENDENT_REVIEW', accepted_k0=0,
                 original_client_proof=False, tests_run=result.testsRun,
                 failures=len(result.failures), errors=len(result.errors),
                 scenario=getattr(case, 'evidence', None),
                 boundaries=['Offline fixture positions and EXP grant, actual world actors and birth packets',
                             'Pre-passive source state, existing EQ1 item1001 only',
                             'No K1/K2 or live selection expansion'],
                 files={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names})
    with (HERE / ('captain-world-' + label + '.json')).open('x') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value[key] for key in ('passed', 'status', 'scenario')}))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
