"""One guest account and one minimal player, committed together."""
from dataclasses import dataclass
import hashlib
import re
import secrets

import psycopg
from psycopg.types.json import Jsonb

from .db import PersistenceError, connect

PROFILE_KEYS = {'base_comp', 'hero_comp', 'combat_comp', 'rank_comp', 'display_comp'}
BASE_KEYS = {'login_entry', 'hall_stub', 'name', 'level'}


def new_credential():
    return secrets.token_hex(32)


def credential_hash(credential):
    if type(credential) is not str or re.fullmatch('[0-9a-f]{64}', credential) is None:
        raise PersistenceError('Invalid project guest credential')
    return hashlib.sha256(credential.encode('ascii')).digest()


def initial_profile():
    return {'base_comp': {'login_entry': 950104, 'hall_stub': 0, 'name': '', 'level': 1},
            'hero_comp': {}, 'combat_comp': {}, 'rank_comp': {}, 'display_comp': {}}


def validate_profile(profile):
    if type(profile) is not dict or set(profile) != PROFILE_KEYS:
        raise PersistenceError('Invalid persisted profile components')
    if any(type(v) is not dict for v in profile.values()):
        raise PersistenceError('Invalid persisted profile maps')
    base = profile['base_comp']
    if (set(base) != BASE_KEYS or base['login_entry'] != 950104 or base['hall_stub'] != 0
            or type(base['name']) is not str or type(base['level']) is not int or base['level'] != 1
            or any(profile[key] for key in PROFILE_KEYS - {'base_comp'})):
        raise PersistenceError('Persisted profile exceeds audited minimal hall scope')


@dataclass(frozen=True)
class GuestPlayer:
    account_id: int
    player_id: int
    region: int
    profile: dict

    @property
    def aid(self):
        return self.account_id

    @property
    def role_guid(self):
        return self.player_id

    @property
    def account(self):
        return 'msw-guest-' + str(self.account_id)

    def evidence(self):
        return dict(account_id=self.account_id, player_id=self.player_id, account=self.account,
                    aid=self.aid, role_guid=self.role_guid, region=self.region, profile=self.profile)


class GuestRepository:
    def __init__(self, dsn):
        self.dsn = dsn

    def resolve(self, credential, region=4, create=True):
        digest = credential_hash(credential)
        if type(region) is not int or region != 4:
            raise PersistenceError('Only audited MAS region is supported')
        try:
            with connect(self.dsn) as conn:
                # Serialize identical credentials without hiding an orphaned account.
                conn.execute('SELECT pg_advisory_xact_lock(%s)',
                             (int.from_bytes(digest[:8], 'big', signed=True),))
                row = conn.execute('SELECT id FROM accounts WHERE guest_hash=%s', (digest,)).fetchone()
                created = row is None
                if created:
                    if not create:
                        raise PersistenceError('Unknown project guest credential')
                    row = conn.execute('INSERT INTO accounts(guest_hash) VALUES (%s) RETURNING id',
                                       (digest,)).fetchone()
                    conn.execute('INSERT INTO players(account_id, region, profile) VALUES (%s,%s,%s)',
                                 (row[0], region, Jsonb(initial_profile())))
                player = conn.execute('SELECT id, region, profile FROM players WHERE account_id=%s',
                                      (row[0],)).fetchone()
                if player is None:
                    raise PersistenceError('Guest account has no associated player; repair required')
                if player[1] != region:
                    raise PersistenceError('Persisted player region differs from login request')
                validate_profile(player[2])
                return GuestPlayer(row[0], player[0], player[1], player[2]), 'CREATE' if created else 'LOAD'
        except psycopg.Error:
            raise PersistenceError('Guest transaction failed; no partial account/player committed') from None

    def save_profile(self, player_id, profile):
        validate_profile(profile)
        try:
            with connect(self.dsn) as conn:
                result = conn.execute('UPDATE players SET profile=%s, updated_at=now() WHERE id=%s',
                                      (Jsonb(profile), player_id))
                if result.rowcount != 1:
                    raise PersistenceError('Cannot save missing player')
        except psycopg.Error:
            raise PersistenceError('Profile save failed; transaction rolled back') from None
