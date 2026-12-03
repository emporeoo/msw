# Independent native continuation review v6

2026-10-22. Separate reviewer agent, independent of the author. Scope is the
v5 force/v6 collision research only. This review changes only this file.

**Verdict: SOUND BOUNDED OBSERVATIONS; FAILED V5 FORECAST CORRECTLY PRESERVED.**
V6 isolates the missing circle raster behavior and predicts its measured queries.
It explains v5 landings retrospectively, without converting them to held-out
force proof. No GB/GM criterion, whole primitive or checkpoint-A closure is
approved. The oracle is the installed ARM64 client in RUN_ENV_SERVER, not the
unavailable dedicated server.

## Checks and results

- `evaluate_grid_v6.py`: PASS through the nested v1-v6 evidence/restoration graph.
  All **6 cases / 12 fresh mappers**, **2,904 obstacle results, 36 rays and 48
  region comparisons** regenerate from the candidate and match frozen/native
  results exactly, with identical repeats and zero exceptions. All recorded
  building-registration and AddUnit returns are True.
- `test_capture_integrity_v6.py`: **3 run / 3 successful**, no failures, errors,
  skips or expected/unexpected successes. Its corruption and paired-truncation
  checks preserve original bytes and reject the altered inputs.
- V5: **14 cases / 28 fresh mappers**, clear starts, recorded AddUnit/Translate
  returns True, identical repeats, zero exceptions. All 14 frozen branch labels
  match; **13/14 frozen landings match**. The diagonal failure at height-force-02
  remains in the frozen prediction/comparison, and verify() explicitly reports
  frozen_forecast_passed=false. It is not a passing independent force forecast.
- Conditional on captured expression registration and native xz, all terrain
  heights match; y residual is at most **0.000001430511474609375**. Conditional
  xz is exact and own-faction TRANS type/speed sequences have zero frame mismatch.
  These checks do not independently forecast expression registration/landing,
  and do not validate every field of a full movement record.
- I independently applied the v6 circle grid to the old 14 inputs and reran
  force_model_v5.predict: **14/14 landings**, xz residual **0**, y residual at
  most **0.000001430511474609375**. This is retrospective. Two branch fixtures,
  height-force-12/13, distinguish the source 3D 70-percent comparison from a
  planar comparison. No tolerance is accepted from these residuals.
- Nested new ARM64 export records/raw hashes, mapped headers, read-only discard
  markers and expected native/program flags pass. a6d368 supports subtracting
  terrain from expression absolute y and clamping the offset at zero for the
  measured terrain move type; a6d694 supports terminal reset. a54f2c supports
  radius + two cell widths and strict squared-distance raster membership.
- Binding bytes regenerate: IsSameRegion is a1eaf0, parse format `iiii`, vtable
  +0x518 resolves to a2f108. Its arguments are integer world x,z,x,z converted
  to floats, bounds-checked by a5a4fc, then compared by a5b628, which rejects
  sentinel regions even when both endpoints share that sentinel. This resolves
  the earlier wrapper-argument ambiguity for the tested API.
- Session6/7 build/probe/overlay/building hashes, runtime environment, public/raw
  seals, original/restored config bytes, backed-up documents and integrity
  summaries pass. All eight restoration graphs are checked. Device-side
  restoration remains recorded evidence, not a fresh device check by this reviewer.
- I inspected the parent's completed `tests-native-v6.json`: **1,012 run /
  1,011 successful / N1 sole expected failure**, zero other failure/error/skip/
  unexpected success. The full suite was run by the parent, not rerun here.

## Findings and scope corrections

**R6-1, CONFIRMED, P2: standalone binding graph has two missing code dependencies.**
bindings_v6.py imports `analysis/phase7j0-native-movement/native_bindings.py`,
which imports `analysis/phase7d2-removal-lifecycle/scan_native_refs.py`. Neither
helper is pinned by the phase's standalone provenance manifests. Current helper
values are correct and the full assignment runner separately guards historical
tracked bytes. Add both dependencies to the next versioned standalone manifest,
and assert the binding-derived native hash against the verifier's fixed NATIVE.
This is a guard gap, not observed native-image or evidence drift.

**R6-2, CONFIRMED, P3: correct the unequal-height count.** REPORT.md says all
14 v5 starts are unequal-height. Height-force-05 and -06 have start/requested/
resolved y all zero. The fixture set is **12 unequal-height cases plus two
equal-height controls**. All 14 starts are clear; none needs exclusion.

**Scope must remain explicit.** with_circles is a fixed-configuration candidate:
root grid, map_class 0, circle raster with the configured class12 exception.
It ignores OBBs, hardcodes that exception and does not reproduce arbitrary
obstacle tables, layers, overlap reference counts or removal. Isolated circles
use one center with radii 2/12/32. “Full scene” means the sampled local grid/rays
with all buildings registered; it does not certify every building elsewhere.

All six scenes return the same eight region booleans. This discriminates the
reported ordinary/sentinel/outside/boundary API cases, but not runtime region
plane updates or crossings between two distinct ordinary region IDs. The static
flood-fill candidate and ray region transitions remain broader open work.

Preflight hashes and local chronology support forecasts preceding capture:
v5 preflight 02:43:46 UTC, launch 02:44:29, pull 02:45:07; v6 preflight 02:54:23,
launch 02:55:04, pull 02:55:43. As before, mutable local records support this
chronology by inference rather than proving an immutable external freeze.

## Next action

Preserve v5's failed forecast and v6's successful component evidence. Freeze new
end-to-end force forecasts using the circle grid, then measure fresh unequal-height
inputs, including changed starts/headings, circle tangency/side branches and
upward/downward terrain. Compare independently predicted requested/resolved xyz,
source expression registration, every trajectory sample and terminal reset, plus
explicit TRANS fields with zero frame allowance. A successful component grid
test does not replace this held-out integration step.

Complete OBB/table/layer and movement/insertion/cap coverage only within the
required contract scope, and retain the source-runtime/live-skill distinction.
No device/native probe, headless export, gameplay/training capture, DB or gateway
operation was performed here. No other file, production code, accepted evidence,
test, index, commit or push was modified.
