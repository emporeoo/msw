"""Compare retained row fingerprints without exposing account data or credentials."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import psycopg
from server.persistence.db import database_url


def record(label):
    assert re.fullmatch('[a-z0-9-]+', label)
    result = {}
    with psycopg.connect(database_url()) as connection:
        for table in ('accounts', 'players', 'schema_migrations'):
            rows = connection.execute('SELECT to_jsonb(t)::text FROM ' + table +
                                      ' t ORDER BY to_jsonb(t)::text').fetchall()
            result[table] = dict(count=len(rows), sha256=hashlib.sha256(
                json.dumps(rows, sort_keys=True).encode()).hexdigest())
    assert result == json.loads((HERE / 'database-sol1-handoff.json').read_text()), 'retained rows changed'
    with (HERE / ('database-' + label + '.json')).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    print('Retained accounts, players and migrations match Sol1 handoff')


if __name__ == '__main__':
    record(sys.argv[1])
