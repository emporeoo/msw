# Checkpoint 4: runtime registry and native differentials passed

`dynamic_obstacles.py` overlays immutable native terrain with counted, verified
per-placement footprints. Add, remove and replacement touch only affected cells.
Unknown placements fail closed. Existing overlapping obstacles and terrain remain
blocked. Faction/layer grids share one match-local registry and lock; native movement
steps hold that lock, preventing partial mutation reads. Revision changes reset
the cached steering trace before the next substep.

The catalog and base masks are private and hash-pinned by dynamic_mapper_data.json.
Startup bytes exactly equal the accepted static mapper, including original map
flags. Radius 2 and the 42 known placements are the supported data contract.
Arbitrary geometry or radii require new native extraction and provenance.

168 actual-building movement differentials / 10,800 positions match native exactly,
with zero tolerance: present, removed, restored, and mid-run remove/restore across
eight approach directions, both factions and three speeds. The explicit native
mutation boundary includes InitUnitTrace; automatic native global trace invalidation
is not assumed. See native_mutation_movement_validation.json.

331/331 full tests pass before the first new dynamic human behavior, including
overlap, terrain retention, faction doors, layers, atomic verified replacement,
cached-trace invalidation, restore around a player, shared state after disconnect,
and no SQL/profile persistence. All accepted 314 test sources are unchanged.

The analysis-only dev runner supplies the same assets object to both real client
connections. Production mutation logic remains outside gateway/transport code.
Dev commands and captures are evidence files, not runtime persistence or SQL state.
