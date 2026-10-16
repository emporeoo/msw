# Checkpoint 3: native mutation contract traced and sampled

Exact ARM64 library SHA and read-only Ghidra provenance are pinned in
`arm64_dynamic_obstacle_target.json`. ARM32 was excluded. The AddBuilding binding
0xa129b4 reaches mapper slot +0x40 at 0xa26330 and manager 0xa37580; RemoveBuilding
0xa1454c reaches +0x80 at 0xa26340 and manager 0xa6fc20. Constructor 0xa367bc
registers the actual circle/OBB geometry; destructor 0xa36aac reverses its cells.
SetDisableQuery 0xa15a30 -> 0xa27270 -> 0xa6afa4 only changes flag 0x200 for a
registered unit query. It is not a substitute for removing these building shapes.

All 42 actual placements were isolated in native. 13,336,428 cells were sampled
across factions 1/2 and layers 0/3. Each removal restored the base. The union of
all isolated footprints exactly reproduces the accepted four complete masks.
There are 424 overlapping building cells per root faction. Intro layer 3 has no
building footprint contribution. Doors 43/44 use classes 12/13 and let their own
faction through. All 42 actual startup shapes are circles; OBB construction and
removal were traced but no arbitrary OBB parity is claimed.

Native building 21 SetDisableQuery(True/False) returned false and changed zero
cells. RemoveBuilding changed eight cells with the other overlapping startup
objects retained; re-add restored the mask exactly.

Six replacement/overlap states also matched 1,905,204 native cell queries exactly,
including replacement at another real placement, duplicate overlapping circles,
faction-door replacement, removal of one overlapping door and full restoration.
See `native_update_validation.json`.

Active source and 13 normalized bytecode methods distinguish creation, death,
release, visibility and parent changes. Normal building death does not generally
call RemoveBuilding. The live proof therefore uses an explicit development
RemoveBuilding/AddBuilding boundary, with model visibility and InitUnitTrace,
without invoking damage, rewards, tower logic or game-over.
