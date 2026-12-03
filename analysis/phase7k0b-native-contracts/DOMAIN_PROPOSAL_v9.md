# Owner decision request OD-A1: live operational domain for the first 7K-1A geometry consumers

2026-10-22. Status: **PROPOSED, not approved.** Independent scrutiny: REVIEW_v9.md.

## What is asked

Approve live use of three exact models, only inside the stated domain, with the server
failing closed (cast refused and logged, hero kept off allowlists) outside it:

1. **C-SHAPE ordered selection, GX**: selection_model_v8.py lifecycle (cell-50 unit hash,
   per-Update rehash in unit-id order, immediate transport rehash, remove/add, 256/128 caps,
   units-then-buildings min-heap) with selection_shapes_v9.py circle/rectangle/fan
   membership, for HOSTILE, FRIENDLY and BOTH faction modes, AGGREGATE_IS_SIGHT absent.
2. **1001 spl2 non-penetrate LEAP landing, GX**: force_model_v5 destination with
   circle_grid_v6 building raster, RootTerrain v4 heights and the reference ray, at spl2's
   source parameters (400 ms, speed_rate 0.5, target_pos_offset 150 x 0.1).
3. **spl2 trajectory/TRANS, GB**: extend the already approved v7 criteria (absolute xz and
   TRANS position <= 0.000031, y <= 0.000002, every other TRANS field and frame exact) from
   the 16 named fixtures to the domain below.

Domain: root tile 0, ground (non-flying) units, the 42 circle buildings of 5v5_marvel,
start on a clear cell, at most 1024 unit hash entries, no OBB/region-clip ('cut')/ring/
triangle/path shapes, no other sub-tile or layer. spl2's crash check is source code
(`ForceMove.GetCrashUnit` -> `SelectByRectangle` swept between frames) and so uses item 1;
its post-crash snap uses the 7K-0 GX GetNearestPoint2/IsObstacle2 API in the same domain.

## Evidence

| Contract | Evidence |
|---|---|
| Selection | v1 48/48 rotated fan/rectangle full orders; v2 18 tie/remove/reinsert; v3 6 radius-discriminating; v8 5 discriminating lifecycle cases (frozen moveto exact-arrival forecast failed and is preserved; conditional replay exact, registration order rejected); v9 351 random hostile and v10 702 random friendly/both queries, 24/24 frozen-or-conditional exact each |
| spl2 landing | v1 20 + v7 16 frozen + v9 40 random = 76 exact landings and branches; the v5 diagonal miss is explained by the later v6 circle raster |
| spl2 trajectory | v7 16 fixtures (approved) and v9 40 random casts: max xz 0.000030517578125, y 0, no TRANS errors |

## Alternatives and consequences

- **A (recommended): approve 1-3 as written.** 7K-1A implements shared selection and
  spl2 movement against these models with domain assertions. Remaining open work stays
  open: OBB/layers/rings/region clip/sight filter, penetrate LEAP/LEAP1/TELR, knock,
  bullets, C-PATH arrival (MoveTo stops short, v8) and full force interruption semantics.
- **B: approve 1 only.** Selection consumers (spl1, Heal, basic shapes) proceed; spl2 stays
  in the exception register and 1001 cannot reach K1 in 7K-1A.
- **C: approve nothing yet** and require further native coverage. 7K-1A is limited to the
  geometry-free engine (cast lifecycle, cooldown/charges, damage, attributes, buffs, hooks,
  RNG, notify, recall timing) behind fail-closed geometry stubs.

Nothing here approves a GM model, a dedicated-server parity claim, or coverage reduction.
Live parity also depends on every unit position matching native each frame (accepted
movement contracts); the models are exact functions of positions.
