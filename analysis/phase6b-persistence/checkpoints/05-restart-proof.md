# Complete restart comparison

Session 1 CREATE and Session 2 LOAD reference the identical stored guest hash,
account PK, player PK, aid, role_guid, region and minimal profile. Both backend
and client have fresh PIDs. PostgreSQL's start time changed while the account,
player and migration rows remained byte-equivalent after JSON normalization.
There was no database reset between sessions or during testing.

Database is the source of truth: repository loads row IDs, region and JSONB;
PlayerAvatar uses those loaded values. Fixture aid/role_guid=1 are absent from
the persistent player path. Account/player construction is atomic and retries
are idempotent; real PostgreSQL tests also prove independent-process reload and
duplicate-credential races.

Both sessions passed the original strict Phase 5 callback/UI proof and Phase 6A
hall health checks. Persistent zlib streams independently inflate to the exact
captured application frames in both directions. Published evidence distinguishes
CREATE from LOAD and excludes raw tokens/SDK captures. There are no duplicate
rows: counts remain [1,1] accounts and [1,1] players.

Phase 6B persistence/restart milestone is complete. Phase 6C has not started.
