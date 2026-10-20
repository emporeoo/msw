"""Read-only retained database and protected-history comparison."""
import json
import sys

from preflight import PHASE, database, verify


if __name__ == '__main__':
    label = sys.argv[1]
    if not label.replace('-', '').isalnum():
        raise ValueError('invalid label')
    target = PHASE / ('environment-' + label + '.json')
    if target.exists():
        raise ValueError('fresh environment label required')
    entry = verify()
    current = database()
    assert current == json.loads((PHASE / 'database-before.json').read_text()), 'retained DB rows changed'
    target.write_text(json.dumps(dict(database=current, retained_rows_identical=True,
        protected_history_identical=True, protected_paths=len(entry['protected']), index_empty=True), indent=2) + '\n')
    print('PASS: retained DB rows and', len(entry['protected']), 'protected paths identical; index empty')
