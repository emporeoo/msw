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
        keys = ('accounts', 'players', 'migrations', 'account_count', 'player_count')
        assert all(value[k] == before[k] for k in keys), 'database changed'
    print(name, 'accounts:', value['account_count'], 'players:', value['player_count'])
