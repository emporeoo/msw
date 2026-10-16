# Phase 7D-1 architecture

Mapper data stays separate from movement, replication, ownership and transport.
`mapper.py` still pins the accepted original maps and static native query masks.
`dynamic_mapper_data.json` pins the new private base masks and 42-placement catalog
to the exact ARM64 library. `DynamicMapperAssets` verifies all hashes and requires
its complete startup bytes to equal the accepted static mapper.

`DynamicObstacles` owns one in-memory registry (process-scoped in the analysis runner;
not yet bound to a match lifetime), immutable terrain bytes,
per-cell overlap counts and faction/layer grids. Only affected footprint cells
change on add/remove/update. All grids use the same reentrant lock. Movement holds
that lock for an entire step, so replacement cannot expose a partially rebuilt grid.
No SQL, profile, actor persistence or per-frame mask rebuild is involved.

`StaticMapper` keeps the existing movement/path algorithm. A changed grid revision
clears its steering trace before its next substep. Existing native blocked-start
correction handles restoration around a unit. Mutation does not independently
teleport players. Layer changes still use the existing source-backed correction.

F1 uses the owner as the sole source of human layer coordinates. Gameplay startup
emits own-human and AI tile changes locally. The existing coordinator fans out
only the owned human tile packet. Ownership, compressed TCP and bounded queues
retain their existing contracts. Coordinator socket-send locking is still F2.

`run_dynamic.py` is an analysis-only proof entrypoint. It constructs one
`DynamicMapperAssets` and passes that same object to both real connections.
`live_control.py` applies explicitly sequenced dev commands to this registry.
`client_control.py` applies matching original native RemoveBuilding/AddBuilding
calls and resets the own-unit trace. Atomic control files and acknowledgements
are private evidence plumbing, not a gameplay protocol or persisted match state.
The ordinary server CLI still loads static MapperAssets; no original destruction
event or network lifecycle has been invented.

The original joystick produces every live movement intent. Planned positioning
uses the original NotifySetParentTile packet and is excluded from crossing counts.
Native obstacle queries, stopped native/rendered positions, complete packet logs
and per-client world revisions validate each transition.
