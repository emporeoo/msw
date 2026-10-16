# Checkpoint 5: cure release/removal order traced

Tier-1 tower KillUnit runs `OnBuildingDie` → `ClearTowerCure`, which calls a nested KillUnit on the cure (synchronous up to its `yield 1`). The cure's `_DeathRemove` then runs SetDisableQuery, SetSightRange(0,0) and RemoveBuilding, and NotifyUnitDie 248 is sent. Next come NotifyShowTowerCureCd 362, the tower's own release (sight-only; `SetDisableQuery` is called by Python but is a native no-op on buildings) and the tower's 248. After one tick, NotifyDelUnit 249 is sent.

Properties:
- server-authoritative and immediate;
- no dedicated packet: the client mirrors via 248 PostNotify;
- no InitUnitTrace;
- native removal unregisters the object and runs the destructor with zero cells;
- a repeated remove returns False.

See runtime_remove_contract.md and replication_order.md.
