# Independent tie-order follow-up review v2

2026-10-22. Separate reviewer agent, independent of the author. Read-only
investigation plus this new file only. FINAL_REVIEW.md remains unchanged.

**Verdict: USEFUL PREDICTIVE EVIDENCE, WITH REQUIRED CORRECTIONS.** The ordering
candidate reproduces the measured projections, but a circle-query radius error
is not discriminated by the held-out fixtures. This does not close C-SHAPE or
checkpoint A, approve GB/GM, or establish dedicated-server parity.

## Required corrections

**T1, CONFIRMED, P2: circle predictions use the wrong broad-phase radius.**
`tie_predictions_v2.py:31` uses 40 for native circle radius 30;
line 43 uses static radius +10. ARM64 `a31eac` retains the circle radius,
adds 10 for fan/ring, and uses the rectangle diagonal. The wrapper `a1c448`
and implementation `a32954` forward circle parameters without that addition.
These are hash-gated historical ARM64 exports, not the interactive ARMv7 image.

I independently recomputed all **20** new projections with the actual circle
radii: they still match. Thus the measurements are valid, but do not validate
this part of the candidate. Preserve v2 predictions/captures/comparison and
publish corrected v3 inputs. Before its capture, freeze fixtures whose predicted
order differs between r and r+10, using cell-edge/hash-collision placement.
Do not silently replace v2 or describe the current exact matches as proof of
the query-input arithmetic.

**T2, CONFIRMED, P2: v2 does not apply the corrected deep provenance checks.**
`tie_predictions_v2.py:66-77` verifies direct manifest hashes, then native hash,
returns and repeat equality. The six spatial export metadata files are pinned,
but their referenced raw export/log files are not traversed. Session3 restoration
metadata/backups are hashed without their semantic relationships being checked.
The public `native_ties_v2.json` is pinned, but its observation/raw hash is not
compared to the capture; run_env/FPS are not asserted. The v1 verifier only
traverses its original seven export records and sessions0-2.

All these present relationships pass my independent checks. This is a verifier
gap, not observed corruption. Extend the v3 verification graph to nested export
hashes/header/discard markers, expected ARM64 environment, public/raw seal
equality and session3 build/restoration relationships. Add negative checks that
exercise these gates without mutating preserved evidence.

## Verified corrections and evidence

- **R1 corrected for v1:** provenance_v1.json now covers the map files/masks,
  arithmetic helpers and original evidence dependencies. The verifier checks
  original build/overlay/building relationships, backups, restoration flags and
  nested export files. The new mocked-hash negative test rejects changed
  map/helper dependencies. `evaluate_v1.py --check` passes with original v1
  native/comparison bytes unchanged; **9/9 local tests pass**, no exclusions.
- **R2 corrected:** unresolved.md now identifies the misnamed mapper-init export
  as AddUnit/destruction. The new exports separately establish owner/hash setup.
- **CONFIRMED static evidence:** six new export records match every referenced
  raw hash, mapped header and read-only discard marker. Their expected installed
  ARM64 hash, mapped hash, arm64-final program and flags match. The Create/factory/
  owner/config chain, owner +0x58, unit hash 1024/256/50, building constructor
  512/256/100, reciprocal scale, bucket-head sentinel and insertion key/order
  agree with the exports. `fcvtms` confirms floor conversion for negative cells.
  Building insertion extent remains a candidate assumption as disclosed.
- **CONFIRMED old measurements:** I reconstructed ordered output for all
  **21 old projections**: 8 controlled ties, 12 rotated queries and 1 static
  duplicate-building query. All match using the candidate and float32 native
  positions/query centers. Membership was held fixed for this order-only check.
- **CONFIRMED new measurements:** `tie_predictions_v2.py --check` passes:
  **8 cases, 20 projections, 16 fresh-mapper repetitions, zero mismatches or
  exceptions**. Repeat pairs are identical. Captured return-map values and
  point AddUnit return values are True. The probe does not record every API
  return, including AddBuilding; qualify “all native return values” accordingly.
- Public numeric observation equals the raw capture; its raw hash, run_env=0,
  FPS=30 and repetitions=2 check out. Session3 build/probe/overlay/building hashes
  match; original/restored neox bytes and the six non-NPK document backup hashes
  match the 113-entry inventory. Device restoration is recorded evidence, not a
  fresh device verification by this reviewer.

## Prediction chronology and next action

Host records support the intended chronology: prediction file creation/write
**01:59:09 UTC**, overlay **01:59:36**, session launch record **01:59:52.509467**,
and pulled capture creation/write **02:00:17**. Candidate write time is earlier
and its current bytes match the frozen dependency hash. Prediction creation uses
exclusive creation and rejects an already-present capture at that path.

**INFERRED from this local timeline:** the present predictions preceded this
session3 launch/capture. Self-reported pre_capture=true, mutable filesystem times
and a current hash cannot independently prove an immutable pre-capture freeze or
the broad claim “no post-capture fitting occurred.” State that evidentiary limit;
retain these records and bind a new prediction hash into the v3 preflight record.

Next: correct T1/T2 and obtain discriminating held-out circle predictions first.
Then investigate movement/bucket updates, allocation/capacity and query caps,
complete building insertion, mixed unit/building traversal and source-consumer
selection. Terrain height/3D force branches and ray region semantics remain open
under the original review. No full suite, device/native probe, headless export,
gameplay capture or database operation was rerun in this review. No other file,
accepted evidence, production code, index, commit or push was modified.
