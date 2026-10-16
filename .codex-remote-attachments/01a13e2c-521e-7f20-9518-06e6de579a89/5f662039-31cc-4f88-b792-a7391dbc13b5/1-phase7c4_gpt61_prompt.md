You are continuing the MARVEL Super War revival project.

Workspace:
D:\projects\superwar

PHASE 7C-4 — AUTHORITATIVE HERO LOCK, AI PICKS, SELECTION COMPLETION + LOADING BOUNDARY

Primary model:
GPT-6.1 Sol

Recommended reasoning effort:
HIGH

Use EXTRA HIGH only if the source/runtime evidence becomes genuinely ambiguous around:
- AI selection scheduling/order,
- authoritative confirmation state,
- selection-period completion,
- FINAL_PREPARE / END transition,
- or the first loading contract.

You own this milestone.

Work autonomously through minor and medium blockers.
Do not broaden into map initialization, entity spawning, movement, frame sync, skills, damage, AI gameplay, or full combat.

==================================================
READ FIRST
==================================================

Before modifying anything, read the current workspace state.

Required:

- HANDOFF.md
- ROADMAP.md

Phase 7C-3:
- analysis\phase7c3-hero-confirm\REPORT.md
- analysis\phase7c3-hero-confirm\phase7c4_readiness.md
- analysis\phase7c3-hero-confirm\unresolved.md
- analysis\phase7c3-hero-confirm\selection_state_map.md
- analysis\phase7c3-hero-confirm\period_contract.json
- analysis\phase7c3-hero-confirm\select_request.json
- analysis\phase7c3-hero-confirm\select_update.json
- analysis\phase7c3-hero-confirm\confirm_request.json
- analysis\phase7c3-hero-confirm\ai_selection_policy.md
- analysis\phase7c3-hero-confirm\message_order.json
- analysis\phase7c3-hero-confirm\checkpoints\

Phase 7C-2 / 7C-1 / 7B as needed:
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
- hero_select_system
- hero selection notify handlers
- combat_system.StartLoading path
- FINAL_PREPARE / END period logic
- aitrain selection config
- AI hero-selection source
- loading-related opcodes / client handlers
- relevant descriptors

Treat the current workspace as source of truth if anything in this prompt differs.

==================================================
CURRENT PROVEN STATE
==================================================

Phases 1–7C-3 are complete.

Current test status:

190 / 190 passing

All 169 tests that existed before Phase 7C-3 remain unchanged.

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

Current proven combat path:

connect_server
→ connect_reply CONNECTED
→ ConnectCombatSuccCb
→ PlayerLoginCombat
→ NotifyInitCombatGame 223
→ NotifyStartHeroSelect 1400
→ NotifyUpdatePeriod 1402 WAITING
→ NotifyUpdatePeriod 1402 SELECT_HERO
→ user selects Captain America
→ NotifyPlayerSelectHero 1452
→ server applies hero 1001
→ NotifySelectHero 1405
→ real client shows Captain America selected
→ original Lock Hero button
→ NotifyPlayerConfirmSelectHero 1453
→ STOP

No authoritative confirmation acknowledgement has been sent.
No AI hero pick has been applied.
No selection completion has occurred.
No loading has started.
No map initialization, spawning or synchronization exists.

==================================================
PROVEN ROSTER
==================================================

Roster:

- 1 existing real human
- 4 allied AI
- 5 enemy AI
- 10 CombatMembers total

AI:

- temporary ai_fill_* GUIDs
- no PlayerAvatar
- no SQL accounts
- no credentials
- no hero ownership
- no profile/social state

Client generates no additional online participants.

==================================================
PROVEN HERO-SELECTION STATE
==================================================

StartHeroSelect:

1400 initial payload:
- select_id = aitrain
- select_type = NORMAL / 1
- select_period = NONE / 0
- public pool = 91
- temporary human permissions = 87

Period activation:

NotifyUpdatePeriod 1402:

WAITING:
[1, {left_duration:0}, 1402]

SELECT_HERO:
[
  3,
  {
    left_duration:45000,
    active_player_list:[all 10 roster GUIDs]
  },
  1402
]

All ordinary Python2 strings / named keys use MessagePack BIN where required.

1402 is one-way.

Server-side member state after SELECT_HERO begins:

- all 10 members status = SELECT / 1
- all active
- hero = 0 initially

==================================================
PROVEN HUMAN PICK
==================================================

Client request:

NotifyPlayerSelectHero
opcode 1452
gate 7

[
  human_guid,
  1001,
  false,
  1452
]

The server validates session/member/period/availability/duplicates and stores:

- human hero = 1001
- human status remains SELECT / 1
- hero_info = {}

Then sends:

NotifySelectHero
opcode 1405
gate 8

[
  EXT47(human_guid),
  {
    select_hero:1001,
    select_status:1,
    hero_info:{}
  },
  1405
]

The real client accepted this:

- Captain America 3D model shown
- selected tile shown
- team portrait updated
- Lock Hero button shown
- runtime human CombatMember hero=1001/status=1

No SQL/profile/ownership state changed.

==================================================
PROVEN LOCK REQUEST / CURRENT STARTING BOUNDARY
==================================================

Original Lock Hero button emitted:

NotifyPlayerConfirmSelectHero
opcode 1453
gate 7

[
  human_guid,
  1001,
  true,
  1453
]

This request was captured and validated but LEFT UNANSWERED.

The client optimistically changed visible controls, but its authoritative runtime member status remained SELECT / 1 because the server did not send the confirmation acknowledgement.

Source reconstruction confirms:

- true confirm changes authoritative member status to CONFIRM / 2
- server emits NotifyConfirmSelectHero opcode 1406
- all active members confirmed, or SELECT_HERO expiry, finishes selection
- source can auto-select/confirm remaining members on expiry
- aitrain FINAL_PREPARE = 20 seconds
- END invokes combat_system.StartLoading
- StartLoading leads to loading notification opcode 225

No 1406 / FINAL_PREPARE / END / 225 has been implemented live.

==================================================
PHASE 7C-4 PURPOSE
==================================================

Complete the source-backed hero-selection state machine far enough to enter the real loading subsystem, while stopping before map initialization/spawning.

Target:

captured human 1453
→ validate authoritative confirmation
→ set human CONFIRM / 2
→ send source-backed 1406
→ prove client/runtime authoritative lock
→ implement only required temporary AI picks + confirmations
→ complete SELECT_HERO
→ traverse source-backed FINAL_PREPARE / END behavior
→ reconstruct the first loading edge
→ send minimum valid loading bootstrap if source-supported
→ real client enters the loading subsystem
→ capture the FIRST genuine loading-side client request / state edge
→ STOP BEFORE map initialization / spawning

Do NOT continue into map initialization 409 or gameplay start 228.

==================================================
SUCCESS DEFINITION
==================================================

Phase 7C-4 is complete when:

- captured 1453 is authoritatively accepted
- exact 1406 contract is reconstructed and sent
- human runtime status becomes CONFIRM / 2
- real client reflects an authoritative locked hero, not merely optimistic UI
- required AI hero picks are generated from source-backed aitrain policy
- required AI confirmations/locks are represented correctly
- all 10 roster members reach the state needed to complete hero selection
- selection completion path is reconstructed
- FINAL_PREPARE / END semantics are understood enough to proceed correctly
- exact loading opcode 225 contract is reconstructed
- the real client enters the loading subsystem/state
- first genuine loading-side request/state edge is captured and documented
- map initialization 409 is NOT implemented
- gameplay start 228 is NOT implemented
- no entity spawn or combat synchronization is implemented
- all historical tests remain passing

==================================================
PART A — SOURCE TRACE 1453 → 1406
==================================================

Trace the full active source path for the captured human confirmation request.

Determine:

- exact handler name
- request validation
- required select period
- required member status
- hero equality check
- is_confirm=True semantics
- cancellation/unconfirm path
- authoritative status mutation
- NotifyConfirmSelectHero sender
- exact 1406 payload
- whether hero_info or cosmetics are included
- whether 1406 is per-member or global
- whether it changes period state
- whether it triggers immediate completion checks

Use normalized bytecode where decompiler control flow is suspicious.

Do not infer from opcode numbering.

Classify:

CONFIRMED
INFERRED
UNKNOWN

==================================================
PART B — IMPLEMENT AUTHORITATIVE HUMAN LOCK
==================================================

Validate the real 1453:

- correct human GUID
- hero ID exactly equals accepted hero 1001
- is_confirm = true
- current select period = SELECT_HERO
- human is active
- current server member status = SELECT / 1
- hero is already selected
- session/allocation/map/member ownership all match

Then mutate ONLY temporary combat-selection state:

human status:
SELECT / 1
→ CONFIRM / 2

Do not persist:
- hero ownership
- selected hero
- progression
- loadout
- cosmetics

to PostgreSQL.

==================================================
PART C — RECONSTRUCT AND SEND 1406
==================================================

Fully reconstruct NotifyConfirmSelectHero opcode 1406.

Determine:

- gate index
- MessagePack wrapper
- use of EXT47 vs BIN GUID
- exact fields
- authoritative member status
- hero ID if present
- hero_info if present
- confirmation boolean if present
- lock/cancel semantics
- wire types
- one-way behavior

Do not assume 1406 mirrors 1405.

Add exact tests before live send.

==================================================
PART D — VERIFY AUTHORITATIVE CLIENT LOCK
==================================================

After 1406, verify BOTH UI and runtime.

Required evidence:

- client member status = CONFIRM / 2
- hero remains 1001
- selection period remains coherent
- UI shows locked/confirmed state
- no exception / traceback
- no accidental loading yet unless source completion conditions are met
- hall and combat connections remain healthy
- roster remains 10 members
- PostgreSQL unchanged

Do not treat optimistic Lock Hero UI alone as proof.

==================================================
PART E — AI HERO PICK POLICY
==================================================

Phase 7C-3 source findings:

- AI pool = benefitaihero ∩ public pool
- ordinary PvE AI selection is server-owned
- AI selection is scheduled after entering SELECT_HERO
- initial delays approximately 2–5 seconds
- later re-pick / confirmation timers exist
- remaining lane coverage influences picks
- core randomness is used
- same-faction duplicate restrictions apply
- opposite-faction duplicates may be allowed by aitrain

Audit the exact minimum behavior needed to complete this bounded match.

Determine:

- whether all 9 AI must receive heroes
- whether allied + enemy AI use identical logic
- lane/position constraints
- hero eligibility
- duplicate rules
- whether skins/cosmetics are required
- status sequence SELECT → CONFIRM
- whether 1405 + 1406 are reused for AI
- whether AI updates are broadcast individually
- whether timers must be reproduced exactly or can be represented deterministically for development

Do NOT implement general AI gameplay.

==================================================
PART F — DETERMINISTIC / TESTABLE AI PICKS
==================================================

For development reproducibility:

prefer a deterministic selection strategy that obeys the source-backed constraints.

This is acceptable if:

- source permits any member of the valid AI pool under its constraints
- no proprietary server seed parity is required for client acceptance
- deterministic choices are documented as replacement-server policy, not claimed as original production randomness

Do NOT claim exact parity with original random scheduling if unavailable.

Do NOT persist AI hero choices.

==================================================
PART G — APPLY AI SELECTION + LOCKS
==================================================

Implement only the minimum source-backed temporary AI selection state needed for this match.

For each AI as required:

- choose valid hero
- ensure same-faction duplicate rules
- mutate temporary member hero
- mutate selection status
- emit exact source-backed client updates if required
- confirm/lock according to original state machine

If the client requires per-member 1405/1406 broadcasts, send them in source-supported order.

Avoid artificial bulk shortcuts unless the original protocol supports them.

==================================================
PART H — SELECTION COMPLETION
==================================================

Trace the exact completion condition.

Determine:

- all active members confirmed?
- expiry fallback?
- any WAITING or intermediate transition?
- how SELECT_HERO exits
- exact period/state transition after all confirmed
- whether active_player_list changes
- whether any completion notification is sent before FINAL_PREPARE
- whether hero selection UI closes immediately or at period boundary

Do not simply force END state.

Reproduce the smallest real state progression.

==================================================
PART I — FINAL_PREPARE
==================================================

Source indicates:

FINAL_PREPARE = period 4
aitrain duration = 20 seconds

Audit:

- entry function
- opcode used to notify period
- exact payload
- active-player list semantics
- whether 20 seconds is mandatory
- whether any AI/cosmetic finalization occurs
- whether the client needs the full 20s live duration
- whether a shorter dev duration is source-supported

Prefer exact source duration unless a clearly supported development-safe shortcut exists.

Do not invent a zero-duration FINAL_PREPARE merely for speed.

==================================================
PART J — END → STARTLOADING
==================================================

Trace:

FINAL_PREPARE
→ END / period 5
→ combat_system.StartLoading
→ first loading notification

Determine:

- exact completion trigger
- END notification if any
- StartLoading call
- exact loading opcode 225 name
- gate index
- MessagePack structure
- required fields
- roster payload
- hero assignments
- map identity
- loading timer
- player readiness state
- client handler/state transition
- whether 225 alone opens loading UI

Do not assume 225 payload from local Hero Training.

Trace the ONLINE path.

==================================================
PART K — LOADING OPCODE 225
==================================================

Fully reconstruct the minimum source-backed 225 contract.

Determine:

- exact notification name
- wrapper
- parameter order
- required fields
- member/player representations
- hero/skin data
- map/mode data
- timestamps/ticks
- load-state fields
- BIN / EXT / INT / BOOL behavior

Add tests before live use.

==================================================
PART L — FIRST BOUNDED LOADING ATTEMPT
==================================================

After source trace and tests:

perform one bounded live attempt that:

- reaches authoritative human lock
- completes required AI selections/locks
- completes hero-selection periods
- sends the proven loading bootstrap
- verifies the real client enters loading

Observe:

- UI
- visual state
- CombatGame status
- member heroes
- first outgoing loading request
- timeouts/retries
- any immediate next server dependency

Do not automatically answer the next loading request.

==================================================
PART M — CAPTURE THE FIRST LOADING-SIDE REQUEST
==================================================

Once loading begins:

capture the FIRST genuine client request/action belonging to loading.

Determine:

- method / opcode
- gate / service route
- parameters
- automatic vs user-driven
- whether per-player
- whether progress or ready/completion
- expected server response
- exact next boundary

This is the intended successful stop point.

==================================================
PART N — HARD STOP BEFORE MAP INIT / SPAWN
==================================================

Do NOT implement:

- NotifyInitMapVisual / opcode 409
- actor/entity spawn
- hero entity creation in the battlefield
- minion/jungle spawn
- gameplay start / opcode 228
- movement
- frame/tick synchronization
- attacks
- skills
- damage
- buffs
- cooldowns
- combat AI behavior
- position replication
- reconciliation

If 225 immediately exposes 409 or another map-init request:

capture it,
document it,
and STOP.

==================================================
PART O — TEMPORARY STATE MODEL
==================================================

Keep temporary state in memory.

Possible fields if proven:

- current select period
- period deadline
- active member set
- each member selected hero
- each member select status
- AI pick source/policy
- confirmation state
- final-prepare state
- loading state
- loading-ready members

Do not persist battle/selection/loading state to PostgreSQL.

Disconnect should clear temporary state.

==================================================
PART P — LIVE ATTEMPT DISCIPLINE
==================================================

Suggested progression:

Attempt 1:
- reproduce 7C-3
- accept captured human 1453
- send only proven 1406
- verify authoritative human lock

Attempt 2:
- add deterministic source-valid AI picks / locks
- verify all 10 members complete selection
- stop before loading if period-completion behavior remains uncertain

Attempt 3:
- add proven completion / FINAL_PREPARE progression
- audit transition into END / StartLoading

Attempt 4 if needed:
- send proven 225
- capture first loading-side client request
- STOP

Do not force four attempts if fewer are sufficient.

For every attempt record:

- enabled responses
- human state
- AI hero/status state
- period
- timers
- incoming/outgoing messages
- exact blocker
- hypothesis
- exact change
- expected result
- actual result
- conclusion

Change one evidence-backed behavior at a time.

==================================================
PART Q — TESTING
==================================================

All 190 existing tests must remain passing.

Add focused tests for:

- 1453 validation
- human SELECT → CONFIRM
- 1406 encoding
- duplicate confirmation
- cancellation behavior if relevant
- wrong hero / GUID / member rejection
- AI hero-pool filtering
- same-faction duplicate restrictions
- deterministic AI picker
- AI member temporary mutation
- AI 1405/1406 updates if required
- all-members-confirmed completion
- period transition
- FINAL_PREPARE contract
- END transition
- 225 encoding
- loading state creation
- first loading-request decoding
- malformed traffic
- disconnect cleanup
- no SQL persistence
- hall/combat zlib independence

Run the FULL suite before every new live response behavior.

Do not modify historical fixtures merely to make new code pass.

==================================================
PART R — ARCHITECTURE
==================================================

Keep modules separated.

Prefer extending:

server\combat_gateway\hero_select.py

and adding a dedicated loading module only if justified, e.g.:

server\combat_gateway\loading.py

Do not put everything into gateway.py/server.py.

Keep separate:

- transport
- session
- battle bootstrap
- roster
- hero selection
- loading
- future map init/spawn
- future synchronization

==================================================
PART S — NATIVE / GHIDRA
==================================================

Use active recovered Python first.

Use matched ARM64 only if blocked by:

- hidden period/state transform
- native notify decode
- opaque loading payload
- native-generated value required for 225
- unexplained crash

Do not broadly reverse libclient.

If HIGH reasoning genuinely cannot resolve an essential ambiguity,
checkpoint exact evidence before escalating to EXTRA HIGH.

==================================================
PART T — DATABASE SAFETY
==================================================

Do not reset PostgreSQL.

Do not create new human players.

Do not create AI accounts.

Do not persist:

- selected hero
- AI picks
- confirmation state
- loading state

as ownership/profile/progression.

Take before/after DB snapshots.

Expected:

- same account/player
- same profile
- same timestamps
- same migrations

==================================================
PART U — PRIVACY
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
PART V — STOP CONDITIONS
==================================================

Do NOT stop for:

- one more traceable 1406 field
- deterministic source-valid AI hero selection
- one more AI update
- ordinary period/timer bugs
- all-members-confirmed bookkeeping
- source-traceable FINAL_PREPARE details
- source-traceable 225 fields
- normal test failures
- first loading-side request decoding

Solve those autonomously.

STOP successfully when:

- human 1453 is accepted
- 1406 authoritatively locks Captain America
- required AI heroes/locks are completed
- selection periods complete correctly
- source-backed loading bootstrap 225 is accepted
- real client enters loading
- first genuine loading-side client request/state edge is captured
- map initialization/spawn has NOT begun

STOP early only for a genuine major blocker:

- essential loading value is opaque/server-only and cannot be derived
- native transformation is required and unresolved
- binary patch becomes necessary
- persistent unexplained crash/corruption
- proceeding necessarily requires map initialization/spawning/synchronization

==================================================
PART W — ARTIFACTS
==================================================

Create:

D:\projects\superwar\analysis\phase7c4-loading-boundary\

Suggested:

REPORT.md

checkpoints\
    01-human-confirm.md
    02-ai-selection.md
    03-selection-complete.md
    04-loading-contract.md
    05-first-loading-request.md

Also maintain where useful:

confirm_contract.json
ai_pick_policy.md
ai_picks.json
selection_completion.md
periods.json
loading_contract.json
first_loading_request.json
message_order.json
attempts.json
tests.json
phase7c5_readiness.md
unresolved.md
cleanup.json

Raw/private evidence must remain ignored.

==================================================
PART X — CLEANUP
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
PART Y — DOCUMENTATION
==================================================

If Phase 7C-4 completes, update:

- HANDOFF.md
- ROADMAP.md
- combat gateway README

Document:

- exact 1453 validation
- exact 1406 contract
- authoritative human CONFIRM state
- AI hero-pick policy
- deterministic replacement-server AI behavior
- AI lock/update contracts
- hero-selection completion condition
- FINAL_PREPARE / END progression
- exact 225 loading contract
- resulting client loading state
- first loading-side request
- exact Phase 7C-5 boundary

==================================================
FINAL REPORT
==================================================

At completion or genuine blocker report:

- whether Phase 7C-4 is complete
- live attempt count
- exact 1453 request validation
- exact 1406 contract
- UI/runtime evidence of authoritative human lock
- AI hero-selection policy
- actual AI heroes chosen
- AI update/lock messages
- all-member final selection state
- period progression
- FINAL_PREPARE / END behavior
- loading opcode 225 contract
- exact live message order
- resulting UI / visual / CombatGame state
- first genuine loading-side client request/state edge
- exact stop boundary
- what is CONFIRMED / INFERRED / UNKNOWN
- test totals
- historical regression status
- DB integrity status
- changed/new files
- checkpoints/artifacts
- secret audit result
- cleanup status
- exact recommended Phase 7C-5 starting task

Do NOT proceed into map initialization, entity spawning, gameplay start, or combat synchronization.
