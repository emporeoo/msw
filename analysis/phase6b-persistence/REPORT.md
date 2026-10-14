# Phase 6B: persistent project guest complete

The real installed MSW client used a SQL-backed project guest through the
original Phase 5 login and Phase 6A minimal HallUI, then reloaded the same guest
after client, backend and PostgreSQL restarts. **Phase 6B is complete.** Phase 6C
was not started; no practice/match button or battle handler was used.

## Identity mechanism

Audit first: the original TryLoginGame ten-field map has no proven project
credential slot. SDK auth.u/t and UID/UIN/SESSION remain absent; provider SAUTH
remains unchanged. Native connect_server.deviceid is generated per gate, not a
persistent install ID. Original local account saving requires provider auth.u.
No proprietary auth/debug/device field was repurposed.

The narrow development bridge owns its credential semantics. Backend startup
uses the selected ADB device to create/read exactly one random 256-bit credential
in **Documents/project-guest-v1**. A reversible project-owned observer reads
that file and logs only its SHA256 plus the current original transport deviceid.
The backend verifies both through that device's runtime log before connect_reply.
No token enters the game protocol. At original TryLoginGame, it hashes/looks up
the locally associated credential and commits CREATE or returns LOAD.

The same client file survives restarts, so returning recognition selects the
same SQL hash/account/player even when the gate deviceid changes. Malformed
files fail without replacement. Creation uses noclobber. Database stores only
SHA256, never the raw credential. ID values are not secrets.

This is a trusted ADB bridge for one bounded private development client. It does
not provide public or multi-client authentication. Existing guarded SDK shutdown
continuation and MAS/default-region hooks remain necessary. New override:
guest_observe.py, with read-only transport association and accepted profile
logging. No SDK credentials, client FSM/UI state or game packet argument is set.
No APK/OBB/NPK/native patch. See [identity flow](identity_flow.md) and
[audit checkpoint](checkpoints/01-identity-audit.md).

## PostgreSQL, schema and fields

Docker/Compose are absent. Existing **PostgreSQL 18.1** binaries run a separate
project cluster at **127.0.0.1:55432**, data in ignored .local/postgres/data.
Project owner msw_owner and non-superuser application role msw_app have generated
SCRAM passwords in ignored local configuration. The existing system service on
5432 is untouched. No installation/admin/UAC or Docker/Compose file was needed.

Two domain tables plus one migration ledger:

- accounts: integer identity PK, unique 32-byte guest_hash, created_at.
- players: integer identity PK, unique account_id FK, region, profile JSONB,
  created_at, updated_at.
- schema_migrations: version, SHA256, applied_at.

SQL account PK is wire **aid**; SQL player PK is wire **role_guid**. Identity
sequences start at **2**, within positive signed 32-bit integer range, preserving
the existing MessagePack integer representation and conservative native reporting
compatibility. The account string is derived as msw-guest-<account PK>.
Per-connection ObjectId routing handles retain the proven Phase 5 values; those
handles are separate from the durable SQL identities. AccountAvatar's audited
empty initialization remains unchanged; it coordinates the proven login before
the committed player is constructed.

Exact persisted profile: base_comp(login_entry=950104, hall_stub=0, name='',
level=1), and empty hero_comp/combat_comp/rank_comp/display_comp maps. Region=4
is its own column. Account/aid/role_guid come from the stored row relationship.
Current server milliseconds and source enum login_type=LOAD_PLAYER(2) are session
metadata, not saved player properties. Other zero/default currency/display/
tutorial semantics remain client defaults. No ownership, inventory, progression,
rank, rewards or future tables. [Schema](schema.md),
[field classification](checkpoints/02-database-design.md).

Numbered SQL migrations execute transactionally with an advisory lock and a
version/checksum ledger. Fresh startup initializes automatically; repeated
startup preserves rows. Changed/unknown applied migrations fail. Reset requires
an explicit reset --confirm-reset command and never runs on startup/tests.
Same-credential races serialize; account plus player creation commits together.
Missing/corrupt players, invalid credentials, migration failure and unavailable
DB fail clearly, without the legacy aid=1 fallback. save_profile is a small
repository boundary, exercised against PostgreSQL; no speculative logout/save
RPC was added because the current hall does not change the persisted profile.

## Real two-session proof

| Evidence | Session 1 | Session 2 |
| --- | --- | --- |
| SQL path | CREATE | LOAD |
| Account/player PK | 2 / 2 | 2 / 2 |
| Account label | msw-guest-2 | msw-guest-2 |
| aid / role_guid | 2 / 2 | 2 / 2 |
| Region | MAS / 4 | MAS / 4 |
| Persisted profile | minimal JSONB above | identical JSONB |
| Account/player rows | 1 / 1 | 1 / 1 |
| Backend PID | 51672 | 3224 |
| Client PID | 40039 | 53337 |
| Connection observation | 180.768 s | 161.347 s |
| Healthy hall samples | 34 over 165.703 s | 30 over 145.442 s |
| Completed activities/pongs/time | 1 / 18 / 1 | 1 / 16 / 1 |
| Outgoing frames/bytes | 25 / 519 | 23 / 501 |
| Stop | planned gateway deadline, then client stop | client stop/socket EOF, backend exits |

Both sessions prove original AccountAvatar/PlayerAvatar creation and promotion,
ONLINE, EventOnPlayerLogin, OnLoginSucc, LoginUI exit and hall_main.Start/HallUI.
The accepted PlayerAvatar profile matches the loaded SQL values. Original hall
FSM is [ONLINE=11, IN_HALL=1, OUTOF_GROUP=16, MATCH_IDLE=5], entry finished,
loading hidden and hall network wait false. Final connected hall is visible,
ping=35ms in both sessions. Session 1 settings opens/closes through real input.
Optional store/social/SDK failures remain the known Phase 6A limits.

Between runs, both client/backend stopped. PostgreSQL was also cleanly stopped
and restarted, retaining its data directory. Its start time changed while all
account/player lifecycle timestamps and migration records remained identical.
No database reset occurred. Returning LOAD created **zero duplicate rows**.
Both directions of each persistent zlib stream independently inflate exactly to
the captured application frames. Credentials/SDK captures/screenshots stay in
ignored private evidence. Published guest hash references are truncated.

[Session 1](session1.json), [Session 2](session2.json),
[restart comparison](restart_comparison.json),
[database restart snapshot](after-db-restart.json),
[creation](checkpoints/03-first-guest-created.md),
[reload](checkpoints/04-returning-guest-loaded.md),
[restart checkpoint](checkpoints/05-restart-proof.md).

## Tests, changes and artifacts

**84/84 pass**, zero skips. All **60 prior test sources remain unchanged**,
including every Phase 5 fixture/test. New tests: 19 persistence tests (17 real
PostgreSQL paths and two credential checks) plus five persistent hall/association
tests. Coverage includes create/relationship, unique IDs, idempotent lookup,
profile/region/ID round-trip, fresh-process reload, migration initialization/
repeat/checksum/rollback, duplicate races, partial creation rollback, missing/
corrupt player, unknown/malformed credentials and unavailable DB. Integration
tests create/drop only independent temporary schemas. [Tests](tests.json).

New server files: persistence/{db.py,guests.py,dev_db.py,README.md,requirements.txt,
migrations/001_guest.sql,tests/test_guests.py}, dev_gateway/{accounts.py,
guest_bridge.py,tests/test_persistent_hall.py}. Changed gateway server.py and
README.md. New .env.example; .env and .local ignored. No Compose files added.
New dev-overrides/src/guest_observe.py; prepare.py and override README updated.
Legacy in-memory proof modes remain explicitly available and regression-safe.

Analysis artifacts include this report, five checkpoints, identity_flow.md,
schema.md, migration_state.json, attempts.json, tests.json, session1.json,
session2.json, restart_comparison.json, phase6c_readiness.md, unresolved.md,
cleanup.json, secret_audit.json, database/process snapshots and reusable
backup/stage/watcher/publish/test/audit tools. Private evidence is ignored.
HANDOFF.md/ROADMAP.md and startup instructions are updated.

## Cleanup and next milestone

Original **112 document hashes**, runtime neox.xml and APK/OBB/ARM64/NPK hashes
verified unchanged. All temporary overlay/server-list/generated player-local/
chat/combat files removed or original bytes restored. Both clients/backends and
proof watchers stopped, TCP/UDP 22104 free. PostgreSQL stopped; data, migrations,
project configuration and the sole client project credential retained. Emulator
remains running. Zero new updater assets were created. Generated host staging
files removed. No secrets found in publishable Git candidates.
[Cleanup](cleanup.json), [secret audit](secret_audit.json).

Start/stop/reset commands are in [database README](../../server/persistence/README.md)
and [gateway README](../../server/dev_gateway/README.md). Main limitations are
the local ADB association, one-client bounded gateway, absent SDK identity, lost
credential recovery and optional hall feature services. See [unresolved](unresolved.md).

Exact recommended Phase 6C starting milestone: **bounded source/wire audit of one
existing practice-entry path from the persisted player's HallUI**, identify its
first request/response and battle-preparation dependencies before implementing
one source-supported practice creation response. [Readiness](phase6c_readiness.md).
No Phase 6C work is included in Phase 6B.
