# Owner decision request OD-A1 (corrected after REVIEW_v9)

2026-10-22. Status: **PROPOSED, not approved.** Supersedes the reviewed draft
DOMAIN_PROPOSAL_v9.md (preserved). Corrections: REVIEW_RESPONSE_v9.md.

## Request

Approve live use of these models **only inside the asserted domain**. The server checks
every precondition per query/cast and fails closed (cast refused and logged, hero kept off
allowlists) when one does not hold.

1. **C-SHAPE ordered selection: GX within the asserted domain.** selection_model_v8.py
   lifecycle with selection_shapes_v9.py circle/rectangle/fan membership; HOSTILE, FRIENDLY
   and BOTH faction modes. Evidence for moving units is conditional on native positions
   (unit positions come from the movement contracts, not from this model).
2. **1001 spl2 non-penetrate LEAP landing: GX for crash-free casts.** force_model_v5
   destination, circle_grid_v6 raster, RootTerrain v4, reference ray; source parameters
   400 ms, speed_rate 0.5, offset 150 x 0.1.
3. **spl2 trajectory/TRANS: extend the approved v7 GB criteria to crash-free casts** in the
   domain (xz and TRANS position <= 0.000031, y <= 0.000002, other TRANS fields and frames
   exact). Note: beyond |coordinate| 512 one float32 ulp is 0.000061, so the criterion means
   bit-exact there; all 35 such samples were exact. The criterion is not loosened.

Excluded and remaining open work: spl2's crash path (source GetCrashUnit sweep on mapper
EVENT_UPDATE, StopForceMove/StopMove, post-crash GetNearestPoint2 snap) has **no capture**;
a cast whose swept corridor would contain a selectable unit is outside the domain.

## Asserted preconditions (each held fixed in every capture)

- RUN_ENV_SERVER, FPS 30, EnableSightMap(True, True), original obstacle tables, root tile 0,
  the 42 circle buildings of 5v5_marvel, ground units only.
- Aggregate flag type nibble 15, no AGGREGATE_IS_SIGHT, no AGGREGATE_MODEL_RADIUS, faction
  mode HOSTILE/FRIENDLY/BOTH; unit priority 0 (the static `+0xd0 <=` nibble filter is then
  vacuous); unit `+0x59` exclusion flag unset (units never made unselectable natively); the
  `a5a4fc` centre check holding (centres on the measured root map); map rehash gates
  (`*(map+0x60)+0xc == 1`, `+0xc9`) as initialised by this configuration.
- Unit model radius 5.5 (other radii unmeasured), at most 1024 unit-hash entries, at most
  128 buildings (map has 42), fan heading within [-10pi, 10pi], shapes circle/rectangle/fan.
- Implementation note (R9-5): host libm double `atan2` may differ by 1 ulp from the device;
  only its float32 conversion may reach any native-equivalent arithmetic, with a regression
  test proving that.

## Evidence per mechanism (R9-1, R9-6)

| Mechanism | Discriminating evidence |
|---|---|
| Hash insertion radius = model radius | v8 moveto replay rejects 2.0 |
| Per-Update rehash exists | v8 frames 0-3; **v11 10 multi-mover cases: no-update-rehash fails 6/10** |
| Rehash in unit-id (key) order | v8 frames 4-39; **v11: registration order fails 4/10, reverse key order 6/10**; primary 10/10 over 900 queries. Key = id is INFERRED from the snapshot map key and these results |
| Immediate transport rehash | v8 transport-timing |
| Units before buildings | v8 mixed cases |
| 256 unit cap, members only | v8 unit-cap-260 (one location) |
| Membership/order, random layouts | v9 351 and v10 702 queries; v1 12 rotated layouts (48 ordered outputs, selection_consistency_v9.py); v2 18 and v3 6 (selection_consistency_v8.py) |
| spl2 landing | v1 20 + v7 16 + v9 40 random = 76 exact |

## Alternatives

- **A (recommended): approve 1-3 as written.** 7K-1A implements selection and crash-free spl2
  movement with these assertions; spl2 stays off the live allowlist until its crash path is
  captured and accepted, so 1001 is not K1 yet.
- **B: approve 1 only.** Selection consumers proceed; spl2 movement waits.
- **C: approve nothing.** 7K-1A builds only the geometry-free engine behind fail-closed stubs.

No GM model, dedicated-server parity claim or coverage reduction is requested or implied.
