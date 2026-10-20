# DEEPSEEK → SOL handoff: Phase 7J-0

2026-10-20. Phase 7J-0 is **BLOCKED and transferred**. Do not treat this as approval for
Stage B or Stage C.

Read these four first; they are authoritative and this file does not duplicate them:

| Document | What it owns |
|---|---|
| [REPORT.md](REPORT.md) | What was built, the Stage A decision table, test counts, restorations, limits |
| [REVIEW_PACKAGE.md](REVIEW_PACKAGE.md) | Files added, per-gate reproduction commands, review challenge points |
| [stage_a_audit.md](stage_a_audit.md) | The owner-authorized audit: what it cleared, the three model defects it fixed |
| [CONTRACT_CONFLICT.md](CONTRACT_CONFLICT.md) | The blocker and the three owner options |

## 1. Current stage and exact blocker

**Stage 0 complete. Stage A complete (device restored). Stage B and Stage C NOT started.**

Blocker: `SCOPING.md` §8 / gate **B1** requires the production mover to reproduce the Stage A
oracle **exactly (tolerance 0)** before any production edit. The best reproduction model
still fails **7 of 11 cases**. That is a declared STOP condition, so no production code was
written.

## 2. What Stage A proved

Tier **CONFIRMED (client-native oracle)**: the exact installed ARM64 client's mapper in
`RUN_ENV_SERVER`, 11 cases, 1 410 frame positions, 61 record frames, marker
`PHASE7J0_MOVEMENT_OK 11 0`, zero probe errors. Client native is a stand-in for the
unavailable dedicated server — never dedicated-server parity.

Settled (full detail in `native_oracle.md`): WALK cadence (leg start only, never periodic);
`x1` = position at emission; `x2`/`x3` = current/next target, both equal to the final point on
the last segment; speed field 2200; natural-end STOP; `StopMove` STOP at the current position;
same-path repeat is a true no-op; new path emits a fresh WALK with the pre-move position as
`x1`; **faction-1 receives a faction-2 mover's WALK/STOP at both 27 and 400 units** (not
distance-gated on this no-fog map); AOI (type 4) records do occur; NEUTRAL carries AOI only.

Also proved: **the mapper keeps per-unit trace and movement-pool state across
`RemoveUnit`/`AddUnit`**, so every case must run in a fresh mapper instance.

## 3. Exact case status (verified by running the current model)

### 4 exact cases — position error 0.000000 AND record stream identical

| Case | Frames |
|---|---|
| C1 straight | WALK 0, STOP 13 |
| C4 `StopMove` mid-segment | WALK 0, STOP 10 |
| C6 new path while moving | WALK 0, WALK 10, STOP 36 |
| C10 `RemoveUnit` mid-walk | WALK 0 (stream ends, no STOP) |

### 7 failing cases — exact frame differences

| Case | Oracle (WALK/STOP frames) | Model | Position error |
|---|---|---|---|
| C2 corner | 0, **14**, 34 | 0, **13**, 34 | 0.000000 (records only) |
| C3 three segments | 0, **14**, **35**, 54 | 0, **13**, **34**, 54 | 0.733344 |
| C5 repeat same path | 0, 14, 35, 54 | 0, 13, 34, 54 | 0.733344 |
| C8 observer near | 0, 14, 35, 54 (+AOI) | 0, 13, 34, 54 | 0.733344 |
| C8 observer far | 0, 14, 35, 54 | 0, 13, 34, 54 | 0.733344 |
| C9 natural end | 0, 14, 35, 54 | 0, 13, 34, 54 | 0.733344 |
| C7 first point behind | 0, **1**, STOP **21** | 0, **1**, STOP **22** | 1.639792 |

**The single remaining rule:** at every intermediate waypoint the oracle inserts **one idle
frame** before emitting the next WALK (WALK lands at 14 and 35, not 13 and 34). My model
emits it one frame early. C7 is the opposite shape — a leg already complete when issued emits
its WALK immediately (frame 1) — but its STOP is one frame late. Every ordering tried
satisfies one case and breaks another.

## 4. File paths

**Tracked evidence (publishable):**
- `analysis/phase7j0-native-movement/native_movement_oracle.json` — the oracle. sha256 `4cb8d21a04e49f33819c8e63236adf78…`
- `analysis/phase7j0-native-movement/native_oracle.md` — the decision table
- `analysis/phase7j0-native-movement/movement_path.json` — staged path (80 units, 3.64 s, 3 segments, trim-safe)
- `analysis/phase7j0-native-movement/movement_probe_inputs.json` — exact case inputs
- `analysis/phase7j0-native-movement/probe_cleanup.json` — device restoration record
- `implementation_pins_v4.json` (current), `tests-final-6.json`, `publication-audit-final-6.json`,
  `environment-final-2.json`, `environment-service-final.json`

**Raw capture (private, git-ignored — do not move or edit):**
- `analysis/phase7j0-native-movement/private/client0/phase7j0-movement.json` — 353 456 bytes, sha256 `f37cb74c15db551747589977b0a34fd4…`. **This is the ground truth; the oracle is verified frame-for-frame identical to it.**
- `private/movement_probe.py` — the generated probe source (sha256 `254b619a3d64082d…`)
- `private/client0/observer.nxs`, `private/client0/probe-runtime.txt`, `private/client0/probe_hashes.json`
- `private/client0/documents-before.json`, `guest-before.json`, `package-hashes-before.json` — restoration evidence

**Reproduction models and diagnostics:**
- `fit_rule_v1.py` — the model as first reported (max error 179.875572)
- `fit_rule_v2.py` — current model (max error 1.639792). `fit_rule_v2_candidate.py` is a byte-identical copy
- `sweep_rule.py`, `sweep_rule_v2.py` — every structural combination tested, with results

**Probe/device tooling:** `movement_path.py`, `make_movement_probe.py`, `movement_probe.py`,
`build_oracle.py`, `preflight.py`, `run_tests.py`, `check_environment.py`,
`pin_implementation.py`, `publication_audit.py`

## 5. Commands to reproduce the mismatch

```powershell
# 1. The mismatch itself (no device needed). Exits 1 while any case differs.
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule_v2.py
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/fit_rule_v1.py

# 2. Rebuild the oracle from the preserved raw capture
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/build_oracle.py

# 3. Verify the staged path's frozen constraints
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/movement_path.py

# 4. Contract/integrity check (read-only)
cd analysis/phase7j0-native-movement; ..\..\.venv\Scripts\python.exe preflight.py verify

# 5. Full suite — START THE DATABASE FIRST, it hangs otherwise
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7j0-native-movement/run_tests.py <fresh-label>
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Re-running Stage A on the device needs the emulator at `127.0.0.1:16384` (~6 min):
`make_movement_probe.py`, then `movement_probe.py backup|stage|launch|wait|cleanup`, then
`build_oracle.py`. `backup` refuses to overwrite an existing backup, so a re-run needs a fresh
phase-local private directory or an explicit move-aside. That is deliberate.

## 6. Hypotheses (clearly separated from facts)

**CONFIRMED FACTS:** everything in §2 and §3 above, plus: trim is **forward projection** (C7
proves a point the unit stands on survives while the point behind is dropped); there is a
**real 33 ms substep clock** (three-substep frames at 49/98/148/197, and each leg's substep
total equals `floor(dt/33)`: 24, 38, 38); arrival is detected **both** at frame start and
inside the substep loop (C1/C2 exhaust budget → STOP next frame; C3 breaks with budget left →
STOP in-frame).

**HYPOTHESES — not verified, do not build on them without measuring:**
1. *(strongest)* The native waypoint transition costs one frame that my model does not charge:
   the unit reaches a waypoint, the next frame re-heads without moving, and the frame after
   that emits the WALK and moves. This fits C2/C3/C5/C8/C9 (14/35, not 13/34) but needs C7's
   immediate-WALK zero-length leg explained as a special case (leg already complete when
   issued).
2. C7's one-frame-late STOP may be the same missing frame seen from the other end, rather
   than a separate rule.
3. C2's record-only failure (position exact, WALK at 13 vs 14) suggests the position model is
   right and only the emission frame is wrong — i.e. this is a scheduling detail, not a
   geometry error.

**Evidence that would settle it (needs owner authorization — new case beyond the approved
set):** one straight leg reaching a single waypoint, run twice with the budget phase shifted
so arrival lands on an odd vs even substep, recording whether the next WALK lands in the
arrival frame, +1, or +2.

## 7. Failed approaches — do not repeat

- **Nearest-point trim.** Wrong; C7 keeps the point under the unit. Forward projection is
  correct. (Fixing this made C6 exact.)
- **A flat two substeps per frame.** Wrong; frame 49 takes three, frame 54 takes one. The
  33 ms clock is real.
- **A single arrival test (only frame start, or only inside the loop).** Wrong; the STOP frame
  differs by case and needs both.
- **An accumulator with period 33.333 ms.** Wrong; it mispredicts almost every frame. Only
  period 33.0 matches.
- **Resetting the accumulator per leg.** Wrong; breaks C3 frame 49.
- **Making the settle frame both idle and moving.** Circular; I oscillated between C7 and
  C2/C3 several times this way. Decide the ordering from new evidence, not by toggling.
- **Reusing one mapper across cases.** Produces contaminated results; the first attempt did
  this and its numbers are invalid. Fresh mapper per case is mandatory.
- **Passing coordinate tuples to `MovePathPoints`.** Crashed the client; it requires a list of
  dicts with exactly the keys `x` and `z`.

## 8. Approvals, frozen contracts, STOP conditions

**Approved:** D1–D4 in `OWNER_DECISIONS.md` + `owner_approval.json`. Four further
clarifications in `OWNER_DECISIONS_ADDENDUM_v1.md`: C1 narrow versioned supersession of
exactly `server/combat_gateway/combat_damage.py` and `server/combat_gateway/match_runtime.py`
(originals preserved, successors recorded in the phase-local pin manifest, no broad
exemption); C2 death-path removal of AI movement state with immediate-removal tests; C3 the
staged path must satisfy the 3 s live proof from Stage A measurements, criterion not reduced;
C4 no coincident fixture spawn.

**Frozen — never edit:** `SCOPING.md`, `RESEARCH.md`, `OWNER_DECISIONS.md`,
`OWNER_DECISIONS_ADDENDUM_v1.md`, `owner_approval.json`, `scope_freeze.json`,
`scope_freeze_final.json`, both handoffs, `entry.json`, `source_hashes.json`,
`native_movement.json`, `native_bindings.py`, `ExportMovement.java`, `record_entry.py`,
`freeze_scope.py`, `freeze_final.py`. `unresolved.md` is append-only. All are verified by
`preflight.py`.

**Mandatory STOP conditions** (`SCOPING.md` §8, `OWNER_DECISIONS.md`, brief §1/§3): Stage A
contradicts §4/RESEARCH §3; exact reproduction fails (currently true); backup/restore or
integrity fails; the client rejects opcode 6 or raises in `HandleAIMovement`; any historical
test, pin, golden, seal, protected path or frozen file would need to change; a second
scheduler, client authority, packet spoofing or human-path change becomes necessary; baseline
is anything other than 814/813/N1. On any of these: write `CONTRACT_CONFLICT.md` and stop for
the owner — never invent a tolerance, special-case a scenario, or drop a case.

## 9. Environment, integrity, Git

| Item | State |
|---|---|
| HEAD / branch | `e4279e493b5e1af11f472cf6b32d40fedaa56473`, `main` |
| Index | **empty**; nothing staged, committed or pushed |
| Changes outside `analysis/phase7j0-native-movement/` | **none** (verified) |
| Production files | **byte-identical to entry**; both authorized supersessions recorded with `changed: false` |
| Protected paths (1 886) / freeze (15 files) | all match |
| Full suite | **814 run / 813 successful / N1 only**, `golden_error` null, `tests-final-6.json` |
| Inherited seals | 7I-2 v2 `52bb4f63…`, EQ-1 `a2a36871…` — both reproduce |
| Publication audit | PASS, 0 findings, index empty (`publication-audit-final-6.json`) |
| PostgreSQL | **stopped** (as at entry), data retained, never reset |
| Device | restored byte-identically twice; `libclient.so` `63a1f6e4…4e9f`; guest credential unchanged (hash only) |

**Do not** stage, commit, push, reset the database, edit frozen files, edit historical tests,
or start Stage B / 7J-1.
