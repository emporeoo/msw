# Phase 7C-6 Prompt — GPT-6.1 Sol Extra High

You are continuing the MARVEL Super War revival project.

Workspace: `D:\projects\superwar`

## PHASE 7C-6 — BOUNDED BATTLEFIELD STARTUP: TICK SYNC, ACTOR CREATION, REQUIRED STARTUP CHAIN, MAP INIT

Primary model: **GPT-6.1 Sol**  
Reasoning effort: **EXTRA HIGH**

You own this milestone. Work autonomously through minor and medium blockers.

Do **not** broaden into continuous synchronization, gameplay start, movement, skills, damage, minion simulation, jungle AI, or full combat.

## Read first

Before modifying anything, read:

- `HANDOFF.md`
- `ROADMAP.md`
- `analysis\phase7c5-map-init-boundary\REPORT.md`
- `analysis\phase7c5-map-init-boundary\phase7c6_readiness.md`
- `analysis\phase7c5-map-init-boundary\unresolved.md`
- `analysis\phase7c5-map-init-boundary\loading_progress_contract.json`
- `analysis\phase7c5-map-init-boundary\loading_complete_contract.json`
- `analysis\phase7c5-map-init-boundary\loading_state_map.md`
- `analysis\phase7c5-map-init-boundary\map_init_dependencies.md`
- `analysis\phase7c5-map-init-boundary\map_init_contract.json`
- `analysis\phase7c5-map-init-boundary\message_order.json`
- `analysis\phase7c5-map-init-boundary\checkpoints\`

Prior phases as needed:

- `analysis\phase7c4-loading-boundary\REPORT.md`
- `analysis\phase7c3-hero-confirm\REPORT.md`
- `analysis\phase7c2-hero-select\REPORT.md`
- `analysis\phase7c1-battle-bootstrap\REPORT.md`
- `analysis\phase7b-combat-login\REPORT.md`

Also inspect:

- `server\combat_gateway\`
- `server\dev_gateway\`
- `server\persistence\`
- `dev-overrides\`
- current tests
- active recovered runtime source
- `CoreGameUpdate`
- `CombatSystem.StartServerGame`
- `NotifyTickTimeSync` / opcode 235
- `CreateActorForPlayer` / actor opcode 222
- `CreateHeroForPlayer`
- `CreateBuildings`
- `InitGrasses`
- `MapSystem.MapInit`
- `NotifyInitMapVisual` / opcode 409
- relevant actor/entity schemas, map born positions, descriptors/opcodes
- current combat observer tooling

Treat the workspace as source of truth if anything here differs.

## Current proven state

Phases 1–7C-4 are complete.

Phase 7C-5 live-verified:

- loading progress 486
- loading broadcast 227
- genuine loading completion 487
- human progress 100 / readiness true
- client `WAITING=5`, `CombatGame LOADING=3`
- 100% VS loading UI
- no 235, 222, 409, 228, spawn, or continuous synchronization sent

Current tests: **218/218 passing**.  
All 202 historical tests remain unchanged.

Persistent player:

- aid = 2
- role_guid = 2
- region = 4

Current match:

- match_id = 6
- map = `pvp_5v5_match_pre_com`
- one real human, Captain America 1001
- four allied temporary AI
- five enemy temporary AI
- all ten heroes selected and confirmed
- AI are temporary CombatMembers only
- no AI accounts / SQL rows

## Proven loading completion

Already proven; do not rework unless contradicted by new evidence.

C→S `NotifyPlayerLoadingPercent` 486, gate 7:

`[BIN player_guid, numeric percent, 486]`

S→C `NotifyLoadingPercent` 227, gate 8:

`[BIN player_guid, same reported percent, 227]`

C→S `NotifyPlayerFinishLoading` 487, gate 7:

`[BIN player_guid, 487]`

On 487:

- original server sets member progress to 100
- invokes `SetPlayerCreated(guid, True)`
- this one-human + AI match becomes ready because AI are already considered loaded
- no final 227 or separate completion ACK exists
- replacement stores readiness only in memory

## Critical source order discovered in 7C-5

The original continuation after loading completion is source/bytecode-confirmed:

1. 487 changes readiness only.
2. A later `CoreGameUpdate` detects all-loaded.
3. Server game status becomes `PLAYING=4`.
4. current/total ticks reset to 0.
5. `CombatSystem.StartServerGame` runs.
6. First server notification: `NotifyTickTimeSync` opcode 235.
7. `CreateActorForPlayer` sorts all ten positions and broadcasts actor creation opcode 222.
8. AI waypoint/statistic initialization occurs.
9. `CreateHeroForPlayer` creates hero units from selected heroes and map born positions.
10. `CreateBuildings` runs.
11. `InitGrasses` runs.
12. `MapSystem.MapInit` broadcasts `NotifyInitMapVisual` opcode 409.
13. Later startup systems continue.
14. `NotifyStartGameGo` opcode 228 occurs later and is outside this phase.

Therefore: **DO NOT send 409 directly after 487.**

## Proven 409 contract

S→C gate 8:

`[409]`

No parameters. No map name, GUID, roster, seed, tick, faction, reconnect flag, entity payload, BIN or EXT fields.

409 has not been sent live yet.

## Phase purpose

Implement the **smallest source-backed startup chain** required to reach and validate online map visual initialization.

Target:

`applied 487 / readiness true`
→ all-loaded transition
→ PLAYING + tick reset
→ initial 235
→ required 222 actor creation
→ minimum required hero/static startup
→ 409
→ capture first genuine post-409 dependency/state edge
→ **STOP**

Do not send 228.

## Success definition

Complete when:

- exact initial 235 contract is reconstructed
- initial 235 is accepted live in correct startup order
- exact 222 actor contract is reconstructed
- all required human/AI actors are accepted live
- minimum required hero-unit/static startup is reconstructed
- required building/grass prerequisites are handled only as needed
- 409 is sent in original order and accepted live
- resulting client map/battlefield visual state is verified
- first genuine post-409 dependency/state edge is captured
- 228 is not sent
- no recurring tick/frame synchronization is implemented
- all historical tests still pass

## A — Audit all-loaded → startup transition

Trace:

`CoreGameUpdate`
→ all-loaded condition
→ `PLAYING`
→ tick reset
→ `StartServerGame`

Determine:

- exact one-shot condition
- scheduling/update delay
- startup guard
- tick fields reset
- whether PLAYING is server-only or notified
- reconnect differences
- duplicate prevention

Do not bypass the real state edge merely for convenience.

## B — Initial 235 contract

Fully reconstruct `NotifyTickTimeSync` opcode 235.

Determine:

- gate / wrapper
- exact argument order
- total_tick_time
- empty tuple/list semantics
- boolean field semantics
- `multi_tick_times` shape
- numeric wire types
- receiver path
- client state mutation
- whether ACK exists
- whether this initial packet differs from later recurring sync

This phase may implement **only the initial startup 235**.

Do **not** implement a recurring 235 loop unless a second immediate startup send is strictly required before 222 by source.

## C — Live-validate 235 first

First bounded startup attempt should ideally enable only:

- proven loading completion
- all-loaded transition
- initial 235

Verify:

- real client accepts it
- tick state updates as expected
- no traceback/crash
- sockets remain healthy
- no recurring sync loop accidentally begins

Checkpoint before moving on.

## D — Audit actor creation 222

Trace `CreateActorForPlayer` completely.

Determine:

- exact notification name/opcode/gate
- per-actor vs batch
- payload structure
- actor GUID
- member GUID
- hero/member association
- faction
- slot/position
- born position
- orientation
- actor type
- AI/human distinction
- whether all ten members receive actor records
- exact ordering

Keep identifiers separate:

- aid
- role_guid
- PlayerAvatar entity id
- CombatMember GUID
- actor GUID
- hero/unit GUID
- hero config ID
- map GUID
- slot
- faction

Do not reuse identities just because types match.

## E — Actor identity generation

If proprietary actor-ID generation is unavailable:

- reproduce only required shape/type/uniqueness semantics
- use deterministic/testable replacement IDs where safe
- document this as replacement-server policy
- do not claim production parity

No SQL rows or fake PlayerAvatar entities.

## F — Implement 222 minimally

Implement only source-backed actor records required by this match.

Requirements:

- exact source order
- exact wire types
- human/AI distinction
- no speculative optional fields
- duplicate-send protection
- stale-session rejection
- temporary in-memory state only

Add exact tests before live send.

## G — Live-validate 222

With initial 235 already proven:

- send required actor creation notifications
- verify all expected actors exist in runtime structures
- verify no missing/duplicate actor
- bind human to Captain America selection
- bind AI to correct temporary members/heroes
- verify no crash/traceback
- keep 228 disabled

Checkpoint after actor acceptance.

## H — Audit hero-unit startup

Trace `CreateHeroForPlayer`.

Determine:

- client notification opcode(s), if any
- hero/unit payload shape
- actor/member association
- hero config ID
- faction
- born position source
- level/stats/loadout fields
- human/AI differences
- whether hero creation is mandatory before 409

Do not implement gameplay logic; only startup construction required by source ordering.

## I — Spawn/born positions

Use installed map/rule data for `pvp_5v5_match_pre_com`.

Determine exact source of:

- human spawn position
- allied AI positions
- enemy AI positions
- orientation
- faction/camp mapping

Do not invent coordinates.

## J — Buildings / grasses / static prerequisites

Trace:

- `CreateBuildings`
- `InitGrasses`
- any step strictly between hero creation and 409

For each classify:

- emits client packet before 409
- server-state only
- required for 409 receiver
- safely deferrable
- would cross into forbidden simulation

Implement only required startup contracts.

No tower/minion/jungle behavior.

## K — Send 409 only after prerequisites

Once source-required prerequisites are implemented and tested:

send `[409]`.

Verify:

- receiver executes successfully
- `MapVisual.MapInit` uses existing map context
- map visual components initialize
- no traceback/crash
- actor/hero references remain coherent
- runtime state proves acceptance

Do not count UI-only changes as sufficient proof.

## L — Capture first post-409 edge

After 409, send nothing speculative.

Observe/source-correlate:

- first outgoing client request, if any
- next required server notification
- state transition
- where spring/rules/sound/faction-spell startup occurs
- where 228 sits relative to remaining startup

Capture the **first distinct post-409 dependency** and stop.

## M — Hard stop before gameplay start / continuous sync

Absolutely do not implement:

- opcode 228
- recurring 235/tick loop
- frame synchronization
- movement
- skill casts
- attacks
- damage
- buffs
- cooldowns
- minion simulation
- jungle simulation
- authoritative combat logic
- reconciliation
- position replication

If post-409 evidence reveals these, document and stop.

## N — Distinguish startup sync from continuous sync

Allowed:

- one-time initial 235 required by StartServerGame
- static actor creation before 409
- static hero/unit creation before 409
- static building/grass initialization before 409

Forbidden:

- recurring tick/world-state loop
- gameplay command relay
- simulation advancement
- movement/state replication

Document exactly where continuous synchronization begins.

## O — State model

Ephemeral only.

Possible fields if proven:

- startup_started
- playing_status
- current_tick
- total_tick
- tick_sync_sent
- actor records
- hero-unit records
- map_init_sent
- post_map_init_boundary

No PostgreSQL persistence.

Disconnect clears startup state.

## P — Live attempt discipline

Suggested:

**Attempt 1**
- reproduce completed loading
- all-loaded transition
- initial 235 only
- validate and stop

**Attempt 2**
- add exact 222 actors
- validate all ten actors
- stop if hero-unit contract remains uncertain

**Attempt 3**
- add required static hero/unit prerequisites
- send 409
- capture first post-409 edge
- stop

Do not force extra attempts.

For every attempt record:

- enabled startup stages
- exact source order
- packets
- actor/unit counts
- runtime state
- blocker
- hypothesis
- exact change
- expected result
- actual result
- conclusion

One evidence-backed behavior change at a time.

## Q — Testing

All **218 existing tests** must remain passing.

Add focused tests for:

- all-loaded → PLAYING transition
- one-shot startup guard
- tick reset
- 235 exact encoding/state
- no recurring sync loop
- 222 exact encoding
- actor ordering
- human/AI association
- duplicate actor prevention
- stale/invalid member rejection
- actor ID uniqueness
- born-position mapping
- hero-unit startup encoding if needed
- building/grass ordering if needed
- 409 ordering
- exact `[409]` encoding
- duplicate 409 prevention
- disconnect cleanup
- no SQL persistence
- hall/combat zlib independence

Run the **full suite before every new live response behavior**.

Do not rewrite historical fixtures to fit new code.

## R — Architecture

Keep startup separate from loading and future sync.

Prefer dedicated modules such as:

- `server\combat_gateway\startup.py`
- `server\combat_gateway\actors.py`

or equivalent.

Do not dump startup logic into `gateway.py` / `server.py`.

Keep separate:

transport ≠ session ≠ bootstrap ≠ roster ≠ hero select ≠ loading ≠ startup/tick-init ≠ actors/units ≠ map init ≠ future sync.

## S — Native / Ghidra

Use recovered Python first.

Use matched ARM64 only if blocked by:

- unknown actor descriptor
- native-generated required field
- opaque unit payload
- native map-init prerequisite
- unexplained crash

Do not broadly reverse `libclient`.

## T — Database safety

Do not reset PostgreSQL.

Do not create human/AI accounts.

Do not persist actors, units, ticks, spawn state, map-init state, or gameplay state.

Take before/after DB snapshots.

Expected:

- same account/player
- same profile
- same timestamps
- same migrations

## U — Privacy

Do not publish:

- device UDID
- guest credential
- DB secrets
- SDK secrets
- raw private tokens

Raw captures/logs/screenshots stay in ignored/private paths.

Run the existing secret audit.

## V — Stop conditions

Do **not** stop for:

- another source-traceable 235 field
- actor schema work
- deterministic actor IDs
- spawn-position lookup
- static hero-unit startup
- server-only building/grass init
- exact 409 ordering
- normal test failures

Solve those autonomously.

**Successful stop:**

- initial 235 accepted live
- required 222 actor creation accepted live
- required static hero/unit/startup prerequisites completed
- 409 sent in correct source order and accepted
- first post-409 dependency/state edge captured
- 228 not implemented
- no recurring/continuous synchronization exists

**Stop early only for genuine major blocker:**

- essential actor/unit payload opaque and not derivable
- required native transformation unresolved
- binary patch required
- persistent unexplained crash/corruption
- proceeding necessarily crosses into recurring synchronization/gameplay simulation

## W — Artifacts

Create:

`D:\projects\superwar\analysis\phase7c6-startup-map-init\`

Suggested:

- `REPORT.md`
- `checkpoints\01-startup-transition.md`
- `checkpoints\02-initial-tick-sync.md`
- `checkpoints\03-actor-creation.md`
- `checkpoints\04-static-world-startup.md`
- `checkpoints\05-map-init.md`
- `checkpoints\06-post-map-init-boundary.md`
- `startup_order.md`
- `tick_sync_contract.json`
- `actor_contract.json`
- `actor_roster.json`
- `spawn_positions.json`
- `hero_unit_contract.json`
- `static_startup.md`
- `map_init_live.json`
- `first_post_map_init.json`
- `message_order.json`
- `attempts.json`
- `tests.json`
- `phase7c7_readiness.md`
- `unresolved.md`
- `cleanup.json`

Raw/private evidence remains ignored.

## X — Cleanup

After testing:

- stop client
- stop hall gateway
- stop combat gateway
- stop watchers
- stop project PostgreSQL if consistent with workflow
- retain database
- retain guest credential
- restore staged overrides
- verify original hashes
- verify development ports are free
- preserve publishable evidence
- run secret audit

Do not remove unrelated/pre-existing files.

## Y — Documentation

If complete, update:

- `HANDOFF.md`
- `ROADMAP.md`
- combat gateway README

Document:

- exact all-loaded startup transition
- initial 235 contract
- initial tick semantics
- exact 222 actor contract
- actor identity model
- actor/member/hero relationships
- required hero/unit startup
- spawn-position source
- required static startup
- exact 409 live acceptance
- first post-409 dependency
- exact boundary where continuous synchronization begins
- recommended Phase 7C-7 task

## Final report

At completion or genuine blocker report:

- whether Phase 7C-6 is complete
- live attempt count
- exact all-loaded → PLAYING transition
- exact initial 235 contract
- tick values/semantics
- whether recurring tick behavior was intentionally not implemented
- exact 222 actor contract
- actor count/order/IDs
- human/AI actor associations
- hero-unit startup contract
- spawn-position source
- required static initialization
- exact 409 contract and live result
- resulting UI/runtime state
- first post-409 dependency/state edge
- exact stop boundary
- CONFIRMED / INFERRED / UNKNOWN
- test totals
- historical regression status
- DB integrity
- changed/new files
- checkpoints/artifacts
- secret audit
- cleanup
- exact recommended Phase 7C-7 starting task

Do **not** proceed into opcode 228, recurring tick sync, movement, skills, damage, AI gameplay, or full combat synchronization.
