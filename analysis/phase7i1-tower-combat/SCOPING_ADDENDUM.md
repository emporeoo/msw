# Phase 7I-1 scope addendum A1: corrected tower data facts

The appended, hash-pinned `SCOPING.md` (SHA-256
`50bff1a9b28f05b87b6ac0b0766ef95c19a892209b1163c2c8caa3d57a659f68`) is **not**
rewritten. This addendum records facts the frozen document stated from the leaf proto row
and that the restricted-literal extraction of the full inherited protos corrected. Only
numbers change; no acceptance gate, exclusion or dependency decision changes.

## A1-1 Inherited `attr` supersedes the leaf row (correction to the CONFIRMED list)

`SCOPING.md` reported tower 4063's `attr` as `max_health 10000`, `atk_speed 0.83` and
`atk_damage 520`, and `bd_damage_reduce 0.0`. Those came from a leaf row that overrides
only part of the field layout. Resolving the complete inheritance chain (`4063` → `4401`
→ `4417`) yields the authoritative values, which the existing production
`startup_data.json` already carries:

| Field | Corrected CONFIRMED value |
|---|---|
| `max_health` | **5000** |
| `atk_speed` | 0.83 (unchanged) |
| `pene_phy_percent` | -0.5 (unchanged) |
| `atk_damage` (lambda, level 0) | **400** (`400 + 28 * int(level / 2)`) |
| `phy_armor` / `mgc_resist` | 200 (unchanged) |
| `bd_damage_reduce` | **0.7** |
| `base_level` | 0 (unchanged) |
| `sight` | 105.0 (unchanged) |
| `radius` / `model_radius` | 6.0 / 15.0 (unchanged) |
| `attack_sight` | 80.0 (unchanged) |

**Consequence:** `bd_damage_reduce` is non-zero, so `_ModifyBuildingDefenseAttr` is *not*
a no-op. Because `_attackTriggerCallback` never runs in 7I-1 (no soldiers), the tower keeps
the `weak_defense_attr = True` state that `CreateBuildingImpl` sets. `_ModifyBuildingDefenseAttr(tower, soldier_in=False)`
then calls `modUpdateAttr('damage_reduce', 0.7, 'pctr', True)` — a **remove** operation —
which for a value with no other contributor leaves `damage_reduce` at **1.0**. No
`NotifyUnitMod` is emitted because the flag was already True. This must be represented and
tested rather than assumed.

## A1-2 Tower attack magnitude (correction)

`SCOPING.md` described the hero damage proto as `power 0.24` of the target's AD. Re-read
from the resolved proto, index 4 — the HERO index of `DAMAGE_PROTO_INDEX` — is:

```
{'self_bonus': [{'power': 1, 'source': 20}], 'type': 1}
```

`source` 20 is `EDamageEnhanceType.AD`, so the magnitude is the **tower's own attack
damage × 1**, not a fraction of the target's. With the corrected `atk_damage` 400 this is
**400** before mitigation. Index 5 (`power 0.02`, `source` -50 target max-HP, type 3 REAL)
remains the tower's execute-style addition, outside 7I-1 because it needs the buff-6 path.

The `power 0.24` / `0.3` / `0.06` protos at indices 0-2 belong to the SOLDIER/TANK/SUPER
indices and are not used for hero targets.

## A1-3 Tier-1 tower set (correction)

This map's tier-1 (`sub_type` 631) lane towers are **4063, 4066, 4069, 4072** (lane
waypoints 1 and 3 respectively for each faction). `4075`/`4076` are `sub_type` 64, the
`BUILDING_WELL` — 7I-2 scope, not a tower.

## A1-4 Unchanged decisions

Gates 1-7, the exclusions, the dependency analysis, the no-supersession policy and the
ownership/packet plan are unchanged. The corrected numbers are carried by the new
`server/combat_gateway/tower_data.json`, which is extracted from the pinned sources by
`analysis/phase7i1-tower-combat/extract_tower_data.py`.
