# Small PostgreSQL design and pre-live validation

Existing PostgreSQL 18.1 binaries initialize an isolated cluster at
.local/postgres/data, listening only on 127.0.0.1:55432. Separate msw_owner and
non-superuser msw_app, random SCRAM passwords in ignored files. Existing system
service/5432 is untouched. No Docker/Compose files are needed.

Two domain tables: accounts(id, guest_hash, created_at),
players(id, account_id, region, profile, created_at, updated_at). Account ID is
the wire aid; player ID is the wire role_guid. Both are database integer identity
sequences beginning at 2, bounded by positive signed 32-bit integers. This keeps
the existing MessagePack integer format and stays conservative around native
SDK integer reporting. No redundant numeric-ID columns. Player account_id is a
unique foreign key; one player per guest. Public account label derives from the
stored account ID. The empty AccountAvatar is a transport/login coordinator;
there is no evidence-backed profile initialization slot to populate in it.

Runtime entity ID MSWLOGIN0001 stays the existing per-connection routing handle
in this one-client bounded gateway, separate from durable aid/role_guid. No
multi-client routing or reconnect subsystem is added.

Classification before persistence:

| Field | Classification | Decision |
| --- | --- | --- |
| credential SHA256, account ID, player ID, relationship | REQUIRED FOR IDENTITY | persisted |
| region=4 | REQUIRED FOR CURRENT LOGIN/HALL | persisted |
| base login_entry=950104, hall_stub=0 | REQUIRED FOR CURRENT LOGIN/HALL | profile JSONB |
| base name='', level=1 | REQUIRED FOR CURRENT LOGIN/HALL profile snapshot | profile JSONB, unchanged client defaults |
| hero/combat/rank/display empty maps | REQUIRED FOR CURRENT LOGIN/HALL initialization | profile JSONB |
| created_at; player updated_at | USEFUL FUTURE METADATA | minimal row lifecycle evidence only |
| server time, login_type=LOAD_PLAYER(2) | current session metadata | built per session, not player persistence |
| account label | identity display | derived from account PK, no redundant field |
| SDK auth, currencies, ownership, progression | NOT NEEDED YET | omitted |

Migration runner executes numbered SQL files transactionally with an advisory
lock, records version/checksum/time in schema_migrations, rejects changed or
unknown applied migrations, and never resets on startup. Explicit reset CLI
requires --confirm-reset. Credential lookup/create uses a per-hash advisory lock;
account plus player creation is one transaction. An orphaned account fails
clearly instead of fabricating a replacement. DB errors have no fixture fallback.

Pre-live suite: 84/84 pass, including 60 unchanged tests, real PostgreSQL tests in
temporary independent schemas, process reload, race, rollback, migration and
corruption checks. Application domain tables remain empty before Session 1.
