# Stage A audit (bounded continuation, 2026-10-20)

Owner-authorized bounded continuation of the Stage A investigation only. This pass did not
start Stage B or Stage C, did not relax B1, and did not change the frozen scope. No
production code, historical test, golden, pin or frozen contract was modified. Nothing was
staged, committed or pushed.

## Verdict

**Still blocked, but the discrepancy is now localised and the residual is 100× smaller.**
The audit found and fixed **three genuine defects in my own reproduction model** (not in the
oracle, the probe or the native data). Exact reproduction is still not achieved: 6 of 11
cases differ, by exactly one frame at each intermediate waypoint.

| Model | Overall position error | Cases exact | Notes |
|---|---|---|---|
| `fit_rule_v1.py` (as first reported) | 179.875572 | 4 / 11 | nearest-point trim, frame-start arrival, no substep clock |
| `fit_rule_v2.py` (this audit) | **1.639792** | 5 / 11 | forward-projection trim, 33 ms substep clock, dual arrival detection, zero-length-leg rule |

## What the audit established about the oracle and the probe

The audit's first duty was to check whether the failures were mine or the measurement's. All
of the following were checked and are sound:

1. **Oracle fidelity.** Every one of the 1 410 frame positions in
   `native_movement_oracle.json` matches the raw capture
   `private/client0/phase7j0-movement.json` exactly (0 mismatches). The tracked oracle is not
   a transcription error.
2. **Case isolation.** Each case really does run in a fresh `mapper.Create`/`Terminate`
   pair. The audit confirmed the reason this is necessary: the mapper keeps per-unit trace
   and movement-pool state across `RemoveUnit`/`AddUnit`, so a shared mapper let earlier
   cases perturb later ones. Isolation is correct and complete.
3. **Case inputs.** `movement_probe_inputs.json` matches what the probe executed; the
   staged path, start and speeds are the intended ones.
4. **Frame accounting.** `dt` is the documented 15 Hz integer grid
   (`((i+1)*1000//15) - (i*1000//15)`, i.e. 66/67/67 repeating). Sampling order is
   `Update` → position → records → cleanup, matching source `UpdateAIMovement4Server`. There
   are **no mid-leg zero-motion frames** anywhere in the oracle, which rules out a
   probe-sampling offset.
5. **Float32 handling.** Positions reproduce bit-exactly under float32 accumulation, so the
   probe is not quantising.

So the mismatches are in the reproduction model, and the audit found three of them.

## Defect 1 — trim rule (was "nearest point", is "forward projection")

`fit_rule_v1.py` kept the nearest point index and dropped everything before it. The oracle
disagrees in C7, which starts at `(-472,-340)` with the path `[(-442,-340), (-472,-340),
(-472,-370)]`:

- the emitted WALK is `x2 = (-472,-340)`, `x3 = (-472,-370)` — so index 1 survives and
  index 0 is dropped even though index 1 is the point the unit is standing on;
- the very next frame emits another WALK and moves, i.e. the leg was already complete.

The rule that fits is **forward projection**: while the unit's offset from the first point
has a positive dot product with the first segment, drop that point. That drops the point
behind the unit, keeps the point under it, and is also what C6 needs. This single fix took
C6 from a 26.44 error to **0.000000 exact**.

## Defect 2 — there is a real 33 ms substep clock

`fit_rule_v1.py` assumed exactly two substeps per frame. The audit proved that wrong with a
clean quantitative test:

- C1 and C2 are flat two substeps on every moving frame (0 deviations over 90 and 110
  frames);
- C3 and C9 take **three** substeps at frame 49 and **one** at frame 54;
- a 33 ms accumulator predicts three-substep frames at exactly **49, 98, 148, 197** — frame
  49 is the first one, and C1/C2 end before it, so there is no contradiction;
- the per-leg totals match that clock exactly: leg 1 is 800 ms → `floor(800/33) = 24`
  substeps, legs 2 and 3 are 1267 ms → `floor(1267/33) = 38` each, and the observed substep
  counts are 24, 38 and 38.

So the substep budget is a 33 ms clock accumulated over moving frames. This is the
mechanism behind the C3/C9 "unexpected" frames the owner asked about, and it is a
**measurement fact, not a model choice**.

## Defect 3 — arrival is detected in two places

The STOP frame differs between cases, and the audit found why:

| Case | Last moving frame | Substeps used | STOP frame |
|---|---|---|---|
| C1 | 12 | 2 of 2 (budget exhausted) | **13** (next frame) |
| C2 | 33 | 2 of 2 (budget exhausted) | **34** (next frame) |
| C3 | 54 | 1 of 2 (budget left) | **54** (same frame) |

Arrival (`distance < 1.0`) is therefore tested both at the start of a frame and after each
substep inside the loop: an in-loop break with budget left stops immediately, while a break
on the budget's last substep defers the STOP to the next frame. That is the exact behaviour
of C1, C2 and C3 simultaneously.

## What remains unresolved

Six cases differ by **exactly one frame at each intermediate waypoint**:

| Case | Oracle WALK frames | Model WALK frames |
|---|---|---|
| C2 corner | 0, 14 | 0, 13 |
| C3 three segments | 0, 14, 35 | 0, 13, 34 |
| C5, C8 near/far, C9 | same as C3 | same as C3 |
| C7 | 0, 1 | 0, 1 (correct) but STOP one frame late |

The oracle inserts **one idle frame** between reaching an intermediate waypoint and emitting
the next WALK; my model emits the WALK one frame earlier. C7 shows the opposite for a
zero-length leg (WALK immediately). Every ordering I tried satisfies one and breaks the
other:

- resume inside the settle frame → C7 correct, C2/C3 one frame early;
- resume after the settle frame → C2/C3 still one frame early on the *first* leg only.

The residual is a single-frame ordering rule in the native waypoint transition that I have
not been able to pin down from the existing 11 cases, and I will not guess it. It is
1.64 units of accumulated position error, all of it downstream of that one frame.

## Why a second device differential is still the right next step

The owner authorized a narrowly targeted second differential "only where the current
evidence cannot distinguish competing explanations". This is exactly that situation, and the
distinguishing experiment is small and cheap:

- **One case, one leg, one waypoint, varied only by budget phase.** Start a unit on a
  straight leg whose length makes it reach the waypoint on an odd versus even substep, and
  record whether the next WALK lands in the arrival frame, +1, or +2. Two runs settle the
  ordering rule definitively.
- The device procedure, overlay and restoration are already proven and repeatable
  (`movement_probe.py`, two successful restores recorded in `probe_cleanup.json`).

That is a new experiment beyond the approved case set, so it needs the owner's explicit
authorization rather than my unilateral continuation. Nothing in this pass requires a device
run: the audit was completed entirely from the preserved raw capture.

## Preservation

All original observations and unsuccessful diagnostics are preserved:

- `fit_rule_v1.py` — the model as first reported (179.88 error), unchanged;
- `fit_rule_v2_candidate.py` — the exact variant that produced the 1.64 result;
- `sweep_rule.py`, `sweep_rule_v2.py` — every structural combination tested, with results;
- `private/client0/phase7j0-movement.json` — the raw capture, untouched;
- `native_movement_oracle.json` — verified identical to the capture.

No tolerances, scenario-specific hacks, excluded cases or parity claims were introduced. The
comparison is still exact-equality or fail.
