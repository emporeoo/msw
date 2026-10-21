# Phase 7K-0 independent review (Opus)

2026-10-21. Reviewer: Opus, independent of the executing agent (Sol). Governing scope: accepted
[SCOPING_v2.md](../phase7-master-scope/SCOPING_v2.md) §0, §3.4, §5, §11 and §18, and
[7K0_OUTLINE_v2.md](../phase7-master-scope/7K0_OUTLINE_v2.md).

**Verdict: READY FOR OWNER CONTRACT DECISIONS.** The research package is sound in method, preservation
and reproducibility. Several native claims were broader than the evidence; they are corrected in place
(§9). The corrected package does **not** yet fix 7K-1A's acceptance criteria. C-SHAPE and the 1001 spl2
self-LEAP landing path still need either a targeted 7K-0 continuation (recommended) or explicit owner GM
decisions (§7, §8). No bound or GM exception is approved by this review.

Labels follow CLAUDE.md: CONFIRMED / INFERRED / UNKNOWN. The native oracle is the installed ARM64
**client** in `RUN_ENV_SERVER`, never the unavailable dedicated server.

## 1. What was independently done

- Read every governing document and phase artifact, the probe sources, specs, reference models and
  evaluator, and the source files the claims rest on: `move_action.py`, `select_action.py`,
  `select_system.py`, `mapper_system.py` and `consts.py`. Source was read as hash-gated text only.
- Re-ran all six offline reproductions. All pass byte-for-byte.
- Re-analysed the four sealed native captures (149 cases, 298 repetitions) with new arithmetic checks.
  These checks are now the reproducible `review_checks.py --check`, which writes `review_checks.json`.
- Independently recounted the 13 port checklists with a separate AST and regex pass. Ran a
  known-secret and pattern scan over all 150 publishable files. Re-fingerprinted the retained database.
- Ran the full suite twice: once on Sol's unmodified package, once after corrections.

Not rerun: no device session, native probe, training pilot, live-client capture or headless Ghidra
export was executed. These are separate evidence tiers (CLAUDE.md), and the verdict did not need them.
Export provenance was verified from hashes and logs (§6). The interactive ARMv7 Ghidra session was not
used.

## 2. Reproduction and tests

| Check | Result |
|---|---|
| `extract.py --check` | PASS, 48 outputs |
| `compare_accepted.py --check` | PASS, 8 accepted 1001 comparisons |
| `analyze_inputs.py --check` | PASS, 6 bounded receipts |
| `analyze_traces.py --check` | PASS, NO-GO verdict |
| `notify_schema.py --check` | PASS, 629 classes, 0 parse gaps |
| `evaluate_contracts.py --check` | PASS after correction: 149 cases, **38 GX / 50 GB / 61 GM** (was 39/50/60) |
| `review_checks.py --check` (new) | PASS |
| Full suite, Sol's package (`tests-review-baseline.json`) | **997 run / 996 successful / N1 sole expected failure**; 0 failures, errors, skips, unexpected successes |
| Full suite, corrected package (`tests-review-final.json`) | **997 run / 996 successful / N1 sole expected failure**; 0 failures, errors, skips, unexpected successes; 14/14 tool tests; 126 historical test-source pins and 34 phase-tool pins verified |

**Windows encoding (CONFIRMED, legitimate).** The 3 failures and 2 errors in `tests-final.json` come
from `test_phase7g2b_tooling.SupersessionGuardTests`. The tests read the accepted
`analysis/phase7g2b-economy-leveling/continuation/owner_approval.json`, which contains a raw CP1252 `§`
(0xA7, invalid UTF-8), with the locale codec. Under `-X utf8` that read fails. The runner now starts the
inherited suite with `-X utf8=0`, which is the default mode the suite was accepted under. The phase tools
still run in UTF-8 mode. No byte, assertion or pin changed. A direct `-X utf8` invocation of an older
runner would still hit this. That is a carried hazard of the accepted file, not something to fix here.

**Inherited-runner adapter (CONFIRMED, not a weakening).** `phase.rebind_head` replaces only the 7J-2
runner's HEAD-equality lock with the verified current HEAD. It is the same pattern 7J-2 used for 7J-1.
Supersession checks still diff against the original `94ae3ce`, and all historical and production hashes
are still verified. The 7K-0 runner separately asserts `HEAD == d13025f` and pins 126 historical test
sources and now 34 phase tools. It writes labelled `tests-k0-*.json` records into the 7J-2 folder. It
never overwrites 7J-2's accepted `tests.json`.

## 3. Native observations versus reference-model matches

All 149 cases are **reproducible observations**: two fresh-mapper repetitions are byte-equal, with zero
exceptions, the ARM64 hash, `RUN_ENV_SERVER` and 30 FPS (CONFIRMED). That makes them oracle data, not
contracts.

| Category | Cases | Meaning |
|---|---:|---|
| Exact model match on the stated projection (GX) | 38 | Bullet types 2/8/3/1/7/14 clear/unit/building, removed guided target, straight grazing, teleport queries, triggers, sight toggles, straight position/unit paths |
| Model match within a float32 residual (GB) | 50 | Bullet 5/6 (direction only), Bezier 4/9 and circle-path 15, expression API slices, knock-up parabola, Bezier grazing |
| No reference model | 18 | 12 terrain bullets, type 13 ×3, primary path-wall and fly ×3 |
| Model fails | 6 | Bezier 4/9 building tangency (frame 7 versus 6); four terrain routes, A* residual 5.49 to 6.65 |
| Positions only, no event model | 2 | terrain flying (positions exact) |
| Membership only, order never compared | 34 | every shape case |
| Fixture defect | 1 | `path-crowding` (§4.6) |

The 88 GX/GB cases reduce to about eleven API slices. All of them sit on one narrow measured domain
(CONFIRMED, `review_checks.json`):

- every bullet heads +x (46) or -x (11) at speed 100, and only `guided-moving` turns;
- every shape query uses orientation 0;
- every expression and path moves along the x axis;
- every GB fixture has |coordinate| between 126 and 350.

Most reference models were also refined against the same captures they are scored on (disclosed:
fan padding, direction getters). Only the grazing session and the terrain landing fixtures act as
held-out predictions. **"GX" here means a model reproduces these fixtures exactly. It does not mean a
validated predictive model for the primitive.** That is why the full-roster gates must not read 38 GX
as 38 completed contracts.

No recorded-output lookup exists in `reference_models.py` (CONFIRMED by reading). Fixture constants
come from probe inputs. Two terms are fitted, not derived:

- **Native type 7.** The first-frame `+v/10` term was observed at a single speed. `v/10`, `speed/300`
  and a constant 1/3 are indistinguishable there, and no cited ARM64 export derives it.
- **Visibility model.** It encodes the probe's own toggle schedule.

## 4. GX/GB verification, bounds and exclusions

### 4.1 Zero-frame policy and exclusions (CONFIRMED correct)

Every GX/GB row has `proposed_frame_bound = 0` and exact event identity; a tool test asserts this. The
Bezier 4/9 building tangency (native frame 7, model frame 6) is correctly excluded. No ±1-frame bound was
introduced and no tolerance was tuned. Terrain bullets, type 13, routes and shapes are correctly left
open. The primary-fixture "wall" is a passable class-12 building, which CONTRACT now states on every
affected row, including `C-CRASH-wall`, which previously had no caveat.

### 4.2 Residuals are one float32 ULP and scale with coordinate magnitude (CONFIRMED)

Every GB position residual is at most **exactly one float32 ULP of the largest coordinate in its
fixture**, with a maximum ratio of 1.000. For example:

| Fixture | Residual |
|---|---|
| Primary fixture, near x=-320 | 0.0000305 |
| terrain-B, near 126 | 0.0000076 |
| terrain-A | 0.0000038 |

The collision grid spans about ±564, and one ULP for |coordinate| ≥ 512 is **0.000061**. The proposed
absolute 0.000031 therefore holds only where |coordinate| < 512. An implementation with the same
one-ULP arithmetic difference near the bases would fail it.

The same applies to bounds derived from positions. The Bezier direction residual (0.0000183) is a
one-ULP position error divided by a ~3.3-unit step, so it also doubles in the outer binade. The
knock-up residual is about 6 ULP of a height of 15. Source knock heights reach 40, so 0.000006 is not
transferable.

The direction-only residual for native 1/5/6 (5.96e-8) is one ULP of a unit vector. It is
magnitude-independent. Direction getters matter: kit source consumes `GetBulletMoveDir` (for example
`CreateBackBullet`).

### 4.3 Sufficiently verified native contracts (on the measured domain)

| Contract slice | Evidence | Reviewer view |
|---|---|---|
| C-TELEPORT `GetNearestPoint2` / `IsObstacle` / `IsObstacle2` | 30 queries, 8 non-trivial, including one where native picks the farther bottom-row corner (-78,-122) over a clear side cell (-78,-126) | **Verified (GX)** for layer 0, radius 20 and 50, static terrain. The ring order is genuinely discriminated |
| Penetrate landing primitives (`RayCastInverse`, `GetNearestPoint2(50)`, `RayCast` revert) | Blocked destinations in both terrain fixtures yield three distinct landings, and model destinations are exact | **Verified** for the primitives. Branch *selection* is the probe's source reading (S tier) |
| `TranslateByExpression` with authored one-second expressions | Position within one ULP; TRANS begin/update/end identities exact | **Verified as GB** on x-axis expressions |
| Bullet types 2/8/3/1/7/14: position, speed, status, events | Exact | **Verified (GX)** for ±x headings at speed 100. Type 7 is single-speed |
| Bullet 5/6 and moving-target guided direction | Positions exact, direction one ULP | **Verified (GB)** |
| Bullet 4/9/15 | One-ULP positions; building tangency excluded | **Verified (GB)** on the measured magnitudes |
| Straight crash grazing | ±9.5 hit on frame 14, ±9.501 miss | **Verified (GX)** for axis-aligned flight. Footprint orientation unknown |
| C-TRIGGER point circle and polygon | Enter 16, leave 33 | **Verified (GX)** on fixture. Edge inclusivity is not discriminated |
| C-TRIGGER unit | Enter 37, leave 62 | **Verified (GX)** on fixture. Whose model radius applies is ambiguous (§4.6) |
| C-SIGHT invisibility / true sight | 100 ms refresh; immediate hide; true-sight exposure at the next refresh | **Verified (GX)**, narrow: two units in range, no grass, occlusion or range edge |
| C-PATH straight position / unit | Own WALK/STOP and positions exact under `SetNoObstacle` | **Verified (GX)**, narrow |
| C-SHAPE membership at orientation 0 | §5.1 | **Reproducible** with the review candidate. Not a full contract |

### 4.4 GB bounds recommended for owner approval (reviewer recommendation, not approval)

| ID | Proposal (Sol) | Recommendation |
|---|---|---|
| GB-1 | Direction 0.000001 for native 1 (moving target) and 5/6; position, speed and frame exact | **Approve.** It is magnitude-independent, and source consumes direction |
| GB-2 | `TranslateByExpression` penetrate-landing slice: position 0.000031, frame 0 | **Approve, restricted to \|coordinate\| < 512 and x-axis expressions,** pending the continuation's rotated and edge fixtures. 7K-1A needs this slice |
| GB-3 | Bezier 4/9 and circle 15: position 0.000031, direction 0.000019, speed 0.000001, frame 0, excluding building tangency | **Defer** to after the continuation's heading and edge fixtures. Not needed before 7K-1B |
| GB-4 | Knock-up parabola 0.000006, frame 0 | **Do not approve as an absolute bound.** It was measured at height 15 only; source heights reach 40. Re-measure at the source height extremes (7K-1B) |
| GB-form | Absolute per-primitive numbers | Owner choice: (A) absolute numbers valid only on the measured binades plus an edge fixture, **recommended** and evidence-only; or (B) "≤ 1 float32 ULP of the sample's largest coordinate", which is cleaner but INFERRED beyond \|coordinate\| 350 |

## 5. The seven GM candidate groups

### 5.1 C-SHAPE: 91 kits / 32 pool (blocks 7K-1A)

New evidence (CONFIRMED, `review_checks.json`):

- **Large-query mismatches are explained.** The extra IDs (24-62) are hostile static buildings the
  model omitted. Adding them with their `model_radius` reproduces **membership in 33/33** queries
  within the collision grid.
- **Order is ascending centre distance** in 33/33: from the source for circle/fan/ring and from the
  centre for rectangles. Sol's evaluator never compared order; it only compared `sorted(members)`.
- **Ties are real and open.** 26 queries contain exact-distance ties. Duplicate tower registrations
  (for example 38/60, 24/48) always tie, and their order follows no ID rule: pair 31/54 appears both
  ways. This is consistent with an unstable heap.
- **`AGGREGATE_MODEL_RADIUS` changed no result** in any case, and source never passes it. The
  "both radius flags" coverage proves nothing about the flag.
- **Orientation untested.** Every query uses orientation 0. Source always passes live orientation:
  `atan2(dir.z,dir.x)` for fans and `-u_dir.y` for rectangles. At orientation 0, a mirrored rectangle
  rotation sign cannot be detected.
- **Server-only sight filter untested.** `if is_sight and switches.IS_SERVER: aggregate_type |=
  AGGREGATE_IS_SIGHT` is a server-only branch (`view_type == 1`). It was never exercised.
- **Off-grid registrations are inconsistent.** Units placed beyond the collision grid (x=680 to 9680)
  are returned by large circles but not by rectangles or rings. This is outside any gameplay domain.

Why it stays open: tie order, rotation and `IS_SIGHT` are all on the 7K-1A path, and 91 kits depend on
them. Recommendation: **targeted continuation first.** A GM decision should cover only what the
continuation cannot reproduce, most plausibly the heap tie order.

### 5.2 C-FORCEMOVE: 68 / 20 (blocks 7K-1A)

The terrain fixtures measured only the **penetrate** branches of `_CalcForceMoveDest`. **150 of 966**
source rows (17 heroes; pool 1001, 1007, 1022, 1058) take `_CalcNoPenetrateFMPos` instead. That path
uses the `mapper_system.RayCast` wrapper at the cast heading, a `target_pos_offset` side-step with
`GetHitObstacle`, and `IsObstacle2`.

**1001 spl2 (100121-100127, 100161-100167) is a non-penetrate LEAP with `target_pos_offset` 150.**
That is exactly the "self LEAP" in 7K-1A's scope. Its native primitive (`RayCast(x,z,o)` at a non-axis
heading) and its source-built expression (time 400, speed_rate 0.5) are unmeasured.

Most of "full source force move" is Python branch logic, which is a source-guided hand port, not
geometry. The native-geometry remainder is small and measurable. Recommendation: **continuation**,
not GM.

### 5.3 C-KNOCK: 50 / 18 (7K-1B)

The authored parabola and the `RayCastByPos` knock-back landing are measured. Piecewise apex, floating,
reset and control branches are source logic. **18 rows (heroes 1003, 1006 (pool), 1086) use
`TranslateByTrack`.** They share the missing track-resource reader with bullet type 13; Sol had not
recorded this. Decide with 7K-1B.

### 5.4 C-BULLET: track 13, binding and headings (7K-1B)

The type 13 resource loads and repeats, but no host reader exists. Source/native enum binding is
correctly marked open. The review adds the heading gap: no native type was measured at a non-axis
heading or at a speed other than 100. Recommendation: rotated-heading cases in the continuation
(cheap). Track 13 stays a GM candidate until a host track-resource reader is attempted.

### 5.5 C-CRASH: terrain callbacks, Bezier building tangency, oriented footprint (7K-1B)

The axis-aligned grazing result cannot distinguish an axis box from an oriented box or capsule.
Bezier building tangency is a one-frame model failure, correctly unbounded. A read-only `arm64-final`
look at the Bezier update and collision test is the natural next step. Not a 7K-1A blocker.

### 5.6 C-PATH: general routing, AOI and crowding (7K-1B cast range, 7M)

`path-crowding` is a **fixture defect**: the crowd units were added with `SetNoObstacle(True)`, so the
case is byte-identical to `path-position`. It was counted GX; it is now open. **Crowding is
unmeasured.** General routing differs from ordinary A* by 5.49 to 5.75 units, which is correctly a model
failure. Native hierarchical routing may be impractical to reproduce. An owner GM decision is the
realistic end state, but it is not needed before 7K-1B and 7M.

### 5.7 C-FLY: 14 / 3 (7K-5A)

The layer-2 sub-tile, parent switch, +1 height offset and direct flight positions are exact. There are
no events and no routes. Not a near-term blocker.

### 5.8 Other review findings

- **Unit trigger radius.** The observed effective radius 10+5.5 cannot say whose `model_radius`
  applies, because both units have 5.5. The point trigger adds no radius for the entering unit, so the
  owner's radius is likely (INFERRED).
- **Report counts.** The notify inventory has 107 reachable *names* but 106 classes; `NotifyUI` has no
  class. REPORT is corrected.

## 6. Parts A, B and D

**Part A (CONFIRMED).**

- Source resolution is hash-gated: 437 sources and 7 dependencies.
- Lambdas fail closed, and tests cover calls, signatures and non-numeric constants. Python 2 integer
  division is preserved.
- Nothing recovered is imported or executed.
- The 13 checklists match an independent AST and regex recount exactly: 147 `Action_*` sites, plus all
  function, yield and source-hash counts.
- The 1001 comparison against accepted basic-attack, combat and economy data passes.
- The five null AI rows are exactly 1035, 1042, 1055, 1060 and 1075; other empty rows are `{}`.
- `IS_SYNC` branching marks 28 classes, matching the master scope.
- The probe's fan half-angle (`data2/360·π`) and rectangle `length < 0.001` guard match source text.

**Part B (CONFIRMED, well bounded).**

- Opcode 489 recall, Heal and Flash, two opcode 124 learns and opcode 1455 summoner type 1 are decoded
  from authentic receipts, with server refusals logged.
- Locked slots and the absent actions 4/5/7/8 are recorded as fixture absences backed by hashed UI
  evidence, not protocol facts.
- The packer correction (trailing `None` retained) is supported by three independent lines: source
  bytecode, the installed dummy probe and the real 489 frames. 7K-1A's generic packer must follow it.

**Part D: NO-GO stands, with corrected reasons.**

- 1001's extra event 92 is `ECbEvent.ON_DELETED_BUFF` (INFERRED enum reading; all seven observed IDs
  map to coherent callbacks). It is an ambient buff expiry, not spell nondeterminism.
- 1001's mana difference at the same level is regeneration.
- **1014's same-level pairs are exactly equal** in names, events and encoded HP/mana.
- The real limits are **timing jitter** and the lack of a causal filter for ambient events. StopForceMove
  lands 372 to 404 ms after SpellStart and SpellEnd 1615 to 1651 ms (1001); 1014's SpellEnd spans
  1039 to 1052 ms.
- Useful limit: same-level notification-name order and argument *types* are a cheap diagnostic. Exact
  ticks, HP/mana and event streams are not an oracle without staging, which is not authorized. Training
  geometry is correctly excluded.

**Static ARM64 provenance (CONFIRMED).** All six export records name the installed hash and
`arm64-final:/arm64-mapped.bin`, with read-only and no-analysis set and `armv7_used=false`. Their
private file hashes match, and the Ghidra logs show the read-only discard marker.

## 7. Preservation, database and publication

- **Git.** HEAD is `d13025f`; the index is empty. Only HANDOFF.md and ROADMAP.md changed among tracked
  files. The full-suite tool test re-verified every tracked entry hash except those two.
- **Database.** Fingerprints are identical before 7K-0, after 7K-0, and at review start
  (`database-review-start.json`): 2 accounts, 2 players, 1 migration. It was never reset. It was
  started for the suites and stopped again (§10).
- **Devices.** The nine device-integrity records report 113 documents, neox, APK/OBB/native and NPKs
  byte-identical and the guest unchanged, with private raw hashes. Not re-executed: no device was
  touched by this review.
- **Publication.** The ignore rules cover `private/` and `__pycache__`. An independent scan loaded 5
  real local secret values (DB credentials, `.env`, account and player rows) and searched all 150
  publishable files. **0 hits.** No binaries were found. The only path hits are the game package's
  public log path in two live tools, which is not an identifier.
- **Size.** `native_kit_oracle.json` is 10.4 MB of numeric observations. Publishable, but large.

## 8. Owner decision table

| # | Decision | Options | Reviewer recommendation | Blocks |
|---|---|---|---|---|
| O1 | Accept 7K-0 as corrected research | accept / reject | **Accept**, with O11 as a separate continuation | Owner commit |
| O2 | GB-1 bullet direction 0.000001 (native 1 moving target, 5, 6) | approve / defer | **Approve** | 7K-1B |
| O3 | GB-2 expression API position 0.000031, frame 0 | approve on \|coord\|<512 and x-axis / defer | **Approve, domain-restricted** | 7K-1A self LEAP (with O9) |
| O4 | GB-3 Bezier/circle-path bounds | approve / defer | **Defer** until headings and edge are measured | 7K-1B |
| O5 | GB-4 knock-up 0.000006 | approve / reject / re-measure | **Re-measure** at source heights | 7K-1B |
| O6 | Bound form | (A) absolute per binade plus edge fixture / (B) ULP-relative | **(A)** | All GB |
| O7 | C-SHAPE GM | approve GM now / continuation then GM only for the remainder | **Continuation first**; GM probably only for tie order | **7K-1A** |
| O8 | Exclude off-grid registrations from the C-SHAPE domain | approve / reject | **Approve** (non-physical; record as domain limit) | 7K-1A |
| O9 | C-FORCEMOVE non-penetrate path (1001 spl2) | continuation / GM | **Continuation** | **7K-1A** |
| O10 | C-BULLET track 13, C-KNOCK track rows, C-CRASH, C-PATH routing and crowding, C-FLY | decide now / defer | **Defer** to their milestones; no GM now | 7K-1B, 7M, 7K-5A |
| O11 | Authorize targeted continuation "7K-0B" (reversible device probes, same harness) | authorize / decline | **Authorize** (scope in §9) | 7K-1A |
| O12 | Tier T | accept NO-GO / authorize staged training | **Accept NO-GO**; diagnostic use only; no staging now | none |
| O13 | 7J-3 in parallel | proceed / hold | **Proceed** (D-8; independent files) | none |

## 9. 7K-1A blockers, continuation and 7J-3

**Blocks 7K-1A:**

- C-SHAPE: rotation, tie order and `IS_SIGHT`.
- C-FORCEMOVE for 1001 spl2: the non-penetrate landing at a non-axis heading, the `target_pos_offset`
  side-step and the source-built expression.

Everything else 7K-1A touches is either verified on its domain or source-tier: teleport snap, the
packer, input shapes, checklists and kit data.

**A targeted continuation is necessary** unless the owner chooses GM for those slices. Proposed bounded
scope, using the same harness with fresh mapper, backup and byte-identical restoration:

1. C-SHAPE.
   - Fan and rectangle at four or more orientations, including a non-symmetric one, with points just
     inside and outside each rotated edge. This fixes the `-u_dir.y` sign.
   - Controlled equal-distance sets with varied registration order, including duplicate tower pairs, to
     model or bound the tie order. A read-only `arm64-final` look at the `Aggregate` sort may settle it
     statically.
   - `AGGREGATE_IS_SIGHT` with invisible and out-of-sight hostiles.
2. Force move.
   - The 1001 spl2 path on real terrain at non-axis headings: wrapper `RayCast`, the
     `target_pos_offset` 150 side-step, and `GetHitObstacle`.
   - `TranslateByExpression` driven by the source-built expression strings for that row.
3. One fixture with |coordinate| in [512, 564], so GB-2 can extend to the whole map.
4. Optional, cheap, for 7K-1B: one rotated heading per native bullet type, with a grazing pair; a
   crowding case with `SetNoObstacle(False)`.

No production code. The coverage exception register stays open until the owner decides.

**7J-3 can proceed independently.** Map-unit level timers use no 7K-0 geometry, and D-8 allows 7J-3
beside 7K-0, including a 7K-0 continuation.

## 10. Corrections made by this review

All are phase-local or current-state documents. No production code, accepted test, golden, historical
evidence, device, database row or credential was touched. Nothing was staged, committed or pushed.

| File | Change |
|---|---|
| `evaluate_contracts.py` | `path-crowding` no longer proposed GX (`fixture_defect`); measured-domain limits added to the bullet, expression and shape scope strings |
| `native_model_comparison.json` | Regenerated: 38/50/61; only `path-crowding` changed class. `native_kit_oracle.json` is byte-identical |
| `review_checks.py`, `review_checks.json` | New reproducible review derivation (§3-§6) |
| `tooling_pins.json` | `evaluate_contracts.py` re-pinned; `review_checks.py` added (34 tools) |
| `coverage_exception_register.json`, `source_model_candidates.json` | C-SHAPE, C-BULLET, C-CRASH, C-FORCEMOVE, C-KNOCK and C-PATH reasons and labels corrected; still seven open, unapproved entries |
| `case_coverage.json` | Caveats for force, knock, shape, crash, path and trigger rows; crowding marked NOT MEASURED |
| `CONTRACT.md`, `REPORT.md`, `unresolved.md`, `trace_pilot.md`, `REVIEW_PACKAGE.md` | Over-claims corrected in place; review notes added |
| `HANDOFF.md`, `ROADMAP.md` | Current state rewritten |
| `package_manifest.json` | Regenerated for the corrected package |
| `database-review-start.json`, `tests-review-*.json`, and the 7J-2 `tests-k0-review-*.json` | New review records |

Final service state: retained PostgreSQL stopped again with data retained (it was stopped at review start); ports 55432, 22104 and 22105 closed; database fingerprint at review end identical to 7K-0 entry (`database-review-end.json`). No device or gateway was started.

**Verdict: READY FOR OWNER CONTRACT DECISIONS.** Owner decisions O1-O13 are listed in §8. 7K-1A must not
start until O7 and O9 are resolved, preferably by the targeted continuation (O11).
