# Building obstacle contract

The target is installed arm64-v8a libclient.so SHA256
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f,
version3.23.0 code164. Both devices were freshly hashed. The read-only Ghidra program
is AARCH64:LE:64:v8A, mapped image SHA256
cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c.
No ARM32 evidence or binary patch was used. Addresses and ELF provenance are in
`arm64_dynamic_obstacle_target.json`; raw exports remain ignored.

| Boundary | ARM64 route |
|---|---|
| AddBuilding | binding0xa129b4, slot+0x40, 0xa26330 -> 0xa37580 |
| RemoveBuilding | binding0xa1454c, slot+0x80, 0xa26340 -> 0xa6fc20 |
| Building construct/destruct | 0xa367bc / 0xa36aac |
| Circle cell add/remove | 0xa54e08 / 0xa55234 |
| OBB triangle registration | 0xa5f7d0 |
| SetDisableQuery | 0xa15a30 -> 0xa27270 -> 0xa6afa4 |
| InitUnitTrace | 0xa17d40 -> 0xa28e7c |

Creation obtains identity, actual x/z, radius/model radius, shape, layer and class
from installed building data and UnitComponent.unitInitForMapper. Native construction
registers the shape; destruction reverses its cells. Replacement uses explicit
RemoveBuilding then AddBuilding at a verified placement with the retained identity.
The replacement port makes this atomic to movement readers.

SetDisableQuery changes unit-tree query flag0x200. For registered building21 it
returned false and changed zero cells. RemoveBuilding changed eight cells with
other startup objects retained; re-add restored the exact mask. Disabling queries,
hiding a model and removing an obstacle are distinct operations.

The active source archive was checked against recovered source and 13 normalized
bytecode methods. `UnitComponent.unitReleaseForMapper` (`61300108.py:415-427`)
always calls SetDisableQuery/SetSightRange for buildings, and calls RemoveBuilding
only for `BUILDING_SUMMON_DOOR` 68, `SUMMON_BUILDING` 35, `MAP_BOOM` 74 and
`MAP_CURE` 73. This is the only RemoveBuilding call in recovered Python. The 42
catalogued placements use subtypes 61 (base), 631/632/633 (towers), 64, 65 and 66, so
recovered source indicates tower/base release does not remove their footprints.
Native-only callers of the remove path and destructor are not yet cross-referenced,
and authoritative lifecycle replication remains UNKNOWN. Evidence is indexed by
`source_evidence.json` and `bytecode_audit.json`.

The live dev boundary uses building 27, unit 4054, which is `BUILDING_BASE`
(sub_type 61), the faction-1 base, not a tower. Actual position (-384.4,-384.4),
radius32/model_radius30. It explicitly removes/re-adds the native shape, updates model
visibility and calls InitUnitTrace. JSON keys must be converted to Python2 byte strings
for the native AddBuilding binding. A native IsObstacle2 assertion verifies the
requested state before acknowledging it. This is a mechanism proof of mapper parity
without damage, tower attacks, rewards or original destruction gameplay. Ordinary
gameplay is not proven to remove this footprint: base death ends the match, and its
source release path does not call RemoveBuilding.
