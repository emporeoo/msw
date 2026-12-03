# Spl2 crash-path diagnostic

2026-10-24. **CAPTURED DIAGNOSTIC, NOT ACCEPTED CRASH CONTRACT.** Original7K-1A
prerequisite. Exact installed ARM64 client RUN_ENV_SERVER is the stand-in, not the
missing original dedicated server. No production consumer or live ability enabled.

Independent pre-capture tooling scrutiny: REVIEW_TOOLING.md. Initial checker
defects were corrected. The first freeze failed JSON round-trip at the build gate,
before staging; crash_frozen_v1.json remains unchanged. Corrected v2 received a
separate serialization re-review,13/13 tests and43 dependency hashes verified.
crash_frozen_v2.json was written before build/stage/capture. Build/probe/frozen and
actually staged overlay hashes are bound by build-crash-v1.json and the checker.

CONFIRMED measured results:28 distinct fixtures, two identical repetitions,
56 successful native runs,0 probe exceptions. Native marker56/0. All28 predicted
ordered target lists and first collision frames match exactly; full raw Aggregate
lists also match28/28. Four fixtures each cover early, late, final-update collision,
lateral miss, friendly exclusion, multiple targets and blocked-stop diagnostics.

All28 prefix trajectories/own TRANS sequences match the existing crash-free bounds
through the collision callback, or all9 frames when there is no collision. Maximum
xz/TRANS residual0.000030517578125; y residual0; remaining compared fields/counts
exact. The source-vector query hypothesis has maximum input residual
0.000057220458984375. That is an observation with no new accepted tolerance, and
must not be confused with the unchanged trajectory/TRANS bound0.000031.

CONFIRMED native observations, per repetition:

- Create/SubTile28/28 True; AddBuilding1176/1176 True; source AddUnit,
  SetNoObstacle and TranslateByExpression28/28 True. Target returns are retained.
- Twenty fixtures collide. StopMove returns True20/20, including four final-update
  callbacks after the last Update already emitted END. Those four add no post-call
  movement records. Earlier collisions retain stop records with raw TRANS code4
  and movement type2 in the captured post-call pool.
- All four blocked-stop fixtures already move to a clear grid point during
  StopMove, before the explicit nearest/Transport calls. The callback intentionally
  checks the cached pre-stop coordinates, matching the source synchronization
  order. GetNearestPoint2 returns the same point as after_stop in all four;
  nearest_obstacle=False and Transport=True. Final positions equal after_stop.
  The final movement pools contain types3/5(code4)/2. This diagnostic does not
  isolate which native call emitted each record; that attribution remains UNKNOWN.
- No second-nearest branch was exercised. No arbitrary rotation, other model
  radius/tile/cadence, speed damping, moving targets or original-client spell
  gameplay is established.

INFERRED: composition and query arithmetic beyond these measurements. StopMove
already correcting a blocked position is an important observation, not a reason
to skip the source callback or presume arbitrary snap behavior. A further held-out
prospective matrix must predict stop/snap positions, individual call event pools
and subsequent frames, then receive independent scrutiny and any required owner
GB/domain approval before a production crash consumer. Existing bounds are intact.

CONFIRMED preservation:113 Documents/config/package hashes restored byte-identically,
retained guest unchanged, app stopped, generated overlay removed. Integrity record:
live/device_integrity-crash-diagnostic-v1.json. The primary emulator was already
running and remains running. ADB was absent and is stopped again; its extra alias
was verified to share the primary's kernel before shutdown. PostgreSQL stayed
stopped, port55432 closed. service-before-crash-v1.json and service-restored-crash-v1.json
record service state. Raw capture/runtime/backup/alias proof stay ignored in private/.

Post-capture review is SOUND AS CAPTURED DIAGNOSTIC EVIDENCE ONLY (REVIEW_CAPTURE.md).
NEXT_EXPERIMENT.md records the required held-out stop/snap work. Latest full production regression is
speed-dot-review-v1:1869/1868/N1,780 C/35 E,47 production hashes. This analysis-only
batch does not change production and does not replace original-client acceptance.
