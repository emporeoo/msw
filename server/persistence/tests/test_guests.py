import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from server.persistence.db import PersistenceError, database_url, migrate
from server.persistence.guests import GuestRepository, credential_hash, initial_profile, new_credential


class CredentialTests(unittest.TestCase):
    def test_random_opaque_credential_and_one_way_hash(self):
        first, second = new_credential(), new_credential()
        self.assertNotEqual(first, second)
        self.assertEqual(len(first), 64)
        self.assertEqual(credential_hash(first), hashlib.sha256(first.encode()).digest())

    def test_malformed_credentials_rejected(self):
        for value in (None, b'a' * 64, '', '1', 'A' * 64, 'g' * 64, 'a' * 64 + '\n'):
            with self.subTest(value=value), self.assertRaises(PersistenceError):
                credential_hash(value)


class PostgreSQLTests(unittest.TestCase):
    def setUp(self):
        self.base_dsn = database_url()
        self.schema = 'phase6b_test_' + uuid.uuid4().hex
        with psycopg.connect(self.base_dsn) as conn:
            conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(self.schema)))
        self.dsn = make_conninfo(self.base_dsn, options='-c search_path=' + self.schema)
        migrate(self.dsn)
        self.repo = GuestRepository(self.dsn)
        self.token = new_credential()

    def tearDown(self):
        with psycopg.connect(self.base_dsn) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(self.schema)))

    def counts(self):
        with psycopg.connect(self.dsn) as conn:
            return tuple(conn.execute('SELECT (SELECT count(*) FROM accounts), (SELECT count(*) FROM players)').fetchone())

    def test_create_account_and_associated_player(self):
        player, path = self.repo.resolve(self.token)
        self.assertEqual(path, 'CREATE')
        self.assertEqual(self.counts(), (1, 1))
        with psycopg.connect(self.dsn) as conn:
            self.assertEqual(conn.execute('SELECT guest_hash FROM accounts WHERE id=%s',
                                         (player.account_id,)).fetchone()[0], credential_hash(self.token))
            self.assertEqual(conn.execute('SELECT account_id FROM players WHERE id=%s',
                                         (player.player_id,)).fetchone()[0], player.account_id)

    def test_ids_are_unique_and_allocated_above_legacy_fixture(self):
        first, _ = self.repo.resolve(self.token)
        second, _ = self.repo.resolve(new_credential())
        self.assertGreater(first.aid, 1)
        self.assertGreater(first.role_guid, 1)
        self.assertNotEqual(first.aid, second.aid)
        self.assertNotEqual(first.role_guid, second.role_guid)

    def test_existing_lookup_never_duplicates(self):
        first, _ = self.repo.resolve(self.token)
        for _ in range(3):
            second, path = self.repo.resolve(self.token)
            self.assertEqual(first, second)
            self.assertEqual(path, 'LOAD')
        self.assertEqual(self.counts(), (1, 1))

    def test_profile_save_and_reload_roundtrip(self):
        first, _ = self.repo.resolve(self.token)
        profile = initial_profile()
        profile['base_comp']['name'] = 'Persisted guest'
        self.repo.save_profile(first.player_id, profile)
        second, _ = GuestRepository(self.dsn).resolve(self.token)
        self.assertEqual(second.profile, profile)

    def test_region_aid_role_guid_roundtrip(self):
        first, _ = self.repo.resolve(self.token, 4)
        second, _ = GuestRepository(self.dsn).resolve(self.token, 4, create=False)
        self.assertEqual((second.region, second.aid, second.role_guid),
                         (4, first.aid, first.role_guid))

    def test_fresh_process_loads_same_database_record(self):
        first, _ = self.repo.resolve(self.token)
        source = '''import json,sys
from server.persistence.guests import GuestRepository
data=json.load(sys.stdin)
player,path=GuestRepository(data['dsn']).resolve(data['token'],create=False)
print(json.dumps(dict(path=path,**player.evidence())))'''
        result = subprocess.run([sys.executable, '-c', source],
            input=json.dumps(dict(dsn=self.dsn, token=self.token)), text=True,
            capture_output=True, check=True, timeout=15)
        self.assertEqual(json.loads(result.stdout), dict(path='LOAD', **first.evidence()))
        self.assertEqual(self.counts(), (1, 1))

    def test_migration_initializes_and_tracks_checksum(self):
        with psycopg.connect(self.dsn) as conn:
            rows = conn.execute('SELECT version, sha256 FROM schema_migrations').fetchall()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], '001_guest.sql')
            self.assertEqual(len(rows[0][1]), 64)
        self.assertEqual(self.counts(), (0, 0))

    def test_repeated_migration_preserves_data(self):
        player, _ = self.repo.resolve(self.token)
        self.assertEqual(migrate(self.dsn), migrate(self.dsn))
        self.assertEqual(self.repo.resolve(self.token)[0], player)
        self.assertEqual(self.counts(), (1, 1))

    def test_changed_migration_is_rejected_without_data_loss(self):
        self.repo.resolve(self.token)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '001_guest.sql'
            path.write_text('DROP TABLE players;')
            with self.assertRaisesRegex(PersistenceError, 'checksum'):
                migrate(self.dsn, Path(directory))
        self.assertEqual(self.counts(), (1, 1))

    def test_failing_migration_rolls_back(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(__file__).resolve().parents[1] / 'migrations/001_guest.sql'
            (Path(directory) / source.name).write_bytes(source.read_bytes())
            (Path(directory) / '002_failure.sql').write_text('CREATE TABLE unwanted(id integer); SELECT missing_column;')
            with self.assertRaisesRegex(PersistenceError, 'migration failed'):
                migrate(self.dsn, Path(directory))
        with psycopg.connect(self.dsn) as conn:
            self.assertIsNone(conn.execute("SELECT to_regclass('unwanted')").fetchone()[0])
            self.assertEqual(conn.execute('SELECT count(*) FROM schema_migrations').fetchone()[0], 1)

    def test_unknown_credential_lookup_only_and_invalid_never_create(self):
        with self.assertRaisesRegex(PersistenceError, 'Unknown'):
            self.repo.resolve(self.token, create=False)
        with self.assertRaisesRegex(PersistenceError, 'Invalid'):
            self.repo.resolve('invalid')
        self.assertEqual(self.counts(), (0, 0))
        self.assertEqual(self.repo.resolve(self.token)[1], 'CREATE')

    def test_duplicate_credential_race_commits_one_player(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(lambda _: GuestRepository(self.dsn).resolve(self.token), range(4)))
        self.assertEqual([path for _, path in results].count('CREATE'), 1)
        self.assertEqual(len({player.player_id for player, _ in results}), 1)
        self.assertEqual(self.counts(), (1, 1))

    def test_player_creation_failure_rolls_back_account(self):
        with psycopg.connect(self.dsn) as conn:
            conn.execute('ALTER TABLE players ADD CONSTRAINT test_failure CHECK (region <> 4)')
        with self.assertRaisesRegex(PersistenceError, 'no partial'):
            self.repo.resolve(self.token)
        self.assertEqual(self.counts(), (0, 0))

    def test_missing_associated_player_is_not_silently_recreated(self):
        self.repo.resolve(self.token)
        with psycopg.connect(self.dsn) as conn:
            conn.execute('DELETE FROM players')
        with self.assertRaisesRegex(PersistenceError, 'no associated player'):
            self.repo.resolve(self.token)
        self.assertEqual(self.counts(), (1, 0))

    def test_corrupt_profile_fails_clearly(self):
        self.repo.resolve(self.token)
        with psycopg.connect(self.dsn) as conn:
            conn.execute("UPDATE players SET profile='{}'")
        with self.assertRaisesRegex(PersistenceError, 'profile'):
            self.repo.resolve(self.token)

    def test_unaudited_region_and_missing_save_rejected(self):
        for region in (0, 1, True):
            with self.assertRaises(PersistenceError):
                self.repo.resolve(self.token, region)
        with self.assertRaisesRegex(PersistenceError, 'missing player'):
            self.repo.save_profile(9999, initial_profile())
        self.assertEqual(self.counts(), (0, 0))

    def test_database_unavailable_has_no_fallback(self):
        bad = make_conninfo(self.dsn, port=1)
        with self.assertRaisesRegex(PersistenceError, 'unavailable'):
            GuestRepository(bad).resolve(self.token)
