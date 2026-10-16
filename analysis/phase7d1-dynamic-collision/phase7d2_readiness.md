# Recommended Phase 7D-2 starting task

Re-scoped after the [independent review](OPUS_REVIEW.md) and [closure](CLOSURE.md).
Do not assume "tower death -> RemoveBuilding". Building 27 / unit 4054, used by the
7D-1 dev proof, is `BUILDING_BASE` (sub_type 61), the faction-1 base. That proof is a
mechanism proof. Recovered Python `unitReleaseForMapper` calls RemoveBuilding only for
subtypes 68/35/74/73, none of which appear in the 42-placement catalog.

1. Cross-reference all native callers of the remove path (RemoveBuilding
   0xa1454c -> 0xa26340 -> 0xa6fc20) and the building destructor 0xa36aac beyond the
   Python binding, including delay-delete/SafeReleaseUnit and match teardown.
2. Determine whether any catalogued tower/base/static footprint (subtypes 61,
   631/632/633, 64, 65, 66) is actually removed during normal gameplay.
3. If none are, explicitly record that their collision persists after death/release.
   In that case towers need no mapper mutation.
4. Only if dynamic removal is still needed, choose an actually removable runtime
   subtype such as summon door 68, summon building 35 or map cure 73.
5. Trace its real runtime: spawn, AddBuilding, lifetime, release and RemoveBuilding.
   This needs runtime placement creation with native-matched footprints (possibly OBB
   or other radii); the current registry rejects unverified placements.
6. Determine whether native InitUnitTrace or an equivalent path reset follows. If it
   does not, align the server's trace reset with native per-unit semantics before
   relying on mid-run parity.
7. Keep this phase without damage unless lifecycle tracing itself requires a minimal
   source-backed trigger.

Preconditions and carry-forward:

- Bind a fresh dynamic registry to each match before any non-analysis or reusable
  server wiring; it is process-scoped in the analysis runner today.
- Add mid-run mutation coverage without explicit InitUnitTrace, restore around a
  stopped unit and non-moving observers. Strengthen `summarize_dynamic.py` with equal
  swipe durations and a deflection/final-x assertion.
- Define client-failure handling for any authoritative mutation notification, and
  send it only after releasing `world.lock`.
- Fix the N1 early-disconnect F1 boundary before reconnect or early-disconnect
  correctness claims; keep `test_phase7d1_review.py` until then.
- Keep native differential tolerance 0 and preserve the accepted test hashes. New
  geometry or radii need their own pinned footprints and native comparisons.
- Carry F2 before WAN/backpressure/>2 clients, F4 before arbitrary simultaneous hero
  selection, and UDP/KCP lost-stop before transport changes. Preserve DB 2/2, both
  guest files, ignored native assets and accepted older backups.
