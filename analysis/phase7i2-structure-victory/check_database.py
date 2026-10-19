"""Compare retained database rows without printing credentials or account data."""
import hashlib
import json
from pathlib import Path
import sys

import psycopg

PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(PHASE.parents[1]))
from server.persistence.db import database_url


def main():
    baseline = json.loads((PHASE/'database-live-baseline.json').read_text())
    result = {}
    with psycopg.connect(database_url()) as conn:
        for table in ('accounts', 'players', 'schema_migrations'):
            rows = conn.execute('SELECT to_jsonb(t)::text FROM '+table+
                                ' t ORDER BY to_jsonb(t)::text').fetchall()
            result[table] = dict(count=len(rows),
                sha256=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest())
    assert result == baseline, 'retained row fingerprints changed'
    target = PHASE/'database-final.json'
    if target.exists():
        assert json.loads(target.read_text()) == result
    else:
        target.write_text(json.dumps(result, indent=2)+'\n')
    print('PASS: all retained account, player and migration row fingerprints unchanged')


if __name__ == '__main__':
    main()
