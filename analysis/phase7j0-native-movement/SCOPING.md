# Phase 7J-0 proposed scope: one server-owned walking unit

**Status: PROPOSED by Opus research. Not owner-approved.** This document does not change
the Phase 7 master scope, the M1–M9 gates, EQ-1/M10 policy or any earlier scope.
Evidence is in [RESEARCH.md](RESEARCH.md); open items are in [unresolved.md](unresolved.md).

## 1. Master-scope boundary (verified)

The master scope (`analysis/phase7-master-scope/SCOPING.md` §1.7, §10, §18, §19, §20 row 6)
defines 7J-0 as the **AI-movement native spike**: resolve the WALK/STOP/AOI movement
contract and path-follow model with a bounded ARM64 differential. It is a gate for 7J-1
waves. Its "minimum live proof" row says "native differential … no device run needed".

The master scope does not say whether 7J-0 adds production code. **PROPOSED:** 7J-0 also
delivers the smallest production path that the original client renders. The reason is
that a native differential alone cannot show that the unmodified client accepts
server-emitted opcode 6. This proposal extends the master row's proof tier from
native-only to native plus one live client. That extension needs **owner decision D2**.

## 2. Goals (PROPOSED)

- **G1 (Stage A, native oracle).** Measure the client-native `RUN_ENV_SERVER` mapper on a
  small case set:
  - `AddUnit`, `MovePathPoints`, `Update`, `GetCurrentPositionInfo`;
  - `GetAllMovementInfo(f)` for f ∈ {1, 2, NEUTRAL};
  - `CleanupMovementInfoPool`, `StopMove`.

  Record per-frame positions and every movement-info record. This fixes the emission
  cadence, x1/x2/x3 contents, natural-end STOP, enemy-faction delivery and AOI presence
  for the cases in scope.
- **G2 (Stage B, production).** Add one match-owned AI-movement component that:
  - moves exactly one server-owned unit along a short staged polyline of line-of-sight-clear segments;
  - updates that unit's authoritative position every frame on the existing `MatchRuntime` clock, under the existing lock;
  - journals source-shaped `NotifyAIMovement` (opcode 6) WALK/STOP frames per faction;
  - cleans up on stop, death, OVER and teardown.
- **G3 (Stage C, live).** With one original client, show the unit walking over multiple
  ticks and stopping at the intended point, with no receiver exception, and with
  restored device state.

## 3. Non-goals

The following are out of scope:

- Waves, the spawn queue, the soldier BT, lane AI and real lane waypoint data (7J-1).
- Attacks by the mover; aggro, chase or target selection.
- A*, pathfinding around obstacles, steering, crowding, radius 3 versus 4 and push-out.
- Fog display, full AOI/sight, grass, `IsInSightOfByFaction`.
- Computer-hero (7M), jungle (7L), the hero kit (7K), 7J-2 scaling and EQ-2.
- `restricted_area` clamping (no restricted area exists for 4039), TELE/TRANS/force move.
- Multiple concurrent movers, reconnect, UDP/KCP and WAN backpressure (F2).
- Any change to the human rocker path (`movement.py`, `replication.py`, opcode 12).
- Any HANDOFF/ROADMAP status change other than the 7J-0 row the owner authorizes.

## 4. Minimum vertical slice (PROPOSED)

| Step | Contract | Basis |
|---|---|---|
| Create | Existing `CombatDamage.create_target` → `NotifyCreateUnit` 245 for the single 4039 fixture (faction = enemy of the caster) | live-proven since 7F-1; unchanged |
| Command | New `move_path(guid, points)` mirroring `mapper.MovePathPoints`: points must be a non-empty list of dicts with exactly the keys `x`, `z` and finite numbers. It returns False and changes nothing for an unknown, dead or non-fixture GUID, after OVER or close, or when a segment is not line-of-sight clear on the static grid. An identical repeat path while moving is a no-op returning True. Optional native nearest-point trim only if Stage A demands it. | native 0xa16ce0/0xa28020 |
| Tick | Runs once per due 15 Hz frame inside `MatchRuntime._frame`, **after** `total_tick += delta` and `_accumulate`, **before** `_lanes`. It advances the mover's position using the Stage A-verified step rule and updates `SoldierState.x/z/yaw` and `mapper_units[guid]` (`x`, `z`, `moving`). | source `CoreGameUpdateFrame` runs `move_system` first |
| Emit | Opcode 6 records journaled under `FACTION(f)` with exactly the Stage A-observed records, cadence and faction set. The record shape is the source tuple: WALK `[guid,1,int(100*x1),int(100*z1),int(100*x2),int(100*z2),int(100*x3),int(100*z3),speed]` with `speed = int(speed*100)` (4039: 22 × 100 = 2200), and STOP `[guid,2,int(100*x),int(100*z)]`. One frame per faction per tick, records in GUID order, only when the list is non-empty. | 32acf5e0:205-247; 0xa50638 |
| Stop | At the final point (natural end), or by explicit `stop(guid)`, emit the Stage A-observed STOP and set `moving=False` | 0xa2aee4 |
| Death | No further records; the mover entry is removed together with the existing `mapper_units.pop`. Source skips dead units (no STOP). | 32acf5e0:185-186 |
| OVER/close | The runtime already freezes after OVER. The component refuses commands after OVER and is cleared by `CombatDamage` close/teardown. | match_runtime `_freeze`, combat_damage close |
| Delivery | Existing journal cursors; each faction-1 session drains independently; sends happen outside the lock | ARCHITECTURE "One match, one clock" |

**Test-fixture labelling:** the mover is a staged, scripted 4039 fixture driven by an
analysis-side live driver or by tests. It is not a minion, wave or AI. Production
sessions must not start it on their own. Default gameplay with no command is
byte-identical to today.

**Path for the live proof:** 2–3 segments, each 15–40 units, in open walkable ground
near the human hero's start. Every point must stay within 60 units of the human hero
(fixture sight is 100). Keep it at least 120 units from any tower so tower combat
cannot fire. Choose points from the static grid, not real lane waypoints.

## 5. Source-to-rule map

| Rule | Source | Tier |
|---|---|---|
| Mapper is position authority; position mirrored each frame | move_system 32acf5e0:76-101 | CONFIRMED (source) |
| AI movement runs first in the frame | combat_update 61ccb70a:286-288 | CONFIRMED (source) |
| Record packing, ×100 ints, dead skipped, NEUTRAL not sent | 32acf5e0:171-247 | CONFIRMED (source) |
| Opcode 6, pass-through list | 2268c82d:13, 5c357121, 85a212ac | CONFIRMED (source) |
| Client walks x1→x2→x3 then holds; STOP corrects or snaps | 0x77f258, 0x780ae0 | CONFIRMED (native ARM64) |
| WALK speed = int(speed×100); client ×0.01 | 0xa50638, 0x1db8168; 0x1da4f6c | CONFIRMED (native ARM64) |
| Path input dicts {x,z}; same-path no-op | 0xa16ce0, 0xa28020 | CONFIRMED (native ARM64) |
| Emission cadence, x1 timing, natural STOP, faction set, AOI | — | UNKNOWN → Stage A |
| Per-substep path-follow position | — | UNKNOWN → Stage A |
| Client acceptance and visible walk | — | UNKNOWN → Stage C |

## 6. Design constraints

- Reuse `MatchRuntime` (clock, frame grid, `CombatDamage.lock`, journal, cursors),
  `RuntimeGuids`, `CombatDamage` state and teardown, and `collision.MapGrid` line-of-sight
  checks. Do not add a second scheduler, thread, timer or lock.
- Do not move the unit with opcode 12, teleport/set-model-position frames, TELE records,
  client-supplied positions or a modified client.
- Do not add native emulation and do not translate Ghidra output into code. Native
  routines may be re-implemented only from documented semantics, and each must be proven
  by the Stage A oracle.
- Fail closed. Any unsupported input, unit or state refuses with no partial mutation and
  no output.
- New behaviour runs only when a mover is commanded. With no mover, every accepted golden
  and seal must stay byte-identical.

## 7. Acceptance gates (PROPOSED)

| Gate | Criterion |
|---|---|
| A0 Preflight | HEAD `e4279e4` or an owner-named later commit; empty index; EQ-1 pins v3, 7I-2 history/goldens, 7H-2/7I-1 seals and this phase's freeze verified. A new 7J-0 runner exists; EQ-1 files are unchanged. |
| A1 Native oracle | Stage A ran through the established reversible overlay, with device documents, configs, packages, NPKs and the guest restored byte-identically and recorded. A tracked summary JSON holds the case inputs, per-frame positions and all records. Raw output stays private. |
| A2 Decision table | Stage A results are mapped to the §4 open cells (cadence, x1/x2/x3, natural STOP, factions, AOI). Any result that contradicts §4 or RESEARCH §3 triggers **STOP** and `CONTRACT_CONFLICT.md`. |
| B1 Exactness | The server mover reproduces Stage A per-frame positions and the record sequence **exactly** (tolerance 0 on recorded float32/×100 ints) for every in-scope case. No tolerance may be invented; a residual means STOP. |
| B2 Wire | Opcode 6 frame bytes equal an independent oracle built from the source formula and Stage A records, not from production helpers. |
| B3 Safety | Negative, ordering, duplicate, death, OVER, teardown and cross-match tests pass (see handoff §6). |
| B4 Regression | All existing tests pass through the new runner, with N1 the only expected failure. The 7I-2 v2 seal, component seals and EQ-1 golden are byte-identical. Historical paths are unchanged. |
| C1 Live | One original client: the fixture visibly walks over at least 3 s across at least 2 segments; client-sampled positions show at least 10 distinct intermediate positions between the endpoints; it stops within 1 unit of the final point; zero `HandleAIMovement`/notify exceptions; device, guest and DB state restored. |
| C2 Honesty | REPORT labels the mover a test fixture, separates oracle, integration and live tiers, and makes no dedicated-server or minion-AI claim. |

Two-recipient delivery (two faction-1 clients) is **integration tier** by default. A
second live client is optional and allowed only if the 7C-9 two-client procedure runs
unchanged.

## 8. STOP and owner-approval boundaries

Stop and report, with no guessing, if any of these occur:

- Stage A cannot run under the established overlay procedure, or restoration fails.
- Stage A contradicts the CONFIRMED client or record semantics in RESEARCH §3.
- Exact reproduction (B1) needs native steering, A*, crowding or AOI modelling beyond
  straight clear segments.
- Enemy-faction records depend on sight or AOI in a way §4 cannot satisfy by keeping
  the path in sight.
- The client rejects opcode 6, raises in `HandleAIMovement`, or shows no motion while
  records were delivered.
- Any accepted test, golden, pin or historical file would need to change. Write
  `CONTRACT_CONFLICT.md` and wait.
- The work would need a second scheduler, client authority, packet spoofing, a native
  execution architecture or a change to the human path.

Owner decisions:

- **D1:** authorize the Stage A device-side native oracle (reversible overlay; same
  procedure as 7C-9/7D-1/7D-2).
- **D2:** accept 7J-0 delivering production code plus one live proof, beyond the master
  row's native-only wording.
- **D3:** accept the staged 4039 fixture as the mover, created by the existing API.
- **D4:** accept a new 7J-0 runner as the authoritative full suite at the post-EQ-1 HEAD.
