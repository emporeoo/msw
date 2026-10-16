# Phase 7C-8 independent review (Opus)

Date 2026-10-16. Inputs: this directory's package (REVIEW_PACKAGE, REPORT, unresolved,
architecture, frame_lifecycle, authority_model, movement_model, contracts, bytecode audit,
checkpoints), `server/combat_gateway/{gameplay_start,frame_loop,sync,movement,gateway}.py`,
the four new test files, the recovered sources under `recovered-client/original/py/`, the
active extracts under `private/active-source/`, and normalized bytecode in
`private/bytecode-details.json`. Recovered code was read/disassembled only, never executed.

## 1. Verdict

**SOUND WITH REQUIRED FIXES.**

The authority model, wire contracts and minimum movement slice match source. One concrete
bug was found and fixed here: timer-driven frame emission could take down the whole
hall+combat process (C1). Two more problems don't block the bounded 180 s proof but must be
fixed before longer or richer sessions (N1 capture growth, N2 legitimate 489 variants tear
down the session).

## 2. Can bounded Phase 7C-8 be closed?

**YES**, if the C1 fix from this review is kept and SendGameLoaded is recorded as an
explicit compatibility gap rather than an open blocker.

The reason it can close: in the whole recovered Python tree, `SendGameLoaded` is an
outbound host callback whose return value is ignored. The flag set right after it,
`is_game_start_go`, has **no Python reader**. Only writers exist:
`49a0d5ef` CombatEnv init (line 64) and reset (225), `916b9d2b` StartServerGame (119), and
ServerGameOver (415). Nothing the client receives or the simulation computes in this slice
can depend on it (§5). The "strict milestone incomplete" framing is more conservative than
the evidence needs. The callback cannot be recovered from client artifacts, so keeping the
phase open for it would gate progress on evidence nobody has.

## 3. Critical findings

### C1 — Scheduled-send failure escaped `poll()` and ended the hall gateway (FIXED)

- **Before:** `CombatGateway.poll()` called `update_gameplay()` with no error handling.
  `update_gameplay()` sends frames through `send()`, which calls `sendall` with a 2 s
  timeout. It also runs `GameplayStart.check_owner`, which raises `ValueError` when the
  allocation no longer matches.
- **Asymmetry:** the same failures inside `handle()` are caught (`gateway.py` `except
  (ValueError, OSError, ...)`) and close only the combat session. From `poll()` they
  propagated into `server/dev_gateway/server.py` `run()`. There the outer
  `except (ValueError, OSError, zlib.error)` ended the **entire** run with
  `protocol_or_transport_error`, tearing down the hall listener too.
- **Why 7C-8 made it worse:** before this phase, `poll()` sent only one-shot startup frames.
  Now it sends at 15 Hz for the whole match. A client that vanishes between selects
  (RST, app killed) or a stalled receive window (send timeout → `OSError`) now very likely
  hits this path.
- **Fix:** `gateway.py` `poll()` now wraps `update_gameplay()` with the same policy as
  `handle()`: log a `combat_protocol_or_transport_error` event, disconnect the combat session
  only, and return.
- **Regression test:** `test_movement.py::test_scheduled_frame_failure_closes_only_combat_session`
  has two subtests: send `ConnectionResetError`, and a released allocation (ownership
  `ValueError`). Both raised out of `poll()` before the fix and pass after it.
- **Live impact on move-04:** none. That run had no send failure. The fix changes only the
  error path.

No other critical finding.

## 4. Non-blocking findings (ordered by risk)

### N1 — Capture rewrite cost still grows linearly

Required before sessions much longer than 3 minutes.

- **Cause:** `event()` keeps every record in `self.records`, including each
  `combat_response` with its plain and wire hex, and rewrites the whole
  `combat_capture.json` once a second.
- **Growth:** in move-04 the file reached **9.08 MB in 180 s**. At about 50 KB/s, a
  30-minute match means rewriting about 90 MB every second on the selector thread. That is
  the same feedback loop that failed move-03, just slower.
- **It is already visible in the accepted run.** Recurring-235 send-interval jitter from
  `private/move-04/events.jsonl`:

  | Window | min | median | max | stdev |
  |---|---|---|---|---|
  | First 60 intervals | 976.6 ms | 999.6 ms | 1016.4 ms | 5.6 ms |
  | Last 60 intervals | 926.3 ms | 999.8 ms | 1068.8 ms | 13.9 ms |

  The 926–1069 ms range quoted in REPORT is largely this late-run drift, not scheduler
  behavior.
- **Smaller, related:** `update_gameplay()` also rewrites `gameplay.json` at 15 Hz with no
  throttle. The file is small, but it is a synchronous write in the frame path.
- **Fix next pass:** make the full snapshot periodic and bounded, or move it off the loop.
  Rely on the append-only JSONL.

### N2 — Legitimate client 489 variants disconnect the combat session

`Movement.receive` raises `ValueError`, and the gateway treats that as a protocol error and
disconnects, for each of these source-legitimate sends:

- **`atype` 3/4/5 and others** (BTN_SPELL, SPELL_ROCKER_DIR, SPELL_ROCKER_SET_ORIENTATION).
  `InputVisual.UpdateFrame_InputVisual`/`SetInputAction` (`f4e6c5de`) send these as the same
  `NotifySetInputAction`/489. Pressing any skill or attack button, or using a spell rocker,
  ends the match.
- **Nonzero turn delta.** This is rare: `turn_speed` defaults to 250 against a border of 10
  (`835127e4:123`). Only spell-time overrides (`007aa4e4`/`b6cedc5d:84`) produce it. The
  server equivalent is a single `Rotate2Dest` (`85d433af` RunNotify lines 273–277).
- **`RE_SEND_DATA` duplicates with a null unit.** Currently `False` (`9a11f3f6:239`). The
  original server returns silently on `unit is None`.

REPORT says these are "rejected". It doesn't say that rejection means session teardown.
Fail-closed *application* is correct. The fix is to capture the input unapplied without
disconnecting, keeping the strict checks on the movement fields themselves. This must land
before any 7C-9 live run where a tester might touch a button.

### N3 — Idle opcode 12 is over-sent compared with the original

Normalized bytecode for `CoreGameMovementUpdate_Interpolation` (`61ccb70a`) settles a
decompiler ambiguity:

- Offset 734 `POP_JUMP_IF_FALSE → 1176` is the first-send `else` branch.
- Offset 977 `POP_JUMP_IF_FALSE need_send → 1327` continues the loop with **no** append.

So the original sends a full 12 only on the first update or when `need_send`. With
`old_o is None and move_o is None` (stopped, unchanged) it sends nothing. The replacement
sends 15 messages per second forever: 2700 in move-04, of which 7 changed position.

This is harmless for one client: the receiver just re-appends a `rocker_up` snapshot, and
move-04 held stable for over 100 s. It is still a parity deviation, multiplied by the human
count, and it hides the original "silence while idle" behaviour that client extrapolation
was tuned for. Recommend copying the original `need_send` gate when 12 is next touched.

### N4 — No catch-up cap in `FrameLoop.advance`

A 10 s stall emits 150 frames, 150 snapshots and 10×235 in one burst. The behaviour is
disclosed. Fine for a dev listener. A cap with a dropped-time policy is needed before load or
multi-client tests.

### N5 — Intro buffs are more than presentation

`NotifyStartCombatVX.PreNotify` (`b5abcd99`) adds 100045 to every hero: type 100044,
`forbid_icon (1,2,3,4,0,5,6)`, 7000 ms. On delete it calls `Action_ReleaseLayerTile(...
FLYING_LAYER ..., key='in_quanshui')`. 100044's delete calls
`Action_SetParentTile(QUANSHUI_LAYER)` (proto `8b1f8dec:203–208`).

Deferring them means:

- skill icons are not forbidden for the first 7 s;
- mapper fountain-layer tiles are never set or released.

That has no effect on free-space movement. It is a **prerequisite for the 7C-9 native
mapper/collision work**: the spawn-area layer state would be wrong without it. Whether
100045 restricts movement is not established from data. Treat that as UNKNOWN.

### N6 — Clock mixing in the lost-release check is safe, but only by construction

`Movement.update` compares frame time (`loop.start_ms + total_tick`) with `last_input_ms`
(raw `time.monotonic` at receipt). Both use the monotonic base. Because frames are drained
before input is applied, frame time is never earlier than an input already applied. A
future change that stops draining first would make the comparison wrong. Add a comment or
assertion when that code is next touched.

### N7 — Evidence inventory is now stale

`changed_files.json` hashes for `server/combat_gateway/gateway.py` and
`server/combat_gateway/tests/test_movement.py` no longer match. The suite is now 277 tests:
25 new, 252 historical, historical files unchanged. Re-run `publish.py`/`run_tests.py` with
PostgreSQL up to refresh `tests.json`.

## 5. SendGameLoaded assessment

### Facts

- Callsite: `916b9d2b` `CombatSystem.StartServerGame` line 118, inside
  `if switches.IS_SERVER:`.
- Order: after `NotifyStartGameGo` and `NotifyStartCombatVX`, before
  `is_game_start_go=True` and `StartActivityServerGame()`.
- The return value is discarded.
- Other host-injected `core_env` egress hooks: `SendNotifyToPlayer`, `SendRPCToPlayer`,
  `SendNotifyWatchEvent`, `CombatGameOver(guid, map_name, info)`, `CombatGameShutdown`.
  SendGameLoaded's name, argument shape and position match this group of core-to-host
  notifications, not an ingress that changes core state.
- `is_game_start_go` has no Python reader anywhere in the recovered tree (§2).

### Effect on the questions asked

| Question | Answer |
|---|---|
| Required for observable gameplay correctness in this slice? | **No.** Movement, 235, 12 and 801/802 depend only on core state plus the replacement's own scheduler, and none of that reads SendGameLoaded's effects. |
| Could it initialize hidden state needed later? | **Possibly, host-side only.** Plausible targets: match/lobby "in progress" status, reconnect eligibility, result attribution, telemetry, or the host starting its scheduler. A host scheduler start is moot here because the replacement owns the scheduler. Could it re-enter core state through a later host→core call? That cannot be excluded, but no such ingress is visible. |
| Affects movement, combat, timers, activity, results, replication? | Movement, timers and replication: no Python path. Results, reconnect, hall match-state: plausible, UNKNOWN. |
| Safe as a documented compatibility gap? | **Yes.** |
| Must it be resolved before 7C-9? | **No** for collision/movement-replication work. **Yes, as a re-gate** before match results/game-over reporting, reconnect, or hall-side match lifecycle. Those are the host concerns it most plausibly touches. |

**Key question.** The missing callback does **not** invalidate the movement and
synchronization proof. Bounded 7C-8 can close with it explicitly unresolved.

## 6. Authority-model assessment

| Claim | Classification | Basis |
|---|---|---|
| 489 is steering intent: radians×10000 plus turn delta×10000; no position, speed, tick or sequence | **CONFIRMED** | `SetInputAction` lines 32–38, 70; captured frames |
| Server owns position integration | **CONFIRMED** (source) | `NotifySetInputAction.RunNotify` IS_SERVER branch → `moveSetRockerO`, `AppendMoveCommand`; `MapperMoveOneStep4Server` → `mapper.MoveOneStep` |
| Free-space equation equals the server step | **PLAUSIBLE BUT UNDERPROVEN** | Native `MoveOneStep` is unavailable. Equality holds only in open space; speed 36 matched the live native property. |
| Opcode 12 is authoritative replication | **CONFIRMED** | Client `ResetUnitPos` force-syncs when squared distance > `MAX_DIST_TOLERATE_SQUARE` and speed-corrects inside the band; the client never sends position. |
| Client interpolates/extrapolates | **CONFIRMED** | Snapshot buffer `[wall_time,pos,frame,move_id]`; offset averaging `time_tick - wall_time` |
| No hidden lockstep | **CONFIRMED** for this path | Inputs are not rebroadcast. `TargetMove` (lockstep-style ROCKER records) exists in `combat_update` but is not on the online human path. |
| Fifth field of 12 is "client_time" | **INCORRECT naming, harmless** | Sender puts `action.client_time` there, but the receiver binds it as `move_id`. `NotifyPosToAllList.RunNotify` passes `cl_time=0` and `move_id=entry[4]`, so the client's offset always uses its own `gtime.Tick()`. Value 0 is correct either way. `authority_model.md` already hints at this. |

## 7. Scheduler/frame-loop assessment

- 15 Hz has source basis only in the `CombatGame.server_frame_type` default (`03257f9c`).
  The real host cadence is UNKNOWN. That is a fair, disclosed choice.
- The delta pattern is actually 66, 67, 67 repeating (`k*1000//15`), so every 15 frames sum
  to exactly 1000 ms. That removes 235 accumulator drift. `test_default_15hz_ms_cadence_without_drift`
  checks this.
- Ordering inside a frame is movement → 12 → 235. In the original, human movement is a
  separate entry and 235 sits inside `CoreGameUpdateFrame`'s 1000 ms block. Their relative
  phase is unknown and nothing observable depends on it.
- Draining elapsed frames before applying a newly received intent is correct and tested
  (`test_elapsed_frames_are_drained_before_new_input`). Input takes effect at the next frame
  boundary, at most about 67 ms later. The original behaves the same way: rocker state is
  read at the next movement update.
- Teardown: `Session.close` → `GameplayStart.close` clears loop, sync and movement.
  `Sessions.current=None` stops further `poll()` updates. After C1, every disconnect path is
  covered. Nothing leaks across sessions because all state is per session and in memory.
- Remaining risks: N1 (capture cost on the same thread), N4 (no catch-up cap).

## 8. 235 assessment

All five points are **CONFIRMED** against `CoreGameUpdateFrame` (`61ccb70a`) and
`NotifyTickTimeSync.RunNotify` (`b5abcd99`):

- **Packet shape.** `(core_total_tick_time, SyncGoldPer5Sec(), False, multi_tick_times)`
  matches `Sync.update`.
- **Accumulator.** `tick_delta_1000` resets to 0 rather than carrying the remainder. Same
  as the replacement.
- **Receiver.** It sets `sync_server_tick_time` only on non-force messages. It updates gold
  only for found units and sends no reply.
- **sync_list.** `SyncGoldPer5Sec` (`6832c884:2449`) gives the 5-tuple
  `gold, total_gold, cur_shangjin_gold, cur_enemy_shangjin_gold`, each ×100. That is
  gold/bounty, **not** movement.
- **Movement is not coupled to 235.** The 12 and 235 paths share no state in either
  implementation.

Gold is frozen at the template value, which is disclosed.

## 9. 489/input assessment

- **Payload and scaling are CONFIRMED.** `atan2` gives [-π, π]. `round(·,4)` then `int(·*10000)`
  bounds the angle at ±31416, which matches the replacement's limit. RELEASE carries `None`
  (the `(0,0)` path also maps to `None`).
- **The client re-sends ROCKER_DOWN every visual frame while held.** `UpdateFrame_InputVisual`
  sends whenever `move_dir` is set. It is not change-only, which explains 14 packets in
  650 ms. A steady hold therefore never trips the 2000 ms lost-release timeout
  (`KEEPK_ROCKER_ROTATE_TIME = 2000`, `d52f40e4:5814`). That limit and the
  `last_send_move_time` semantics are CONFIRMED.
- **Ownership is validated** by EXT43 main-unit identity plus `check_owner` on the
  allocation. Tested.
- **Python bool/int equality cannot sneak values in.**
  - `values[1]`: checked with `type(...) is int` before `in (1,2)`.
  - `values[3]` and `values[5]`: the list comparison would accept 0/1, but the extra
    `type(...) is bool` checks close that.
  - `values[4]` and `values[6]` must equal `None`, which only `None` does.
  - `data` elements: checked with `type(...) is int`.
  - Tests cover `True`, NaN and out-of-range values.
- **No sequence or tick exists anywhere on the input path.** Replay on a valid session is
  indistinguishable from holding the stick, and it is idempotent for distance. Correct.
- **Gap:** N2.

## 10. Opcode 12 replication assessment

- **Payload, ×10 truncation toward zero, and heading ×100 are CONFIRMED identical** to the
  sender: `int(unit.position.x*10)`, `int(move_o*100)`, `None` when stopped.
- **FULL=1 bypasses delta addition: CONFIRMED** in `NotifyPosToAll.RunNotify` bytecode.
  Offset 71 `POP_JUMP_IF_FALSE → 213` skips the `+= old_*` block at 162–210.
- **Timestamp.**
  - Original: the real `gtime.Tick()` at each movement update.
  - Replacement: a monotonic-anchored synthetic `wall_start + total_tick`.
  - In steady state they differ only by poll latency (≤ about 10 ms), which is absorbed by
    the client's averaged `inter_offset`.
  - Under catch-up the replacement gives evenly spaced stamps. That is arguably better than
    real-time stamps on a burst.
  - It is also immune to wall-clock steps, because the epoch is read once.
  - Monotonic by construction (tested).
- **Quantization:** a residual of 0.117 sits within one 0.1×0.1 cell's diagonal (0.141).
  Consistent.
- **Deviation:** N3 (idle over-send).
- **TCP vs `use_udp=True`.** This is a **parity difference, not a 7C-9 blocker** for
  one-human collision work. It becomes a real issue in multi-human or lossy conditions:
  - TCP head-of-line blocking turns loss into bursts; the client's force-sync absorbs that
    but it will look rubber-banded.
  - The client's UDP/KCP setup may matter for reconnect.

  Gate it before the first multi-human or loss test, not before 7C-9.

## 11. Timing/race risks

| Risk | Status |
|---|---|
| Queued output / send failure after disconnect | **Was a bug (C1), fixed.** `handle()` path was already safe. |
| Movement after release | Safe. Release sets `direction=None` and the next frame does not move. Tested. |
| Input arriving between frames | Safe. Applied at the next boundary, after draining. Tested. |
| Stale or wrong session, wrong unit | Rejected (`check_owner`, EXT43). Tested. |
| Duplicate 228/388 | Guarded by one-shot flags and a state machine. Tested. |
| Hall/combat interference | C1 was the one path that crossed the boundary. Combat state never mutates hall state. |
| Wall-clock vs game-clock misuse | None found. Each clock has one purpose. See N6 for the fragile coupling. |
| Integer/sign/scaling | Matches the sender exactly, including negative truncation. |
| Long-run degradation | N1 (measured). |
| Catch-up burst | N4. |

## 12. Source-fidelity deviations

| Area | Original | Replacement | Risk | Blocks 7C-9? |
|---|---|---|---|---|
| Scheduler | Host-driven world and separate movement callbacks; cadence unknown; default type 15 | Combined 15 Hz, 66/67/67 ms | Low; phase is unobservable | No |
| 12 send policy | Only on change or first send | Every frame | Bandwidth; idle semantics (N3) | No |
| 12 transport | `use_udp=True` (UDP/KCP) | Ordered TCP | Head-of-line blocking under loss; reconnect | No; gate before multi-human |
| Collision/pathfinding | Native `mapper.MoveOneStep` | Free-space integration | Walk-through-walls | It *is* 7C-9 |
| Visibility/AOI | Native faction sight | All-visible masks (804 reports) | Competitive integrity | No; gate before competitive claims |
| SendGameLoaded | Host egress, unknown effects | In-memory marker | Host-side lifecycle | No; re-gate before results/reconnect |
| Intro buffs/economy | 100043/44/45, salary | Deferred; gold frozen | Spawn mapper layer (N5); skill gating | 100044/100045 layer effects belong *in* 7C-9 collision |
| 489 non-rocker | Dispatched to cmd/spell systems | Session teardown | N2 | Fix before 7C-9 live runs |

## 13. Tests reviewed / tests added

**Reviewed:** `test_gameplay_start.py`, `test_frame_loop.py`, `test_sync.py`,
`test_movement.py`, plus the gateway integration path through
`test_elapsed_frames_are_drained_before_new_input`.

**Added:** `test_movement.py::MovementTests::test_scheduled_frame_failure_closes_only_combat_session`,
with `send` and `owner` subtests. It fails on the pre-fix `gateway.py` and passes after.

**Run with `.venv`:**

| Suite | Result |
|---|---|
| `server/combat_gateway/tests` | 157/157 OK |
| `server/dev_gateway/tests` | 101/101 OK |
| `server/persistence/tests` | **Not completed.** It needs the project PostgreSQL, which phase cleanup had stopped. |

Historical test sources were not modified.

**Side effect, my mistake:** an early `run_tests.py` invocation with the system Python
(no msgpack) overwrote the ignored `private/tests.txt` before the runner's assert stopped
it. `tests.json` and `historical_test_hashes.json` were not modified. Re-running
`run_tests.py` with `.venv` and PostgreSQL up regenerates all three.

## 14. Files changed by this review

- `server/combat_gateway/gateway.py`: `poll()` error isolation for `update_gameplay()`
  (C1), 7 lines.
- `server/combat_gateway/tests/test_movement.py`: one regression test.
- `analysis/phase7c8-sync/OPUS_REVIEW.md`: this file.
- `analysis/phase7c8-sync/private/tests.txt`: overwritten accidentally (ignored; see §13).

## 15. Recommended next action

**Close bounded 7C-8 and proceed toward 7C-9**, after a short closure pass:

1. Keep the C1 fix. Re-run `run_tests.py` with PostgreSQL up, then refresh
   `changed_files.json`, `tests.json` and the README/HANDOFF counts (277).
2. Re-label SendGameLoaded from "strict blocker" to "explicit compatibility gap; re-gate
   before results/game-over, reconnect or hall match-lifecycle work", citing §5.
3. Before any 7C-9 live run:
   - (N2) capture non-rocker or null-unit 489 unapplied instead of disconnecting;
   - (N1) bound the capture snapshot cost.

   Both are small and testable.
4. Put into 7C-9 scope, not 7C-8:
   - the 12 `need_send` gate (N3);
   - a catch-up cap (N4);
   - 100044/100045 mapper-layer effects together with native mapper/collision (N5).
