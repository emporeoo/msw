"""Publish only nonsecret PostgreSQL identity/profile evidence."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.persistence.db import connect, database_url


def snapshot():
    with connect(database_url()) as conn:
        accounts = conn.execute('SELECT id, guest_hash, created_at FROM accounts ORDER BY id').fetchall()
        players = conn.execute('SELECT id, account_id, region, profile, created_at, updated_at FROM players ORDER BY id').fetchall()
        versions = conn.execute('SELECT version, sha256, applied_at FROM schema_migrations ORDER BY version').fetchall()
        return dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
            server_version=conn.execute('SHOW server_version').fetchone()[0],
            database_start_time=conn.execute('SELECT pg_postmaster_start_time()').fetchone()[0].isoformat(),
            account_count=len(accounts), player_count=len(players),
            accounts=[dict(id=a, guest_hash_ref=h.hex()[:16] + '...', created_at=t.isoformat()) for a, h, t in accounts],
            players=[dict(id=p, account_id=a, aid=a, role_guid=p, region=r,
                          profile=v, created_at=c.isoformat(), updated_at=u.isoformat()) for p, a, r, v, c, u in players],
            migrations=[dict(version=v, sha256=h, applied_at=t.isoformat()) for v, h, t in versions])


if __name__ == '__main__':
    name = sys.argv[1]
    assert name in ('before-live', 'session1-db', 'after-db-restart', 'session2-db', 'final-db')
    value = snapshot()
    (OUT / (name + '.json')).write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value, indent=2))
