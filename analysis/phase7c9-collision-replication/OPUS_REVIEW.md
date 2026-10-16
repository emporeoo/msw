# Phase 7C-9 — independent targeted review

Reviewer: Claude Opus 5.5, 2026-10-16. Scope: challenge the highest-risk 7C-9 conclusions against the workspace (code, private native oracle, recovered source, private live event logs). Phase 7C-9 was not redone and no production code was changed.

## 1. Verdict

**SOUND** for the bounded claims as written. One concrete latent defect was found (F1). It is outside every live-proven envelope, but it must be fixed before the next feature that can move a human before 7 s or that adds another layer source. The native-oracle evidence is real and reproducible, but it covers less than "47 cases / 2670 positions" suggests (F3).

## 2. Can bounded Phase 7C-9 be closed?

**YES.** Every claim in REPORT.md's "Accepted live results" and "Verified behavior" sections either reproduces here or is supported by artifacts I re-read. I found no defect that invalidates collision-02, fountain-03, fidelity-04 or paired-08. F1 is a real bug in 7C-9 code, but none of the five accepted runs could have triggered it: the first applied 489 always came 26–79 s after 228, long after the 7000 ms release (see F1). F1, F2 and F4 go into the closure record as carried-forward gates, not as a reason to reopen 7C-9.

## 3. Critical findings (blocking)

None.

## 4. Non-blocking findings

### F1 — Stale peer position in intro `NotifySetParentTile` (latent correctness bug; must fix before intro steering or any new layer source)

- **Code:** `server/combat_gateway/gameplay_start.py:101-105`. On each intro transition (layer 0→3 at 1000 ms, 3→0 at 7000 ms), each session sends `NotifySetParentTile` for **all ten** heroes. For every hero except its own unit it uses the spawn coordinates `hero['x'], hero['z']`. That includes the **peer human's** unit, whose current position this session does not know. `NotifySetParentTile` is not in `PairedMatch.replicated` (`paired_match.py:17-18`), so the peer's correct notification is never forwarded.
- **Original:** `Action_ReleaseLayerTile` / `Action_SetParentTile` (`recovered-client/original/py/240048e3.py:445-473`) call `NotifyAll('NotifySetParentTile', unit, layer, x, z)` with the unit's own current position.
- **Client effect:** `NotifySetParentTile.RunNotify` (`ba7dd511.py:38`) → `MapperSystem.SetParentTile` (`7d81771c.py:468-494`) calls native `mapper.SetParentTile(guid, tile, posx, posz, …)` and then sets `unit.position` from the native result. The recipient client therefore **teleports the peer's avatar back to spawn**.
- **Interaction with idle 12:** if the peer then stands still, the bytecode-correct suppression (stopped + stopped is silent) means no 12 arrives to correct the position. The peer stays visibly wrong on the other client until it moves again.
- **Why it did not show up live:** in the private event logs, the first applied 489 after `NotifyStartGameGo` came at +79.3 s / +79.2 s (paired-08 client0/client1), +26.8 s (fountain-03), +35.1 s (collision-02) and +43.5 s (fidelity-04). The last `NotifySetParentTile` always came about 7 s after 228, so no human had moved yet. The one attempted intro gesture produced no 489 (REPORT.md). Reachability before 7 s is therefore UNKNOWN, not disproven.
- **Fix (next pass):** emit local tile notifications only for the own unit and computer heroes, and forward the own-unit tile to the peer (filtered by unit, so AI tiles are not duplicated). A narrower alternative is to fail closed if a peer human has applied input before 7000 ms. Either fix needs a test and a two-client live recheck of the 20 tile packets.
- **Classification:** INCORRECT for any peer that moves before 7 s. Correct within every proven run.

### F2 — Coordinator lock held across socket sends (documented risk; confirmed mechanism)

`PairedMatch.flush` (`paired_match.py:160-184`) calls `gateway.send_local` while holding `self.lock`. `send_local` (`gateway.py:77-85`) blocks for up to 2 s on `sendall`. Meanwhile the healthy peer thread's `gateway.send` → `shared_match.sent()` waits on the same lock, which stalls that peer's `update_gameplay`. The healthy client then hits the five-step cap and drops frames because of the slow client. A timeout also leaves a partial `sendall` on the slow socket, though that connection is then closed via `ValueError/OSError` → `disconnect`, so it does not spread. This is acceptable on a healthy LAN and was not seen in paired-08 (0 dropped frames on both clients). Fix before any WAN, backpressure or more-than-two-client claim: pop and decode under the lock, then send outside it.

### F3 — Native-oracle coverage is narrower than the headline number

I re-ran `verify_native.py` against the private oracle. It reproduced 47 cases, 2670 positions and max error 0.0. The regenerated `native_oracle_validation.json` is byte-identical (sha256 `0753ce90…a3aaa`, matching `changed_files.json`).

I then instrumented the port on the same 47 inputs (scratch script, not committed):

| Path exercised | Count |
|---|---|
| `steering_path` calls | 1890 |
| …single-point result (exhaustion / best == start → move to cell centre) | 1759 (93%) |
| …multi-waypoint smoothed paths (LOS smoothing, segment thresholds) | **131**, spread over ~25 cases |
| frames with zero displacement (held wall) | 547 |
| `_correct_position(1000)` blocked-start correction | **1** (sample-37) |
| `_correct_position(16)` layer reparent | **2** (fountain-44/46) |

Never sampled by any oracle case:
- **Speed ≠ 36.** Every case uses 36. Iron Man's 34.5 and the fountain's 56.6 were never compared. Lookahead `int(2*cell/distance)` is 6 at speed 36 or 34.5, but **4** at 56.6, so the direct-path test the fountain actually uses is unsampled.
- **Faction 2.** `verify_native.py` only uses `assets.grid(1, …)`. The faction-2 masks (and their door classes 12/13) come from native `IsObstacle2`, but movement over them was never compared.
- **Angle change during a case.** Every case holds one constant angle, so the `>5°` trace-clear branch (`collision.py:290`) and re-planning mid-path are never compared. That is exactly what a live joystick does.
- **Release, then re-press.** Not covered.
- **VANT header byte 62 half-cell flag.** It is `0x00` in both maps, so the `& 1` choice (`collision.py:32`) is untested. The notes say "bit1", which is ambiguous.

Conclusion: the port matches native for the sampled shapes. Generalising to speed changes, faction 2 and turning input is PLAUSIBLE BUT UNDERPROVEN. Live runs did involve turning and fountain speed, and every root progress point was walkable with sub-unit residuals. That is good evidence of *safety* (no walking through walls), weaker evidence of *exactness*.

### F4 — Simultaneous conflicting hero pick is unguarded on replicated input

`HeroSelection` rejects a duplicate pick only against the local roster (`hero_select.py:157-162`). `PairedMatch.flush` writes the peer's `select_hero` / `select_status` into the local roster without validating it (`paired_match.py:168-174`). If both humans lock the same hero inside the replication window, both clients can end up with that hero. This was not exercised (1001 / 1002 were picked live). Add a fail-closed check in `flush` before any general-matchmaking claim.

### F5 — 261 cadence differs from source

The source `YieldUpdateBuffAttrRatio` (`3bf1b4b8.py:385-401`) re-evaluates every 100 ms and is restarted by `ResetBuffDuration` on each 500 ms refresh. Inside the well this produces a source-consistent sawtooth of 56.6 → ~55.6. The replacement checks the 100 ms gate on 66/67 ms frames (`fountain.py:40-42`), so it updates about every 133 ms (~7.5 Hz instead of 10 Hz). That is why paired-08 shows 1304 `NotifyCombineUnitMod` per client. The shape is correct; the cadence is a property of the 15 Hz host. Not a correctness problem for prediction, because every change is notified. Re-check only if exact speed timing ever matters.

### F6 — Synthetic disconnect stop frame is a replacement invention

On disconnect, `paired_match.py:200-206` builds a stopped full 12 stamped with real `monotonic` time (not logical time) and appends it without the 256 cap. Timestamps stay monotonic because logical ≤ real, so this is harmless. However, what the original server does with a disconnected human's unit (keep it, hand it to AI, remove it) is UNKNOWN. This frame is not evidence of original behaviour and must be revisited with reconnect / hosting.

### F7 — Minor

- `MapGrid.index` (`collision.py:43-47`) uses `int()` truncation, so coordinates slightly below `x_min` map to column 0 instead of `None`. This is harmless because of the 2-cell blocked border.
- `_correct_position` raising `ValueError` closes combat (fail-closed). This is correct.

## 5. ARM64 mapper / collision assessment

| Claim | Status |
|---|---|
| Exact build: package 3.23.0/164, libclient sha256 `63a1f6e4…4e9f`, AArch64, ARM32 excluded | CONFIRMED (arm64_mapper_target.json, `test_arm64_provenance_excludes_the_open_arm32_program`, mapper_data.json pin) |
| Mapper function identification (MoveOneStep 0xa170d0→0xa28560, rocker search 0xa57a80, A* 0xa82984, smoothing 0xa513dc, LOS 0xa5a9f8/0xa59efc, reparent 0xa6bb88, nearest-walkable 0xa57ec4) | CONFIRMED to the extent that the port built from these addresses reproduces native positions exactly. I did not re-disassemble them. |
| RUN_ENV_SERVER on the client as an oracle | CONFIRMED as a client-native oracle. Its parity with the unavailable dedicated server is UNKNOWN (correctly stated). |
| Static inputs: real map bytes (Murmur3-checked), 42 static buildings, radius-2 masks per faction/layer | CONFIRMED. Assets fail closed on hash mismatch (`mapper.py:21-31`). Masks must be a superset of raw high flags. |
| float32 substeps 33 ms, speed/30, remainder/33 | CONFIRMED (oracle) |
| 32-node limit, neighbour order, 10/14 costs, no corner cut, stop heuristic ≤ 6, lowest-heuristic fallback | CONFIRMED for the sampled cases. Exhaustion fallback is heavily exercised (1759 calls). |
| Heap tie rules | PLAUSIBLE BUT UNDERPROVEN. A bottom-up sift (`collision.py:146-163`) matches the samples; ties are only distinguished in the 131 multi-waypoint paths. |
| LOS smoothing, 150/120/90° at 8/16/32 units, 400 path cap | PLAUSIBLE BUT UNDERPROVEN (131 paths, speed 36 only) |
| Parent-tile correction ring order, ×8 radius | CONFIRMED but thin (2 samples); blocked-start correction has 1 sample |
| Map-boundary masks | CONFIRMED by construction (2-cell border, `collision.py:36-39`) plus native classifier |
| Can the replacement walk through static geometry? | **No path found.** Direct mode samples every lookahead point; path mode commits only if the endpoint is clear; the maximum step (1.89 at 56.6) is below the 4-unit cell; dropped time is never replayed. All live root progress points were walkable. |
| Can it stick? | It stops (`reset_trace`, no move) when the path end is blocked, matching native for the wall cases. It could stick incorrectly only through the unsampled branches in F3. |
| Python-source vs native assumptions | The mapper is native-traced, not copied from Python. The Python layer calls (`Action_SetParentTile`/`ReleaseLayerTile`) are correctly treated as source. |

## 6. Fountain / layer assessment

- **100044/100045 → layer 0 → 3 at 1 s → 0 at 7 s via a priority key; release deletes the key and does not select layer 2:** CONFIRMED against `240048e3.py:445-473` and the four native layer cases (fountain-43..46).
- **`QUANSHUI_LAYER` = 3:** used correctly.
- **`FLYING_LAYER`:** correctly not used.
- **`in_quanshui`:** tracked as `Fountain.in_well`.
- **Live layer-3 steering:** UNPROVEN (stated correctly). See F1 for the related multi-client defect.
- **Buff 100025 (not 100002), radius 70, centres (±500, ±500), +0.7 with soft cap 52 / half excess, 500 ms refresh, 6000 ms damping:** CONFIRMED against the damping source above. The arithmetic gives 36 → 56.6, matching the stated value.
- **Trigger predicate:** center distance `<` radius, checked every 200 ms of logical time (`fountain.py:24-28`). The native gadget body-overlap edge (UpdateTrigger 0xa3062c / query 0xa49074) is INFERRED. At hero `model_radius` 5.5, a body-overlap predicate could trigger up to ~5.5 units earlier at the boundary. This affects entry/exit timing at the edge only, not the claimed live entry/exit. **No current claim is stronger than this evidence.**
- **Oracle speed:** the fountain oracle cases ran at constant speed 36. Movement at boosted speed is live-proven only (F3).

## 7. Movement fidelity assessment

- **Server authority:** CONFIRMED. `Movement.receive` (`movement.py:96-145`) accepts only an angle or release for the owned unit (or ignores a null-unit resend). Client position, tick and sequence are never read. `gateway.handle` drains due frames (`update_gameplay`) before applying new intent (`gateway.py:110-115`).
- **Clocks:** `receive` stamps input with real monotonic time; `update` compares it with logical `loop.start_ms + total_tick`. Both are the same process monotonic clock, and logical ≤ real, so the 2 s release timeout is consistent.
- **Repeated DOWN resets the trace (`movement.py:133-134`):** CONFIRMED native.
- **Residuals (0 / 0.37 / 0.048 / 0.108 / 0.044):** within the client reconciliation tolerance (`MAX_DIST_SPEED_SQUARE_NEW` 144). They are correctly not claimed as exact prediction parity.

### Idle 12 (`replication.py`)

Verified against the stated bytecode policy:

| Case | Result |
|---|---|
| First snapshot | Always sent |
| Moving | Sent every frame, including when blocked (heading stays non-None) |
| Moving → stopped | Sent once |
| Stopped + stopped | Silent, even if position changed (`test_first_snapshot_then_stopped_silence_including_changed_position`) |
| Heading | `int(direction*100)` or `None` |
| Timestamp | `wall_start + logical tick`, strictly monotonic per unit |

Peer replication is unaffected because each fanned-out 12 is a full state. The only risk is F1: a non-12 position change for a *peer* unit that idle suppression will never correct. Silent own-unit correction on a layer change is benign, because the own client runs the same native correction from the same `SetParentTile` input.

## 8. Scheduler / catch-up assessment

- **`FrameLoop.advance` (`frame_loop.py:20-34`):** checked algebraically. `due = ((elapsed+1)*15-1)//1000` is exactly the largest k with `k*1000//15 ≤ elapsed`. It runs at most 5 deltas. Skipped frames advance `frame_index` and `total_tick` monotonically and are counted.
- **`GameplayStart.update` (`gameplay_start.py:84-89`):** applies skipped time to the startup clocks without movement. `sync.accumulator` is capped at 1000, so at most one overdue 235 is sent. No burst of 235 or 12 is possible: at most 5 snapshots per poll.
- **Long stalls:** the position jump is bounded to 5 frames (about 12 units at speed 36), because older motion is dropped rather than replayed.
- **Intro layer and fountain timers:** use logical time that includes skipped time. A stall across 1 s / 7 s fires both transitions in order (`test_layer_timer_is_one_shot_and_crossed_deadlines_are_ordered`).
- **Late-starting peer:** inherits the shared `gameplay_ms` (`paired_match.py:126-131`), so it catches up with drops if it starts more than 333 ms late. paired-08 recorded 0 drops on both clients.
- **Separation from original cadence:** the 15 Hz development scheduler is clearly labelled as not the original host cadence (`frame_loop.py:1`, movement_fidelity.md). Acceptable.

## 9. Two-client ownership / replication assessment

**CONFIRMED:**
- Distinct entity IDs.
- Distinct `aid` / `role_guid` (`paired_match.py:58-59`, with a test that rejects a cloned player).
- Both real confirmations are required before handoff.
- Both 487s are required before startup.
- A late 227 cannot downgrade a finished peer (`paired_match.py:179-180`).
- Canonical roster built once and deep-copied.
- Own 246 only.
- 489 bound to the own unit; a foreign unit raises an error and closes only that connection.
- Queues are per recipient and capped at 256; overflow fails only that recipient (`test_backlog_closes_only_slow_recipient`).
- Disconnect removes only that gateway and queue (`disconnect_gateway`).
- Scheduled-send errors close only combat (`gateway.py:279-286`).

**Thread model:** each hall/combat pair runs on its own executor thread. Every shared-state mutation happens under the RLock, and each session's own state is mutated only on its own thread (flush runs inside its own `poll`). I found no cross-session mutation, apart from F2's lock coupling.

**Ordering:** the flush gates on the required local stage (selection period 3, `loading` present, `gameplay.loop` present). Because the queue is FIFO with `break`, a frame that can never satisfy its gate would block the queue until overflow. I found no reachable case for this, because each side's progression depends on processing the peer's frames first. The failure mode is fail-closed (bounded queue → disconnect), not silent.

**Gaps:** F4 (simultaneous picks); F1 (peer tile).

## 10. Transport assessment — TCP vs UDP/KCP

- **TCP is acceptable for this bounded proof.** The original routes only `NotifyPosToAllList` over `use_udp` (NotifyManager `85a212ac`). Over a lossless local link, TCP delivers a superset of what UDP would, in order.
- **Head-of-line blocking:** not a correctness risk locally (pong p95 135 ms on both clients). Under loss it would deliver stale 12s late rather than drop them. Because 12 is full state with wall timestamps, that causes latency, not divergence.
- **Hidden reliability assumption:** the code does assume reliable delivery. Idle suppression sends exactly one stop snapshot, and the synthetic disconnect stop is sent once. Under UDP, losing that single stop leaves a peer's avatar extrapolating or at a stale position until the next movement. The original presumably handles this through KCP redundancy or `SetRedundancyCnt` (`3695e340`/`ef2ad4c2`). **This is the main thing to re-gate.**
- **Before a UDP/KCP move:** recover the redundancy and retransmit behaviour for 12, and test lost-stop handling on two real clients. `SetRedundancyCnt` matters for this reason. Also confirm that 261/408/227/1405/1406 remain on the reliable channel.

## 11. Visibility / AOI assessment

No overclaim found. 245 is all-visible (`[True, True]`); 804 is captured without an acknowledgement; both humans are faction 1. Fanout is match-membership, not spatial. This is correct for bounded allied PvE.

Before enemy humans: implement per-faction recipient filtering of 12/261/408 and the sight-reference lifetime (`mapper_system 7d81771c` NotifyUnitSight), with two-client enter/leave tests. Today an enemy would receive every position (an information leak).

## 12. Dynamic-collision next-step assessment

The static masks bake 42 building footprints into OR-ed `cells` at load (`mapper.py:31`). Nothing ever clears them. If a building or tower is destroyed:
- The server keeps blocking the freed area (an invisible wall).
- The client's native mapper (dynamic) would predict movement into it, causing repeated reconciliation and snap-back.
- Faction-door classes 12/13 are baked per faction and have the same limitation.

The masks silently survive destruction because no destruction exists yet; correctness depends on that staying true.

Dynamic building collision is the right dependency **before any feature that removes a building**. Doing F1 first (it is smaller) and widening the oracle (F3) at the start of 7D-1 are cheap, and both protect 7D-1's own differential tests.

## 13. Timing / race / teardown risks

| Risk | Finding |
|---|---|
| Peer startup race / different loading entry | Shared `select_ms` / `prepare_ms` / `gameplay_ms`; 487 barrier; queue stage gating. OK. |
| Late 227 / 487 | Guarded (`finished_loading`). OK. |
| Duplicate 228 / 388 / SendGameLoaded | Rejected by `GameplayStart.release/post_start/loaded` one-shot checks. OK. |
| Stale peer snapshots | Delivered late but in order with original wall timestamps; client interpolation tolerates this. OK on LAN. |
| Disconnect during fanout | `sent()` skips missing peers; `disconnect_gateway` pops the queue under the lock. OK. |
| Send backpressure | F2. |
| Queue overflow | Fail-closed per recipient. OK. |
| Stale PlayerAvatar / member GUID | I grepped all non-test `PLAYER_ENTITY_ID` / `MSWLOGIN0001` uses. The combat modules keep only unused imports. `session.connect_request` and `Sessions` take `hall.player_entity_id`. In dev_gateway, the remaining uses are default arguments overridden per connection (`login_experiment.py:25`, `matchmaking`/`practice` decode defaults), `player.callback_target`, which deliberately retargets the legacy prefix to the connection's entity, and an unused `match_experiment.PLAYER_GUID`. No stale shared identity found. Dead imports and `PLAYER_GUID` are cleanup-only. |
| Scheduler state after teardown | `GameplayStart.close` / `Movement.close` clear the loop, mapper and sender. PairedMatch is per-runner and not reused. OK. |
| Capture leakage | Per-client output directories, per-gateway records. OK. |
| Peer tile position | F1. |

## 14. Source-fidelity deviations

| Deviation | Original | Replacement | Risk | Blocks closure? | Belongs in |
|---|---|---|---|---|---|
| Dedicated-server parity | Unknown server binary | Client ARM64 RUN_ENV_SERVER port | Low for sampled shapes | No | Ongoing differential tests |
| Fountain trigger | Native gadget body overlap | Centre distance < 70, 200 ms checks | Edge timing ±5.5 units | No | Only if edge parity matters |
| 261 cadence | 100 ms yield | ~133 ms at 15 Hz | Cosmetic | No | Later |
| Combined 15 Hz scheduler | Unknown host cadence | 66/67 ms, 5-step cap | Low, bounded | No | Re-gate before competitive timing |
| TCP vs UDP/KCP | 12 over UDP/KCP + redundancy | Ordered TCP | Lost-stop handling unproven | No | Transport phase before WAN/loss |
| Visibility / AOI | Faction sight refs | All visible, membership fanout | Information leak with enemies | No (allies only) | Before PvP |
| Dynamic collision | Native add/remove obstacles | Static baked masks | Invisible walls after destruction | No (nothing destroys) | **7D-1** |
| External SendGameLoaded | Server callback | Bookkeeping only | Unknown downstream effects | No | Before results/reconnect/hall lifecycle |
| Peer layer tile | NotifyAll with the unit's own position | Peer gets spawn position | Avatar teleport if peer moved before 7 s | No (not reachable in proven runs) | **First fix in the next pass** (F1) |
| Disconnect stop | Unknown | Synthetic stopped 12 | Low | No | Reconnect/hosting |

## 15. Tests reviewed / tests added

- **Reviewed:** `tests/test_collision.py` (9), `test_replication.py` (7), `test_paired_match.py` (10), and the 3 updated 7C-8 files.
- **The 7C-8 diffs** change only the always-send / unbounded-catch-up expectations and add `dropped_frames` assertions. They are policy updates, not weakening.
- **Re-run here:**
  - combat_gateway: 194/194 OK
  - dev_gateway: 101/101 OK
  - persistence (19): **not re-run**. The project PostgreSQL is stopped and the suite blocked waiting for it.
  - `verify_native.py`: 47/2670, error 0, output byte-identical
  - Private live logs: re-checked for first-input vs last-tile timing (F1)
- **Added:** none. F1 has no contained fix: it needs a replication design choice and a live recheck. Adding a deliberately failing test would break the suite contract. The suggested regression test is: a two-session pair where the peer moves before 7000 ms must not cause either session to emit a `NotifySetParentTile` for the peer's unit carrying spawn coordinates.

## 16. Files changed by this review

- Added `analysis/phase7c9-collision-replication/OPUS_REVIEW.md` (this file).
- `native_oracle_validation.json` was regenerated by `verify_native.py` with byte-identical content.
- No production, test or evidence file was modified. Scratch instrumentation lives only in the session scratchpad.
- An empty stray file `D:\projects\AppData`, created by a mistyped review command, was deleted.

## 17. Recommended next action

**Close bounded Phase 7C-9 and proceed to Phase 7D-1.** Open 7D-1 with this short preamble, before any destruction work:

1. **Fix F1.** Own-unit and AI tile notifications stay local; the own-unit tile is forwarded to the peer. Add the regression test, then recheck the 20 tile packets on two live clients.
2. **Expand the native oracle (F3):** speed 34.5 and 56.6, faction 2, angle changes mid-run, release and re-press, and more blocked-start corrections. Reuse the existing probe; do this before the 7D-1 before/after-removal differential tests depend on it.
3. **Record gates:** F2 (send outside the lock) before WAN/backpressure; F4 (validate replicated picks) before general matchmaking; lost-stop handling before UDP/KCP.
