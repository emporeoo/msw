"""Read-only retained-database snapshot for Phase 7I-1.

Records account/player/schema/migration state without writing or resetting anything.
Usage:  .venv\\Scripts\\python.exe analysis/phase7i1-tower-combat/db_snapshot.py <label>
"""
import json
import os
from pathlib import Path
import sys

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent

QUERIES = {
    'accounts': 'select count(*) from accounts',
    'players': 'select count(*) from players',
}


def snapshot():
    load_dotenv(ROOT / '.env')
    with psycopg.connect(os.environ['MSW_DATABASE_URL']) as connection:
        with connection.cursor() as cursor:
            data = {}
            for name, sql in QUERIES.items():
                cursor.execute(sql)
                data[name] = cursor.fetchone()[0]
            cursor.execute(
                "select schema_name from information_schema.schemata "
                "where schema_name not like 'pg_%' and schema_name <> 'information_schema' "
                'order by schema_name')
            data['schemas'] = [row[0] for row in cursor.fetchall()]
            cursor.execute('select version, sha256 from schema_migrations order by version')
            data['migrations'] = [list(row) for row in cursor.fetchall()]
            cursor.execute(
                'select table_schema, table_name from information_schema.tables '
                "where table_schema = 'public' order by table_name")
            data['public_tables'] = [row[1] for row in cursor.fetchall()]
    return data


def main():
    label = sys.argv[1]
    if not label or any(not (c.isalnum() or c in '-_') for c in label):
        raise ValueError('invalid label')
    path = PHASE / ('database-%s.json' % label)
    if path.exists():
        raise ValueError('fresh label required')
    data = snapshot()
    record = dict(phase='7I-1', label=label, persisted=False, reset=False, **data)
    path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: data[k] for k in ('accounts', 'players', 'schemas', 'public_tables')}, indent=2))


if __name__ == '__main__':
    main()
