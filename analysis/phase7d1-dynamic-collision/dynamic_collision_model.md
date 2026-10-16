# Dynamic collision model

The supported model is the actual 42 startup placements at unit radius 2, factions
1/2, layers 0/3. Every placement has native-extracted cell indices per faction and
layer, rather than a guessed rectangle. All actual shapes in this map are circles.
OBB construction/removal was traced but arbitrary OBB parity is not claimed.

Native probes sampled 13,336,428 isolated cells. Removing each isolated building
restored its base, and the union exactly reproduces all four accepted static masks.
Root layer attributable cells total 1966 for faction1 and 1893 for faction2.
Each faction has 424 overlapping cells, maximum overlap two. Layer3 has no building
contribution. Original terrain flags are retained byte for byte.

Each runtime cell equals its immutable base OR obstacle bit 0x80 if its count is
nonzero. Removal decrements counts and cannot clear terrain or another obstacle.
Add/remove are idempotent for an existing/missing identity. Replacement validates
the new placement first, then removes/adds under one shared lock. Unknown placements
fail before mutation. Identity and placement are separate so a verified placement
can replace another object's geometry without losing overlap ownership.

Door43 class12 allows faction1; door44 class13 allows faction2. Their extracted
footprints encode that rule, including layer behavior. Six native replacement and
overlap states match 1,905,204 cell queries with zero mismatches. `verify_update.py`
reproduces those comparisons, including overlapping identity replacement and doors.

Every mutation advances the world revision and affected grid revisions. A mapper
observes that revision under the same lock and clears cached path state before its
next substep. This corresponds to the explicit InitUnitTrace boundary used in the
native differentials; native AddBuilding alone is not assumed to reset all units.

168 recorded movement cases / 10,800 positions match exactly, tolerance 0. They
include present, removed, restored and mid-run removal/restoration, eight approach
directions, edge slides, both factions and all three speeds. They are 120 distinct
native setups, because present and restored are natively identical. The 24 mid-run
cases all call InitUnitTrace explicitly; mutation without that reset is unproven.

The server clears traces for every mover on a changed grid, while native clears only
the unit passed to InitUnitTrace. They agree here because every tested mutation resets
the moving unit explicitly.

Runtime state is in memory and never saved to SQL. Its lifetime is the process, not
the match: `DynamicMapperAssets` owns one `DynamicObstacles`, and the analysis runner
builds it once per process with no reset hook. Each accepted run served one match per
process, so cross-match leakage is not exercised. A fresh per-match registry (for
example a verified immutable catalog plus a new `DynamicObstacles` per match) is
required before non-analysis or reusable server wiring.
