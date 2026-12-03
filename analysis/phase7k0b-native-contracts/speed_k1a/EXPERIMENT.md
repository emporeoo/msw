# Speed-path native oracle (7K-1A)

2026-10-24. Prospective evidence for the 7K-1A speed path, not an approved contract.

Source consumer: `attr_trigger._ModUnitAttr_Speed` calls
`mapper.SetSpeed(unit.guid, max(round(unit.speed, 2), 1e-05))`. The replacement's human
mover is the production `collision.StaticMapper`, natively validated in 7C-9 at
speed 36 only. This experiment asks whether `SetSpeed` and non-36 initial speeds keep
`MoveOneStep` exactly equal to `StaticMapper` with its `speed` changed before a step.

Setup per case mirrors the accepted 7C-9 oracle (same Create, obstacle tables, 42
buildings, AddUnit fields, 15 Hz deltas, `InitUnitTrace` when `reset`, layer-3 tile
switch at 1000 ms and back at 7000 ms). Differences: the mapper is created and
terminated per case (precedent: 7K-0B probes), the initial speed varies, `SetSpeed` is
called before the scheduled frames, and every case runs 110 frames so fountain runs
cover both tile switches. `SetSpeed` and `SetParentTile` returns are recorded and must
be explained. 44 held-out cases (seed 61873), two repetitions.

Criterion: exact equality at every frame (GX candidate). Any residual is evidence for
an owner proposal, never a self-approved bound.

## Runbook (order matters)

1. Record entry state of MuMu, ADB and PostgreSQL; do not change PostgreSQL for the device run (in this session it was running for a concurrent suite and is restored stopped afterwards).
2. `speed_oracle_k1a.py freeze` before any device start.
3. `mumu-cli control --vmindex 0 launch`; `adb connect 127.0.0.1:16384`.
4. `device_session_k1a.py backup` (fresh Documents/neox/package hashes).
5. `speed_oracle_k1a.py build` (hash-gated overlay), then `device_session_k1a.py stage`.
6. `device_session_k1a.py launch`; wait for `PHASE7K1A_SPEED_ORACLE_DONE` in the runtime log.
7. **`device_session_k1a.py pull` before cleanup** (cleanup deletes the capture on device).
8. `device_session_k1a.py cleanup <label>`; verify the integrity record.
9. Shut down MuMu, disconnect ADB and stop a session-started daemon; record restoration.
10. `speed_oracle_k1a.py compare`.

Raw logs, backups and the capture stay under ignored `private/`.
