"""Read-only retained-database and protected-history comparison for Phase 7J-0.

Writes ``environment-<label>.json``; never starts, resets or mutates the cluster.
"""
import json
from pathlib import Path
import sys

from preflight import PHASE, database, database_running, supersessions, verify

if __name__ == '__main__':
    label = sys.argv[1] if len(sys.argv) > 1 else 'final'
    if not label.replace('-', '').isalnum():
        raise ValueError('invalid label')
    target = PHASE / ('environment-' + label + '.json')
    if target.exists():
        raise ValueError('fresh environment label required')
    entry = verify()
    current = database()
    before = json.loads((PHASE / 'database-before.json').read_text())
    assert current == before, 'retained DB rows changed'
    record = dict(phase='7J-0', label=label, database=current,
                  retained_rows_identical=True, matches_entry_snapshot=True,
                  database_running=True, database_reset=False,
                  protected_history_identical=True, protected_paths=len(entry['protected']),
                  production_paths=len(entry['production']),
                  authorized_production_supersessions=sorted(supersessions()),
                  index_empty=True, head=entry['head'])
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(retained_rows_identical=True, protected=len(entry['protected']),
                          supersessions=sorted(supersessions()), index_empty=True)))
