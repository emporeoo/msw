# Runtime and tests

CONFIRMED: match-owned BuildingEntities holds transient units, mapper registrations,
delay states, cure ownership, spell hooks and pending deletes. No persistence is added.
Static grids are shared read-only; cure registration never enters DynamicObstacles.
Paired clients share one lifecycle and maintain independent faction-filtered cursors.
The final peer teardown closes the lifecycle. Socket sends happen outside its lock.

The ordinary move-stage frame loop drives timers and proximity sampling. The historical
sync diagnostic remains clock-only, preserving its accepted test. A first full run
identified that regression; it was fixed without changing an accepted test.

ReleaseEffect retains `disable_query` solely as Python call intent, explicitly not mapper
state. `building_removed` reports actual removal; collision removal also depends on the
real return. Static release zeroes registered sight and retains the footprint. Cure
release removes only its radius-zero registration, then list deletion follows next tick.

31 new tests cover inventories, audiences, wire shapes/order, deduplication, input
validation, orientation, conditional clear, actual removal, runtime/peer ownership,
cleanup, source pins, profiles and real collision masks/movement traces. Full accepted
result: `tests.json`, 374 run, 373 pass, one intentional N1 expected failure; 254 combat,
101 dev, 19 real PostgreSQL. No failures/errors/skips/unexpected successes.

37 prior test/fixture sources are pinned, alongside the older 29/22/36 pin sets.
Collision/mapper/dynamic-obstacle/movement/replication/fountain implementations are
byte-identical to baseline (`collision_source_hashes.json`). Native probes are not rerun.
