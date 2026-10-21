# Phase 7K-0 native contract proposals

**Opus-reviewed ([FINAL_REVIEW.md](FINAL_REVIEW.md)); corrections applied in place. No proposed bound or
GM exception is owner-approved.**

CONFIRMED: 149 distinct native cases, 298 fresh mapper instances, 21,030 frame/query records,
two byte-equal decoded repetitions per case, zero exceptions in the four final captures.
The oracle is the installed ARM64 **client** in `RUN_ENV_SERVER=0`, not the unavailable original
dedicated server. Native image SHA-256:
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

## Decision rules

Each proposal applies only to its stated observable projection and tested input domain.
Matching a final position does not certify a route, callback stream, ordered selection or whole hero.
`native_model_comparison.json` retains every case, mismatch and measured residual. GX/GB rows have
zero proposed event-frame tolerance. A missing reproduction remains a GM **candidate**, with the
missing source-model work stated explicitly. It is not permission to implement a fallback.

All residuals are maximum absolute coordinate errors, not Euclidean errors. Proposed numeric bounds
round the measured maximum upwards to the next 0.000001. That reporting rule is not an accepted
tolerance. There is no hidden epsilon in event comparison. Original 7C-9 and 7J-0 contracts remain intact.

## Opus review corrections (2026-10-21)

Reproduced by `review_checks.py --check` (`review_checks.json`), from the sealed captures and hash-gated
source text only.

- **Measured domain.** Every bullet registration heads +x or -x at speed 100 (only `guided-moving` turns).
  Every shape query uses orientation 0. Every expression moves along x. Rotated headings, rotated fans and
  rectangles (including the rectangle's `-u_dir.y` sign convention), other speeds and oriented collision
  footprints are **unmeasured**. The GX/GB rows below hold only on this domain.
- **Bounds scale with magnitude.** Every GB position residual is at most exactly one float32 ULP of the
  largest coordinate in its fixture (ratio 1.000). The fixtures span |coordinate| 126 to 350. The map spans
  about ±564, where one ULP is 0.000061, so the same one-ULP discrepancy can exceed the proposed absolute
  0.000031. The owner decides how to state the bound (FINAL_REVIEW §4).
- **C-PATH crowding is a fixture defect.** Crowd units were registered with `SetNoObstacle(True)`. The case is
  byte-identical to `path-position`. It is reclassified from GX to open; counts are now **38 GX / 50 GB / 61 GM**.
- **C-FORCEMOVE covers penetrate branches only.** 150 of 966 force rows use `_CalcNoPenetrateFMPos`, including
  1001 spl2 (`target_pos_offset` 150), which 7K-1A needs. That path is unmeasured.
- **C-KNOCK depends on track resources** for 18 rows (heroes 1003, 1006, 1086).
- **C-SHAPE is narrower than stated.** Adding hostile static buildings to the arithmetic candidate reproduces
  on-grid membership and ascending centre-distance order in 33/33 queries. Open: exact-distance tie order,
  rotation, server-only `AGGREGATE_IS_SIGHT`, off-grid registrations. `AGGREGATE_MODEL_RADIUS` changed no
  result, and source never passes it.
- **Native type 7.** The first-frame +v/10 term is fitted to a single speed and has no cited ARM64 export.

## Per-primitive decisions

Roster weights below come from the accepted scope's `contract_summary.json`; overlapping sets are
not additive. `coverage_exception_register.json` lists affected hero IDs and pool IDs for each open
primitive. `cases.json` lists individual data variants and their own use counts.

| Primitive | Affected heroes / pool | Measured result and proposal | Open consequence |
|---|---:|---|---|
| C-SHAPE, circle/fan/rectangle/ring, default circle | 91 / 32 | **GM candidate for full ordered selection.** 34 cases include literal/distance-domain extrema and near-boundary points, all at orientation 0. The radius flag pair changed no result. Small-query membership agrees. Review: large circle/fan mismatches are hostile static buildings; with them, on-grid membership and distance order reproduce in 33/33. | Exact ties, rotation, `AGGREGATE_IS_SIGHT` and off-grid registrations need reproduction or a separate owner-approved GM decision. All kits depend on selection. |
| C-BULLET, native straight 2, crow 8, smart-guided 3, guided 1, delayed 7, physical-acceleration 14 | 28 / 9 for C-BULLET; 46 / 15 for C-GUIDED | **GX for the clear/unit/building fixtures** of these native types, including observed position, speed, direction, status and event frames. Native 1 also has moving/removed-target cases. Moving-target direction residual is 0.000000059604645: **GB proposal 0.000001 direction only**, positions/speed/events exact. | This is not a claim that every source missile row has the same native enum or registration. General source binding remains explicit work. Review: ±x headings at speed 100 only; type 7 is a single-speed fit. |
| Native acceleration 5/6 | Same dependency sets | Position/speed/events exact; direction residual 0.000000059604645. **GB: position 0, speed 0, direction 0.000001, frame 0.** | Owner approval required before using the bound. |
| Native Bezier 4/9 and circular path 15 | Same dependency sets | Matching clear/unit cases, plus type-15 building case and type-4 unit tangencies: maximum position residual 0.000030517578125, direction 0.000018310658560949378, speed 0.000000007450580596923828. **GB ceilings: position 0.000031, direction 0.000019, speed 0.000001, frame 0.** Per-case tighter values are in JSON. | Type-4/9 building tangency is excluded from this proposal because its event frame differs. |
| Native track 13 | Same dependency sets, source-specific binding unresolved | **GM candidate.** Original track resource loads and repeats, but no independent track-resource evaluator exists here. | No trajectory lookup or substitution with a straight bullet. A source hand port still needs a resource reader and separate approval. |
| C-CRASH, units/buildings/terrain/grazing | 63 / 19 | Straight 2: unit tangencies at ±9.5 hit on frame 14, ±9.501 miss, **GX**. Bezier 4: corresponding hit frame 15, identities exact, **GB** within the Bezier bounds above. | **GM candidates** for general terrain callbacks and Bezier building tangency. Native building hit is frame 7, model frame 6; no ±1-frame bound is proposed. Review: axis-aligned flight only, so axis box versus oriented footprint is undetermined. |
| C-FORCEMOVE, LEAP/LEAP1/TELR landing and expression API | 68 / 20 overall; data variants 20/5, 60/17, 5/0 | Two actual terrain fixtures distinguish all three **penetrate** landing branches (branch selection is the probe's source reading; native supplied the ray/nearest queries). All predicted landing points match. One-second authored expressions and own-faction TRANS begin/update/end identities match; maximum coordinate/event-position residual 0.000030517578125. **GB proposal 0.000031 position, frame 0 for that API slice.** | **GM candidate for full source force move**, including speed-rate, source height formula, animation timing, interruption and control flags. Authored expression tests do not certify those branches. Review: the non-penetrate path (150 rows, 1001 spl2 included) is unmeasured. |
| C-KNOCK, vertical/back trajectory and wall landing | 50 / 18 | Authored knock-up parabola residual 0.000005841255187988281; **GB proposal 0.000006 position, frame 0**. Knock-back landing on actual terrain agrees; expression slice uses 0.000031. | **GM candidate for full source knock**, including piecewise apex/floating/reset height, control reduction, cross-wall and callback behavior. Review: 18 `trk` rows need the open track reader. |
| C-TELEPORT, `GetNearestPoint2`, `IsObstacle`, `IsObstacle2` | 21 / 7 | **GX**, all 30 explicit queries across clear/building and two terrain fixtures. Square-ring scan, top row then bottom row then side interiors; return first clear cell centre, not Euclidean nearest. Expression LEAP1 also exercises radius 50. | Direct snap API only. No teleport action/event or all-layer claim. |
| C-TRIGGER, enter/leave | 39 / 10 | **GX** for the three fixture projections. Point circle and polygon enter frame 16, leave 33. Unit trigger enters 37, leaves 62, with effective radius 10+5.5. Membership and event identities/frames match. | No arbitrary concave polygon, moving trigger or all-gadget claim. Review: both units have model radius 5.5, so whose radius applies is undetermined. |
| C-SIGHT, invisible/true/share/spot | 26 / 4 | **GX** for the two-unit 18-frame scenarios, faction masks 0/1/2, original 100ms server refresh config. Invisible hides immediately at frame 3. True sight set at 7 exposes at 8. Share/spot do not reveal this invisible target. | No grass, arbitrary occlusion or complete observer-AOI contract inferred from this fixture. |
| C-PATH, hero position/unit/crowding | 91 / 32 engine dependency | **GX** for two straight fixture positions (position, unit) and full own-unit own-faction WALK/STOP records. Review: the crowding case is a fixture defect (crowd units `SetNoObstacle`) and is not evidence. Position target stops at x=-240.7993927001953, STOP frame 66; unit following at x=-269.5994873046875, STOP frame 42. | **GM candidate for general routing/AOI.** Independent ordinary A* differs by up to 5.749786376953125 coordinates on the two terrain routes. This is a model discrepancy, not a proposed GB tolerance. |
| C-FLY, flying-layer obstacle behavior | 14 / 3 | Actual `5v5_marvel_wuzhudang` sub-tile 2, parent switch and height offset +1 are measured. Flying crosses directly; ground paths detour. Flying fixture positions reproduce exactly. | **GM candidate for the full route/event contract.** Ground A* differs by up to 6.65447998046875. Position agreement alone does not certify movement records or layer-wide pathfinding. |

Case-level accounting: **38 GX / 50 GB / 61 GM candidates** (review moved `path-crowding` from GX to open). These are projections, not 149 approved
implementation contracts. The family-level open work is tracked as seven GM candidate entries.

## Native details and corrected assumptions

CONFIRMED: `GetBulletSpeed` returns the per-frame step, or angular step for native 15, in these
registrations. At 30 FPS, input speed 100 gives 3.3333332538604736. Native 5/6 update speed before
position with `(end_step²-start_step²)/(2*distance)`. Native 14 accelerates toward the target with
the greater of the encoded acceleration and `2*step²/distance`, capped by its registered maximum.
The ARM64 constructor/update exports support these arithmetic models.

Native 8's direction getter remains zero even while moving. Native 9 with collision checks keeps
zero direction until arrival, while its no-collision variant updates direction each frame. Earlier
candidate models assumed geometric direction and produced a residual of **1.0**. Those were model
errors; no 1.0 bound is proposed. Corrected residuals are 0 for these two affected fixtures. The
Bezier no-collision direction residual remains measured and bounded as stated above.

The initial fan model incorrectly padded sector edges by model radius. ARM64 shows radial expansion
followed by a centre-angle test. Rectangle selection expands each projected half extent, rather
than using rounded corners. The corrected models and boundary cases retain zero small-query set
differences. Full ordered selection is still open, especially for large circle/fan queries including
static buildings and registered units beyond the ordinary map range.

The original artificial building has obstacle class 12, which the original obstacle table makes
passable to these heroes. Old `*-wall` labels in the primary probe are **diagnostic labels**, not
terrain wall-stop evidence. The supplemental `terrain-A-*` and `terrain-B-*` cases supply actual
terrain evidence. `SetFlying(True)` is also insufficient for C-FLY; only the layer-2 cases count.

No false return occurs among the recorded source/target/add/move operations in the final captures.
`SetSightShare` returns `None` because its native binding is void; that is not a failed call.
Exploratory invalid building registrations and NaN-producing bullet inputs remain private and are
excluded from the final oracle. Type-14 terrain registration also does not establish an authentic
source direction/target combination; it remains an unmodeled diagnostic input.

## Reproduction and review boundary

Run `.venv\Scripts\python.exe -X utf8 analysis/phase7k0-kit-contract/evaluate_contracts.py --check`.
It verifies raw hashes, finite numbers, server environment/FPS, and exact repeated cases before
comparing the independent models. `native_kit_oracle.json` embeds numeric observations and pins the
four private captures and their probe builds. The captures require the preserved client assets to
recreate; no proprietary asset or binary is published.

Read-only `arm64-final:/arm64-mapped.bin` exports record both installed and mapped image hashes,
`-readOnly -noanalysis`, and the Ghidra discard marker. The interactive ARMv7 session was not used.
The accidental read-only address-zero diagnostic export is not contract evidence.

Opus should assess the projection boundaries, source/native enum binding, large shape queries,
resource tracks and general routing before recommending any owner decision. Neither this table nor
the exception register permits a later batch to count missing geometry as completed functionality.
