# Phase 7D-2 architecture

```
original client/server (source + ARM64)                 this project (bounded)
---------------------------------------                 ----------------------
BuildingSystem.CreateBuildings                          static_world.create_buildings (245 x42, 350)
  unitInitForMapper -> AddBuilding (r>0: cells)         DynamicMapperAssets / DynamicObstacles
InitBuildingDelayShow (tier-1 towers, 10/13 s)            42 native footprints, counted, process-scoped
  _TowerCureCreate -> 4999 AddBuilding (r0: no cells)     (analysis runner only; unchanged)
KillUnit -> _DeathRemove -> unitReleaseForMapper        building_lifecycle.release_effect / release
  SetDisableQuery + SetSightRange(0,0)                    sight-only for catalog subtypes*
  RemoveBuilding only for 68/35/(74)/73                   world.remove only if listed subtype and r>0
NotifyUnitDie 248 -> client PostNotify mirror           (no tower death / cure / summon door yet)
mapper.Terminate -> BuildingManager deleted             match teardown
```

\* `SetDisableQuery` is called by Python but is a native no-op on buildings (unit-map
lookup only; see FINAL_REVIEW.md C1). Building release is sight-only at the mapper.

Native removal (`0xa6fc20`):
1. Unregister: per-unit notifications, spatial unlink, sight/AOI.
2. Deleting destructor: reverses cells only when radius > 0.

Native removal never calls the per-unit trace reset. Native add pushes out overlapping
units only when radius ≥ 2.

## Code changes

- `server/combat_gateway/building_lifecycle.py` (new, about 70 lines). It is a pure
  release contract with no runtime caller yet. It encodes:
  - the source list `{68, 35, 74, 73}`;
  - MAP_BOOM as mapper-ignored;
  - the native radius gates;
  - `release()`, which mutates a `DynamicObstacles` world only for listed shapes with
    radius > 0;
  - the exact tower-cure placement.
- `server/combat_gateway/tests/test_phase7d2_lifecycle.py` (new, 11 tests).
- No existing production file changed. Collision, movement, dynamic-registry,
  replication and network code are byte-identical to the 7D-1 closure. No accepted test,
  tolerance or evidence changed.

## Registry lifetime

The process-scoped `DynamicObstacles` from 7D-1 is untouched. No reusable or non-analysis
path was introduced, because authentic play needs no runtime collision mutation in this
map. The "bind a fresh registry per match before non-analysis wiring" requirement carries
forward unchanged.

## Analysis tooling (this folder)

| File | Purpose |
|---|---|
| `scan_native_refs.py` | Raw AArch64 BL/B/ADR/ADRP and RELA/data pointer reference scan; hash-locked |
| `scan_virtual_dispatch.py` | Mapper-global loads and slot +0x80 virtual dispatch scan |
| `dump_binding_table.py` | PyMethodDef table, binding → vtable slot, mapper vtable |
| `find_func_start.py` | Heuristic function starts for call sites (each confirmed by export) |
| `ExportRemovePath.java` | Hash-gated read-only headless Ghidra export |
| `build_native_artifacts.py` | Re-asserts every caller fact from the private scans; writes the published JSON |
| `make_lifecycle_probe.py` | Native probe: cure lifecycle and mutations without `InitUnitTrace` |
| `prepare_probe_observer.py`, `device_probe.py` | Reversible single-device probe run (backup/stage/launch/wait/cleanup) |
| `verify_lifecycle.py` | Native vs server replay (production / no_reset), cure invariants |
| `run_tests.py` | Full suite with 7C-9/7C-8/7D-1-closure source pins |
| `db_snapshot.py` | Nonsecret DB comparison against the accepted 7D-1 baseline |
| `secret_audit.py`, `publish_inventory.py` | Publication audit and changed-file inventory |
