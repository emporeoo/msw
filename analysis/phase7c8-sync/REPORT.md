# Phase 7C-8 complete: bounded gameplay synchronization and one-human movement

2026-10-16, workspace D:\projects\superwar. **Bounded Phase 7C-8 is complete.**
Healthy one-human online free-space movement and synchronization are proven by the
accepted move-04 run. The closure pass keeps the independent review's C1 fix and
resolves both required input-safety and capture-growth findings. No broad combat
simulation was added, and Phase 7C-9 has not started.

The original `SendGameLoaded(map_guid)` downstream callback remains an explicit
compatibility gap. Its callsite/order are known and its return is ignored. It does
not block this milestone or 7C-9 collision/movement work. Re-gate its unknown host
contract before results/game-over, reconnect or hall match-lifecycle work. The
replacement's local marker does not reconstruct that missing callback.

## Closure fixes and validation

- C1 remains: scheduled frame-send and ownership failures close only combat. The
  send-reset and stale-allocation regression remains passing; hall stays alive.
- N1 is fixed: complete events append to private events.jsonl through one ordered
  worker. JSON serialization, console output and disk writes run outside the selector
  thread. combat_capture.json retains only the latest 256 events, a total count and
  JSONL reference, at most every 10 seconds plus errors/disconnect/close. gameplay.json
  and frame-progress summaries run at most once a second plus a final state before
  session teardown. State copies preserve queued values; snapshots replace atomically.
  The queue is bounded to 4096 records and overflow/write failures are explicit errors,
  never silent evidence loss. Shutdown drains the worker and closes listeners even
  when evidence writing fails. This is bounded development capture, not a production
  logging or crash-durability platform.
- N2 is fixed: source-legitimate action types 3..9, valid nonzero turn-delta intent,
  and null-unit re-sends are captured with applied=False and left unapplied. They
  neither disconnect combat nor alter position, direction, input count or release
  timeout. Supported ROCKER movement validation and encoding are unchanged. Malformed
  payloads, impossible actions, dangerous metadata and wrong ownership/session fail.
- Tests cover 100,001 events with at most 256 retained records per snapshot, bounded
  snapshot cadence, identical frame bytes with zero or 10,000 prior capture events,
  blocked-writer isolation/backlog, ordered JSONL/final flush, and failure cleanup.
- Final full suite: **288/288**, comprising **168 combat**, **101 dev gateway** and
  **19 persistence** tests, with real PostgreSQL integration and no skips. All **252
  historical tests and 22 source files remain unchanged**. There are 36 phase tests,
  including the retained C1 regression and 11 closure additions.
- No live rerun was needed: supported movement semantics, scheduler and wire encoding
  are unchanged, and focused/integration tests establish the bounded fixes. The four
  accepted/historical attempts below remain the live evidence, not new closure runs.

## Results

- Exactly one 228 per attempt. Entry-only `entry-01` crossed VS to battlefield at
  client PLAYING6/game PLAYING4, with camera, HUD, ten heroes and main unit11.
  No 388, recurring loop or new gameplay replies were enabled. It stayed connected
  until the planned 180 s close; no receiver tracebacks. Absence of recurring235 did
  not itself disconnect this idle client during that bounded observation.
- `sync-02` accepted 388, recurring235 and 802. A real 650 ms joystick drag/release
  produced 14 genuine489 packets, captured without applying movement. Position stayed
  (-495,-519), snapshot_count0. This separates input intent from state replication.
- `move-03` visibly moved but developed high latency. Writing the entire growing
  capture on every event caused a feedback loop of scheduler catch-up and more
  capture work. The run exceeded its intended observation window and was superseded.
  The final client restart ended it with transport cleanup; it is not healthy proof.
- Accepted proof `move-04`: 180000 ms/2700 frames, 2700 full12 snapshots, 180 recurring
  235 plus the initial235, 1610 gameplay pongs, 14 real489 inputs, one228 and one388.
  Every entered receiver completed, with zero tracebacks. The hero visibly moved
  **16.896 world units** and stopped after release, remaining stable for over100 s.

Final server position is (-478.866776,-514.296205); client is
(-478.799988,-514.200012), **0.117106 units** apart, consistent with signed int(x*10)
snapshot quantization. Source-backed speed36 matches the live native property.
The connection indicator stayed green10 ms. Sampled age of last received pong:
median68 ms, p95 135 ms, max313 ms. These ages include the client's >100 ms ping
schedule; they are not RTT measurements. Raw screenshot/runtime evidence is private.

## Contracts and architecture

228 is gate8 `[228]`, plain `0700000008000a0391cce4`. Its receiver closes loading,
changes state and calls MapStartGameVisual. No simulation loop starts inside228.

Original StartServerGame order is 228 -> 388 sender PreNotify intro buff effects ->
388 -> server-only SendGameLoaded(map_guid) -> is_game_start_go=True -> activity
startup. The replacement defers the intro buff effects, emits388 with integer hero
GUIDs11..20, records the callback boundary/start flag in memory, and explicitly sets
external_callback_implemented=False. 388's online receiver starts scene presentation,
temporarily disables/restores HUD/joystick, and reaches OnCombatRealStart. Its online
receiver does not depend on GUID list ordering. No client SendGameLoaded RPC exists
in the captured path; the original external callback implementation is absent.

The source world frame advances total milliseconds and processes mapper/AI movement,
bullets, timers, commands, triggers, AI, summons, spawn queue, buildings, animation,
map and damage. Staggered500 ms work handles rebirth/status/events/regen. A1000 ms
accumulator handles salary/levels and235, then hit/mod/death notifications flush.
Human interpolation movement has a separate original entry point and movement clock.
The replacement combines the two schedules at15 Hz with66/67 ms deltas; original
default frame type15 is source-confirmed, exact proprietary scheduling is UNKNOWN.

Recurring235 is `[server_ms, sync_list, false, 1, 235]`. sync_list is ten rows of
`[unit_guid,gold*100,total_gold*100,bounty*100,enemy_bounty*100]`, not movement.
Receiver records the server tick; next visual logic frame replaces local clock and
clears that pending value, then gold updates the HUD. No reply. The accumulator
resets to0 at >=1000, rather than carrying the remainder. Live server intervals
were exactly1000 ms; packet wall intervals926.304..1068.845 ms, median1000.085 ms.

489 input is `[EXT43('11'),atype,data,false,null,true,null,489]`. DOWN1 carries
`[radians*10000,turn_delta*10000]`; UP2 carries null. The captured turn delta is0.
No position, speed, gameplay tick or input sequence exists in these packets.
Repeated intent is legitimate and idempotent with respect to position; there is no
invented replay token. Wrong unit/session/allocation and malformed or dangerous fields fail. Valid
unsupported actions are captured and ignored without changing movement state.

Automatic804 is NotifyClientUseSightPlugin, not a gameplay command or readiness ack.
SightPluginCheck reports an enemy model that remains visible outside native faction
sight after ten checks. Its original receiver increments an actor counter/logs and
does not reply. The historical all-visible startup mask is the likely cause here
(INFERRED). It is captured unanswered. Visibility/AOI parity is not proven merely by
healthy movement. First post228 traffic: post228_client_traffic.json.
574 is the equipment panel's shopping-status notification. Original server broadcasts
faction575; that UI replication remains deferred, independently of movement.

Minimum movement is server-owned speed/time integration followed by full12:
`[[[unit_guid,heading*100_or_null,[x*10,z*10,FULL1],wall_ms,client_time0]],12]`.
The client stores snapshots, interpolates/extrapolates, adjusts speed for smaller
errors, and force-syncs larger ones. This is server authority with client smoothing,
not deterministic lockstep or client-owned absolute state. TCP delivers these
frames in the replacement; original NotifyPosToAllList requests use_udp=True.
No additional human client was tested. Native world collision/pathfinding is not
implemented, so this is a free-space proof, not whole-map movement parity.

AI/minions/towers are server-simulated through AI/map/building systems. Soldier
events start at38 s in this map (30 s +8 s intro); spawn cadence is per event table.
AI movement uses mapper state/event notifications rather than client lockstep.
Skills enter server commands, validate caster/state/cooldown, run spell modules,
create effects/projectiles and broadcast spell notifications. Server damage mutates
health and emits batched DamageList; death/rebirth and buffs use separate systems.
These paths were traced, not broadly implemented. Details: architecture.md.

## Verification and integrity

288/288 tests pass, including36 phase tests. All252 historical cases and22
test files are unchanged. Tests cover one-shot/order/owner guards,388/loaded marker,
frame cadence, accumulator reset/exact encoding/gold, ping identity, real489 fixture,
input validation/actor ownership, stale sessions, repeated input, lost release,
full state scaling, monotonic snapshots, queued-frame/input order, disconnect,
no SQL and no broad simulation. Historical stream-independence tests also pass.

29 active modules were resolved against installed archives, including7 updated
modules, and19 exact active normalized methods inspected without executing recovered
game code. Ghidra currently has an ARM32 library, while the live client is ARM64;
no matching native collision or server callback claim is made from that program.

Before/after accounts, players, profiles, timestamps and migrations are identical:
one retained account and one player, no AI SQL rows. All113 original document hashes
and original package/config hashes restored. Client, gateways, watchers and project
PostgreSQL stopped; five TCP/UDP/DB port checks pass. Guest/database retained. Raw
logs, captures, screenshots and active source extracts remain ignored under private/.
Secret audit: see secret_audit.json for the final checked-file count and zero matches.

Changed implementation: gameplay_start.py, frame_loop.py, sync.py, movement.py;
thin gateway/session/stage integration; ordered private evidence writer; hall selector polling interval; read-only
gameplay observer; four new test files and evidence helpers/artifacts. Full inventory:
changed_files.json. The existing user modification to .gitignore was preserved.

Exact stop: healthy one-human free-space movement demonstrated; no combat simulation,
native collision parity, original SendGameLoaded downstream implementation, additional
client replication, reconnect or production scheduler parity claimed. Start with
matching ARM64 mapper/collision/pathfinding evidence for the next bounded 7C-9
pass, including fountain/intro mapper-layer effects and movement replication fidelity.
Validate additional-client replication before broad combat systems. SendGameLoaded
is a compatibility re-gate before results/game-over, reconnect or hall match lifecycle.

Review entry point: REVIEW_PACKAGE.md. Exact evidence: attempts.json,
runtime_evidence.json, recurring_235.json, movement_contract.json and six checkpoints.

Closure integrity was freshly rechecked without launching or staging the client: closure_integrity.json.
