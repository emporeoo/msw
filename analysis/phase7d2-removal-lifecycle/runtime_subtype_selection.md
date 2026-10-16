# Runtime removable subtype selection (Checkpoint 3)

Checkpoint 2 settled that no catalogued footprint is removed in normal play. Checkpoint 3
asks a narrower question: does any authentic runtime building in this build and mode
change collision when it is removed?

All 29 `*UnitProto` tables listed in `game_data/proto_list.py` were scanned for subtypes
68, 35, 73 and 74. The rows are in `private/removable_subtype_protos.json`; the summary is in
[geometry_validation.json](geometry_validation.json).

| Subtype | Protos found | Registers with mapper? | Removed by release? | Collision cells? | Reachable in this mode without broad combat? |
|---|---|---|---|---|---|
| 68 summon door | wrf 1121301 "反浩克牢笼" r5/r2 19.5 OBB; yxy 1075403 "纳摩阻挡门" r4/r2 35 OBB | yes (door class 12/13, OBB) | yes | **yes** | **No.** Both are hero-skill summons (hero `wrf` spell 1121301; hero `yxy`). Spawning one needs the hero skill/spell engine. The proof heroes are Captain 1001 and Iron Man 1002. |
| 35 summon building | **none** in any table | — | — | — | No: absent from data |
| 73 map cure | MapUnitProto **4999** "医疗设备" r0.0, model_radius 7 | yes (`AddBuilding`, class 10/11, circle) | yes (`RemoveBuilding`) | **no** (native radius gate) | **Spawn: yes.** Tier-1 tower delay-show at 10/13 s, no damage. **Removal:** needs tier-1 tower death. |
| 74 map boom | MapUnitProto 4998 "反重力装置", unit_type 13 | **no** (`unitInitForMapper` sets `ignore_mapper`) | branch never runs | no | — |

## Decision

**No runtime building in this build and mode removes collision without hero skills.**
The preferred candidate list resolves as follows:

1. **Summon door 68: rejected.** It is collision-relevant, but it exists only as a hero
   skill summon. That would require the skill engine, which is broad combat and out of
   scope.
2. **Summon building 35: rejected.** No data exists.
3. **Map cure 73: selected for lifecycle tracing**, as the only authentic engine-driven
   AddBuilding → RemoveBuilding lifecycle in this map.
   - Its spawn, geometry and removal are fully traced; see
     [runtime_spawn_contract.md](runtime_spawn_contract.md) and
     [runtime_remove_contract.md](runtime_remove_contract.md).
   - The native probe proves that the lifecycle changes **zero collision cells** in
     factions 1/2 and layers 0/3, and that movement across a cure position is identical
     with the cure present or absent.

Because the only authentic removable building is collision-neutral, the server needs
**no runtime obstacle registry extension** (Checkpoint 7) and **no obstacle mutation
replication** (Checkpoint 8) for normal play.

A one-human or two-client live "collision disappears" proof (Checkpoints 9–10) has no
authentic object to exercise:
- towers keep their footprints;
- cures never had one;
- summon doors need hero skills.

Staging such a proof on building 27 would repeat 7D-1's mechanism proof and add nothing.
That boundary is documented here rather than faked.
