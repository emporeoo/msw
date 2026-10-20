# CONTRACT_CONFLICT: Stage A reproduction is not exact, so Stage B must not proceed

**Status: BLOCKED for owner decision. No production code was written. No frozen file was
edited. Nothing was staged, committed or pushed.**

Phase 7J-0, 2026-10-20, after the owner-authorized bounded Stage A audit. The audit fixed
three genuine defects in my own reproduction model and cut the residual by 100×, but exact
reproduction at tolerance 0 (`SCOPING.md` §8, B1) is still not achieved. That is a declared
STOP condition: "exact reproduction of the Stage A positions and records fails".

Read [stage_a_audit.md](stage_a_audit.md) for the full audit, the evidence and the
recommended next experiment.

## What is proven and reusable

Stage A ran to completion under the established reversible overlay and the device was
restored byte-identically, twice (`probe_cleanup.json`):

- 11 cases, 1 410 frame positions, zero probe errors (`PHASE7J0_MOVEMENT_OK 11 0`);
- every case in a **fresh mapper instance** — the audit confirmed the mapper keeps per-unit
  trace and movement-pool state across `RemoveUnit`/`AddUnit`;
- 113 documents, `neox.xml`, APK/OBB/`libclient.so` and the retained guest verified
  identical; the guest credential recorded as a hash only.

`native_movement_oracle.json` is verified frame-for-frame identical to the raw capture, and
`native_oracle.md` documents the measured contract. Both are **CONFIRMED (client-native
oracle)** and worth keeping regardless of this conflict.

## The conflict

| Model | Overall position error | Cases exact |
|---|---|---|
| `fit_rule_v1.py` (as first reported) | 179.875572 | 4 / 11 |
| `fit_rule_v2.py` (after the audit) | **1.639792** | 5 / 11 |

Three defects in **my model** were found and fixed, none of them in the oracle, the probe or
the native data:

1. **Trim is forward projection, not nearest point.** C7 shows a point the unit stands on
   surviving while the point behind it is dropped. Fixing this made **C6 exact** (26.44 →
   0.000000).
2. **There is a real 33 ms substep clock.** C3 and C9 take three substeps at frame 49 and one
   at frame 54; a 33 ms accumulator predicts three-substep frames at exactly 49, 98, 148,
   197, and the per-leg totals match `floor(dt/33)` exactly (24, 38, 38).
3. **Arrival is detected in two places.** C1 and C2 exhaust their budget and emit STOP on the
   *next* frame (13, 34), while C3 breaks with budget left and emits STOP in the *same* frame
   (54). The model now reproduces both.

The audit also ruled out measurement error: the oracle matches the raw capture exactly, case
isolation is complete, `dt` is the documented 15 Hz grid, sampling order matches source
`UpdateAIMovement4Server`, there are no mid-leg zero-motion frames, and positions reproduce
bit-exactly under float32.

## What remains unresolved

Six cases differ by **exactly one frame at each intermediate waypoint**:

| Case | Oracle WALK frames | Model WALK frames |
|---|---|---|
| C2 corner | 0, 14 | 0, 13 |
| C3 three segments | 0, 14, 35 | 0, 13, 34 |
| C5, C8 near/far, C9 | as C3 | as C3 |
| C7 | 0, 1 (correct) | STOP one frame late |

The oracle inserts one idle frame between reaching an intermediate waypoint and emitting the
next WALK; my model emits it one frame earlier. C7 shows the opposite for a zero-length leg
(WALK immediately). Every ordering tried satisfies one and breaks the other, and I will not
guess a rule to fit one case at the expense of another.

## What the owner must decide

1. **Authorize one narrowly targeted second differential (recommended).** A single straight
   leg reaching one waypoint, run twice with the budget phase shifted so arrival lands on an
   odd versus even substep, settles the ordering rule definitively. It is one small case and
   the device procedure, overlay and restoration are already proven. It is a new experiment
   beyond the approved case set, hence the request.
2. **Or re-scope B1** to the five cases that are exact today and defer the rest. That
   weakens the frozen acceptance gate, so it is the owner's call, never mine.
3. **Or defer 7J-0** and carry the measured oracle forward as the milestone's Stage A
   deliverable.

## What is already true

- Stage 0 complete: the 7J-0 runner works; baseline and final **814 run / 813 successful /
  N1 only**.
- The device procedure is proven reversible with two recorded byte-identical restores.
- `movement_path.json` is a verified staging plan: 80 units, 3.64 s, three segments, every
  segment clear, every point within 60 units of the hero and ≥128 units from a tower, a
  34.9-unit non-overlapping fixture start, and a trim-safe first point.

## Preservation and integrity

All original observations and unsuccessful diagnostics are preserved: `fit_rule_v1.py` (the
model as first reported, unchanged), `fit_rule_v2_candidate.py`, `sweep_rule.py`,
`sweep_rule_v2.py`, the raw capture, and the oracle verified identical to it. No tolerance,
scenario-specific hack, excluded case or parity claim was introduced; the comparison is
exact-equality or fail.

No production file, test, pin, golden, seal, protected path or frozen file was modified.
`server/combat_gateway/` is byte-identical to entry; the two owner-authorized supersessions
were never exercised because Stage B never started. The index is empty.
