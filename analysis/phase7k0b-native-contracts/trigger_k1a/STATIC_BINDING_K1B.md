# C-TRIGGER unit-trigger static binding (7K-1B prerequisite)

2026-10-25, Opus rotation. **STATIC ARM64 EVIDENCE, NOT A CONTRACT.** No runtime probe,
GX/GB/GM classification, consumer or approval follows from this note. It needs independent
scrutiny before any prospective matrix is frozen.

Every export is read-only/noanalysis `arm64-final`, hash-gated to the installed image
`63a1f6e4…4e9f` through `export_arm64_k1b.py` (GHIDRA_ACCESS_K1B.md). String keys were
decoded with `read_strings_k1b.py`, which maps VAs through the ELF PT_LOAD headers of the
same hash-gated file. As a self-check, it decodes `0x1dc621c` as `model_radius`, which
agrees with the accepted 7H-2 trace. The ARMv7 MCP session was not used.

| Export label | Functions |
|---|---|
| `repro-factory-v1` | `0xa494e4`; byte-identical to preserved `sight-trigger-factory-k1a-v1` |
| `trigger-grids-v1` | `0xa129b4` AddBuilding binding, `0xa26330` AddBuilding impl, `0xa25e0c`, `0xa6fcfc`, `0xa6f578`, `0xa49074` |
| `trigger-objects-v1` | `0xa367bc` building ctor, `0xa376f8` grid insert, `0xa65b44` unit ctor |
| `trigger-base-v1` | `0xa6f6a0` shared base ctor |

Hashes are in the `k1b-export-*.json` records in this folder. Raw text stays under
`../private/native/`.

## CONFIRMED (static)

1. **`AddGadgets` argument block** (`0xa13234`, keys decoded): `+0 id`, `+4 type`,
   `+8 sub_type`, `+0xc int_param`, `+0x10 int_param2`, `+0x14 r`. All are read with
   `PyInt_AsLong`, so `r` is an integer. `obs` is a list of `{x, z}` floats.
2. **Unit-trigger object** (factory `0xa494e4` case 5, `GADGET_TRIGGER_UNIT = 5`):
   `+0x58` last update time is set to 0, `+0x5c` interval is set from `int_param2`,
   `+0x60..0x70` holds the previous member set, `+0x78` radius is `(float)r`, `+0x7c` is
   `sub_type`, and `+0x80` owner id is `int_param`.
3. **Correction to FACTORY_BINDING_NOTE.md.** That note said `+0x7c` is "unread by the
   membership predicate". That is wrong. Membership `0xa4d7e0` reads `+0x7c` bit 8 (keep
   only candidates whose `+0x38` equals the owner's) and bit 9 (keep only those whose
   `+0x38` differs).
4. **Object fields.** The shared base ctor `0xa6f6a0` writes faction to `+0x38` and clamps
   values above 3 to 0 with a log line. The building ctor `0xa367bc` writes `+0x34 =
   model_radius` (input `+0x14`), or `radius` when `|model_radius| < 0.001`. The unit ctor
   writes `+0x34 = model_radius` (accepted 7H-2 trace). The id is at `+0x8`.
5. **Two candidate grids, units first.** The owner is looked up in the unit map
   (`0xa25e0c`, mapper `+0x10`), then the building map (`0xa6fcfc`, mapper `+0x20` →
   `+0x18`). Candidates come from the unit grid (mapper `+0x58`), then the building grid
   (mapper `+0x20` → `+0x28`). AddBuilding (`0xa26330`) inserts into that grid with radius
   `+0x34`.
6. **Membership predicate per grid.** The broadphase spans cells at `(owner ± (r + 64)) ×
   cell scale`. The gather accepts `d² <= (r + c)²` and keeps at most 128 distinct
   candidates per grid, where `c` is the candidate's `+0x34`. The final test excludes the
   owner id and is **strict**: `d² < (r + c)²`. It uses float32 `fsub`/`fmul`/`fadd`
   (no fused multiply-add) and squares `r + c` after one float32 add. The trigger's owner
   radius is not added.
7. **Positions.** Getter `0xa6f578` returns local `+0x20/+0x24` on the root tile. On a
   sub-tile it applies that tile's 3×3 homography and divides by the projective term.
8. **Enter/leave.** Event difference `0xa4c648` returns early when
   `now(+0x98) - last < interval`, else sets `last = now`. It then merges the new and
   previous id sets in ascending id order: new-only ids go to *enter*, old-only ids go to
   *leave*. With interval 0 it runs on every `UpdateTrigger`.
9. **Output order.** Manager `0xa49074` walks the trigger vector in storage order and
   emits only triggers whose enter or leave list is non-empty.
10. **Python side** (`trigger_system.UpdateFrame_Trigger`): enter callbacks run before
    leave callbacks for each trigger. Each GUID first passes `_ConditionTrigger`, which
    drops BUILDING_FLAG units, different-space mismatches and `is_no_block` bullets.

## Consequence for `home_speed_refresh` (10018)

The owner is the hero, `r = distance` (0 on this map row), and `sub_type` and interval
are 0. A friendly tower enters once the hero's position is **strictly** within that
tower's building `model_radius` (15.0 for the `mapper_buildings.json` towers). The trigger
is created only after `user_defined[0]` ms of `SpellStart` waits.

## UNKNOWN until a runtime probe

- Vector order after removals (`RemoveGadgets`), and behaviour when the owner is removed
  (both lookups fail, so the new set is presumably empty and every member leaves:
  INFERRED).
- The first `UpdateTrigger` after creation (INFERRED: all current members enter).
- Whether the 128-candidate cap is reachable in any accepted fixture.
- The `now(+0x98)` clock source, which matters only for non-zero intervals.
- Sub-tile candidates, and `mapper.AGGREGATE_FACTION_*` constant values.

## Next

1. Independent scrutiny of items 1–10 against the private exports.
2. Write a replacement trigger model and freeze its predictions for a held-out matrix:
   asymmetric owner/candidate radii, exact `d² == R²` boundaries in float32, both grids,
   self-exclusion, faction bits, interval > 0, removal and owner deletion, and the
   first-update membership.
3. Independent tooling review, then device capture, restoration and post-capture
   review. An exact result is a GX candidate. Any residual is evidence for an owner
   proposal, never a self-approved bound.

## Addendum after independent scrutiny, 2026-10-25

REVIEW_STATIC_BINDING_K1B.md's verdict is "sound enough to design a prospective runtime
matrix". No claim was found WRONG. Its corrections are adopted:

- The constants are FRIENDLY 0x100, HOSTILE 0x200 and BOTH 0x300. Bit 8 is tested
  first, so BOTH behaves as FRIENDLY.
- The faction clamp is a signed compare, so negative factions are kept.
- Cell indices use floor (`fcvtms`).
- When a 129th candidate appears, that grid's scan stops and keeps the first 128. The
  model refuses instead.
- The UpdateTrigger entry point is `0xa3062c` (mapper vtable slot `0x5e8`).
- The sub-tile transform adds in float32 as `c + (a·x + b·z)`.
- `now` is an int32 at `[trigger+0x10]+0x98`.
- When the owner is removed, every member leaves. This is now CONFIRMED statically.

Separate exports (`trigger-remove-v1`, `trigger-remove-impl-v1`) show:

- `RemoveGadgets` (vtable `0x88` → `0xa2637c`) deletes a unit trigger from the gadget
  manager vector at `mapper+0x40 → +0x28` with an order-preserving `memmove` erase, and
  returns 1 when the trigger was found. It emits no native leave rows; Python
  `DelTrigger` owns those.
- `AddGadgets` (`0xa4ace8`) appends gadget types {4, 5, 7, 9, 10, 11} (mask `0xeb0`) to
  that vector, after a duplicate-id scan.
