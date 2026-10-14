# Phase 7 starting milestone

Phase6C is complete for the visible original Hero Training path. Persistent
guest2 enters local match301/mapm1 with source-supported public catalogue,
selects Captain America1001, completes preparation, moves in CombatUI and returns
to connected HallUI. No continuous combat network dependency appeared.

Recommended next milestone: **one bounded online battle allocation and handoff
audit from the persisted hall**, following original PlayerLogic.RequestMatch /
DoRequestMatch, RequestMatchResult, confirmation/assignment and the actual combat
connection flow. Select a source-supported one-human AI mode during that audit,
then passively capture its endpoint/session/first packet before implementing any
game-server handshake. The present local practice path cannot establish online
combat framing, tokens or synchronization semantics.

Do not begin generalized queues, ranking, public rooms, multiple humans or
authoritative combat here. First Phase7 combat-network packet for Phase6C:
**none encountered**. ClientCombatGameOver is a one-time local result report,
not continuous replication. Any future sync=true NotifyServer route through
CallCombatNotifyMethod is a new transport/protocol audit, not a drop-in reuse of
the local engine observation.

Known foundation: existing SQL guest/profile, proven gate descriptors, stateful
zlib, active source selection and read-only ADB observers. Retained data and
credential must remain intact. Current practice server mode/startup is in
server/dev_gateway/README.md. No game_server service was added.
