# Phase 7J-0 implementation report

2026-10-20. Source reconstruction and a client-native oracle, not dedicated-server parity.
**Verdict: BLOCKED** — Stage A produced a complete measured contract and a bounded audit cut
the reproduction residual 100×, but exact reproduction (B1, tolerance 0) still fails for 6 of
11 cases, which is a declared STOP condition. Stage B was therefore **not started**: no
production file, test, pin, golden, seal, protected path or frozen file was modified. Nothing
was staged, committed or pushed. 7J-1 was not started.

See [CONTRACT_CONFLICT.md](CONTRACT_CONFLICT.md) for the conflict and the owner options, and
[stage_a_audit.md](stage_a_audit.md) for the audit that followed the owner's authorization.

## Bounded Stage A audit (owner-authorized continuation)

The audit's first duty was to decide whether the failures were the measurement's or my
model's. It cleared the measurement on five separate checks (oracle identical to the raw
capture frame-for-frame; complete case isolation; correct case inputs; the documented 15 Hz
`dt` grid with source sampling order and no mid-leg zero-motion frames; bit-exact float32
positions) and then found **three genuine defects in my reproduction model**:

| # | Defect | Correction | Effect |
|---|---|---|---|
| 1 | Trim was nearest-point | Forward projection: drop points the unit is already past | **C6 became exact** (26.44 → 0.000000) |
| 2 | Assumed a flat two substeps per frame | A real 33 ms clock accumulated over moving frames | Explains C3/C9 frames 49 (3 substeps) and 54 (1) |
| 3 | Single arrival test | Arrival tested both at frame start and inside the substep loop | Explains C1/C2 STOP on the next frame vs C3 STOP in-frame |

Result: overall residual **179.875572 → 1.639792**, cases exact 4 → 5. The six remaining
cases differ by exactly one frame at each intermediate waypoint; every ordering tried
satisfies one case and breaks another, so the rule is not guessed. The recommended next step
is one narrowly targeted differential (a single leg, two budget phases), which needs owner
authorization because it is a new experiment beyond the approved case set.

## Entry

HEAD `e4279e493b5e1af11f472cf6b32d40fedaa56473`, branch `main`, empty index, only this
phase's files untracked. `implementation-entry.json` records the entry. Every hash in
`entry.json` `protected` (1 886) and `production` (99), every `scope_freeze_final.json`
hash (15), the EQ-1 freeze and pins v3 (44), 7I-2 history (1 700) with its 14 approved
replacements, and the 7H-2/7I-1 component seals verified. PostgreSQL was **stopped** at
entry; it was started without reset for each suite run and stopped again.

## What was built

All in `analysis/phase7j0-native-movement/`, plus one new runner:

| File | Purpose |
|---|---|
| `OWNER_DECISIONS_ADDENDUM_v1.md` | Records the four owner clarifications (narrow versioned supersession, death-path removal, 3 s path, no coincident spawn) without editing any frozen file |
| `preflight.py` | Read-only verification of own entry/freeze, EQ-1 freeze+pins, 7I-2 history/replacements, component seals, plus the authorized-supersession resolver |
| `run_tests.py` | The authoritative 7J-0 runner: full discovery including EQ-1's 19 tests, inherited audit hook and clock cleanup, both golden verifiers, fresh-label records |
| `movement_path.py`, `movement_path.json` | Derives and verifies the staged path against the real grids |
| `make_movement_probe.py`, `movement_probe.py` | Builds the overlay probe and runs the reversible device procedure |
| `native_movement_oracle.json`, `native_oracle.md` | The measured contract: 11 cases, 1 410 positions, 49→61 record frames |
| `fit_rule.py`, `sweep_rule.py` | Reproduce the oracle from a candidate rule; report exact residuals |
| `build_oracle.py`, `check_environment.py`, `pin_implementation.py`, `publication_audit.py` | Evidence builders and audits |

## Stage A decision table (filled from the oracle only)

Tier: **CONFIRMED (client-native oracle)** — the exact installed ARM64 client's mapper in
`RUN_ENV_SERVER`; a stand-in for the unavailable dedicated server, never proof of it.
Marker `PHASE7J0_MOVEMENT_OK 11 0`, one fresh mapper per case.

| Question | Answer |
|---|---|
| WALK cadence | Start of a leg only, plus one after each intermediate waypoint. No periodic WALK: 1 410 frames produced 61 record frames |
| x1/z1 | The authoritative position at emission, **not** the previous waypoint |
| x2/x3 | Next point, then following point; both equal the final point on the last segment |
| Speed field | **2200** = `int(22.0×100)` on WALK; 0 on STOP/TELE/AOI |
| Natural end | STOP at the arrival position, one frame after the last motion (C1 frame 13 at z −340.933; C3 frame 54) |
| `StopMove` | STOP immediately at the current position in the command frame (C4 frame 10) |
| Repeat same path | True no-op: no record, no re-heading, no motion (C5 frame 10) |
| New path | Fresh WALK with the pre-move position as x1, motion continues that frame (C6 frame 10) |
| Faction-1 receives faction-2 mover | **Yes for WALK/STOP at both near and far observer distances** on this no-fog map |
| AOI records | Yes, type 4: frame-0 for every pooled unit; `speed=1` enter when the observer is close; `speed=0` later in the far case |
| NEUTRAL contents | AOI records only, never WALK/STOP; the source then drops NEUTRAL before packing |
| Per-frame step | Two `f32(22.0/30)` = 1.4666748046875-unit float32 substeps, heading once per leg from the client's float32 sine/cosine polynomial; arrival at `distance < 1.0` |
| Trim | Nearest-point trim; C7 shows a point the unit stands on is kept and the point behind is dropped |

Full detail, including the three facts that block exact reproduction, is in
[native_oracle.md](native_oracle.md) and [CONTRACT_CONFLICT.md](CONTRACT_CONFLICT.md).

## Reproduction status (B1)

`fit_rule_v1.py` (as first reported) and `fit_rule_v2.py` (after the audit), against
`native_movement_oracle.json`:

| Case | v1 error | v2 error | v2 records |
|---|---|---|---|
| C1 straight, C4 `StopMove`, C6 new path, C10 `RemoveUnit` | 0.000000 (C6 26.44) | **0.000000** | match |
| C2 corner | 0.000000 | 0.733331 | differ by one frame |
| C3 three segments, C5 repeat, C8 near/far, C9 natural end | 0.733344 | 0.733344 | differ by one frame |
| C7 first point behind | 179.875572 | 1.639792 | STOP one frame late |

The residual is structural, not rounding, and it is now a single rule: the oracle inserts
one idle frame between reaching an intermediate waypoint and emitting the next WALK, while my
model emits it one frame earlier. C7 shows the opposite for a zero-length leg (WALK
immediately). Every ordering and accumulator variant tested is preserved in `sweep_rule.py`
and `sweep_rule_v2.py`; the audit that narrowed this is in
[stage_a_audit.md](stage_a_audit.md).

## Tests and verification

- Baseline (after repairing a module-shadowing bug where this phase's `preflight` hid
  EQ-1's): **814 run / 813 successful / N1 only** (`tests-baseline-3.json`; `baseline-1`
  and `baseline-2` are preserved diagnostics).
- Final: **814 run / 813 successful / N1 only**, zero failures/errors/skips/unexpected
  successes, `coverage_complete` true, `golden_error` null (`tests-final-3.json`,
  `tests-final-4.json`). The 7I-2 v2 seal reproduces at `52bb4f63…`, EQ-1's equipment seal
  at `a2a36871…`, and both component seals are byte-identical.
- Pins `implementation_pins_v1.json`: 37 phase files, plus the two authorized supersession
  entries with their original hashes and `changed: false`, because Stage B never ran.
- Environment: retained rows identical to entry (`environment-final-2.json`); the cluster is
  stopped with data retained (`environment-service-final.json`), matching entry.
- Publication audit: PASS, 0 findings, index empty (`publication-audit-final-3.json`).

## Device

Two probe launches, both restored and verified:

1. First launch crashed the client because I passed coordinate tuples to
   `MovePathPoints`, which requires `{x, z}` dicts (RESEARCH §3.1). That was my defect, not
   a native contradiction. Restored: 113 documents, `neox.xml`, APK/OBB/native and guest
   all identical.
2. Second and third launches succeeded (`PHASE7J0_MOVEMENT_OK 11 0`). The second exposed
   cross-case mapper state (trace and movement pool survive `RemoveUnit`), so cases were
   moved into fresh mapper instances; the third produced the final oracle. Both restored:
   113 documents byte-identical, `neox.xml` identical, package hashes identical, guest
   credential unchanged, only `phase7j0-*`, `server_list` and `dev-phase5a/` removed
   (`probe_cleanup.json`, timestamped 05:08 and 13:21 UTC).

## What was not run

- **Stage B** (production `ai_movement.py`, `match_runtime` phase, `combat_damage` death
  hooks) — blocked by B1.
- **Stage C** (original-client live walk) — depends on Stage B.
- No test was added, because tests are required to replay the oracle exactly and the oracle
  does not yet reproduce. `fit_rule_v1.py` and `fit_rule_v2.py` are analysis helpers, not
  tests; neither is wired into the runner.
- No native Ghidra re-export was needed; Stage A used the device mapper directly.

## Honest limits

The mover is a staged, scripted 4039 fixture, never a minion, wave or AI. The client native
is a stand-in, not the dedicated server. The oracle describes this client build only, at
`RUN_ENV_SERVER`, on this map with these 42 static buildings.
