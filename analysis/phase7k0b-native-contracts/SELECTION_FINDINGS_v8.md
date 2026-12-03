# Ordered selection lifecycle v8

2026-10-22, Assignment 1 checkpoint A, implementer Opus (third implementing agent).
Not owner approved. Independent scrutiny pending (REVIEW_v8.md).

## Static chain (CONFIRMED, read-only ARM64 arm64-final, -noanalysis)

Exports: sight-export-spatial-update-v8.json (a2e520 fragment, a2e92c, unit-code insert
callers), sight-export-spatial-rehash-v8.json (a2e05c, a2e7e0, a31eac). Direct-branch
call sites were found by scanning the hash-gated installed image for AArch64 `BL`
encodings (no Ghidra project change). Constants read from the same image:
1dbc4e0 = 1e-6f, 1dc1268 = +inf, 1da4b00 = 1e-4f.

- a2e92c insert: covered cells by `fcvtms` floor of `(c ± radius) * (1/cell)`, z-major then
  x-minor, prepending a pool entry to each bucket chain. Pool full -> entry silently skipped.
- a2e7e0 remove: unlinks the matching entry per covered cell, using the supplied position.
- a2e05c, map Update: if the owner rehash flag (+0xc9) is set, snapshot each unit's
  (x, z, radius at +0x30) into a map keyed by unit id (+8), run movement (a60b54), then walk
  the unit map in key order; when x, z or radius differs by more than `(|old| + 1) * 1e-6`
  the unit is removed at its old position and reinserted at the new one.
- a31eac: traversal a31a18 collects at most 0x100 units with the shape callback applied
  during collection (the cap counts members only, in traversal order), then a31d08 collects
  at most 0x80 buildings from the cell-100 building hash. Both feed one distance-squared
  min-heap in that order, then pop order is written out. Fan/ring broad radius r+10,
  rectangle sqrt(l^2+w^2), circle r.

## Held-out device capture (session9)

Predictions frozen before capture in selection_predictions_v8.json, with four labelled
alternatives. One fresh mapper per case, 5 cases x 2 repetitions, identical repetitions,
zero exceptions, every native return True. Device restored byte-identically
(live/device_integrity-selection-v8.json). Compare: selection_comparison_v8.json.

| Case | Result |
|---|---|
| transport-timing | Primary (SimpleTransport rehashes immediately) matches before and after Update; deferred-transport rejected (it predicts the transported units missing before Update) |
| mixed-normal / mixed-reverse | Primary (units pushed before buildings, one heap) matches 7-member order with a 3-unit/2-building distance tie; buildings-first rejected |
| unit-cap-260 | Primary (256-member traversal cap, then heap) matches the full 256-element order; no-cap rejected (different membership and order) |
| moveto-key-order | **Frozen final prediction FAILED**: it assumed MoveTo arrives exactly; native stops 0.599854 short of both targets on frame 11. Conditional replay using native per-frame mover positions matches all 40 frames for the key-order candidate and **rejects registration order** |

The failed frozen forecast is preserved. Its failure is a C-PATH arrival property
(already a GM candidate in 7K-0), not hash ordering. AGGREGATE_DIST_SORT and unsorted calls
returned identical sequences in every v8 query, consistent with a31eac always sorting.

## Classification proposal

GX candidate for ordered selection membership/order **as a lifecycle model**:
selection_model_v8.py. Earlier evidence it must stay consistent with: 21 v1 + 20 v2 + 6 v3
sequences. It is a hand port of the traced algorithm, not a lookup table.

Remaining structural limits (fail closed in any consumer, not completed functionality):

- Hash entry pool capacity 1024 (a25790 init). Overflow silently drops insert entries in
  native; the server must refuse to emulate beyond it rather than guess.
- Building cap 128 is unreachable on this map (42 registered buildings).
- OBB buildings, other layers/sub-tiles and the AGGREGATE_MODEL_RADIUS flag are not covered.
- Order reproduction is only as exact as the positions fed to it: live parity also needs the
  accepted movement contract to place every unit where native would, every frame.

## v9 random live-domain sweep (session10) and v10 faction modes (session11)

domain_sweep_v9.py generates every input from fixed seeds (97001 force, 97002 selection)
over clear root-map cells across the whole playable grid; forecasts were frozen in
domain_predictions_v9.json / domain_predictions_v10.json before each capture. Both
sessions restored byte-identically (live/device_integrity-domain-v9.json, -faction-v10.json).
Comparisons: domain_comparison_v9.json, domain_comparison_v10.json; identical repetitions,
zero exceptions, all native returns True.

selection_shapes_v9.py adds circle/rectangle/fan membership over the v8 lifecycle: per-entry
radius padding, rectangle broad radius sqrt(a^2+b^2), fan r+10 broad radius and the float32
fan angle wrap with constants read from the image. Before any capture it reproduces all
48 preserved v1 rotated fan/rectangle ordered outputs with map buildings registered.

| Sweep | Result |
|---|---|
| Selection, hostile (v9) | 24 random layouts (6-28 units, mixed factions, exact-distance tie lattices, buildings), 351 circle/rectangle/fan queries with random headings/extents, interleaved SimpleTransport/MoveTo/AddUnit/RemoveUnit. 12 transport-only cases **fully frozen: 12/12 exact**; 12 MoveTo cases **conditional on native positions: 12/12 exact**. 307 queries non-empty |
| Selection, friendly/both (v10) | Same layouts, 702 queries: 12/12 frozen and 24/24 conditional exact. Native FRIENDLY includes the caster (484 of the 616 non-empty results contain it); source filters self afterwards |
| 1001 spl2 force (v9) | 40 random clear starts/headings, distance 8-64: **40/40 requested and resolved destinations exact, 40/40 branch labels exact** (34 ray>=70%, 3 both-sides-blocked, 3 side-step). Every trajectory/TRANS record **within the owner-approved v7 numeric criteria**: max xz 0.000030517578125, max y 0, zero TRANS field/frame errors |

Expression fields: 33/40 identical. The 7 others differ only in the double `orientation`
by exactly one ulp (device Android libm vs host Windows libm `atan2`); the float32 value
handed to native is identical in all 7. This is a host arithmetic property the server must
treat explicitly (it drives only the float32 native expression), not a geometry residual.
