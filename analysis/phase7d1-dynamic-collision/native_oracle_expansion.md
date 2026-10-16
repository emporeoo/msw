# F3: expanded exact ARM64 oracle

The exact client native mapper in RUN_ENV_SERVER now matches 438 cases and 26,640
sampled positions, with maximum error 0 and tolerance 0. Each of factions 1/2 and
speeds 36/34.5/56.6 includes constant headings, mid-run turns, release/re-press,
blocked starts and intro parent/layer correction. The previous 47-case/2670-point
oracle was rerun and its accepted output remains byte-identical.

The initial expanded differential exposed 22 failing cases. Twelve involved the
short parent search retaining its clamped point on failure, followed by the wider
movement correction. Four involved consuming a tiny intermediate waypoint before
popping it. Six involved one-ulp float trig differences that changed path ordering.
Matching ARM64 libm polynomial coefficients and fused operation order resolve the
last class. No tolerance, expected point or historical fixture was weakened.
Four focused precision tests cover the fixes and fail-closed correction failure.

| Branch | Count |
|---|---:|
| Movement substeps | 67,020 |
| Path searches | 11,998 |
| One-waypoint paths | 10,896 |
| Two-waypoint paths | 1,096 |
| Three-waypoint paths | 6 |
| Stationary substeps | 8,509 |
| Movement correction, bound 1000 | 72 |
| Parent correction, bound 16 | 30 |

`native_oracle_validation.json` records all cases, class distributions and failures.
`native_oracle_inputs.json`, `make_oracle.py` and `verify_native.py` reproduce the
comparison using ignored raw output. Python 3.13 provides math.fma for the matched
polynomial. The runtime ARM64 libm hash is
956cfff1ecb16270d727ce9b567b11854e88953dba3afbfdb15b50f8568d0dc3.
This is client-native evidence, not an unavailable original dedicated server.

The 26,640 positions are dominated by direct and one-waypoint movement; three-waypoint
paths (6), bound-1000 correction (72) and bound-16 parent correction (30) are narrow.

## Mutation oracle coverage

`native_mutation_movement_validation.json` records 168 cases and 10,800 positions at
error 0. They are 120 distinct native setups. Each static case runs RemoveBuilding(27)
and, unless `removed`, AddBuilding before movement, so the 48 `present` and 48
`restored` cases are natively identical setups (48/48 final positions match
pairwise). The distinct setups are 48 re-added, 48 removed and 24 mid-run.

Mid-run coverage is narrow: 24 cases, building 27 only, layer 0, mutations at frames
20 (remove) and 45 (restore), and every mutation explicitly calls
`InitUnitTrace`. Mutation without an explicit trace reset, restore around a stopped
unit and non-moving observer units remain unproven. The recorded evidence and
tolerance are unchanged; this section corrects the coverage description only.
