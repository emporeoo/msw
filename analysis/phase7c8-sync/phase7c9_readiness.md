# Phase 7C-9 readiness: bounded mapper/collision and movement fidelity

Bounded Phase 7C-8 is complete. Start the next separately authorized task with a
matching ARM64 mapper/collision/pathfinding audit and one-human movement validation.
Phase 7C-9 has not started in this closure pass.

1. Identify and hash the exact live ARM64 libclient.so and matching analysis program.
   Trace mapper.MoveOneStep/Update, obstacle/terrain resolution and pathfinding calls.
   Preserve UNKNOWN where native/server evidence is absent; do not reuse ARM32 claims.
2. Establish fountain/intro mapper-layer setup and release alongside collision:
   buffs100044/100045, QUANSHUI_LAYER/FLYING_LAYER and in_quanshui transitions. Determine
   any movement restriction from source/native evidence, not inferred presentation.
3. Define the smallest collision-aware one-human stepping change, then validate
   free-space, obstacle edges, fountain entry/exit and server/client reconciliation.
   Keep one228,388,235 clock/gold,801/802 and strict supported489 ownership semantics.
   Valid unsupported controls remain captured/unapplied. Keep gameplay in memory.
4. Audit and bound movement replication fidelity: original idle12 need_send gate,
   separate movement cadence/phase, catch-up cap and dropped-time policy, timestamps,
   full/delta behavior and client smoothing. Establish tests before bounded live runs.
5. Only after the one-human slice is accepted, validate an additional real client.
   Gate TCP versus original UDP/KCP replication, loss/redundancy, per-client ownership
   and visibility/AOI (including804 reports) before multi-human parity claims.

Exit evidence: exact ARM64 hashes/source boundaries, mapper-layer state, bounded
collision/movement contracts and tests, reconciled client/server positions and healthy
transport, preserved historical fixtures/DB, refreshed captures/audit and full cleanup.
Additional-client proof must precede broad combat systems; do not begin with skills,
damage, AI, minions or towers. Results/reconnect/hall lifecycle remain separate work.

SendGameLoaded is an explicit compatibility gap, not a blocker for this collision and
movement work. Re-gate its missing host callback before results/game-over, reconnect
or hall match-lifecycle integration; do not invent an implementation.

Reusable stage: --stage move (180s), with entry/sync for isolation and pregame retaining
its pre228 boundary. Current closure suite:288/288 (168 combat,101 dev,19 persistence),
all252 historical tests/22 files unchanged. Capture is private ordered JSONL with a
bounded256-event summary/10s, gameplay state/progress1Hz and a final flush. No closure
live rerun was needed. Take a fresh reversible device backup for any new live cycle;
never overwrite the accepted proof's backup. Retained guest and database are intact.
