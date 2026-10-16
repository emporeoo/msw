# Checkpoint 2: static towers/bases — COLLISION PERSISTS

Subtypes 61, 631/632/633, 64, 65 and 66 (all 42 catalogued placements) behave the same way. Construction runs AddBuilding (cells only if radius > 0). Death runs `_DeathRemove` → `unitReleaseForMapper`, which calls SetDisableQuery(True) and SetSightRange(0,0) only. At the mapper this is sight-only (`SetDisableQuery` is called by Python but is a native no-op on buildings). The client mirrors this in NotifyUnitDie.PostNotify. The tower shows a rubble model (tower_damage_model 46). NotifyDelUnit removes list entries only.

Base death triggers game over (`combat_system.OnKillUnit`). Doors are invincible. Pedestals 66 are never killed. Wells have radius 0, so no cells.

Every footprint stays registered until mapper.Terminate deletes the BuildingManager at match teardown.

Classification: COLLISION PERSISTS DURING NORMAL PLAY for all of them; removal happens only at match teardown, as global cleanup. The 7D-1 building-27 removal stays a mechanism proof. See static_building_lifecycle.md.
