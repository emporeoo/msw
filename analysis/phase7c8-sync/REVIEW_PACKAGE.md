# Phase 7C-8 final closure review package

Read REPORT.md first. **Bounded Phase 7C-8 is complete.** OPUS_REVIEW.md is the
unchanged independent review of the pre-closure state; its C1 fix remains and its
required N1/N2 findings are now fixed. Healthy one-human online movement is live-proven.
The missing SendGameLoaded host implementation is a documented compatibility gap,
not a blocker for 7C-9 collision/movement. Re-gate before results/game-over, reconnect
or hall match lifecycle. No broad combat simulation was added.

Closure: ordered asynchronous private JSONL, 256-event capture tail every 10s,
1Hz gameplay state/progress, final state/flush and cleanup on write failure. Valid
unsupported 489 actions 3..9, nonzero turn deltas and null-unit re-sends are captured
unapplied without disconnect or movement-state mutation. Malformed/unsafe inputs
and ownership/session violations still fail closed. Focused tests establish unchanged
supported movement frames; no live rerun was needed.

## Change inventory

Implementation: server/combat_gateway/{gameplay_start,frame_loop,sync,movement}.py;
gateway.py, session.py, server.py; server/dev_gateway/server.py (active-game selector
interval and private evidence integration), server/dev_gateway/capture.py; dev-overrides/src/combat_observe.py (read-only gameplay samples).
Tests: test_gameplay_start.py, test_frame_loop.py, test_sync.py, test_movement.py.
Docs: HANDOFF.md, ROADMAP.md, combat gateway README and this phase's artifacts.
Evidence helpers reproduce backup, staging, original UI operation, source selection,
bytecode inspection, tests, snapshots, publication, secret audit and cleanup.
Exact path/hash inventory: changed_files.json. .gitignore was already modified by
the user and is preserved.

## What is established

CONFIRMED source + live: one228 entry,388 receiver, 235 force/nonforce differences,
gold-list encoding, original489 and release payloads, owned human identification,
full12 scale/shape, client snapshot interpolation, server-owned free-space position,
healthy180s connection with movement/release and no broad simulation. Source confirms
original server authority for AI/skills/damage; these subsystems are not live-proven.

INFERRED: using default15Hz for the replacement's world and human movement schedules
is suitable for this slice. Free-space planar stepping matches the explicitly visible
client prediction equation. It does not reconstruct native obstacle handling.

UNKNOWN: original SendGameLoaded downstream route/effects, proprietary world/human
scheduler phase/cadence, full native collision, UDP redundancy/reconnect/AOI, and
actual additional-human replication. Do not promote replacement measurements into
claims about an unavailable original server.

## Exact source evidence

source_evidence.json gives active archive/blob/source hashes and paths; bytecode_audit.json
identifies exact normalized methods. Recovered code was inspected, never imported.
Important virtual paths/stems/functions:

| Stem | Source | Functions |
|---|---|---|
|916b9d2b|gcore/systems/combat_system.py|CombatSystem.StartServerGame|
|61ccb70a|gcore/combat_update.py|CoreGameUpdate, CoreGameUpdateFrame, CoreGameMovementUpdate_Interpolation, CoreGameMovementUpdateOne_Interpolation, MapperMoveOneStep4Server|
|b5abcd99 active|gcore/notifys/game_notify.py|NotifyStartGameGo, NotifyStartCombatVX PreNotify/RunNotify, NotifyTickTimeSync.RunNotify|
|6832c884|gcore/systems/unit_system.py|SyncGoldPer5Sec, UpdateFrame_CheckUnitDeath, KillUnit, RebornUnit|
|f4e6c5de|gvisual/visuals/input_visual.py|SetInputAction, UpdateFrame_InputVisual|
|85d433af active|gcore/notifys/visual_notify.py|NotifySetInputAction.RunNotify, NotifyPing.RunNotify|
|ba7dd511|gcore/notifys/move_notify.py|NotifyPosToAllList.RunNotify, NotifyPosToAll.RunNotify/ResetUnitPos|
|d2fcdf88|gvisual/visuals/move_visual.py|UpdateHeroMove4Client_Interpolation, MapperMoveOneStep_Interpolation, ForceSyncPos|
|aaaea201|gvisual/visual_update.py|VisualUpdateFrame|
|85a212ac|gcore/bases/notify_manager.py|NotifyPlayers, _RunInSender, NotifyServer|
|01913d0a active|gcore/notifys/unit_notify.py|NotifyPong, NotifyCreateUnit.UnpackParms, NotifyClientUseSightPlugin|
|49a0d5ef|gcore/combat_env.py|CombatEnv initialization and host callback boundary|
|03257f9c|gcore/entities/combat_game.py|default server_frame_type15|
|1c5f43ae/32acf5e0|AI/move systems|UpdateFrame_AI, UpdateAIMovement4Server|
|037393b6/419d053a|map spawn component/entity|Play_Update, SpawnSoldierEvent.Init|
|6618fc92/a5e7d797|cmd/spell systems|AppendInputCommand, UpdateFrame_Command, SimpleCheckSpellCaster, StartCastSpell, StartSpellCooldown|
|977033b8/3bf1b4b8|damage/buff systems|UpdateFrame_Damage, buff state/add/delete paths|

Full-vs-delta movement branch is checked in normalized bytecode. The decompiler's
indentation misleadingly puts delta addition outside its branch; full packets skip
it. This is a concrete place to challenge the implementation against bytecode.

## Exact live evidence

attempts.json includes enabled behavior, assumptions, outcomes, stop reasons and
capture hashes for all four runs. runtime_evidence.json includes receiver counts,
completion, tracebacks, samples, coordinates, pong freshness and private-log hashes.
Exact sanitized contracts: gameplay_start_228.json, post228_388.json,
recurring_235.json, first_gameplay_input.json, movement_contract.json, message_order.json.
frame_cadence.json records the replacement scheduler. Raw evidence stays ignored.

Accepted `move-04`:228 at2026-10-16T01:12:33.000420Z;388 at01:12:33.007944Z; then12,
801/802 and recurring235. Final2700 frames/180000ms,2700 snapshots,180 recurring235,
1610 pongs,14 genuine489 inputs. Client moved16.896 units and stopped. Server/client
residual0.1171. Every entered receiver completed; zero tracebacks. Green10ms screenshot
at2:28; pong freshness p95 135ms, which is not an RTT percentile.

Private screenshots: entryaccepted-screen.png; syncready-screen.png;
movementbefore/after-screen.png (superseded latency run);
move04before/after/stable-screen.png (accepted). Private captures under each attempt.
The original helper still labels its terminal capture "Pre-228"; packet/state evidence
overrides that stale text. No native patch and no fake joystick packets were used.

## Highest-risk assumptions and deviations

1. In-memory SendGameLoaded boundary has no external effect. It is not equivalent
   to unavailable host glue. The gap re-gates results/reconnect/hall lifecycle only.
2. Free-space movement has no world collision/pathfinding/terrain or buff-dependent
   validation. Do not generalize its proof to walking through walls or combat.
3. World and human movement run together at15Hz. Original separate callback cadence
   is unavailable. Host cur_tick is mirrored to elapsed total in this bounded adapter.
4. TCP snapshots replace the original use_udp hint. No second human, loss, redundancy,
   KCP, reconnect or production AOI is proven.
5. Intro buffs100043/100045/100044, earlier startup immunity/faction effects, salary,
   all AI/minion/tower/skill/damage work remain disabled. Gold is repeatedly300/300.
6. Roster order replaces Python2 member-GUID dict order for388; online receiver ignores
   that list. Multiplier is fixed1; valid unsupported input/turn-limited variants
   are captured and ignored, while malformed and dangerous packets still fail.
7. Input has no per-command sequence, so identical replay cannot be distinguished
   from held intent on a valid current TCP session. Position changes only per frame.
8. Scheduler catch-up remains bursty after a large stall. Growing full-capture
   serialization caused a real failure in move-03, with measurable drift even in
   move-04's interim 1Hz fix. Closure replaces it with a 256-event tail every 10s
   and complete JSONL through a worker; gameplay state/progress are 1Hz. Queued frames
   still drain before incoming intent. Move-04 is the accepted prior live proof;
   closure infrastructure/input fixes are test-proven without a live rerun. No
   production scheduler or crash-durability claim is made.

9. Automatic804 reports native faction-sight/model-visibility disagreement. The
   original receiver increments a counter/logs without reply; the replacement only
   captures it. Startup's all-visible masks are a likely cause. Connection health
   must not be described as fog-of-war/AOI or competitive integrity parity.

## Validation and review questions

288 passing tests (168 combat,101 dev gateway,19 persistence);252 historical
cases/22 sources unchanged;36 phase cases including11 closure additions.
Risk coverage: test_gameplay_start (order/duplicate/owner), test_frame_loop (cadence,
regression, capture overhead), test_sync (literal encoding/accumulator/gold/ping/no
SQL/broad simulation), test_movement (real fixture, ownership, malformed input,
repeated/release timeout, scaling, stale allocation, queued frames, monotonic wall
times and cleanup). Historical tests retain zlib and hall/combat independence.
Before/after DB identical; cleanup verifies113 documents/package/config, processes
and ports. secret_audit.json records the actual final scan.

Reviewer should challenge:

- Keep SendGameLoaded explicitly unresolved and re-gate results/game-over,
  reconnect and hall lifecycle; it does not invalidate the bounded movement proof.
- Are source/active-bytecode claims correctly separated from replacement behavior?
- Do full12 coordinates/heading/wall time/client-time match both sender and receiver?
- Does pre-input frame draining avoid applying new intent to old frames under stalls?
- Is any input identity or unsupported value accepted through Python bool/int equality?
- Is free-space proof limited enough, or must native mapper validation precede reuse?
- Are disabled intro buffs/economy/AI correctly called out rather than assumed safe
  for later combat? Would enabling any of them need another bounded milestone?
- Is the180s live proof sufficient for this listener, given no packet-loss/reconnect
  tests and the previous capture-cost failure?

Next exact bounded task is in phase7c9_readiness.md: matching ARM64 mapper,
collision/pathfinding and fountain/intro mapper-layer effects, then movement fidelity
and additional-client replication. Phase 7C-9 has not started. Changed-file hashes,
tests, historical verification, secret audit and closure integrity are refreshed.
