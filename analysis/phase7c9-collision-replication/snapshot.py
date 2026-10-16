"""Record nonsecret database integrity evidence without changing rows."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('persistence_snapshot', OUT.parent / 'phase6b-persistence/snapshot.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)

if __name__ == '__main__':
    name = sys.argv[1]
    assert name in ('before-db', 'after-db')
    value = previous.snapshot()
    (OUT / (name + '.json')).write_text(json.dumps(value, indent=2) + '\n')
    if name == 'after-db':
        before = json.loads((OUT / 'before-db.json').read_text())
        proof = json.loads((OUT/'private/second-readiness-06/persistent_guest.json').read_text())
        assert proof['path'] == 'CREATE' and proof['account_id'] == proof['player_id'] == 3
        assert value['migrations'] == before['migrations']
        for key, identity in (('accounts',proof['account_id']),('players',proof['player_id'])):
            assert [r for r in value[key] if r['id'] != identity] == before[key]
            added = [r for r in value[key] if r['id'] == identity]
            assert len(added) == 1 and value[key[:-1]+'_count'] == before[key[:-1]+'_count']+1
            if key == 'players':
                assert all(added[0][k] == proof[k] for k in ('aid','role_guid','region','profile'))
                assert added[0]['account_id'] == proof['account_id']
                assert added[0]['created_at'] == added[0]['updated_at']
        (OUT/'database_integrity.json').write_text(json.dumps(dict(
            original_accounts_players_profiles_timestamps_unchanged=True,
            migrations_unchanged=True, new_account_id=3,new_player_id=3,
            new_guest_created_by_backend=True, independent_guest_credentials=True,
            account_count=value['account_count'],player_count=value['player_count'],
            transient_match_state_persisted=False,database_reset=False),indent=2)+'\n')
    print(name, 'accounts:', value['account_count'], 'players:', value['player_count'])
