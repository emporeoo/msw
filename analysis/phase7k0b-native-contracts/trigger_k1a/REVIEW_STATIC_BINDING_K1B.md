# Independent review: STATIC_BINDING_K1B.md and GHIDRA_ACCESS_K1B.md

2026-10-25. Independent native-evidence reviewer. This is a **static ARM64 review only**.
It is not a contract, not a runtime measurement and not a GX/GB/GM classification. No
device, emulator, PostgreSQL or test runner was touched. No existing file was modified.
The ARMv7 Ghidra MCP session was not used: no `mcp__ghidra__*` call was made.

## Scope

- `STATIC_BINDING_K1B.md` claims 1–10 and the `home_speed_refresh` (10018) consequence.
- `GHIDRA_ACCESS_K1B.md`: the claims that the headless ARM64 oracle runs and that it
  reproduced a preserved export byte-identically.
- Tools: `export_arm64_k1b.py` and `read_strings_k1b.py`.

## Method

1. **Hashes.** I recomputed the sha256 of every file listed in the four `k1b-export-*.json`
   records and the four `sight-export-trigger-*-k1a-v1.json` records. For each export I
   checked the first line (the mapped-image hash) and the "Discarding changes" line in
   the Ghidra log. I also hashed the installed ELF, the exporter and `ExportMovement.java`.
2. **Instructions, not just the decompile.** For every claim I read the disassembly. The
   exporter (`ExportMovement.java`) prints `getInstructions(function.getBody())` without
   addresses, so I re-numbered the instructions myself. I validated the numbering against
   branch targets in each function I relied on.
   - **Hazard found:** two listings are **not address-contiguous**. `0xa26330` is a
     4-instruction thunk whose tail-call body at `0xa37580…` Ghidra merged into the same
     function. In `0xa494e4`, the jump-table case bodies were never disassembled in the
     saved program, so the listing omits them. Their decompile is the only view in the
     preserved export (see the fresh export below).
3. **Fresh read-only exports** with `export_arm64_k1b.py`. Both passed all gates.

   | Label | Addresses | Export sha256 |
   |---|---|---|
   | `review-case5-v1` | `0xa495d0` (factory case-5 body), `0xa4d7d8` (TriggerUnit vtable +0x20), `0xa4b920` (gadget base ctor) | `1336ebfa…ff45` |
   | `review-objbase-v1` | `0xa6f2e4` (object base ctor), `0xa5a3c4` (tile position clamp), `0xa2e92c` (unit-grid insert) | `f8d2ac98…d90f` |

   Raw text is in `../private/native/k1b-review-*` (git-ignored). Metadata is in
   `k1b-export-review-case5-v1.json` and `k1b-export-review-objbase-v1.json`. The
   exporter created these as a side effect, which the brief allows (fresh `review-`
   labels).
4. **Direct ELF reads.** I read the hash-gated installed `libclient.so` through its
   PT_LOAD headers to get:
   - the float constants at `0x1dc8b58` and `0x1da69b0`;
   - the factory jump table at `0x1dc9714`;
   - the TriggerUnit vtable at `0x276d588`, with its RELA relative relocations checked;
   - the mapper vtable slots, found by searching for 8-byte pointers;
   - the `AGGREGATE_FACTION_*` name/value table.

   No Ghidra program and no ARMv7 data was involved.
5. **Python.** I read `gcore/systems/trigger_system.py`, `gcore/action/trigger_action.py`
   and `gcore/spells/home_speed_refresh.py` as text through the pinned `src.py` helper.
   None of it was executed.

## Hash verification: all pass

- Every one of the 24 files listed in the 8 metadata JSONs matches its recorded sha256.
- Every export `.txt` begins with `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`.
- Every `-ghidra.log` contains both "Processing read-only project file: /arm64-mapped.bin"
  and "Discarding changes to the following read-only file: /arm64-mapped.bin". This
  includes my two fresh runs.
- The installed `extracted-apk/lib/arm64-v8a/libclient.so` sha256 is
  `63a1f6e4…4e9f`, as expected.
- `ExportMovement.java` sha256 is `ffb16ef1…d273`, matching `export_script_sha256`.
- `export_arm64_k1b.py` sha256 is `57c9c7e7…31e7`, matching `exporter_sha256`.
- `read_strings_k1b.py` sha256 is `dbe05882…20ba`. No record pins this hash; the gap is
  noted, not a failure.
- `k1b-repro-factory-v1.txt` and `sight-trigger-factory-k1a-v1.txt` are byte-identical
  (`cmp`), with sha256 `1d45fbf1…7292` for both.

## Verdicts on GHIDRA_ACCESS_K1B.md

| Claim | Verdict | Basis |
|---|---|---|
| The headless read-only/noanalysis ARM64 oracle runs on this host | **CONFIRMED** | `tools/ghidra_12.1.4_PUBLIC/support/analyzeHeadless.bat` exists. I ran two fresh exports myself (about 7 s each) and both passed every gate. `arm64-final.gpr` has no lock file. `.gitignore:115` ignores the install. |
| The repro export is byte-identical to the preserved k1a factory export | **CONFIRMED** | `cmp` reports identical files with matching sha256. |
| Earlier record "no Ghidra install" was wrong | **CONFIRMED** | Follows from the above. |
| Running GUI PID and the MCP program being ARMv7 | Not re-verified | Deliberately not probed: no MCP call was made. This does not affect any ARM64 claim. |

## Per-claim verdicts on STATIC_BINDING_K1B.md

Addresses are instruction addresses in the ARM64 image. Every native verdict is a
**static** finding.

| # | Verdict | Instruction-level basis | Correction / addition |
|---|---|---|---|
| 1 | **CONFIRMED** | `0xa13234`: the strcmp chain at `0xa133cc…0xa13444` dispatches to keys `id`, `type`, `sub_type`, `int_param`, `int_param2` and `r` (decoded with `read_strings_k1b.py`). Each goes to `bl 0x6f4d70` (PyInt_AsLong), then `str w0,[sp,#0x40/44/48/4c/50/54]` (`0xa13684…0xa13710`). The block `sp+0x40` is passed to `blr [vt+0x48]` (`0xa137b8–0xa137c0`). `obs` dicts hold `x` at +0 and `z` at +4, as float32. | Each int field is type-checked first (`tbz w8,#7` on type flags `+0xaa`). A **non-int `r` is rejected** with an error log, and no gadget is created. Python always passes `int(radius)`, so radius is **truncated toward zero** in Python before native code sees it. |
| 2 | **CONFIRMED** (by instructions, through the fresh export) | `0xa495d0` (jump-table entry 5 → `0x1dc9714 + entry`): `stp wzr,w8,[x19,#0x58]` writes last=0 and interval=`in+0x10`. `+0x60/+0x68/+0x70` is an empty set header. Vtable `0x276d588+0x10 = 0x276d598` is installed. `ldr s0,[x20,#0x14]; scvtf s0,s0; str s0,[x19,#0x78]` converts int32 to float32. Then `+0x7c ← in+8` and `+0x80 ← in+0xc`. | `0xa4d7d8` (vtable +0x20) returns 5. The AddGadgets impl puts kinds in mask `0xeb0` (4, 5, 7, 9, 10, 11) into the trigger vector, so a TriggerUnit goes into the vector the manager walks. The ELF constant table at `0x276b7e8` binds `GADGET_TRIGGER_UNIT` to 5. Base ctor `0xa4b920` writes `+8 = id` and `+0x10 = third argument`. Also, the AddGadgets impl (`0xa26374` → `0xa4ad…`) **refuses a duplicate id**: if the id is already in the gadget map or the trigger vector, it returns 0 and creates nothing. |
| 3 | **CONFIRMED** | `0xa4da78: ldr w8,[x10,#0x7c]`, `tbnz w8,#8` then `tbnz w8,#9`. Bit 8: `cmp [owner+0x38],[cand+0x38]; b.eq keep`, otherwise skip (same faction kept). Bit 9: `b.eq skip` (different faction kept). The same pattern repeats in the building grid at `0xa4dd70`. | **Bit 8 takes precedence.** The ELF name/value table resolves `AGGREGATE_FACTION_FRIENDLY = 0x100`, `HOSTILE = 0x200` and `BOTH = 0x300`. Given the test order, **`BOTH` behaves as FRIENDLY** in TriggerUnit membership. In Python, `filter_friend` overrides `filter_hostile`. This settles the doc's "UNKNOWN constant values" item statically. That the table is the Python `mapper` attribute table is INFERRED from its identical form to the `GADGET_*` entries. |
| 4 | **CONFIRMED WITH CORRECTION** | Base `0xa6f6a0`: `str w20,[x19,#0x38]; cmp w20,#4; b.lt` keeps the value, otherwise it logs "faction should be inside [0, %d]" with 3 and stores 0. Building ctor `0xa367bc`: `ldr w10,[x21,#0x14]; str w10,[x20,#0x14]` stores at +0x34, then `and #0x7fffffff; fcmp s1,s0(=[0x1da69b0]); b.pl skip; str w9(radius @in+0xc),[x19,#0x34]`. The AddBuilding binding (`0xa129b4`) stores `model_radius` at block +0x14 (`0xa12d94`, `0xa12f04`), `radius` at +0xc and `faction` at +0x24. Object base `0xa6f2e4`: `str w1,[x19,#0x8]` (id). | (a) The epsilon is float32 `0x3a83126f`, which is 0.0010000000474974513. The fallback fires when `\|mr\| < 0.001f` (ordered). A NaN keeps NaN. (b) The faction clamp is **signed** (`b.lt`): **negative factions are not clamped**. (c) The **unit ctor has its own fallback** (`0xa65c4c: fcmp s0,#0.0; b.gt keep; else ldr s0,[x19,#0x30]`). Unit +0x34 is `model_radius` only if it is greater than 0; otherwise it is the derived collision radius at +0x30. This matches the accepted 7H-2 text but was omitted here. The two fallback rules differ (`> 0` for units, `\|x\| >= 0.001` for buildings). (d) Unit faction comes from the unit input +0x30. The AddUnit key binding for that slot was not re-exported, so it is INFERRED. |
| 5 | **CONFIRMED** (one link INFERRED) | Membership `0xa4d824–0xa4d84c`: `bl 0xa25e0c` on `[trig+0x10]` with key `[trig+0x80]`. On a null result, `bl 0xa6fcfc` on `[[trig+0x10]+0x20]`. The unit grid is `[[trig+0x10]+0x58]` (`0xa4d870`); the building grid is `[[[trig+0x10]+0x20]+0x28]` (`0xa4dba0`). The unit ctor inserts into `[unit+0x10]+0x58` (`0xa2e92c`). The AddBuilding body inserts into `container+0x28` (`0xa376f8`, radius `[obj+0x34]`) and maps id → obj at `container+0x18`, the same layout `0xa6fcfc` reads. Vtable slots: the mapper vtable at `0x276bd10` holds `0xa26330` at +0x40, `0xa26374` at +0x48 and `0xa3062c` at +0x5e8. These match the binding calls `vt+0x40` (AddBuilding), `vt+0x48` (AddGadgets) and `vt+0x5e8` (UpdateTrigger). | `0xa26330` is a thunk (`ldr x0,[x0,#0x20]; cbz; b 0xa37580`). That `trig+0x10`, `unit+0x10` and the building container's owner are one and the same world object is **INFERRED** (strongly consistent, not proven by a single store chain). If the owner is not found in either map, both grids are skipped and the result set is empty. |
| 6 | **CONFIRMED WITH CORRECTION** | `[0x1dc8b58]` = 64.0. `fadd s1,s10,s0` gives `r + 64`. Cell indices: `fsub/fadd`, then `fmul` by `[grid+8]`, then **`fcvtms`**. Gather: `fadd s15,s10,c; fsub s0,s8,cx; fsub s1,s9,cz; fmul; fmul; fadd; fmul s1,s15,s15; fcmp; b.hi skip`, so it accepts `d² <= R²` (`0xa4d96c–0xa4d9a8`). Final test: `cmp id; b.eq skip` (`0xa4da34–0xa4da40`), then `fadd s15,r,c … fcmp s0,s1; b.ge skip`, so it accepts `d² < R²` (`0xa4da44–0xa4da74`). No `fmadd` anywhere. Cap: `cmp w28,#0x7f; b.le append; b 0xa4da18`. Duplicates are skipped by pointer. | (a) Cell indices use **floor (`fcvtms`)**. The decompile's `(int)` cast (truncation) is wrong for negative coordinates. Grid insert (`0xa376f8` and `0xa2e92c`) also floors. (b) The cap does not just drop extras. When a 129th distinct candidate appears, the gather for that grid **stops scanning at once** and goes to the final loop with the first 128 in scan order (rows by z outer, columns by x inner, bucket chains newest-first). Each grid has its own counter. (c) The gather and the final test compute bit-identical `d²` and `R²` (negated differences square exactly; r is reloaded from the same +0x78). So the net predicate is strict. NaN is rejected by the gather's `b.hi`. (d) Self-exclusion compares candidate +8 with the owner object's +8. Any candidate (unit or building) with an id equal to the owner's is excluded. (e) The result is a `std::set<int>` keyed by candidate +8. A unit and a building with the same id collapse into one entry. (f) Grid insertion silently skips an object when the cell-entry pool is full (`0xa37770 cmp; b.cs`). The capacity is UNKNOWN. (g) The candidate array aliases the owner-position buffer at `sp+0x58`. This is harmless: the owner position is held in `s8/s9` (loaded at `0xa4d878`) before any candidate store, and the getter writes exactly 8 bytes (`stp s1,s0,[x8]`) to `sp+0x50/0x48/0x40`. |
| 7 | **CONFIRMED WITH CORRECTION** | `0xa6f578`: `ldr x9,[x0,#0x18]` (tile); `ldr x10,[x9,#0x20]; cbz` takes the root path and returns `+0x20/+0x24`. Sub-tile path: `x' = (h54 + (x·h4c + z·h50)) / (h6c + (x·h64 + z·h68))` and `z' = (h60 + (x·h58 + z·h5c)) / same`, using separate `fmul`/`fadd` then `fdiv`. | The float32 association is `c + (a·x + b·z)` (`0xa6f594–0xa6f5c8`), not the decompile's left-to-right `c + a·x + b·z`. Building storage passes (x, z) through `0xa5a3c4`, which is the identity when the point lies inside the tile bounds (margin `+0xf4`) and otherwise clamps the point onto those bounds. The tile is chosen from `tile_id`, with the root tile `mapper+0x50` as fallback (`0xa6f2e4`). |
| 8 | **CONFIRMED** (one wording correction) | `0xa4c68c: ldr x8,[x19,#0x10]; ldp w9,w10,[x19,#0x58]; ldr w8,[x8,#0x98]; sub w9,w8,w9; cmp w9,w10; b.lt return`, otherwise `str w8,[x19,#0x58]`. The membership call is `blr [vt+0x48]`, which is `0xa4d7e0` from the vtable. The merge loop at `0xa4c6e0–0xa4c99c` walks both sorted sets: when old < new, the old id goes to `x2`; when old > new, the new id goes to `x1`; remaining new ids go to `x1` and remaining old ids to `x2`. Then `prev ← new` (`0xa4d3ec`). The UpdateTrigger binding `0xa214a8` builds `{'id': rec+0, 'enter': rec+0x8 vector, 'leave': rec+0x20 vector}`, and the manager passes `x1 = sp+8` and `x2 = sp+0x20` into the record. | "now" is the **int32 at `[trig+0x10]+0x98`**. The subtraction wraps in 32 bits and the comparison is signed. When gated, the output vectors are already cleared, so nothing is emitted. With interval 0 it runs on every call unless `now < last`. The enter/leave **key names are CONFIRMED** through the binding strings `'enter'` and `'leave'`. |
| 9 | **CONFIRMED WITH CORRECTION** | `0xa49074` and `0xa3062c` have identical loops: index-order walk of the trigger vector, `blr [vt+0x40]`, and a 0x38-byte record appended only if `enter` or `leave` is non-empty. | The function actually dispatched for `mapper.UpdateTrigger` is **`0xa3062c`** (mapper vtable +0x5e8, verified above). It walks `[[this+0x40]+0x28]`, the same vector AddGadgets appends to. The doc's `0xa49074` has the same semantics but its call path was not shown. The Python dict list keeps vector order. |
| 10 | **CONFIRMED WITH CORRECTION** (Python source) | `trigger_system.py` lines 159–189: for each trigger in order, all `enter` GUIDs are passed through `_ConditionTrigger` and scheduled with `YieldFunction(cb, id, guid, True)`, then all `leave` GUIDs with `False`. | (a) Callbacks are **scheduled** through `cur_env.yield_mgr.YieldFunction`. That execution order equals scheduling order is INFERRED, because `YieldFunction` was not read. (b) Triggers not registered, or in `_delete_set`, are skipped. (c) The condition is narrower than stated. BUILDING_FLAG units are dropped. The different-space mismatch is **waived when the caster is a building**. The bullet branch drops `is_no_block` bullets, plus a specific mismatch involving a building caster with `caster_space` falsy. GUIDs that resolve to neither a unit nor a bullet pass. |

## The `home_speed_refresh` (10018) consequence: CONFIRMED WITH CORRECTION

What the source and statics support:

- **Arguments (CONFIRMED).** `Action_AddTriggerUnit(caster.guid, int(distance), cb)` is
  called with `tick_interval` 0. `filter_hostile` and `filter_friend` are left unset, so
  `sub_type` is 0 and there is no native faction filter. On this map row `r = 0`
  (k1a REPORT).
- **Native enter condition (CONFIRMED static).** A candidate's id enters once
  `d² < (0 + c)²` in float32, where `c` is the candidate's +0x34. For towers 631–633 in
  `phase7c9-collision-replication/mapper_buildings.json`, `model_radius` is 15.0, so
  `c = 15.0`. That this JSON matches the client's real AddBuilding input is INFERRED. The
  hero's own radius is not added.

Corrections:

1. **Native emission is not limited to friendly towers.** It emits every unit and
   building, of any faction, whose own `c` reaches the hero; for a hero candidate, that
   is its +0x34. Friendliness and tower type are filtered only in the Python callback:
   `is_building`, sub_type in TOWER_1/2/3, same faction, the caster holding
   `QUANSHUI_SPEED_BUFF`, the tower holding `INVINCIBLE_BUFF_ID`, and a once-per-buff-guid
   check.
2. **`_OnIntOutCb` ignores `is_enter`.** A *leave* event passes through the same refresh
   logic. It refreshes only if that tower is not already in the set for the current buff
   guid, which in practice means the buff guid changed while the tower was inside. Any
   replacement model must keep this.
3. **The creation time is not just `user_defined[0]` ms.** `SpellStart` waits `yield 1`,
   then `combat_vx_time` if `combat_vx_tp == COMBAT_5V5_VX`, then adds buff index 0, then
   waits `delay_time = user_defined[0]` before creating the trigger.
4. **First update after creation.** The previous set is empty and `last = 0`. On the
   first `UpdateTrigger` where `now >= interval`, which is immediate for interval 0 with
   `now >= 0`, every current member enters. This is statically CONFIRMED by the merge
   code, apart from the value of `now`.

## Additional findings (beyond the doc)

- The AddGadgets duplicate-id refusal (claim 2).
- The `AGGREGATE_FACTION_*` values, and that `BOTH` behaves as FRIENDLY (claim 3).
- The floor (not truncation) in cell indices (claim 6).
- The cap aborts the remaining scan for that grid (claim 6).
- Ids collapse across the unit and building grids, and self-exclusion is by id (claim 6).
- Grid insert silently skips objects when the pool is full (claim 6).
- The leave events consumed by `home_speed_refresh` (consequence, correction 2).
- **Owner deletion.** If the owner is in neither map, the new set is empty. By the merge
  code, every previous member then goes to `leave` on the next ungated update. This is
  statically CONFIRMED, conditional on the trigger itself still being in the vector. The
  doc labelled it INFERRED.
- **Export-reading hazard.** The `ExportMovement.java` listings carry no addresses and can
  be non-contiguous: tail-call-merged bodies such as `0xa26330`, and missing jump-table
  cases such as `0xa494e4`. Future reviews should number instructions only after checking
  branch targets.

## Remains UNKNOWN

- Vector order and membership after `RemoveGadgets`, and whether removing a trigger emits
  leaves natively. Python `DelTrigger(is_trigger=True)` synthesises leaves itself.
- Whether unit-grid cell membership is refreshed on every move before `UpdateTrigger`. The
  broadphase reads grid cells, while the final test reads live positions; a stale grid
  could miss candidates.
- The clock behind `[mapper]+0x98` (only matters for interval > 0 or a negative or
  decreasing `now`).
- The grid cell scale `[grid+8]`, the hash-table size, and the cell-pool capacity.
- Sub-tile behaviour, and whether the `0xa5a3c4` clamp ever moves a real building.
- That `trig+0x10`, `unit+0x10` and the building container's owner are the same object
  (INFERRED).
- The AddUnit key binding for unit input +0x30 (faction) and +0x10 (collision radius).
- The `YieldFunction` execution order.
- Whether the 128 cap is reachable in any accepted fixture.
- The authenticity of `mapper_buildings.json` as the real client AddBuilding input. Its
  `shape: 'circle'` string, for example, would fail the binding's int check, so that file
  is a reconstructed representation and not a byte record.

## Overall verdict

**The static chain is sound enough to design a prospective runtime matrix**, with the
corrections above folded into the frozen predictions. No claim is WRONG or NOT
ESTABLISHED.

- Claims 1, 2, 3, 5 and 8: CONFIRMED (5 has one INFERRED identity link).
- Claims 4, 6, 7, 9 and 10, and the 10018 consequence: CONFIRMED WITH CORRECTION.

The matrix should add:

1. Negative-coordinate cases, to exercise floor cell indexing.
2. Units with a non-positive model_radius, and buildings with `|mr| < 0.001`, for both
   fallbacks.
3. A negative faction.
4. `sub_type` 0x100, 0x200 and 0x300.
5. A duplicate trigger id.
6. Unit/building id collisions.
7. Owner removal (a leave for every member).
8. Leave events reaching `_OnIntOutCb`.
9. Moving units, to test grid freshness.

All of this remains **static evidence**. Per CLAUDE.md, any runtime result is only a GX
candidate after device capture and review. Any residual is evidence for an owner-approved
GB/GM proposal, never a self-approved bound. Nothing here implies parity with the original
dedicated server.
