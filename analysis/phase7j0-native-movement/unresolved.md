# 7J-0 unresolved items (research section, 2026-10-20)

Implementers append new dated sections below. Do not delete this one.

## Blockers and owner decisions

- **U-RUN (CONFIRMED):** the latest runner `analysis/phase-eq1-equipment-core/run_tests.py`
  refuses at the committed HEAD `e4279e4`. `preflight.verify()` requires HEAD `85d3942`.
  This is not a 7J-0 feasibility blocker, but no full-suite record can be produced at HEAD
  until a new runner inherits EQ-1's checks (owner decision D4). EQ-1 files must not be
  edited.
- **U-DOC (CONFIRMED stale):** HANDOFF.md and ROADMAP.md say EQ-1 is "uncommitted"
  and "awaiting owner acceptance"; Git has it at `e4279e4`, equal to `origin/main`
  (local ref, no fetch). This research task was told not to edit top-level docs. The
  owner or the next scoped task should correct the state line.
- **D1:** authorize the device-side client-native oracle (Stage A).
- **D2:** 7J-0 proof tier extended to production plus one live client.
- **D3:** the staged 4039 fixture as the mover.
- **D4:** the new 7J-0 runner as the authoritative suite.

## Native and contract unknowns (resolved by Stage A, not by guessing)

- U-A1: emission cadence of WALK records (start, each waypoint, periodic or forced).
- U-A2: the exact x1/z1 at emission; x2/x3 on the last segment; natural-end STOP and its
  position.
- U-A3: whether faction 1 receives a faction-2 unit's records under
  `EnableSightMap(True, True)` on this no-fog map, and whether any `MOVEMENT_AOI` (4)
  records occur. `EnableMapAOI` is never called by recovered Python.
- U-A4: per-substep path-follow positions and the arrival rule on clear straight segments
  (presumed close to the 7C-9 rocker substep rule; unproven).
- U-A5: nearest-point trim behaviour when the unit is ahead of the first point
  (0xa28020 forward-projection test).
- U-A6: the native all-unit append loop at 0xa50aa8: when it runs and what its two
  predicates are (0xa6f9fc, 0xa6f788).

## Deferred functions (outside 7J-0)

- Full native path following around obstacles, A*/`SetTarget`/`MoveTo`/`CheckMoveLocation`,
  steering, crowding, radius 3 versus 4 and push-out (7J-1/7J-2 as needed).
- `restricted_area_*` clamping of x2/x3 (monsters/leash, 7L).
- TELE (3) and TRANS (5) records, mapper event callbacks, force/knock moves (7K).
- `UpdateReconnectMovement` (32acf5e0:572-602) uses `GenerateMovementInfo` and
  `NotifyOne`. Its guard `faction not in all_move_info_list` compares an int with a list
  of dicts. It appears to return early for every non-empty list (INFERRED source
  behaviour; reconnect is out of scope).
- Late joiners: a client connecting mid-walk sees no motion until the next record
  (INFERRED from the transition-only cadence). Reconnect resync stays with the carried
  reconnect gate.
- Real lane waypoints: `InitAllWayPoints` reads the map proto `waypoint` lanes 0–3, with
  f2 reversed. The data module has not been extracted. 7J-1 must extract it with the
  literal helpers and the P4 overlay check (lists usually have 5+ elements).
- P4 note: `ai_system` (1c5f43ae) overlay corrections affect hero-waypoint random offsets
  (`[-15, 0, 15, -30, 30]`, `[15, 0, -15, 30, -30]`, published as `[1..5]`/`[3,2,1,5,4]`)
  and line 2036. These matter for 7M, not 7J-0.
- Soldier speed scaling (`soldier_speed_min_level`) and `direct_kill_damage` (7J-1/7J-2).

## Historical carryovers (unchanged; not 7J-0 tasks)

N1; F2 WAN; F4; UDP/KCP; reconnect; external SendGameLoaded parity; D1–D3/door-68 OBB;
bullet/sight/trigger edges; 7H-2 live chase cancellation and the 200 ms rocker nuance;
180 s capture boundary; 7G-2B cooldown UI (7K); 7I-2 F3 default immunities; the economy
255 trailing default; 7G-1 score/P4 erratum; EQ-1 deferrals R1/R2 and limits; the
M10 decision.

## Precise follow-up experiments

1. Stage A oracle (DEEPSEEK_HANDOFF §3): settles U-A1 to U-A5 for the in-scope cases.
2. If U-A6 matters (for example, forced resync), add one more Stage A case:
   `SetForceSyncMovementInfo(guid, True)` and observe per-frame records. It is not
   needed unless Stage A shows unexplained records.
3. Stage C live: a read-only sampler of the fixture position and clogic state during the
   WALK sequence.

## Owner decisions (2026-10-20)

D1–D4 are APPROVED; see `OWNER_DECISIONS.md` and `owner_approval.json`. The open
decision items above are closed. U-RUN is resolved by the approved new 7J-0 runner
(D4), once DeepSeek builds it. U-DOC (stale HANDOFF/ROADMAP EQ-1 status) remains for the
owner or the 7J-0 closure documentation pass. U-A1 to U-A6 remain open until Stage A.

# 7J-0 implementation section (2026-10-20): Stage A resolved, B1 blocked

The research section above is preserved unchanged. This section records the implementation
pass.

## Resolved by Stage A (previously U-A1 to U-A5)

- **U-A1 (cadence) — RESOLVED.** WALK is emitted at the start of a leg and once after each
  intermediate waypoint; never periodically. 1 410 frames produced 61 record frames.
- **U-A2 (x1/x2/x3, natural STOP) — RESOLVED.** `x1` is the authoritative position at
  emission; `x2` is the current target and `x3` the next one, both equal to the final point
  on the last segment. STOP is emitted one frame after the last motion, at the arrival
  position (which is slightly short of the final point because of the < 1.0 tolerance).
- **U-A3 (faction delivery, AOI) — RESOLVED, and it contradicts the plan's assumption.**
  A faction-1 observer received the faction-2 mover's WALK and STOP both 27 units away and
  400 units away. Delivery is **not** distance-gated on this no-fog map. AOI (type 4)
  records do occur: frame-0 entries for every pooled unit, a `speed = 1` enter when the
  observer is close, and a `speed = 0` record later in the far case. NEUTRAL carries AOI
  records only and is dropped before packing.
- **U-A4 (per-substep positions) — RESOLVED.** Two `f32(22.0/30)` float32 substeps per
  frame with the heading taken once per leg from the client's own float32 sine/cosine
  polynomial reproduces C1, C2, C4 and C10 exactly. Arrival is `distance < 1.0`.
- **U-A5 (trim) — RESOLVED.** Nearest-point trim; C7 shows a point the unit is standing on
  is kept and the point behind it is dropped.

## New, still open

- **U-B1 (BLOCKING, CONFIRMED).** Exact reproduction fails for 7 of 11 cases. C3, C5, C8
  and C9 are off by 0.733344 with one record frame displaced by one frame; C6 is off by
  26.441966; C7 by 179.875572. The residual is structural: C3/C9 take 3 substeps at frame
  49 and 1 at frame 54 while C1/C2 are flat 2, so no single accumulator period fits all of
  them. Owner options are in `CONTRACT_CONFLICT.md`.
- **U-A7 (new).** The mapper keeps per-unit trace and movement-pool state across
  `RemoveUnit`/`AddUnit`. A probe that reuses one mapper lets earlier cases perturb later
  ones; every case now runs in a fresh mapper instance. Any future probe must do the same.
- **U-A8 (new).** A mid-walk `MovePathPoints` replacement (C6) is not behaviourally
  identical to a first path, even though its fresh WALK carries the pre-move position as
  `x1`. This needs its own differential.
- **U-A9 (new).** The record `guid` field is always 0 in this build; the unit GUID travels
  in `id`. Production must use `id`, not `guid`.

## Carried forward unchanged

U-A6 (the all-unit append loop), U-DOC (stale top-level EQ-1 status prose) and every
historical carryover listed above are untouched by this pass. Stage B and Stage C did not
start, so no production, test, pin, golden or device-integration work was performed.

## Integrity note

No frozen file was edited. The four owner clarifications of this session are recorded in
`OWNER_DECISIONS_ADDENDUM_v1.md`, a new phase-local file. The two authorized production
supersessions were never exercised: `implementation_pins_v1.json` records both with
`changed: false` and their original hashes.

# 7J-0 bounded Stage A audit (2026-10-20, owner-authorized continuation)

Stage B and Stage C were not started. No production code, test, golden, pin or frozen file
changed. Full detail in `stage_a_audit.md`; the decision request is in `CONTRACT_CONFLICT.md`.

## Resolved by the audit

- **U-B1 (partly resolved).** The reproduction residual fell from 179.875572 to 1.639792 and
  C6 became exact, after three defects in *my* model were corrected. The remaining failure is
  one specific rule, described below.
- **U-A10 (new, resolved): trim is forward projection, not nearest point.** C7 shows a point
  the unit stands on surviving while the point behind it is dropped. This also explains C6's
  mid-walk replacement, which was previously filed as a separate unknown.
- **U-A11 (new, resolved): a real 33 ms substep clock.** C3/C9 take three substeps at frame 49
  and one at 54. A 33 ms accumulator predicts three-substep frames at exactly 49, 98, 148,
  197, and each leg's substep total equals `floor(dt/33)` (24, 38, 38). This supersedes the
  earlier "flat two substeps" reading.
- **U-A12 (new, resolved): arrival is detected in two places.** At the start of a frame and
  again after each substep inside the loop. C1/C2 exhaust their budget and emit STOP on the
  next frame (13, 34); C3 breaks with budget left and emits STOP in the same frame (54).
- **Measurement cleared.** The oracle is frame-for-frame identical to the raw capture; case
  isolation is complete; inputs, `dt` grid, sampling order and float32 accumulation are all
  sound; there are no mid-leg zero-motion frames.

## Still open

- **U-B2 (BLOCKING, narrowed).** Six cases differ by exactly one frame at each intermediate
  waypoint: the oracle inserts one idle frame between reaching a waypoint and emitting the
  next WALK, and my model emits the WALK one frame earlier. C7 requires the opposite for a
  zero-length leg (WALK immediately). Every ordering tried satisfies one and breaks the other.
  The recommended experiment is one straight leg run at two budget phases, which needs owner
  authorization because it is a new case beyond the approved set.
- **U-A6** (the all-unit append loop at 0xa50aa8) remains unexamined and is not needed for the
  in-scope cases.
- **U-DOC** (stale top-level EQ-1 status prose) remains for the owner, unchanged by this pass.
