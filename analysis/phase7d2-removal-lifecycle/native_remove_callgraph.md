# Native remove-path call graph (ARM64)

Target: installed arm64-v8a `libclient.so`, SHA256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`, freshly re-hashed on
the device during the probe backup. Analysis used the read-only headless Ghidra program
`arm64-final:/arm64-mapped.bin` (AARCH64:LE:64:v8A, image SHA256 `cc69ceb7…f07c`).

The interactive Ghidra MCP session had the **ARMv7** library open. It was not used, and no
ARM32 evidence appears here.

Machine-readable record: [native_callers.json](native_callers.json) and
[arm64_remove_target.json](arm64_remove_target.json).

## Method

Four independent methods were used, so missing Ghidra auto-analysis cannot hide a caller.

1. **Raw instruction decode** (`scan_native_refs.py`). Every aligned word in the
   executable `PT_LOAD` segment is decoded for BL, B, ADR, ADRP+ADD and ADRP+LDR that
   reference each target.
2. **Pointer scan** (same script). Every `R_AARCH64_RELATIVE` addend and every raw 8-byte
   data word is checked, to find vtable and binding-table slots.
3. **Virtual-dispatch scan** (`scan_virtual_dispatch.py`). It finds every load of the
   mapper singleton global `0x2e57500`, and every `ldr Xt,[Xn,#0x80]` followed by
   `blr Xt` in the mapper range.
4. **Hash-gated headless exports** (`ExportRemovePath.java`, ten runs). The script
   refuses any program that is not the exact ARM64 image. The exports give decompilation
   and disassembly of every caller.

RTTI names (`N4game…E`) resolve the classes: `game::BattleField` (the mapper),
`game::Building : MovableUnit`, `game::BuildingManager : ManagerBase`, `TreeManager`,
`BulletManager` and `StaticObstacles`.

## Graph

```
Python mapper.RemoveBuilding(id)
  -> binding 0xa1454c  (PyMethodDef slot 0x28fd788; loads singleton [0x2e57500])
  -> BattleField vtable +0x80 = 0xa26340   ldr x0,[x0,#0x20]; b 0xa6fc20
  -> ManagerBase::Remove 0xa6fc20 on BuildingManager (mapper+0x20)
       find id in map
       -> mgr->vfunc[+0x30] = BuildingManager::Unregister 0xa3785c
            0xa26080  per-unit "object removed" notifications (see trace_invalidation.md)
            0xa37938  spatial hash unlink
            0xa455a0  sight/AOI unregister
       -> obj->vfunc[+8]  = Building deleting dtor 0xa36c60
            -> Building dtor 0xa36aac
                 radius(+0x30) > 0 ?  circle: 0xa55234   OBB: 0xa5f7d0(mode 0) x2
                 live-object counter 0x2e57538 -= 1
            -> operator delete
       erase map node

Python mapper.Terminate()  |  BattleField dtor 0xa25b1c
  -> 0xa258e0 (vtable +0x620)
       mapper+0x20 BuildingManager->vfunc[+8] = 0xa3755c -> dtor 0xa374d4
            for every building: Unregister(+0x30), deleting dtor (+8)
       ... other managers; logs "mapper obj leak! obj_count = %d" if 0x2e57538 != 0
```

## Every discovered caller or reference

| Target | Reference | Kind | Object passed | Classification |
|---|---|---|---|---|
| RemoveBuilding binding `0xa1454c` | binding table `0x28fd788` | data pointer | Python int id | Binding-only (Python) |
| slot +0x80 thunk `0xa26340` | vtable `0x276bd90` | data pointer | mapper `this` | Binding-only |
| ManagerBase remove `0xa6fc20` | `0xa26348` (b) | slot +0x80, BuildingManager | building id | **Only building route** |
| | `0xa262f8` (b) | slot +0x60 RemoveTree, TreeManager (mapper+0x28) | tree id | Not buildings |
| | `0xa26204` (b) | slot +0x58 RemoveBullet, BulletManager (mapper+0x38) | bullet id | Not buildings |
| slot +0x80 on the mapper | `0xa145e0` | blr | mapper singleton | RemoveBuilding binding only |
| any `[x,#0x80]` blr in mapper range | `0xa01338` in `0xa012cc` | blr | renderer object | Unrelated draw loop |
| mapper global `0x2e57500` | 201 functions | loads | — | **All inside the binding range** |
| Building dtor `0xa36aac` | `0xa36c70` (bl) | in deleting dtor | `this` | Destructor |
| | vtable `0x276c410` | complete-dtor slot | — | Destructor |
| Building deleting dtor `0xa36c60` | vtable `0x276c418` only | virtual | — | Reached via `0xa6fc20` or `0xa374d4` |
| BuildingManager dtor `0xa374d4` | `0xa3756c` (bl in `0xa3755c`), vtable `0x276c448` | — | — | Teardown |
| BuildingManager deleting dtor `0xa3755c` | vtable `0x276c450` | virtual | — | Called by Terminate cleanup |
| Terminate cleanup `0xa258e0` | `0xa25b3c` (BattleField dtor), vtable `0x276c330` (+0x620) | — | — | **Match teardown** |
| circle remove `0xa55234` | `0xa36be8` | Building dtor | building centre/radius | Destructor |
| | `0xa4df38` | StaticObstacles dtor `0xa4ded8` | gadget | Spell/tutorial gadgets |
| | `0xa65208` | Tree dtor `0xa651d0` | tree | Spell sight areas |
| OBB register `0xa5f7d0` | `0xa36a0c`/`0xa36a28` (ctor add), `0xa36bb8`/`0xa36bd4` (dtor remove), `0xa4a280`/`0xa4c0d0` (gadgets) | bl | — | — |
| Building ctor `0xa367bc` | `0xa375e8` only | AddBuilding impl `0xa37580` | — | Construction |

## Python callers

`mapper.RemoveBuilding` has exactly **one** caller in the recovered Python:
`UnitComponent.unitReleaseForMapper` (`unit_comp.py:424`). It calls it only for subtypes
68, 35, 74 and 73. The full list of `unitReleaseForMapper` callers is in
[native_callers.json](native_callers.json).

These paths do **not** touch the mapper:
- `SafeReleaseUnit`
- `Release_Unit` and the component `__release_component__` hooks
- `DelayDelUnit` / `NotifyDelayDelUnit`
- `UnitManager.DelUnit`, including the native `clogic.unit_mgr.del_unit`, which never
  loads the mapper global

## Conclusion (CONFIRMED)

A `game::Building` is deleted, and its cells reversed, by exactly two native routes:

1. `RemoveBuilding`, reached only from Python `unitReleaseForMapper` for subtypes
   68/35/74/73.
2. Global teardown (`Terminate` or the BattleField destructor), which deletes the whole
   BuildingManager.

There is no native-only gameplay caller. The startup and static buildings take neither
route during normal play.
