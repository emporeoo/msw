"""Phase 7H-1 review: retained-database integrity and bounded temporary-schema cleanup.

``inspect LABEL`` is read-only. It records the nonsecret phase6b snapshot (accounts,
players, migrations; guest hashes truncated) plus every non-system schema with its owner
and object counts, and classifies each schema.

``cleanup LABEL`` drops only schemas that are *positively identified* as temporary:
the name must fully match ``probe_<hex>`` (the disclosed 7H-1 diagnostic) or
``phase6b_test_<32 hex>`` (``test_guests.PostgreSQLTests`` fixtures), and the schema
must contain no table with rows. ``public`` and any other schema are never touched.
Accounts, players and ``schema_migrations`` are compared before and after and must be
identical. Never resets the database.
"""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PRIVATE = OUT.parent / 'private/review'
sys.path.insert(0, str(ROOT))
from psycopg import sql
from server.persistence.db import connect, database_url
from server.persistence import dev_db

TEMPORARY = (re.compile(r'probe_[0-9a-f]+'), re.compile(r'phase6b_test_[0-9a-f]{32}'))
SYSTEM = ('pg_catalog', 'information_schema', 'pg_toast')
VOLATILE = ('timestamp_utc', 'database_start_time')


def guest_snapshot():
    spec = importlib.util.spec_from_file_location(
        'guest_snapshot', ROOT / 'analysis/phase6b-persistence/snapshot.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.snapshot()


def owner_dsn():
    return dev_db.dsn('msw_owner', 'msw_development')


def schemas():
    import psycopg
    with psycopg.connect(owner_dsn(), autocommit=True) as conn:
        rows = conn.execute(
            "SELECT n.nspname, pg_get_userbyid(n.nspowner) FROM pg_namespace n "
            "WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') "
            "AND n.nspname NOT LIKE 'pg_toast%' AND n.nspname NOT LIKE 'pg_temp_%' "
            "ORDER BY n.nspname").fetchall()
        result = []
        for name, owner in rows:
            tables = conn.execute(
                "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = %s AND c.relkind = 'r' ORDER BY c.relname", (name,)).fetchall()
            populated = []
            for (table,) in tables:
                count = conn.execute(sql.SQL('SELECT count(*) FROM {}.{}').format(
                    sql.Identifier(name), sql.Identifier(table))).fetchone()[0]
                if count:
                    populated.append(dict(table=table, rows=count))
            objects = conn.execute(
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = %s", (name,)).fetchone()[0]
            temporary = any(pattern.fullmatch(name) for pattern in TEMPORARY)
            result.append(dict(schema=name, owner=owner, objects=objects,
                               tables=[t for (t,) in tables], populated=populated,
                               temporary=temporary,
                               removable=temporary and not populated))
        return result


def stable(value):
    return {key: row for key, row in value.items() if key not in VOLATILE}


def inspect(label):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    path = OUT / ('db-' + label + '.json')
    if path.exists():
        raise ValueError('fresh label required')
    snap = guest_snapshot()
    (PRIVATE / ('db-snapshot-' + label + '.json')).write_text(json.dumps(snap, indent=2) + '\n')
    found = schemas()
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label,
                  account_count=snap['account_count'], player_count=snap['player_count'],
                  account_ids=[row['id'] for row in snap['accounts']],
                  player_ids=[row['id'] for row in snap['players']],
                  migrations=[dict(version=row['version'], sha256=row['sha256']) for row in snap['migrations']],
                  schemas=found, reset=False, persisted=False)
    path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=1))


def cleanup(label):
    import psycopg
    path = OUT / ('db-cleanup-' + label + '.json')
    if path.exists():
        raise ValueError('fresh label required')
    before = guest_snapshot()
    targets = [row for row in schemas() if row['removable']]
    dropped = []
    with psycopg.connect(owner_dsn(), autocommit=True) as conn:
        for row in targets:
            name = row['schema']
            if not any(pattern.fullmatch(name) for pattern in TEMPORARY) or name == 'public':
                raise ValueError('refusing to drop ' + name)
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(name)))
            dropped.append(dict(schema=name, objects=row['objects'], tables=row['tables']))
    after = guest_snapshot()
    unchanged = stable(before) == stable(after)
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), label=label,
                  dropped=dropped, remaining=schemas(), accounts_players_migrations_unchanged=unchanged,
                  account_count=after['account_count'], player_count=after['player_count'],
                  reset=False)
    path.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=1))
    if not unchanged:
        raise SystemExit(1)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('inspect', 'cleanup'):
        raise SystemExit('usage: db_review.py inspect|cleanup LABEL')
    {'inspect': inspect, 'cleanup': cleanup}[sys.argv[1]](sys.argv[2])
