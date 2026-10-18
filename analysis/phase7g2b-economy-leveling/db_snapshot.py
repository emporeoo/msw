"""Nonsecret DB integrity for 7G-2B against the retained accepted development state.

Usage: python db_snapshot.py before|after   (writes before-db.json / after-db.json
and db_integrity.json on 'after'). Never writes rows; never resets.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('persistence_snapshot',
                                             OUT.parent / 'phase6b-persistence/snapshot.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
ACCEPTED = OUT.parent / 'phase7d1-dynamic-collision/before-db.json'
VOLATILE = ('timestamp_utc', 'database_start_time')


def stable(value):
    return {k: v for k, v in value.items() if k not in VOLATILE}


if __name__ == '__main__':
    name = sys.argv[1]
    assert name in ('before', 'after')
    value = previous.snapshot()
    accepted = json.loads(ACCEPTED.read_text())
    assert stable(value) == stable(accepted), 'database differs from accepted 7D-1 baseline'
    (OUT / (name + '-db.json')).write_text(json.dumps(value, indent=2) + '\n')
    if name == 'after':
        before = json.loads((OUT / 'before-db.json').read_text())
        assert stable(value) == stable(before)
        (OUT / 'db_integrity.json').write_text(json.dumps(dict(
            timestamp_utc=datetime.now(timezone.utc).isoformat(), status='PASSED',
            compared_against=['before-db.json', 'phase7d1-dynamic-collision/before-db.json'],
            account_count=value['account_count'], player_count=value['player_count'],
            accounts_profiles_timestamps_migrations_unchanged=True,
            volatile_fields_excluded=list(VOLATILE), reset=False,
            runtime_match_state_persisted=False), indent=2) + '\n')
    print(name, 'accounts:', value['account_count'], 'players:', value['player_count'],
          'identical to accepted 7D-1 baseline')
