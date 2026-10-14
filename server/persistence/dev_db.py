"""Manage only the isolated project PostgreSQL 18 development cluster."""
import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from dotenv import dotenv_values

from .db import ROOT, PersistenceError, migrate

LOCAL = ROOT / '.local/postgres'
DATA = LOCAL / 'data'
CONFIG = LOCAL / 'credentials.json'
PORT = 55432
DATABASE = 'msw_development'


def config():
    if not CONFIG.exists():
        raise PersistenceError('Development database not initialized; run start')
    return json.loads(CONFIG.read_text())


def dsn(user='msw_app', database=DATABASE):
    return make_conninfo(host='127.0.0.1', port=PORT, dbname=database, user=user,
                        password=config()[user], connect_timeout=5)


def binary(name):
    values = dotenv_values(ROOT / '.env')
    directory = os.environ.get('MSW_POSTGRES_BIN') or values.get('MSW_POSTGRES_BIN') or 'C:/Program Files/PostgreSQL/18/bin'
    path = Path(directory) / (name + '.exe')
    if not path.is_file():
        raise PersistenceError('PostgreSQL 18 binaries missing; set MSW_POSTGRES_BIN')
    return str(path)


def command(name, *args):
    if name == 'pg_ctl':
        # PostgreSQL must not inherit the caller's terminal pipes on Windows.
        output = LOCAL / 'control.log'
        with output.open('wb') as stream:
            result = subprocess.run([binary(name), *map(str, args)], stdin=subprocess.DEVNULL,
                stdout=stream, stderr=stream, close_fds=True,
                creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
        if result.returncode:
            raise PersistenceError('pg_ctl failed; inspect .local/postgres/control.log')
        return output.read_text(errors='replace')
    result = subprocess.run([binary(name), *map(str, args)], capture_output=True, timeout=60)
    if result.returncode:
        raise PersistenceError(name + ' failed: ' + result.stderr.decode(errors='replace')[-2000:])
    return result.stdout.decode(errors='replace')


def running():
    return DATA.exists() and subprocess.run([binary('pg_ctl'), '-D', str(DATA), 'status'],
                                          capture_output=True, timeout=10).returncode == 0


def provision():
    with psycopg.connect(dsn('msw_owner', 'postgres'), autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='msw_app'").fetchone():
            conn.execute(sql.SQL('CREATE ROLE msw_app LOGIN PASSWORD {}').format(sql.Literal(config()['msw_app'])))
        if not conn.execute('SELECT 1 FROM pg_database WHERE datname=%s', (DATABASE,)).fetchone():
            conn.execute(sql.SQL('CREATE DATABASE {} OWNER msw_app').format(sql.Identifier(DATABASE)))
    env_path = ROOT / '.env'
    generated = 'postgresql://msw_app:' + config()['msw_app'] + '@127.0.0.1:' + str(PORT) + '/' + DATABASE
    existing = dotenv_values(env_path)
    if existing.get('MSW_DATABASE_URL') not in (None, generated):
        raise PersistenceError('Existing .env selects another database; preserved without overwrite')
    if existing.get('MSW_DATABASE_URL') is None:
        with env_path.open('a', encoding='utf8') as stream:
            stream.write('\nMSW_DATABASE_URL=' + generated + '\n')
    return migrate(dsn())


def start():
    version = command('postgres', '--version').strip()
    if not version.startswith('postgres (PostgreSQL) 18.'):
        raise PersistenceError('This development setup requires PostgreSQL 18')
    LOCAL.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        if DATA.exists():
            raise PersistenceError('Cluster exists without project credentials; inspect before repair')
        CONFIG.write_text(json.dumps({u: secrets.token_hex(32) for u in ('msw_owner', 'msw_app')}))
    if not (DATA / 'PG_VERSION').exists():
        if DATA.exists():
            raise PersistenceError('Incomplete cluster initialization; inspect .local/postgres')
        password_file = LOCAL / 'init-password'
        try:
            password_file.write_text(config()['msw_owner'] + '\n')
            command('initdb', '-D', DATA, '-U', 'msw_owner', '--pwfile=' + str(password_file),
                    '--auth=scram-sha-256', '--encoding=UTF8', '--locale=C',
                    '-c', 'listen_addresses=127.0.0.1', '-c', 'port=' + str(PORT))
        finally:
            password_file.unlink(missing_ok=True)
    if not running():
        command('pg_ctl', '-D', DATA, '-l', LOCAL / 'postgres.log', '-w', 'start')
    versions = provision()
    print(json.dumps({'status': 'healthy', 'version': version, 'host': '127.0.0.1',
                      'port': PORT, 'database': DATABASE, 'migrations': versions}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'stop', 'status', 'reset'))
    parser.add_argument('--confirm-reset', action='store_true')
    args = parser.parse_args()
    try:
        if args.action == 'start':
            start()
        elif args.action == 'stop':
            if running():
                command('pg_ctl', '-D', DATA, '-w', '-m', 'fast', 'stop')
            print('Project database stopped; data retained')
        elif args.action == 'status':
            with psycopg.connect(dsn()) as conn:
                print(json.dumps(dict(status='healthy', database=conn.info.dbname,
                    accounts=conn.execute('SELECT count(*) FROM accounts').fetchone()[0],
                    players=conn.execute('SELECT count(*) FROM players').fetchone()[0])))
        else:
            if not args.confirm_reset:
                parser.error('reset destroys project accounts; requires --confirm-reset')
            with psycopg.connect(dsn('msw_owner', 'postgres'), autocommit=True) as conn:
                conn.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(DATABASE)))
            provision()
            print('Project development database explicitly reset')
    except (PersistenceError, psycopg.Error, OSError, subprocess.TimeoutExpired) as error:
        # psycopg diagnostics can contain connection strings, so keep them private.
        print(str(error) if isinstance(error, PersistenceError) else 'Development database operation failed')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
