# Independent pre-capture tooling review

2026-10-24. Reviewer `/root/review_speed_repair`, read-only; parent edits frozen.
The author does not independently approve this work. No device or freeze before readiness.

## Initial verdict, before corrections

Verdict: **NOT READY TO FREEZE OR CAPTURE.** Correct the evidence checker and dependency binding first.

CONFIRMED checker gaps, independently reproduced with both synthetic repetitions changed identically:

- Removing `stop_return` is accepted.
- Removing `nearest` and `transport_return` is accepted.
- Setting `nearest='corrupt'` is accepted.
- Clearing raw Aggregate results while retaining predicted selected targets is accepted.

All four still report `all_identities_and_frames_exact=True`. Require the stop/snap fields, validate branch-specific nearest/transport shapes, and check that selected targets follow the raw results and registered hostile fixture IDs. Unknown native outcomes should remain diagnostic observations, with complete records.

CONFIRMED dependency omissions: the freeze does not bind imported local helpers `analysis/phase7k0-kit-contract/phase.py` and `tools/msw_normalize.py`. Add these to the dependency closure.

The probe also ignores `CreateSubTile` and all 42 `AddBuilding` returns. Record their complete return counts and values, or explicitly narrow the "every return" claim and justify the established infrastructure assumptions. Do not silently treat unexpected results as successful setup.

Otherwise, the inspected composition is coherent:

- **7/7 synthetic checker tests independently pass.**
- Source confirms ground synchronization, deduplicated update callbacks, pool cleanup before callbacks, StopMove before obstacle/snap work, and retention of newly generated records.
- `Action_ForceMove` initializes `crash_check_pos` at the starting position, supporting the first-frame sweep.
- Fixture construction includes the intended 28 cases and four mandatory blocked-stop diagnostics.
- Native hash gates, prospective hypothesis labels and unchanged restoration helper are appropriate.
- Host code reads recovered material as data.

No edits, freeze, build, device/ADB/MuMu, DB, native/Ghidra, gateway or full-suite actions taken. These tests validate tooling behavior, not native hypotheses or crash-gate closure.

## Author corrections submitted for re-review

Required exact branch-specific stop/snap fields; raw filtering consistency, duplicate
and unknown identity rejection; full raw-list hypothesis reporting; setup return
counts/values for Create/CreateSubTile/all42 AddBuilding; both missing dependency
pins. Added malformed-record probes and complete second-nearest branch coverage.
False/None native observations remain visible, without an invented success rule.
Established setter/Terminate assumptions are explicitly bounded in EXPERIMENT.md.

## Final independent verdict

Verdict: **READY FOR PROSPECTIVE DIAGNOSTIC FREEZE AND CAPTURE.**

The prior tooling findings are resolved. No remaining actionable defect found within this diagnostic scope.

Independently verified:

- **12/12 checker tests pass**, zero failures or errors.
- **16 additional probes pass**, covering valid nearest-point branches, malformed stop/snap observations, duplicate targets, and in-memory build-binding corruption.
- Exactly **28 fixtures**, four in each of seven modes.
- Stop/snap fields now have branch-specific validation.
- Selected targets must match filtering of registered raw Aggregate identities.
- Setup records include Create, CreateSubTile and all 42 AddBuilding returns.
- Previously omitted local helper dependencies are bound.
- False/None observations remain recorded without invented success criteria.

Reviewed hashes:

```text
crash_oracle.py
5a4d8709a800f0e4a406c543e967d392cf580b0043cabcdaf68e175bf43ebe3b

crash_probe.py
f839a0b10553c8257ed246e05cc933645ec8e6fb6163dd8d5c42b28f9d1623c9

build_crash.py
025077e65a44f0d064c71bcd9c03863d4de1d69bb6aa4d6e5dd444d70448b186
```

This verdict concerns tooling readiness only. Native hypotheses, query arithmetic, stop/snap behavior and crash-gate closure remain unverified. Preserve the planned fresh backup, byte-identical restoration and initial service states.

No files edited, build/freeze created, or device/ADB/MuMu/DB/native/Ghidra/gateway/full-suite actions taken.

## Pre-staging build finding

The author then froze v1 and backed up113 device Documents/config/package hashes.
The build refused before generation or staging: the source-function hash pairs were
tuples, so a JSON read did not equal the in-memory forecast. This was missed by
both the author and readiness review. No native probe ran. The v1 freeze is retained
unchanged as failed tooling evidence. Changed pairs to lists, selected fresh v2
freeze filename, and added a JSON round-trip test. Re-review required before v2.

## Serialization re-review

Verdict: **SERIALIZATION CORRECTION SOUND; READY FOR FRESH v2 DIAGNOSTIC FREEZE AND CAPTURE.**

CONFIRMED independently:

- **13/13 checker tests pass.**
- Actual JSON serialization/deserialization preserves the complete forecast exactly.
- All **43 dependency hashes** match current files.
- v1 fixture predictions and source contracts remain unchanged.
- Function pairs are lists, and the new target is `crash_frozen_v2.json`. Historical v1 remains preserved.

Reviewed hashes:

```text
crash_oracle.py
d6f8b0908bf774f679f47bc1326d518bb75abd82a5713341e19bf928c2e477b0

test_crash_checker.py
4c48d16beb31ab408960aab717699fa152c7595dfab4adea659acae92c350c85
```

I missed the tuple-versus-list roundtrip in the first tooling review. The added check now covers the actual freeze-loading boundary.

No edits, device actions, build or freeze performed. Readiness remains limited to diagnostic tooling; native behavior and crash-gate closure remain unverified.
