# Checkpoint 7: runtime registry — no extension required

The only authentic runtime removable building (cure 4999) has no footprint, so the bounded registry needs no runtime identity, placement or geometry support. It keeps failing closed on unknown placements (tested with a cure identity).

No reusable or non-analysis path was introduced, so the process-scoped lifetime is unchanged. The fresh-registry-per-match requirement carries forward.

Added: a pure release contract, `building_lifecycle.py`, which mutates a world only for listed subtypes with radius > 0. It is idempotent on repeats, has 11 tests and no SQL.
