You are continuing the MARVEL Super War revival project.

Workspace:
D:\projects\superwar

PHASE 7C-5 — LOADING PROGRESS / COMPLETION + MAP-INIT BOUNDARY

Primary model:
GPT-6.1 Sol

Recommended reasoning effort:
HIGH

Use EXTRA HIGH only if the source/runtime evidence becomes genuinely ambiguous around:
- loading completion ordering,
- opcode 487 semantics,
- the first required map-init dependency,
- opcode 409 payload construction,
- or a native/generated value required to cross the loading boundary.

You own this milestone.

Work autonomously through minor and medium blockers.
Do not broaden into entity spawning, gameplay start, movement, frame sync, skills, damage, AI gameplay, or full combat.

==================================================
READ FIRST
==================================================

Before modifying anything, read the current workspace state.

Required:

- HANDOFF.md
- ROADMAP.md

Phase 7C-4:
- analysis\phase7c4-loading-boundary\REPORT.md
- analysis\phase7c4-loading-boundary\phase7c5_readiness.md
- analysis\phase7c4-loading-boundary\unresolved.md
- analysis\phase7c4-loading-boundary\loading_contract.json
- analysis\phase7c4-loading-boundary\first_loading_request.json
- analysis\phase7c4-loading-boundary\selection_completion.md
- analysis\phase7c4-loading-boundary\periods.json
- analysis\phase7c4-loading-boundary\message_order.json
- analysis\phase7c4-loading-boundary\checkpoints\

Phase 7C-3 / 7C-2 / 7C-1 / 7B as needed:
- analysis\phase7c3-hero-confirm\REPORT.md
- analysis\phase7c2-hero-select\REPORT.md
- analysis\phase7c1-battle-bootstrap\REPORT.md
- analysis\phase7b-combat-login\REPORT.md

Also inspect:

- server\combat_gateway\
- server\dev_gateway\
- server\persistence\
- dev-overrides\
- current tests
- active recovered runtime source
- loading-related notify handlers
- combat_system.StartLoading
- load-visual / load-scene code
- opcode 486 / 227 / 487 paths
- map-init / NotifyInitMapVisual / opcode 409 path
- relevant descriptors and map data

Treat the current workspace as source of truth if anything in this prompt differs.

==================================================
CURRENT PROVEN STATE
==================================================

Phases 1–7C-4 are complete.

Current test status:

202 / 202 passing

All 190 tests that existed before Phase 7C-4 remain unchanged.

Persistent player:

aid = 2
role_guid = 2
region = 4

Current online path:

HallUI
→ Match
→ PvE Clash
→ Easy
→ Match
→ Accept

Current proven combat flow includes:

connect_server
→ CONNECTED
→ ConnectCombatSuccCb
→ PlayerLoginCombat
→ NotifyInitCombatGame 223
→ NotifyStartHeroSelect 1400
→ hero selection periods
→ human Captain America 1001 accepted and confirmed
→ all 9 AI selected and confirmed
→ FINAL_PREPARE
→ NotifyStartLoading 225
→ END period 1402
→ client enters online VS loading
→ NotifyPlayerLoadingPercent 486 [human_guid, 0]
→ STOP

No 227 response was sent.
No 487 completion was accepted.
No 409 map initialization was sent.
No 228 gameplay start was sent.
No battlefield entities or synchronization exist.

==================================================
PROVEN FINAL HERO STATE
==================================================

All ten members are confirmed.

Faction 1:
- human: 1001 Captain America
- AI: 1002 Iron Man
- AI: 1004 Hawkeye
- AI: 1018 Cloak & Dagger
- AI: 1013 Quicksilver

Faction 2:
- AI: 1001 Captain America
- AI: 1002 Iron Man
- AI: 1004 Hawkeye
- AI: 1018 Cloak & Dagger
- AI: 1013 Quicksilver

All AI are temporary CombatMembers.
No bot/player accounts or SQL rows exist.

==================================================
PROVEN LOADING ENTRY
==================================================

After all ten members confirm:

FINAL_PREPARE period 4:

[
  4,
  {
    left_duration:20000,
    exchange_hero_list:[],
    vote_left_duration:10000
  },
  1402
]

The full 20 seconds was used live.

Then source order is:

1. NotifyStartLoading 225
2. END period 5 via 1402

NotifyStartLoading 225:

S->C
gate 8
MessagePack:

[
  map_name,
  false,
  this_faction,
  225
]

For the current match:

map_name = pvp_5v5_match_pre_com
is_reconnect = false
this_faction = 1

225 causes:

- CombatGame.status = LOADING / 3
- client_step = LOADING / 4
- VS/loading UI
- local scene/resource loading

No roster/timestamp/readiness list is inside 225.

==================================================
CURRENT STARTING BOUNDARY
==================================================

The first genuine loading-side request was captured:

NotifyPlayerLoadingPercent
opcode 486
gate 7

[
  human_guid,
  0
]

It is:

- automatic
- per-player
- not a service RPC
- not user-triggered
- sent ~34 ms after 225 in the proven run

It was captured and left unanswered.

Source evidence from 7C-4 indicates:

- server mutates loading progress from 486
- progress is clamped to 99 before completion
- server then broadcasts NotifyLoadingPercent opcode 227
- later completion request is opcode 487
- map-init dependency comes after loading completion
- exact 409 contract/order is still not live-proven

==================================================
PHASE 7C-5 PURPOSE
==================================================

Complete the online loading state machine far enough to identify and prove the first map-initialization boundary.

Target:

captured 486
→ reconstruct and implement 486 handling
→ send source-backed 227 progress broadcast
→ observe real loading progress
→ trace/capture 487 loading completion
→ reconstruct and implement only the minimum source-backed completion handling
→ determine exact next map-init dependency
→ reconstruct opcode 409 contract and ordering
→ perform a bounded map-init attempt ONLY if sufficiently proven
→ capture the first post-409 dependency/state edge
→ STOP BEFORE entity spawning/gameplay start

Do NOT proceed to gameplay start 228 or continuous combat synchronization.

==================================================
SUCCESS DEFINITION
==================================================

Phase 7C-5 is complete when:

- 486 contract is fully traced and handled
- exact 227 contract is reconstructed and accepted by the client
- loading progress advances correctly in real runtime
- 487 completion request is captured and understood
- server-side loading-complete semantics are reconstructed
- all required readiness conditions are understood for this one-human + AI match
- exact first map-init dependency after completion is identified
- opcode 409 contract/order is reconstructed
- the client accepts the first map-init edge OR, if 409 itself is the next boundary, its exact contract is proven and captured
- no gameplay-start 228 is implemented
- no battlefield entity spawning is implemented beyond the minimum unavoidable effect of the proven 409 edge
- no movement/combat synchronization is implemented
- all historical tests remain passing

==================================================
PART A — SOURCE TRACE 486
==================================================

Trace NotifyPlayerLoadingPercent opcode 486 completely.

Determine:

- exact handler
- gate
- wrapper
- parameter order/types
- player/member identity validation
- allowed progress range
- clamping rules
- repeated-progress behavior
- monotonicity requirements
- whether regressions are allowed
- whether 100 is reserved for completion
- how AI progress is represented
- whether progress is stored per CombatMember or elsewhere
- whether broadcast occurs on every update

Do not infer from naming alone.

Classify:

CONFIRMED
INFERRED
UNKNOWN

==================================================
PART B — IMPLEMENT 486 HANDLING
==================================================

Validate:

- correct human GUID
- current combat session/allocation
- game status LOADING
- member belongs to current roster
- human/MAN member
- integer progress
- legal range
- no stale session
- no malformed duplicate wrapper

Mutate only temporary in-memory loading state.

Do not persist loading progress to PostgreSQL.

==================================================
PART C — RECONSTRUCT OPCODE 227
==================================================

Trace NotifyLoadingPercent opcode 227.

Determine:

- direction
- gate
- MessagePack wrapper
- per-member vs aggregate payload
- GUID representation: BIN / EXT47 / other
- progress field
- whether AI members are included
- whether updates are broadcast to all players
- whether progress is clamped before send
- whether 99 is special
- whether 100 is ever sent via 227
- whether it changes UI only or runtime state too

Add exact tests before live send.

==================================================
PART D — LIVE PROGRESS VALIDATION
==================================================

Use the real loading flow.

When 486 arrives:

- apply source-backed loading progress
- send only the proven 227 response/update
- verify client/runtime loading UI accepts it
- observe subsequent progress updates
- capture the exact sequence of 486 values
- record whether client reaches 99 naturally
- verify no traceback/crash
- verify hall/combat sockets remain healthy

Do not fake completion early.

==================================================
PART E — TRACE OPCODE 487
==================================================

Find the exact source path for loading completion opcode 487.

Determine:

- exact notification name
- gate
- wrapper
- parameters
- automatic vs explicit
- whether it carries GUID only or additional data
- prerequisite progress
- required game status
- per-player readiness semantics
- whether AI are already considered complete
- whether it immediately triggers map init
- whether all humans must complete
- reconnect differences

Capture the genuine live 487 before implementing its response path if possible.

==================================================
PART F — LOADING COMPLETION STATE
==================================================

Reconstruct the temporary server state transition for the human:

LOADING progress
→ LOADING COMPLETE / READY

Determine:

- exact stored status/flag
- whether progress becomes 100 internally
- whether 227 broadcasts final 100
- whether a distinct completion broadcast exists
- whether map init begins immediately when all required humans are complete
- whether AI are automatically 100/ready
- whether one-human + 9 AI means the human is the sole readiness blocker

Do not invent extra client acknowledgements.

==================================================
PART G — MAP-INIT DEPENDENCY AUDIT
==================================================

After 487, trace the exact original source continuation.

Determine the first required server-side map-init action.

Candidate known from prior work:

NotifyInitMapVisual
opcode 409

But do NOT assume 409 is immediately next until source confirms ordering.

Audit:

- loading completion handler
- all-loaded check
- map initialization scheduler
- visual init messages
- player data/entity setup
- any pre-409 notifications
- any map config/state generation
- any server tick initialization
- any spawn preparation

Build an ordered dependency map.

==================================================
PART H — RECONSTRUCT OPCODE 409
==================================================

If 409 is confirmed as the next map-init edge, fully reconstruct:

- exact notification name
- gate index
- MessagePack wrapper
- payload structure
- parameter order
- map GUID/name
- map configuration
- scene data
- entity/unit descriptors
- player/member data
- camp/faction info
- tick/time fields
- random seed if any
- reconnect flags
- BIN/EXT/INT/BOOL types
- client receiver
- resulting client visual/combat state

Do not guess opaque values.

Do not copy local-training 409 data unless the online source proves it is shared.

==================================================
PART I — BOUNDED 409 LIVE ATTEMPT
==================================================

Only if the contract is sufficiently source-proven and tests pass:

send the minimum valid 409 once.

Observe:

- client visual state
- CombatGame/client_step changes
- whether scene/map init begins
- whether hero entities are created locally
- next outgoing request
- next required server notification
- whether 228 becomes the next boundary

Do not continue automatically.

==================================================
PART J — HARD STOP BEFORE GAMEPLAY START / SPAWN
==================================================

Do NOT implement:

- gameplay start opcode 228
- continuous actor/entity spawning beyond unavoidable 409 receiver behavior
- movement
- frame/tick synchronization
- attacks
- skills
- damage
- buffs
- cooldowns
- minions
- jungle AI
- position replication
- reconciliation

If 409 immediately exposes 228 or another gameplay-start dependency:

capture it,
document it,
and STOP.

==================================================
PART K — AI LOADING
==================================================

Determine how AI loading state works.

Known 7C-4 source finding:
AI progress is set to 100 when loading begins.

Confirm:

- whether AI emit no 486/487
- whether they are always considered ready
- whether any 227 update for AI is required
- whether the client expects AI progress visuals
- whether AI readiness participates in all-loaded checks

Do not fabricate AI network traffic.

==================================================
PART L — TEMPORARY STATE MODEL
==================================================

Extend only in-memory state as proven.

Possible fields:

- per-member loading percent
- per-member loaded flag
- all-required-loaded flag
- loading start tick
- map-init state
- map-init-sent flag

Do not add SQL battle/loading state.

Disconnect must clear temporary state.

==================================================
PART M — LIVE ATTEMPT DISCIPLINE
==================================================

Suggested progression:

Attempt 1:
- reproduce 7C-4 loading
- handle 486
- send only proven 227
- observe real loading progression
- capture 487 if it occurs
- STOP if completion semantics remain unclear

Attempt 2:
- add proven 487 handling
- observe exact post-completion dependency
- capture next required map-init edge

Attempt 3 if needed:
- send only proven minimum 409
- capture first post-409 dependency
- STOP

Do not force extra attempts if fewer are sufficient.

For every attempt record:

- enabled responses
- loading percentages
- 227 broadcasts
- 487 capture
- readiness state
- map-init state
- exact blocker
- hypothesis
- exact change
- expected result
- actual result
- conclusion

Change one evidence-backed behavior at a time.

==================================================
PART N — TESTING
==================================================

All 202 existing tests must remain passing.

Add focused tests for:

- 486 decoding
- player/session validation
- progress range/clamping
- monotonic loading state
- duplicate/repeated progress
- 227 encoding
- GUID/member encoding
- AI loading=100 semantics
- 487 decoding
- completion validation
- all-loaded gating
- map-init dependency ordering
- 409 encoding
- malformed map-init payload rejection
- duplicate 409 prevention
- disconnect cleanup
- no SQL persistence
- hall/combat stream independence

Run the FULL suite before every new live response behavior.

Do not modify historical fixtures merely to make new code pass.

==================================================
PART O — ARCHITECTURE
==================================================

Prefer keeping loading work in:

server\combat_gateway\loading.py

If map-init needs a new module, keep it separate, e.g.:

server\combat_gateway\map_init.py

Do not dump map-init logic into gateway.py/server.py.

Keep separate:

- transport
- session
- battle bootstrap
- roster
- hero selection
- loading
- map initialization
- future gameplay start
- future synchronization

==================================================
PART P — NATIVE / GHIDRA
==================================================

Use active recovered Python first.

Use matched ARM64 only if blocked by:

- native-generated 409 payload
- hidden map-init descriptor
- native state transition
- opaque tick/seed/token
- unexplained crash

Do not broadly reverse libclient.

If HIGH reasoning genuinely cannot resolve an essential ambiguity,
checkpoint exact evidence before escalating to EXTRA HIGH.

==================================================
PART Q — DATABASE SAFETY
==================================================

Do not reset PostgreSQL.

Do not create new human or AI accounts.

Do not persist:

- loading progress
- ready state
- map-init state
- battle state

to player profile/progression.

Take before/after DB snapshots.

Expected:

- same account/player
- same profile
- same timestamps
- same migrations

==================================================
PART R — PRIVACY
==================================================

Continue existing privacy rules.

Do not publish:

- device UDID
- guest credential
- DB secrets
- SDK secrets
- raw tokens

Raw captures/logs/screenshots belong under ignored/private paths.

Run the existing secret audit before completion.

==================================================
PART S — STOP CONDITIONS
==================================================

Do NOT stop for:

- one more traceable 486 field
- 227 encoding
- loading percentage bookkeeping
- 487 decoding
- one source-backed readiness flag
- exact all-loaded logic
- source-traceable 409 fields
- normal test failures

Solve those autonomously.

STOP successfully when:

- 486/227 loading progress works live
- 487 completion is captured and handled
- the exact first map-init dependency is proven
- 409 contract/order is reconstructed
- if safe and source-backed, the client accepts the first 409 edge
- first post-409 dependency/state edge is captured
- gameplay start / 228 has NOT been implemented
- no continuous combat synchronization exists

STOP early only for a genuine major blocker:

- essential map-init data is opaque/server-only and cannot be derived
- native transformation is required and unresolved
- binary patch becomes necessary
- persistent unexplained crash/corruption
- proceeding necessarily requires gameplay synchronization

==================================================
PART T — ARTIFACTS
==================================================

Create:

D:\projects\superwar\analysis\phase7c5-map-init-boundary\

Suggested:

REPORT.md

checkpoints\
    01-loading-progress.md
    02-loading-complete.md
    03-map-init-dependency.md
    04-map-init-contract.md
    05-post-map-init-boundary.md

Also maintain where useful:

loading_progress_contract.json
loading_complete_contract.json
loading_state_map.md
map_init_dependencies.md
map_init_contract.json
first_post_map_init.json
message_order.json
attempts.json
tests.json
phase7c6_readiness.md
unresolved.md
cleanup.json

Raw/private evidence must remain ignored.

==================================================
PART U — CLEANUP
==================================================

After testing:

- stop client
- stop hall gateway
- stop combat gateway
- stop watchers
- stop project PostgreSQL if consistent with current workflow
- retain database
- retain guest credential
- restore staged overrides
- verify original hashes
- verify development ports are free
- preserve publishable evidence
- run secret audit

Do not remove unrelated/pre-existing files.

==================================================
PART V — DOCUMENTATION
==================================================

If Phase 7C-5 completes, update:

- HANDOFF.md
- ROADMAP.md
- combat gateway README

Document:

- exact 486 contract
- exact 227 contract
- observed loading-progress sequence
- exact 487 contract
- all-loaded semantics
- AI loading behavior
- exact map-init dependency order
- exact 409 contract
- resulting client state
- first post-409 dependency
- exact Phase 7C-6 starting boundary

==================================================
FINAL REPORT
==================================================

At completion or genuine blocker report:

- whether Phase 7C-5 is complete
- live attempt count
- exact 486 request contract
- exact 227 response/broadcast contract
- live loading-percent sequence
- exact 487 completion contract
- human/AI readiness semantics
- all-loaded condition
- exact map-init dependency chain
- opcode 409 contract
- whether 409 was sent live
- resulting client UI/runtime state
- first post-409 dependency/request
- exact stop boundary
- what is CONFIRMED / INFERRED / UNKNOWN
- test totals
- historical regression status
- DB integrity status
- changed/new files
- checkpoints/artifacts
- secret audit result
- cleanup status
- exact recommended Phase 7C-6 starting task

Do NOT proceed into gameplay start 228, battlefield simulation, movement, or combat synchronization.
