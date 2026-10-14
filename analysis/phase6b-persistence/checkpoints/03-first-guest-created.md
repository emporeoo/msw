# Session 1: committed CREATE and real HallUI

The first application login committed account PK=2 and player PK=2, mapping to
aid=2, role_guid=2, region=MAS/4, account label msw-guest-2. Initial application
counts were zero; counts after creation are one account and one player. Guest
hash reference is redacted in session1-db.json. Raw token stays on the client.

Existing original callbacks created/promoted AccountAvatar, sent unchanged
TryLoginGame, created/promoted PlayerAvatar, reached ONLINE and HallUI. The
project profile observer confirms accepted account/aid/role_guid/region and
minimal SQL profile. The server recorded CREATE, not a fixture or mock path.

180-second bounded connection completed. Original activity callback, repeated
HallPong and the 120-second UpdateServerTime callback completed. Common loading
cleared, original hall FSM [11,1,16,5], entry finished, network wait false.
Settings opened and closed using real input. No practice/match button pressed.

The gateway exited at its planned deadline; the client was then force-stopped.
PostgreSQL was cleanly stopped/restarted retaining .local/postgres/data. Snapshot
after-db-restart.json proves identical rows/profile/lifecycle timestamps and a
different database start time. No schema or data reset occurred.

Private gateway/runtime/screenshots and session1-process.json distinguish this
backend/client process from Session 2. The initial account watcher expired while
the UI was still at SDK prompts, before any connect_server or account response.
It was restarted with a longer observation window; packets were unchanged.
