# 7K-0B targeted independent contract review

2026-10-22. Reviewer: separate Codex agent, independent of the package author.
Scope: Assignment 1 checkpoint A only, starting from corrected 7K-0 review
sections 8-9. This review changes only this file.

**Verdict: SOUND AS BOUNDED RESEARCH EVIDENCE, WITH REQUIRED GATE CORRECTION.**
The recorded projections reproduce. This package is useful for continued
investigation, but is **not ready to close checkpoint A or fix whole-primitive
acceptance criteria**. Ordered selection, terrain height and ray region semantics
remain open. No GB tolerance, GM primitive or coverage reduction is approved.
The oracle remains the installed ARM64 client in RUN_ENV_SERVER, not the original
dedicated server.

## Findings

### R1. Complete the offline dependency gate before acceptance proposals

**CONFIRMED, P2.** `evaluate_v1.py:33-46` checks the files listed in
`inputs_v1.json`, but that list omits the map assets consumed at
`evaluate_v1.py:51` and the production arithmetic helpers imported by
`reference_models_v1.py:3`. A change outside the tested cells or helper inputs
can therefore pass this standalone check without an input-drift rejection.
The build records pin `mapper_buildings.json` and overlay bytes, but
`test_native_contracts.py:61-77` checks only the native/probe fields, not those
two artifact hashes. The export provenance and restoration summaries are also
outside the standalone seal's checked dependency graph.

This is a reproducibility guard gap, not evidence of drift: I independently
verified the present overlay/building hashes, export files and local restoration
artifacts successfully. Before presenting acceptance proposals, add a versioned
dependency/provenance manifest and a verifier covering the actual map inputs,
arithmetic helpers, probes/builds, exports and restoration records. Preserve
v1 captures and comparison bytes. Distinguish a new verification record from a
replacement of accepted or historical evidence.

### R2. Correct the spatial-hash investigation pointer

**CONFIRMED, P3.** `unresolved.md:5` says to inspect the mapper-init export and
follow constructor calls. `sight-export-mapper-init.json` names `a25bf8` and
`a25b1c`; their bodies are an AddUnit path and destruction path. They do not
establish the spatial-hash initialization parameters. The AddUnit path does
call a unit constructor (`a65b44`), which must not be mistaken for spatial-hash
construction. Rename or qualify this pointer and trace the actual hash owner
and insertion functions before claiming initialization is reconstructed.

## Independently verified

- `evaluate_v1.py --check`: PASS, both versioned JSON outputs byte-identical.
- `test_native_contracts.py`: **8 run, 8 successful**, zero failures/errors,
  skips, expected failures or unexpected successes.
- Three sealed captures: **62 unique cases / 124 repetitions**, identical pairs,
  zero probe exceptions. All captured AddUnit, TranslateByExpression and sight
  setter return values are True. Eight obstacle-start fixtures stay excluded.
- Six rotation pairs match membership. I separately checked the live Euler sign,
  equality of both DIST_SORT outputs and registration-sensitive tie sequences.
  The source-origin fan result is orientation-dependent as reported. No stable
  ID or insertion-order tie rule follows from these observations.
- Sight-cache filtering matches all 25 frames for the three probe enemies.
  Frames 2/6/14 have the reported refresh/hide/true-sight behavior. This compares
  two native observations; it is not an independent visibility implementation.
- Twenty force destinations/branches and **52 ray outputs** reproduce exactly
  with the candidate. Source text confirms effective offset 15, time 400 ms,
  speed rate .5 and the default vertical term. I independently recalculated
  horizontal expression coefficients from destinations for all 32 valid cases
  and checked their complete 18-frame sequences. Own-faction TRANS identity/frame
  comparisons pass with frame bound zero. Maximum xz/event residual is
  **0.000030517578125**. Per-case rounded proposals remain unapproved.
- All six new export records' private file hashes and read-only discard markers
  match. The exporter gates the installed ARM64 hash and mapped-image hash;
  no interactive ARMv7 evidence was used. The earlier geometry-core export is
  hash-gated by inputs_v1.json. Bucket traversal/deduplication and heap ordering
  are consistent with the static explanation, without completing ordered output.
- Each build's overlay hash and building-input hash match the retained files.
  Each session's original/restored neox bytes match; all six backed-up non-NPK
  document files match their inventory hashes. The integrity records report
  113-document inventories and unchanged packages/NPKs/guest. Device-side equality
  is recorded evidence, not a fresh device verification by this reviewer.
- Pattern scan of **28 publishable phase text files** found zero matches for
  credential assignments/private keys/AWS access-key patterns. Raw material is
  private. This was a pattern audit, not proof of absence of every possible secret.

## Required next work and acceptance boundaries

1. **Ties:** derive hash cell scale, bucket count, signed cell conversion, insertion
   and rehash/list order, then reproduce the separate unit/building traversal and
   heap comparisons. ARM64 instructions use floor conversion in bucket traversal;
   do not copy the decompiler's apparent C integer cast for negative coordinates.
   Predict held-out insertion/ID permutations, moved/removed/reinserted units and
   duplicate buildings before proposing GX. A remaining GM tie rule needs a
   concrete consumer-impact explanation, independent scrutiny and owner approval.
2. **Height:** derive GetHeight data/interpolation and expression y/reset behavior.
   Existing force fixtures stay at height 0 and corrected edge fixtures at height
   12. Add held-out upward/downward transitions with independent expected y and
   exact TRANS frames. `force_destination` uses planar squared distances, whereas
   source `_CalcNoPenetrateFMPos` compares 3D vector `length_sqr` before clearing y.
   Their current branch agreement does not cover unequal start/target heights.
   The current expression evaluator is conditioned on captured registration;
   it does not independently validate terrain-dependent expression construction.
3. **Regions/rays:** trace the u16 plane at native mapper offset +0x1a8 and its
   producer. `a5b7e4` blocks transitions between differing non-sentinel region
   values, with 0x7fff masking/sentinel behavior. The candidate ignores that
   check. Test differing-region and sentinel transitions, signs/axis/corner ties,
   and boundary clipping with held-out predictions before generalizing 52 matches.
4. **Bounds:** retain zero event-frame allowance. Choose a measured, explicit
   domain and owner-reviewable per-primitive proposal only after the missing
   dimensions are resolved. Three nearby negative-well starts do not establish
   a whole-map or all-binade guarantee. Optional bullets/crowding remain open.

No full suite, device probe, gameplay/training capture, headless export or database
operation was rerun. The accepted **997/996/N1** suite remains prior evidence;
the 8 local successes above are not a replacement. No production, historical
test/evidence, device, DB, index, commit or push was changed by this review.
7K-1A/1B must not consume the unresolved geometry. Independent 7J-3 can proceed
sequentially under the assignment while these gates await resolution.
