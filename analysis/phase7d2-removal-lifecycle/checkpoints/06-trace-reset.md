# Checkpoint 6: trace-reset semantics — SETTLED

Native: the per-unit reset `0xa6be78` has a single reference, from InitUnitTrace. Removal does notify units (target-bound movement ends; bind/lock movements drop the target) but never resets traces. Add pushes out overlapping units only when r ≥ 2.

New native differential, with no trace reset anywhere: 64 cases, 4,920 mover + 600 observer positions, tolerance 0.
- The server replay without trace reset is exact for mid-run (24/24), restore-while-moving (24/24) and observer (8/8) cases.
- The current production semantics (reset all movers on revision) mismatch in 18 mid-run and 4 observer cases (max 9.59; observer alone 9.22).
- For restore over a stopped unit (8 cases), native pushes the unit out at AddBuilding while the server corrects lazily to the same cell. The deviation covers frames 5–14 only.
- Native observers are unaffected.

These are deviations D1 and D2. They are reachable only through the dev mutation mechanism, because no authentic gameplay mutation changes cells. The server is unchanged. See trace_invalidation.md and native_lifecycle_validation.json.
