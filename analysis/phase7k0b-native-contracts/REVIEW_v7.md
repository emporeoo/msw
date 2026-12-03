# Independent v7 force forecast and proposal review

2026-10-22. Separate reviewer agent, independent of the author. Read-only checks
and this new file only. No criterion is approved by this review.

**Verdict: READY FOR OWNER DECISIONS ON THE EXPLICIT FINITE SLICES, AFTER THE
DOCUMENT CORRECTIONS BELOW.** The new force forecasts provide the held-out
integration evidence requested by REVIEW_v6. No additional broad geometry
campaign is necessary merely to present those measured slices to the owner.
They do not close full C-SHAPE/C-FORCEMOVE, checkpoint A or Assignment 1, and
must not become unrestricted production acceptance criteria by implication.
The oracle remains the ARM64 client RUN_ENV_SERVER stand-in.

## Independently verified

- `evaluate_force_v7.py`: PASS through the nested provenance and nine session
  restoration graphs. **16 cases / 32 fresh mappers**, identical repetitions,
  clear starts, zero exceptions; recorded AddUnit/Translate returns are True.
- I regenerated every frozen forecast from its input spec and map/building
  dependencies. The predictor contains no captured-output lookup and reads no
  native capture. The 16 start/heading/distance tuples have no overlap with v5.
  Source arithmetic, fixed prior circle-grid implementation and float32 helpers
  drive the forecast. Exact byte reproduction checks the frozen model/source
  dependencies, including Python 2 expression-string formatting.
- Independently checked **16/16 initial xyz, requested xyz, resolved xyz,
  branch labels and complete expression dictionaries**. The set has **6 uphill /
  10 downhill** cases: 10 ray-at-least-70-percent, 4 both-sides-blocked,
  1 negative-side and 1 positive-side. These are four measured branch classes,
  not every possible source branch variant.
- All **288 trajectory frames** have the expected frame identity and xyz
  comparison. Maximum xz residual is **0.000030517578125** and y residual
  **0.000001430511474609375**. Predicted-input terrain residual reaches
  **0.000030517578125**: this compares terrain at slightly differing trajectory
  xz values, unlike an exact GetHeight comparison at identical input coordinates.
- Independently checked **240 own-faction TRANS records**, exactly ten keys each:
  type, speed, id, guid, x1, z1, x2, z2, x3, z3. Every field other than x1/z1
  matches exactly; their maximum position residual is **0.000030517578125**.
  Record counts, empty post-end frames and frame identities match, with zero
  event-frame/non-position errors. This verifies the claimed record projection,
  not unmodeled observer-faction delivery or all fields of position-info state.
- R6-1 is corrected for the new standalone graph: preflight pins both binding
  imports and the evaluator compares the derived image hash with fixed NATIVE.
  Nested exports, installed hash, seals and session8 build/backup/config/
  restoration relationships pass. No device-side check was rerun here.
- Preflight creation/write at **03:09:50 UTC**, launch record at **03:10:16.821161**
  and capture pull at **03:11:00** support the pre-capture chronology by local
  record inference. Mutable local times are not an external immutable attestation.

## Corrections before owner presentation

**R7-1, CONFIRMED, P2: numeric proposal describes the wrong coordinate domain.**
CONTRACT_PROPOSALS_v7.md says the v7 fixtures have coordinate magnitudes below
512. Forecast-06 reaches z=-514 and forecast-08 reaches x=-514; frame 11 already
has magnitude 513.7587890625. The proposed 0.000031 xz bound does hold for these
finite measured fixtures, including those samples. Correct the description to
the actual finite domain, and retain the explicit fixture restriction. Do not
infer that all coordinates through magnitude 514 or all outer-map binades share
that bound. Include TRANS position residuals explicitly in the numeric criterion.

**R7-2, CONFIRMED, P3: R6-2 is not fully applied to the canonical report.**
The proposal says the v5 count is corrected, but REPORT.md's v5 section still
says “14 clear unequal-height starts.” It must say **12 unequal-height cases
plus two equal-height controls**. The later v7 6/10 split is correct. Mark the
v5/v6 scrutiny-pending paragraph as historical now that REVIEW_v6 exists.

## Proposal assessment and exact next action

The finite-fixture GX statements and GB proposals are reviewable. xz 0.000031,
y 0.000002 and event allowance 0 exceed or equal the observed maxima on their
named samples without changing historical criteria. No GM substitute or
reclassification of accepted contracts is needed for this presentation. The
original 12 clear-start edge expressions support only their measured xz bound;
they do not establish a broader vertical or whole-map domain.

Before asking for the owner's decision, apply R7-1/R7-2 and add/run the scoped
v7 integrity checks plus the latest full runner with a fresh label. The prior
**1,012/1,011/N1** record predates v7 and is not evidence that new tooling has
joined the full suite. Preserve v5's failed 13/14 forecast and all earlier bytes.
The proposed numbers remain proposals until the owner explicitly accepts them.

For implementation, define how each first consumer stays within an approved
geometry domain or fails closed. A criterion limited to 16 named fixtures is
an exact evidence-backed regression gate, not an automatic rule for arbitrary
live 1001 spl2 positions. The owner must decide the operational domain separately
if broader gameplay use is intended. This distinction is necessary before
dependent abilities consume these slices; it does not require expanding this
research checkpoint to every geometry primitive now.

Keep mixed/moving selection lifecycle and caps, OBB/table/layer behavior,
force animation/interruption/control semantics, non-tested region transitions
and authentic online skill proof open under their scoped consumers. No broad
coverage reduction is accepted by approving finite numeric slices alone.

No full suite, device/native probe, headless export, gameplay capture, DB or
gateway operation was run by this reviewer. No other file, production code,
accepted test/evidence, index, commit or push was modified.
