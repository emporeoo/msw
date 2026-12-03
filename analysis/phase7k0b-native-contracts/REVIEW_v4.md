# Independent continuation scrutiny v4

2026-10-22. Separate reviewer agent, independent of the author. This review
changes only this file; earlier review verdicts and evidence remain preserved.

**Verdict: SOUND FOR THE MEASURED CIRCLE-ORDER AND ROOT-HEIGHT PROJECTIONS.**
The new evidence resolves the prior undiscriminated circle-radius defect on
these fixtures and materially improves the height evidence. No native mismatch
was found in the new measured projections. This is not checkpoint-A completion,
whole-primitive acceptance, GB/GM approval or dedicated-server parity.

## Independently checked

- `verify_captures_v4.py`: PASS, six circle cases, two discriminating cases,
  40 exact height cases, six recorded session restorations verified through the
  nested graph. `test_tie_provenance_v3.py`: **3 run / 3 successful**, no failures,
  errors, skips or expected/unexpected successes. No full suite was rerun.
- I independently regenerated all six frozen v3 correct-radius predictions and
  all six rejected r+10 predictions from building registrations and the candidate.
  All six native sequences match the correct predictions. Radius 810 in both
  registration orders rejects the erroneous padding prediction; the other four
  cases do not distinguish it. Twelve fresh-mapper observations repeat exactly.
- All **40** new root-map GetHeight outputs match the frozen predictions and
  model exactly, with **80** identical fresh-mapper observations and zero probe
  exceptions. The new queries include 17 fractional results and two -10000
  sentinel results, so this is more than a flat-height check.
- I independently checked the **40 old requested-destination heights** against
  the new model. All match. These include the **eight excluded obstacle-start
  fixtures**: this recount does not rehabilitate them or prove 40 valid force
  trajectories. Only 32 old force/expression fixtures remain valid.
- New height/region export metadata, nested raw hashes, expected ARM64/mapped
  hashes, arm64-final program, read-only/noanalysis flags, export headers and
  discard markers pass the verifier. No interactive ARMv7 evidence was used.
  ARM64 a4334c supports the explicit float32 interpolation and truncating
  `fcvtzs` indices, distinct from the spatial hash's floor conversion.
  The height-plane constructor supports signed-short decoding, -32767 sentinel
  conversion, minimum-valid-height fallback and the measured root-plane layout.
- Sessions4/5 public/raw seals, runtime environment, repeats, build/probe/
  overlay/static-building dependencies, original/restored neox bytes, backed-up
  document hashes and restoration summaries pass. Restoration remains recorded
  device evidence, not a fresh device verification by this reviewer.

## Qualifications and maintenance

1. **Prior T1/T2:** the new discriminating circle evidence and deep verification
   resolve those findings for these preserved packages. v2 remains historical
   evidence with its original input error; do not rewrite its predictions.
2. **Prediction chronology, INFERRED:** host timestamps place v3 preflight at
   02:16:10 UTC, before session4 launch at 02:17:18 and capture pull at 02:17:46.
   Height preflight was last written at 02:28:17, before session5 launch at
   02:29:07 and pull at 02:29:44. Frozen hashes match. This supports the intended
   sequence, with the same mutable-local-record limitation as TIE_REVIEW_v2.
3. **Root-height scope:** RootTerrain is a hash-gated root-map candidate. Forty
   samples do not establish all coordinates, subtile selection/offsets, layers,
   vertical expression integration or grounding/reset behavior. In particular,
   exact GetHeight is not exact full force movement.
4. **Regions remain static inference:** `RootTerrain.regions()` produces one
   ordinary component plus sentinel cells on this root map. There is no new
   native region-plane/connectivity comparison. The flood-fill export a53870
   supports the candidate's threshold/connectivity structure, but the region-api
   export a1eaf0 alone only establishes a four-argument boolean wrapper through
   vtable +0x518. Confirm the public binding, argument types and implementation
   before treating it as an oracle for region IDs or particular coordinate units.
5. **Current documentation is stale:** REPORT.md still says no v3 device capture
   has run, describes three/four-session totals, and says terrain y has no model.
   Update its current-state summary and immediate next action to incorporate
   the new measurements while preserving the distinction between GetHeight and
   vertical force behavior. REVIEW_RESPONSE.md also predates follow-up scrutiny.
6. **Verifier hardening, no current evidence defect:** the new radius validator
   compares frozen sequences to native results but does not regenerate those
   sequences from the candidate; I did that independently above. Future revisions
   should make that derivation reproducible and assert prediction/preflight list
   lengths before the zip loops in validate_radius_v3.py and verify_captures_v4.py.
   Present manifests pin the actual complete lists, and all current counts check.

## Exact continuation

Freeze held-out unequal-height force fixtures next. Derive requested/resolved y
and the source's **3D** 70-percent branch comparison independently, then construct
and verify full expressions, y samples, own-faction TRANS identities/frames and
reset/grounding through the terminal frames. Include upward and downward terrain
transitions; keep failed fixtures excluded and event-frame allowance zero.

Separately verify region/sentinel behavior through a correctly identified native
API and ray endpoints. The one-component candidate cannot supply a discriminating
ordinary-region crossing by assumption. Complete building insertion extents,
movement/bucket lifecycle, mixed unit/building ordering and capacity/query caps
before any broad ordered-selection contract. Geometry approval gates remain open.

No device/native probe, headless export, gameplay/training capture, database or
gateway operation was performed by this reviewer. No other file, production code,
accepted test/evidence, index, commit or push was changed.
