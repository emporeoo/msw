# C-TELEPORT static notes (7K-1B, Flash prerequisite)

2026-10-25. **UNREVIEWED STATIC NOTES, NOT A CONTRACT.** Read-only/noanalysis ARM64
exports via `../trigger_k1a/export_arm64_k1b.py` (labels `teleport-bindings-v1`,
`teleport-transport-v1`, `teleport-helpers-v1`). Bindings were resolved with
`list_methods_k1b.py`, which reproduces every previously recorded binding and vtable
address.

## Source path (CONFIRMED source)

`summoner_shanxian.SpellStart` → `Action_Teleport(caster, caster.position + dir * distance,
SHANXIAN)` (`move_action.py:740`):

1. `mapper.IsObstacle(x, z)` is checked on the target. If it is blocked, the target
   becomes `mapper.GetNearestPoint2(guid, x, z, 100.0)` (when one is found).
2. `TeleportToPos` → `moveSetMapperPosition` calls
   `mapper.Transport(guid, x, z, ori, SMV_TELEPORT, False)` (`move_comp.py:322-349`), then
   reads `GetCurrentPositionInfo` back as the authoritative position.
3. Then `NotifyTeleport`, `ON_TELEPORT`/`AFTER_ON_TELEPORT`, and the force-move resume.

7K-0 already holds `GetNearestPoint2`/`IsObstacle`/`IsObstacle2` as a fixture-level GX
projection at radii 20 and 50 (`../../phase7k0-kit-contract/CONTRACT.md`). Flash uses
radius **100**, and the `Transport` step is unmeasured.

## Static, unreviewed

| Binding | Address | Dispatch |
|---|---|---|
| `Transport` | `0xa18298` | mapper vtable `0x238` → `0xa2a94c`, args `(x, z, o, mapper, guid, type, make_tp_msg)` |
| `GetNearestPoint2` | `0xa1b684` | |
| `IsObstacle` | `0xa1a544` | |
| `GetHeight` | `0xa1a9ec` | |

`0xa2a94c` finds the unit, converts the target through the tile transform and stamps the
unit. Then:

- **type `0xc`** sets the position without a check.
- **type `0xd`** uses a separate search (`0xa57ec4`).
- **Otherwise** it calls `0xa5b468`. That returns true when the start and target cells
  have **different, valid region ids** (ushort table at tile `+0x1a8`), and in that case
  the move is abandoned. If the regions match, `0xa5b038` walks a grid ray from the
  current position toward the target and stops at an occupied cell (byte table at tile
  `+0xb8` masked by the unit's class) or at a region change. The unit is then set to the
  ray result.

Which numeric value `SMV_TELEPORT` has is UNKNOWN until read from the module constants or
echoed by a probe.

## Consequence

A Flash replacement needs three things: the 7K-0 nearest-point model extended to radius
100, a region-id and occupancy ray walk on the replacement grid, and a measured
`SMV_TELEPORT` value and outcome matrix (clear, blocked, cross-region, wall-adjacent).
This follows the trigger cycle and needs its own scrutiny, tooling review and capture.
