# Phase 7J-1 native movement findings

CONFIRMED means observations from the exact installed ARM64 mapper in RUN_ENV_SERVER,
SHA-256 `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
This client-native stand-in does not establish dedicated-server behaviour, which is UNKNOWN.

Two reversible original-client oracle runs executed ten fresh-mapper cases, 2,650 frames,
42 static buildings each, zero probe exceptions. Every case samples Update, positions,
faction 1/2/neutral records, then CleanupMovementInfoPool, on the 66/67/67 ms frame grid.
The raw results and observer hashes remain private. The public projection is
`native_wave_oracle.json`; `wave_movement_replay.json` records every residual.
No ARMv7 Ghidra output or unverified binding address was used as ARM64 evidence.

## Confirmed observations

- Both full mid-lane paths work. F1 inserts (-302,-278) around the home mid tower and
  (278,302) around the enemy mid tower. F2 uses the same corners in reverse. Both finish
  the complete lane within 679 frames. The full 24-soldier objective remains supported.
- Inserted navigation corners snap to their exact coordinates, emit the next WALK at the
  snapped coordinate, then move on the next frame. Source lane points keep the accepted
  sub-unit arrival rule. The WALK lookahead remains the next source waypoint until a
  blocked segment is actually entered; an upcoming inserted corner is not exposed early.
- `SetTarget(..., 0)` succeeds. The clear stationary case walks to eight units short of
  the target, snaps there and emits STOP at frame 28. This reflects the pair of radius-4
  native navigation footprints in these cases.
- Moving-target chase recomputes grid-cell destinations approximately every 300 ms and
  modifies both the chaser and the target's native paths through crowding. It is not a
  straight geometric pursuit. The centered stationary case ends at (42,2) for a (50,0)
  target, demonstrating navigation-cell quantization even without target movement.
- `CheckMoveLocation` returns integer 1, exactly CHECK_PROCESS_AI_STATE_PREPARE. It is
  successful, not an unexpected false return. Both distance 0 and distance 10 retain the
  requested destination in WALK and stop within one unit of it. The argument did not
  produce a ten-unit standoff in the measured clear case.
- Command records follow command issue order. Update-generated records follow AddUnit
  order even when MovePathPoints commands were issued in reverse order. A GUID sort is
  not supported by this experiment.

## Bounded reproduction audit and residuals

The production mover preserves the old eleven exact fixture trajectories and own-faction
records. New replay is exact for six of ten cases: F2 mid, the two move-to cases, both
two-mover orders, and clear stationary chase. Mid F1 packed own-faction records are exact,
with maximum position error 0.000030517578125 units and a one-ULP heading discrepancy.

The audit distinguished wrong lookahead, corner snapping, premature ordinary arrival,
unnecessary stationary-target repathing and command-order versus AddUnit-order defects.
Those defects were corrected. It also compared rounded atan2 with rounded atan of the
float32 ratio. The ratio variant removes F1 position residuals but introduces heading
differences on the final leg and worsens F2. The production implementation retains the
single established atan2 rule, without faction-specific or case-specific arithmetic.
Consequently mid F1 arithmetic reproduction is INFERRED at that recorded residual.
The native obstacle corners themselves are CONFIRMED and the production route table is
explicitly bounded to those measured mid-lane waypoint connections, not a new pathfinder.

Moving chase uses an INFERRED geometric endpoint eight units short of the target and
300 ms repathing when the target changes position. It snaps at that endpoint. This does
not reproduce native grid-cell quantization or crowding. Replaying against the *measured*
target trajectory gives maximum chaser errors of 9.252026280140187 units (centered case)
and 6.018140848639504 (clear corridor). Stationary centered chase differs by two units.
These are explicit residuals, not exactness claims or acceptance tolerance increases.
The permitted primitive fallback in the handoff section 6.4 applies. Crowding is the
already excluded U7 mechanism. The historical eleven-case exactness was never relaxed.

Trigger radius/tick edges and sight-grid eligibility were not probed. They remain the
bounded INFERRED models specified in the technical brief; this oracle does not validate
them. Native guided flight was not probed.

## Preservation and validation

Each run used a fresh backup. Each cleanup restored all 113 documents and neox.xml
byte-identically, verified APK/ARM64/OBB hashes, and verified the retained guest unchanged.
No NPK, original package, library or extracted master was modified. The two backups have
identical document inventories, original config bytes, package hashes and guest hashes.
`native_probe_cleanup.json` is the final cleanup record; raw backup/capture files remain
under ignored `private/native-client0` and `private/native-client1`.

Checks run directly, without any historical runner or accepted evidence overwrite:

- Historical movement replay: 11/11 exact, 34 own-faction records.
- Historical movement unit tests: 12 run, 12 successful.
- New movement tests: 3 run, 3 successful, including explicit residual accounting,
  initial/later visibility lifecycle, registered hero chase and atomic invalid target.

The full suite, original-client gameplay proof and secret publication audit belong to the
milestone integration pass. These native oracle runs do not replace gameplay proof.
