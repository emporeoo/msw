# Checkpoint 1: native caller cross-reference — SETTLED

Target: exact installed ARM64 libclient.so (63a1f6e4…4e9f), read-only headless arm64-final image (cc69ceb7…f07c). The open interactive Ghidra session was ARMv7 and was excluded.

Methods: raw AArch64 decode of every exec word (BL/B/ADR/ADRP pairs), RELA/data pointer scan, mapper-singleton load and slot +0x80 dispatch scan, and ten hash-gated decompile/disassembly exports. RTTI names resolve BattleField, Building, BuildingManager, TreeManager, BulletManager and StaticObstacles.

The remove manager `0xa6fc20` has 3 callers, all mapper-vtable tail calls reached only from Python bindings: RemoveBuilding (+0x80, BuildingManager), RemoveTree (+0x60) and RemoveBullet (+0x58). The mapper global `0x2e57500` is loaded by 201 functions, all in the binding range; only RemoveBuilding dispatches +0x80 on it.

The Building deleting destructor is reached only via ManagerBase remove or the BuildingManager destructor. The BuildingManager destructor is reached only from Terminate / BattleField cleanup (`0xa258e0`). Circle cell remove has 3 callers (Building, StaticObstacles gadget and Tree destructors).

In Python, `RemoveBuilding` has one caller: `unitReleaseForMapper`, for 68/35/74/73.

Result: no native-only gameplay caller. Static buildings are removed only at teardown. Details: native_remove_callgraph.md, native_callers.json, arm64_remove_target.json.
