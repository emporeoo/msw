# Current consumer status, 2026-10-24

The human lane consumer is now implemented and separately reviewed within its
source/native evidence bounds. See ../../phase7k1a-shared-core/SPEED_CONTRACT_K1A.md
and REVIEW_SPEED_REPAIR.md. The original capture report below describes the
pre-consumer snapshot; raw native evidence and measured scope remain unchanged.
No AI speed, original-client variable-speed or dedicated-server parity follows.

## Original capture report

# Speed-path native oracle: exact

2026-10-24, Opus rotation. **CONFIRMED measured evidence; GX candidate on the 44 measured
fixtures. Independent post-capture review: SOUND WITHIN MEASURED BOUNDS (REVIEW_CAPTURE_K1A.md).** This is the ARM64 client in
RUN_ENV_SERVER, not the missing original dedicated server. No production consumer is
enabled by this report.

## Result

- Tooling independently reviewed before freeze (REVIEW_TOOLING_K1A.md, B1-B4 resolved).
- Predictions frozen before any device action: `speed_frozen_k1a.json`
  (sha256 54e7de7d…d9ef), 44 held-out cases, seed 61873, 110 frames each.
- Native run: marker `PHASE7K1A_SPEED_ORACLE_DONE 88 0` — 88 runs (two repetitions),
  zero errors. Capture sha256 d64be417…03a8 (private).
- `compare`: **all 44 cases exact, 4840 positions, maximum axis error 0**, identical
  repetitions, captured inputs equal to the frozen inputs, build/probe/overlay hashes
  verified. Record: `speed_comparison_k1a.json`.
- Native returns per repetition: `SetSpeed` 81/81 True; `SetParentTile` 4/4 True (162/162 and 8/8 overall). Nothing to explain.

Measured domain: `MoveOneStep` at 15 Hz (66/67 ms) on the root map and fountain sub-tile 3
(both switch directions), faction 1, radius 2 / model radius 5.5, 42 static buildings,
trace reset and cached trace, initial AddUnit speeds 36 / 34.5 / 25.2, and `SetSpeed`
values 1e-05, 23.4, 34.5, 36, 36.01, 46.58, 48.6, 52, 56.6, 61.3 applied before a frame,
including consecutive-frame changes. Conditions: `SetNoObstacle(True)` (no unit-to-unit
obstruction), obstacle_class 10, map_class 0, steering_speed/walkable_angle 999, a fresh
mapper per case.

CONFIRMED: on the 44 measured fixtures the production `StaticMapper` with `speed` replaced
before a step reproduces native `SetSpeed` exactly. A constant-36 model differs in 28/44
cases, so the test discriminates. INFERRED: untested speed values, starts, radii, factions,
tiles, deltas and `time_rate`. At 1e-05 both sides hold position (StaticMapper skips steps
shorter than 0.001); 18 cases end stationary, so wall sliding is less heavily sampled.
That predictions were frozen before the device run rests on hashes plus file times only.

Consumer domain this justifies: the human-hero production `StaticMapper` with `speed` set to
the already-final `max(round(speed, 2), 1e-05)`, under the conditions above. It does not
cover `SpeedSpecialModify`/the attribute path (source-ported, not native), AI or soldier
movement, or dynamic unit collisions.

## What this does not establish

- No server consumer exists yet. The kit attribute model still refuses the `speed`
  trigger; it lacks source `SpeedSpecialModify` (soft cap above 52, soft floor below 22,
  times `time_rate`) and `round(speed, 2)`/`1e-05` handling, and the narrow 7C-9 fountain
  sets an unrounded speed outside the attribute model. These are integration work.
- AI/soldier movement (`ai_movement.py`) is a different mover; not covered.
- No original-client live proof of variable speed beyond the accepted 7C-9 fountain run.

## Preservation

Device integrity `live/device_integrity-speed-oracle-k1a-v1.json`: 113 Documents, neox
config, APK/OBB/native/NPK hashes identical; retained guest unchanged; client stopped;
overlay removed. MuMu was already running at entry and was left running; the ADB daemon
started by this session was stopped (`service-restored-k1a.json`). PostgreSQL was not
changed by the device run. Raw logs, backups and the capture stay under ignored `private/`.
