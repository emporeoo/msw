"""Record the complete offline scenario without conferring owner or review acceptance."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from test_roster_captain_k0 import CaptainK0

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    case = CaptainK0('test_registered_birth_max_level_regen_attack_death_reborn_buy_sell')
    result = unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite([case]))
    passed = result.wasSuccessful() and not result.skipped
    names = ['analysis/phase7k2-roster-shell/test_roster_captain_k0.py',
             'analysis/phase7k2-roster-shell/roster_templates_v2.json',
             'server/combat_gateway/roster_data.json',
             'server/combat_gateway/basic_attack.py',
             'server/combat_gateway/combat_damage.py',
             'server/combat_gateway/kit_core.py',
             'server/combat_gateway/equipment.py']
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), passed=passed,
                 status='K0_INTEGRATION_CANDIDATE_PENDING_INDEPENDENT_REVIEW',
                 accepted_k0=0, original_client_proof=False,
                 classification='CONFIRMED offline integration; dedicated-server parity UNKNOWN',
                 scenario=getattr(case, 'evidence', None), tests_run=result.testsRun,
                 failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
                 boundaries=['Source pre-passive birth, no passive-kit initialization',
                             'Spawn means authoritative constructor/registry and lane binding',
                             'Initial creation replication and original-client receivers not rerun',
                             'Fixture grants EXP via authoritative economy API',
                             'Only existing EQ1 item1001 buy/sell; full equipment remains open',
                             'No K1/K2, new live allowlist or geometry approval'],
                 files={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names})
    with (HERE / ('captain-k0-' + label + '.json')).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print(json.dumps({key: value[key] for key in ('passed', 'status', 'scenario')}))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(record(sys.argv[1]))
