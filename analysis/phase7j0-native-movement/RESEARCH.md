# Phase 7J-0 research: AI movement (WALK/STOP/AOI)

Opus research and scoping only. No production code, test, golden, pin, device, emulator,
database or Git write was made. Client native is a stand-in; nothing here claims parity
with the unavailable original dedicated server.

## 0. Baseline (verified, not assumed)

| Item | Value |
|---|---|
| Branch / HEAD | `main` at `e4279e493b5e1af11f472cf6b32d40fedaa56473` ("EQ-1") |
| Upstream | `origin/main` is the same commit (local tracking ref; no fetch was made) |
| Index | empty |
| Entry dirty paths | none; this task's untracked files are only under `analysis/phase7j0-native-movement/` |
| Latest runner | `analysis/phase-eq1-equipment-core/run_tests.py` |
| Runner state | **refuses at this HEAD**: `preflight.verify()` requires HEAD `85d3942…`; it raises `HEAD/index changed` (read-only check, `entry.json`) |

HANDOFF.md and ROADMAP.md still say EQ-1 is "uncommitted". That is stale. Git shows the
owner committed EQ-1 as `e4279e4`. This task does not edit those files (§5 of the prompt
forbids it here); see `unresolved.md` U-DOC.

Consequence: no runner can currently produce a full-suite record at HEAD without a new
phase runner. 7J-0 must add its own runner that re-verifies the EQ-1 pins, goldens and
history without the EQ-1 HEAD lock. EQ-1's own files must stay unchanged (U-RUN).

## 1. Who computes position, who renders it

There are two separate movement paths in the recovered source. They must not be
conflated.

| Path | Authority | Wire | Used for |
|---|---|---|---|
| Human rocker | Server steps the human hero (`MoveOneStep`); the client predicts | `NotifyPosToAllList` (opcode 12), full-state snapshots | Non-computer actors' control units when not under AI control (`combat_update.CoreGameMovementUpdate_Interpolation`, 61ccb70a:96-188) |
| AI / server-owned | Server native mapper follows a path (`MovePathPoints`, `SetTarget`, `MoveTo`) | `NotifyAIMovement` (opcode 6), per faction, records only on movement-state changes (see §3) | Soldiers, monsters, AI-enabled heroes, summons |

The gateway implements only the first path today (`movement.py`, `replication.py`,
`match_runtime._lanes`). The second path is absent: there is no `NotifyAIMovement`,
no path follower and no movement-info producer in `server/`.

"WALK/STOP" is not a hypothesis. These are the native constants `MOVEMENT_WALK = 1` and
`MOVEMENT_STOP = 2` (CONFIRMED ARM64 constant table), packed by source `move_system` and
consumed by client native `clogic`.

## 2. End-to-end call graph

### 2.1 Server side (recovered Python, CONFIRMED source)

`gcore/combat_update.py` `CoreGameUpdateFrame` (61ccb70a:269-300): on the server, the
first per-frame step is `move_system.UpdateFrame(delta)`. Bullets, timers, commands,
triggers, AI and the spawn queue follow.

`gcore/systems/move_system.py` (32acf5e0):

- `UpdateFrame` → `UpdateAIMovement4Server` (lines 76-92): `mapper.Update(int(delta))`,
  then, for every live unit, `SyncMapperPosForUnit` copies the mapper's
  `GetCurrentPositionInfo` x/z/o into `unit.position`/`unit.orientation` (lines 94-101).
  **The native mapper is the position authority; Python mirrors it each frame.**
- `UpdateMovementInfo4Server` (lines 103-116): factions `Player_Fs` plus `NEUTRAL`;
  `GetMovementInfo` reads `mapper.GetAllMovementInfo(faction)` per faction, then
  `mapper.CleanupMovementInfoPool()`, then `ProcessMovementInfo`.
- `GetMovementInfo` (lines 171-203): dead or unknown units are skipped. `MOVEMENT_TRANS`
  becomes a mapper event callback, not a client record. NEUTRAL records are not sent.
- `ProcessMovementInfo` (lines 205-247) packs one tuple per record:
  - WALK `(guid, 1, int(100*x1), int(100*z1), int(100*x2), int(100*z2), int(100*x3), int(100*z3), speed)`.
    Before packing, `x2`/`x3` are clamped to `restricted_area_*` only for units that have one.
  - STOP `(guid, 2, int(100*x1), int(100*z1))`.
  - TELE `(guid, 3, x1, z1)` and AOI `(guid, 4, x1, z1, speed)`, both ×100 ints.
  - It sets `unit.is_ai_moving` for WALK/STOP, then sends
    `notify_mgr.NotifyFaction('NotifyAIMovement', faction, list)` per faction.
- Commands that create path movement: `MoveToPos(..., ai_move=True)` (`CheckMoveLocation`),
  `MoveToUnit(..., ai_move=True)` (`mapper.SetTarget`), soldier `mapper.MovePathPoints`
  (ai_system 1c5f43ae:322, 414, 785), with waypoint lists of `{'x','z'}` dicts built in
  `InitAllWayPoints` (1c5f43ae:1050-1067; f2 is the reversed f1 list).
- `StopNormalMove` (32acf5e0:271-276) additionally sends `NotifyStopNormalMove` to all.
- The offline-watch path (lines 118-152) shows the WALK speed field is
  `int(unit.speed * 100)`.

Routing: `NotifyFaction` sends to every combat member whose faction equals the argument
(notify_manager 85a212ac:41-60, 71-77). The gateway's two humans are both faction 1, so
only faction-1 records have a live recipient.

### 2.2 Wire

`EOPCODE.NotifyAIMovement = 6` (both/opcode.py, 2268c82d:13). The base `Notify` packs and
unpacks arguments unchanged (gcore/bases/notify.py, 5c357121), and the receiver pops the
trailing opcode (85a212ac:198-226). The frame is therefore a msgpack list:

```
[ [ record, record, ... ], 6 ]      record = list of ints, guid as a plain int (not ExtType 43)
```

This matches the gateway's existing `hero_select.notify_frame(*args)` encoding.
No original server capture of opcode 6 exists. The shape is CONFIRMED from source plus
native; its live acceptance is UNKNOWN until 7J-0 live proof.

### 2.3 Client side (recovered Python, CONFIRMED source)

- `NotifyAIMovement.RunNotify(move_infos)` → `move_visual.HandleAIMovement`
  (ba7dd511:57-62; d2fcdf88:184-219). It requires sync mode and a list or tuple per record:
  - WALK: `clogic.handle_movement_info(guid, 1, speed, x1*0.01, z1*0.01, x2*0.01, z2*0.01, x3*0.01, z3*0.01)`.
  - STOP: skipped for force-moving units, otherwise `handle_movement_info(guid, 2, 0, x1, z1, 0…)`.
  - TELE: same shape. AOI: watch/replay special case, otherwise `handle_movement_info(guid, 4, flag, x, z, …)`
    plus `sfx_visual.LineSfxAOI(guid, flag == 1)`.
- Per frame, `UpdateAIMovement4Client` (d2fcdf88:111-140) calls
  `clogic.update_all_movement(dt, dt_logic, IS_SYNC)`. For each unit returned it updates
  the moving animation state via `moveUpdateIsMoving`/`HandleIsAIMoving`.
- Every client unit is registered in clogic: `ClogicUnitMgr.AddUnit` calls
  `clogic.unit_mgr.add_unit` (visual_unit_mgr 22ca25fa:16-20). Any created unit, such as
  the live-proven 4039 fixture, is therefore a valid target. Records for unknown GUIDs are
  silently ignored by native (§3.2).
- `UpdateFrame_HeroMove` (d2fcdf88:60-82) skips computer actors and AI-enabled control
  units. Non-actor soldiers are moved only by clogic.

## 3. Native ARM64 evidence

All addresses below come from the exact image `63a1f6e4…4e9f` (mapped
`cc69ceb7…f07c`). Ghidra `arm64-final:/arm64-mapped.bin` was run headless
`-readOnly -noanalysis` with the hash-gated `ExportMovement.java`, and every log shows
the read-only discard marker. The ARMv7 MCP session was not used. Raw exports are in
`private/`; `native_movement.json` (from `native_bindings.py`) is the tracked summary.

### 3.1 Bindings and constants (CONFIRMED native ARM64)

| Surface | Binding | Notes |
|---|---|---|
| `mapper.MovePathPoints` | 0xa16ce0 → vtable+0x1b0 0xa28020 | args `iO`; each list item must be a dict with only keys `x`, `z` (int or float, stored float32); any other key errors |
| `mapper.GetAllMovementInfo` | 0xa1bf68 → +0x440 0xa30f58 | args `i` (faction); returns dicts `{id:i,type:i,x1,z1,x2,z2,x3,z3:f,speed:i,guid:i}` from a 52-byte record |
| `mapper.CleanupMovementInfoPool` | 0xa1bec8 → +0x430 0xa30f48 | zeroes the pool count |
| `mapper.GenerateMovementInfo` | 0xa1c1e0 → +0x448 0xa31158 | same record shape (not used by recovered Python) |
| `mapper.StopMove` | 0xa193e0 → +0x2b8 0xa2aee4 | sets command 0x65 and status 100, logs "StopMove At" |
| `mapper.Update` | 0xa19da8 → +0x300 0xa2df88 | same as 7C-9 |
| `clogic.handle_movement_info` | 0x7717e0 → 0x781024 | args `iiiffffff` = guid, type, speed, x1, z1, x2, z2, x3, z3; **enqueues** a 52-byte record; error "mapper is NULL!" if no client mapper |
| `clogic.update_all_movement` | 0x7719e0 | args `iib`; sync mode uses 0x780ae0, which consumes the queue in 0x77f258 |
| Constants | table 0x276bbb8 | `MOVEMENT_NONE 0, WALK 1, STOP 2, TELE 3, AOI 4, TRANS 5`; `EVENT_LEAVE 0, ENTER 1, BEGIN 2, UPDATE 3, BREAK 4, BLOCK 5` |

### 3.2 Client native semantics (CONFIRMED native ARM64, static)

The queue consumer 0x77f258 looks up the GUID in the clogic unit map. A missing GUID is
skipped silently.

- **WALK (case 1):**
  - Sets node state 1, target T1 = (x2,z2) and T2 = (x3,z3), each with mapper height.
  - If the local mapper reports the unit moving, it stops it.
  - Unless the model is in a guarded animation state, it **snaps** the node to (x1,z1) and
    sets the local mapper position.
  - Speed is `speed * 0.01` (float 0x1da4f6c). Catch-up: if the node is at least 20 units
    from (x1,z1) and at least 1 unit from T1, speed is scaled by
    |T1 − current| / |T1 − (x1,z1)|, clamped to [1, 2].
  - Facing is set to atan2 of the segment.
- **Per frame (0x780ae0, state 1):** step = node speed × dt_ms × 0.001 toward T1. On
  arrival it snaps to T1. If T2 differs from T1, T1 becomes T2. **After T2 the node holds
  position in state 1.** The client does not extrapolate past (x3,z3), so the server must
  emit a new WALK before the unit passes x3.
- **STOP (case 2):** target = (x1,z1), state 2. It snaps if more than 1 unit away (or no
  animated model); otherwise it corrects at 5 units/s (`dt*5*0.001`).
- **TELE (case 3):** set position, state 2.
- **AOI (case 4):** visibility toggle (`speed == 1` enters); on enter it snaps to (x1,z1);
  state 2.
- A state change pushes the unit into the Python `move_list`, which drives the
  running/idle animation.

### 3.3 Server native producer (CONFIRMED static structure; cadence INFERRED)

- `MovePathPoints` impl 0xa28020:
  - Hashes the point list. If the hash equals the unit's stored path hash and the
    unit's command is already 0x66, it returns True with no change: **re-issuing the
    same path is a no-op.**
  - Otherwise it trims the list to the nearest point, with a forward-projection test
    on the first segment, and installs the remainder through 0xa6a7c0. That sets a path
    trace and steps command state via 0xa68eec/0xa66a70.
  - It returns False for an unknown GUID or an empty list.
- `AppendMovementInfoPool` 0xa50638 (log string at 0x1dc9cab):
  - Skips units flagged at +0x59.
  - Record type is **WALK when unit status ∈ {2,3,4}** and **STOP when status ≤ 1**.
    A higher status logs and appends nothing.
  - WALK x2/z2 come from the next trace node, or the path head. The speed field is
    `int(speed * 100.0 * rate)` (float 0x1db8168 = 100.0).
- 23 direct `BL` call sites to 0xa50638 sit inside the unit movement/command module
  (0xa66xxx–0xa6dxxx), plus one all-unit loop at 0xa50aa8 gated by two predicates.
  **INFERRED:** records are appended on movement-state transitions (path start,
  waypoint/corner advance, stop, block), not every frame. That matches the client
  holding at x3.
- `GetAllMovementInfo(faction)` iterates the pool through 0xa50b1c. Whether, and how,
  sight or AOI filters enemy-faction records is **UNKNOWN**. The source server enables
  `EnableSightMap(True, True)` and `MESSAGE_REMOTE` (combat_env 49a0d5ef:414-415).
  Recovered Python never calls `EnableMapAOI` or `SetSendClientMessage`.

Static analysis did not settle the exact emission sequence, x1 timing, trace-node
selection, final STOP emission, enemy-faction filtering or AOI on this no-fog map. A
bounded client-native `RUN_ENV_SERVER` differential settles these. The established
overlay procedure (7C-9 `prepare_native_probe.py`, 7D-1, 7D-2 `device_probe.py`) supports
it. It was **not run** in this research task (see SCOPING Stage A).

## 4. What the gateway already has

| Need | Existing | Gap |
|---|---|---|
| Unit identity | `RuntimeGuids` (match-owned, from 66) | none |
| Spawn/visibility of one soldier | `CombatDamage.create_target` → `NotifyCreateUnit` 245 (4039, `visible_dict [True, True]`, `ignore_mapper False`), live-proven since 7F-1 | only one target per match; enemy faction is fixed |
| Clock/lock/journal | `MatchRuntime` (15 Hz, `CombatDamage.lock` RLock, `ALL/FACTION/RECIPIENT` journal, per-session cursors, sends outside lock) | no AI-movement phase |
| Positions used by combat | `SoldierState.x/z/yaw`, `CombatDamage.mapper_units[guid]` (`moving=False`), read by attack, tower, reward and assist code | static after creation |
| Collision | native-exact `collision.MapGrid/StaticMapper` (rocker `MoveOneStep` port, `line_clear`, `grid_line_clear`) | no path-follow mode, arrival or trim semantics |
| Death/teardown | `mapper_units.pop` on death (combat_damage 614/819/987) and clear at close (1210); runtime freezes after OVER | nothing to stop |
| AI movement wire | none | opcode 6 producer and cadence |

## 5. Evidence matrix

| Claim | Tier | Evidence |
|---|---|---|
| AI units move by native mapper path follow; Python mirrors the position each frame | CONFIRMED (source) | 32acf5e0:76-101 |
| `move_system.UpdateFrame` is first in the server frame | CONFIRMED (source) | 61ccb70a:286-288 |
| Packing of WALK/STOP/TELE/AOI tuples, ×100 ints, per-faction `NotifyFaction` | CONFIRMED (source) | 32acf5e0:205-247 |
| Opcode 6; pass-through args; list-of-records frame | CONFIRMED (source) | 2268c82d:13; 5c357121; 85a212ac:198-226 |
| Client WALK/STOP/TELE/AOI dispatch to `clogic` | CONFIRMED (source) | d2fcdf88:184-219 |
| Every client unit is a clogic node | CONFIRMED (source) | 22ca25fa:16-20 |
| Constant values WALK=1, STOP=2, TELE=3, AOI=4, TRANS=5 | CONFIRMED (native ARM64) | table 0x276bbb8 |
| Client snap/walk-to-x2-then-x3/hold; speed×0.01; catch-up [1,2]; STOP snap >1 | CONFIRMED (native ARM64) | 0x77f258, 0x780ae0 |
| `MovePathPoints` input contract, same-path no-op, nearest-point trim | CONFIRMED (native ARM64) | 0xa16ce0, 0xa28020 |
| Pool record type from unit status; WALK speed = int(speed×100) | CONFIRMED (native ARM64) | 0xa50638; source offline path agrees |
| Records emitted only on state transitions (start/corner/stop) | INFERRED | 23 call sites; client holds at x3 |
| Exact x1/x2/x3 values at each emission; STOP at natural path end | UNKNOWN | needs Stage A |
| Enemy-faction delivery and AOI records on a no-fog map | UNKNOWN | needs Stage A |
| Native path-follow per-substep positions on clear straight segments | UNKNOWN | expected near rocker step (speed/30 per 33 ms, 7C-9); needs Stage A |
| Crowding, steering around units, radius 3 versus 4 | UNKNOWN | out of 7J-0 scope |
| Original client accepts a server opcode 6 frame and renders motion | UNKNOWN | needs Stage C live proof |
| Dedicated-server parity | UNKNOWN | unavailable; never claimed |
| Gateway match clock/lock/journal/teardown reusable for a mover | INTEGRATION | match_runtime.py, combat_damage.py |

## 6. Alternatives considered

| Option | Verdict |
|---|---|
| A. Source-shaped Python path follower inside the match runtime, emitting opcode 6 records; native-oracle gated | **Recommended.** It reuses the clock, lock, journal and teardown. The native oracle makes the cadence and positions checkable rather than self-confirming. |
| B. Move the unit with `NotifyPosToAllList` (human snapshot path) | **Rejected.** The source never uses it for AI units, and it would be packet spoofing of the human path. |
| C. Teleport steps (`NotifyTeleport`/`NotifySetModelPosition`/TELE records) | **Rejected.** That is not walking, and it fails the anti-teleport requirement. |
| D. Run native mapper code server-side (emulated ARM64, or Ghidra output as code) | **Rejected** without owner approval: it is a new execution architecture. |
| E. Client-authoritative position (let clogic decide) | **Rejected.** The server must stay authoritative. |
| F. Full port of native A*/steering/crowding first | **Deferred.** Too broad for a spike; 7J-1/7J-2 may need parts of it. |

## 7. Feasibility verdict

**Feasible, staged.** The client side is fully specified from source plus ARM64. A
single server-owned unit can be rendered walking and stopping by emitting source-shaped
opcode 6 WALK/STOP records from authoritative server positions. No missing *client*
function blocks this. What is missing is entirely server-side:

1. a path-follow position model;
2. the movement-info producer (cadence and contents);
3. a match-runtime phase to emit it.

Items 1–2 must be fixed against a client-native `RUN_ENV_SERVER` oracle before they
count as contract evidence. Live client acceptance needs one original-client run.
Neither the oracle nor the live proof was run in this research task.

The mover for the spike is a **deterministic server-owned test fixture** (the existing
4039 soldier commanded along a staged path). It is not minion or bot AI.
