# Project PostgreSQL development database

Phase 7B adds no database tables, migrations or profile fields. Combat sessions and
verification state are in memory, linked to the existing hall allocation/player.
Before/after snapshots retain the sole account/player2 and identical timestamps/profile.
At Phase 7B the full suite was `analysis/phase7b-combat-login/run_tests.py`, 148 tests.
The current full suite is the latest phase runner (see [CLAUDE.md](../../CLAUDE.md));
through Phase 7D-2 no tables, migrations or profile fields were added. Normal
startup/stop and guest retention stay the same. Do not reset this database unless the
project owner explicitly asks (see below).

This uses already installed PostgreSQL **18** binaries. The tested host has
18.1 in `C:/Program Files/PostgreSQL/18/bin`. No Docker/Compose is installed, so
the project runs a separate user-owned cluster without touching the existing
system service, changing its credentials, or installing system software.
`initdb` creates this independent cluster as described in the
[PostgreSQL documentation](https://www.postgresql.org/docs/18/app-initdb.html).

From `D:/projects/superwar`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r server/dev_gateway/requirements.txt -r server/persistence/requirements.txt
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe -m server.persistence.dev_db status
```

Startup generates ignored `.local/postgres/credentials.json` and `.env`, creates
SCRAM credentials for owner `msw_owner` and application `msw_app`, creates
`msw_development`, applies migrations and checks connectivity. It does not
overwrite an existing different `.env` database selection. Optional
`MSW_POSTGRES_BIN` points at another existing PostgreSQL 18 binary directory.
The application role is neither superuser nor database/role creator.

Data persists under `.local/postgres/data`; PostgreSQL listens only on
**127.0.0.1:55432**. Existing host port 5432 is untouched. Local SQL/profile
operations use the non-superuser application role. Startup output and status
contain no passwords. Control/server diagnostics are ignored under `.local`.

Stop the project database and retain its data:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Explicitly destroy all development accounts/players and recreate the schema:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db reset --confirm-reset
```

Stop the game gateway first. Reset is never part of normal startup or tests.
Keeping the client credential after a deliberate reset creates a new account
for that credential on next login; reset is not account recovery.

`db.py` runs ordered SQL migrations under a transaction/advisory lock. Each
file's version, SHA256 and application timestamp is tracked in
`schema_migrations`. Unknown/changed applied migrations fail. New migration
failures roll back, preserving the prior schema and rows. Existing migration
files must not be edited after application.

`guests.py` owns lookup/create/save operations and validation. Same-credential
races serialize through a transaction-scoped advisory lock. Account/player
creation commits together; unique guest hashes and unique account relationships
enforce idempotence. Missing/corrupt players and unavailable DB fail clearly.
There is no fallback to the Phase 5 fixture in persistent mode. Psycopg
connection contexts commit success and roll back exceptions, following its
[transaction documentation](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).

Run all previous tests and real PostgreSQL integration tests:

```powershell
.\.venv\Scripts\python.exe analysis/phase6b-persistence/run_tests.py
```

Database must be running. Integration tests use unique temporary schemas and
remove only those schemas. They never reset or delete application rows.

Phase6C's current full suite includes practice regressions and all84 historical
tests: `python analysis/phase6c-practice/run_tests.py` (**102 tests**). Practice
adds no database tables or saved profile fields. Its public availability is
outgoing bootstrap metadata; local session lifecycle stays in memory. The same
account/player2 and minimal JSONB profile remain unchanged after live practice.

Phase7A's current full suite is `python analysis/phase7a-match-handoff/run_tests.py`
(**120 tests**: 102 historical unchanged + 18 match/handoff). Team, match request and
allocation state are in memory only; no tables or profile fields were added, and the
database after live matching is identical to Phase 6C.
