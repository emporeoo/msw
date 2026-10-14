"""Transactional, checksummed SQL migrations for the small guest schema."""
import hashlib
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = Path(__file__).with_name('migrations')


class PersistenceError(RuntimeError):
    pass


def database_url():
    load_dotenv(ROOT / '.env')
    value = os.environ.get('MSW_DATABASE_URL')
    if not value:
        raise PersistenceError('MSW_DATABASE_URL missing; start the development database first')
    return value


def connect(dsn):
    try:
        return psycopg.connect(dsn, connect_timeout=5)
    except psycopg.Error:
        raise PersistenceError('PostgreSQL unavailable or credentials rejected') from None


def migrate(dsn, directory=MIGRATIONS):
    try:
        with connect(dsn) as conn:
            conn.execute('SELECT pg_advisory_xact_lock(6062001)')
            conn.execute('''CREATE TABLE IF NOT EXISTS schema_migrations (
                version text PRIMARY KEY, sha256 text NOT NULL,
                applied_at timestamptz NOT NULL DEFAULT now())''')
            applied = dict(conn.execute('SELECT version, sha256 FROM schema_migrations').fetchall())
            files = sorted(directory.glob('[0-9][0-9][0-9]_*.sql'))
            if set(applied) - {p.name for p in files}:
                raise PersistenceError('Database contains unknown migrations')
            for path in files:
                source = path.read_bytes()
                digest = hashlib.sha256(source).hexdigest()
                if path.name in applied:
                    if applied[path.name] != digest:
                        raise PersistenceError('Applied migration checksum changed: ' + path.name)
                    continue
                conn.execute(source.decode('utf8'))
                conn.execute('INSERT INTO schema_migrations(version, sha256) VALUES (%s, %s)',
                             (path.name, digest))
                applied[path.name] = digest
            return applied
    except psycopg.Error:
        raise PersistenceError('PostgreSQL migration failed; transaction rolled back') from None
