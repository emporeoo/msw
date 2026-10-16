You are continuing the MARVEL Super War revival project.

Workspace:
D:\projects\superwar

PHASE 7C-3 — HERO SELECTION PERIOD, ACCEPTANCE, CONFIRMATION / LOCK

Primary model:
GPT-6.1 Sol

Reasoning effort:
HIGH

Escalate to EXTRA HIGH only if a genuine ambiguity appears around native selection state, hidden confirmation semantics, or an opaque server-owned field that cannot be resolved from active source/runtime evidence.

You own this milestone.

Work autonomously through minor and medium blockers.
Do not broaden into loading, battlefield entry, entity spawning, movement, combat sync, skills, damage, AI behavior, or full combat.

==================================================
READ FIRST
==================================================

Before modifying anything, read the current workspace state.

Required:

- HANDOFF.md
- ROADMAP.md

Phase 7C-2:
- analysis\phase7c2-hero-select\REPORT.md
- analysis\phase7c2-hero-select\phase7c3_readiness.md
- analysis\phase7c2-hero-select\unresolved.md
- analysis\phase7c2-hero-select\roster_model.md
- analysis\phase7c2-hero-select\ai_policy.md
- analysis\phase7c2-hero-select\hero_select_info.json
- analysis\phase7c2-hero-select\hero_availability.md
- analysis\phase7c2-hero-select\first_selection_request.json
- analysis\phase7c2-hero-select\checkpoints\

Phase 7C-1 / 7B as needed:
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
- selection notify handlers
- aitrain config
- hero selection UI/controller code
- relevant descriptors/opcodes

Treat the workspace as source of truth if anything in this prompt differs.

==================================================
CURRENT PROVEN STATE
==================================================

Phases 1–7C-2 are complete.

Current test status:

169 / 169 passing

All 156 tests that existed before Phase 7C-2 remain unchanged.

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

Current combat path:

connect_server
→ connect_reply CONNECTED
→ ConnectCombatSuccCb
→ RequestCombatServerTime
→ PlayerLoginCombat
→ NotifyInitCombatGame opcode 223
→ NotifyStartHeroSelect opcode 1400
→ SELECTHERO
→ user clicks Captain America
→ NotifyPlayerSelectHero opcode 1452
→ STOP

No selection acknowledgement was sent.
No hero lock / confirmation completed.
No loading started.
No combat synchronization exists.

==================================================
PROVEN ROSTER / HERO SELECT STATE
==================================================

Roster:

- 1 existing real human
- 4 allied AI
- 5 enemy AI
- 10 CombatMembers total
- client generates no additional participants

AI:

- temporary ai_fill_* GUIDs
- CombatMembers only
- no persistent PlayerAvatar
- no PostgreSQL account/player
- no credentials
- no ownership/profile/social state

Human:

- faction 1
- slot / position derived from accepted roster
- existing persistent identity retained

Online aitrain hero selection:

- select_id = aitrain
- select_type = NORMAL / 1
- initial select_period = NONE / 0
- hero pool = 91
- temporary human selection permissions = 87
- no permanent ownership granted
- AI hero picks remain server-owned

==================================================
PROVEN NOTIFYSTARTHEROSELECT
==================================================

S->C:

IGateClient.notify_message
gate index = 8
opcode = 1400

MessagePack:

[hero_select_info, 1400]

Keys / strings requiring Python2 str semantics use BIN.

This moves the client:

INITCOMBAT 2
→ SELECTHERO 3

The original hero catalogue opens successfully.

==================================================
PROVEN FIRST PLAYER ACTION
==================================================

User clicked Captain America.

Client emitted:

NotifyPlayerSelectHero
opcode = 1452

C->S
gate 7
IGateSvr.notify_message

Parameters:

[
  human_guid,
  1001,
  false,
  1452
]

Meaning:

- current human combat member GUID
- hero 1001 = Captain America
- auto_confirm = false
- opcode 1452

This request was captured and validated but deliberately NOT acknowledged.

==================================================
NEXT PROVEN SOURCE BOUNDARY
==================================================

Phase 7C-2 established the next intended sequence:

1. activate the original selection period using opcode 1402
2. move selection/member state into SELECT_HERO
3. accept the captured 1452 selection request
4. send the source-backed 1405 PackSelectHeroInfo acknowledgement/update
5. trace the confirmation/lock path
6. likely capture the first 1453 confirmation/lock request
7. STOP BEFORE loading opcode 225

No 1402 / 1405 / 1453 / 225 has been implemented yet.

==================================================
PHASE 7C-3 PURPOSE
==================================================

Make the original hero-selection state machine genuinely active, accept one real human hero pick, propagate the accepted state back to the client, and trace the confirmation/lock flow.

Target:

existing SELECTHERO screen
→ source-trace period activation
→ send opcode 1402
→ client/member enters SELECT_HERO state
→ user selects Captain America
→ receive opcode 1452
→ validate and apply selection in temporary in-memory state
→ send source-backed opcode 1405 update/acknowledgement
→ real client visibly/statefully accepts Captain America
→ trace first confirmation/lock action
→ capture first genuine confirmation request, likely opcode 1453
→ STOP

Do NOT start loading.

==================================================
SUCCESS DEFINITION
==================================================

Phase 7C-3 is complete when:

- original hero-selection period/state machine is correctly activated
- exact opcode 1402 contract is reconstructed
- human becomes eligible to select
- real 1452 Captain America request is accepted
- server applies hero 1001 to the correct temporary CombatMember/selection state
- exact opcode 1405 contract is reconstructed and sent
- client accepts/displays the selected hero state
- confirmation/lock flow is traced
- first real confirmation/lock request is captured and understood
- loading is NOT started
- NotifyStartLoading opcode 225 is NOT implemented
- no battlefield/map spawn/synchronization is implemented
- all historical tests remain passing

==================================================
PART A — SOURCE TRACE THE HERO-SELECTION STATE MACHINE
==================================================

Trace the complete active source path around:

- StartHeroSelect
- period activation
- SELECT_HERO period
- WAITING period
- member selection status
- human selection eligibility
- NotifyPlayerSelectHero
- selection application
- PackSelectHeroInfo
- NotifySelectHeroInfo / equivalent callback
- confirmation / lock action
- auto-confirm
- timer behavior
- AI selection timing
- transition toward loading

Determine exact ordering.

Do NOT infer state order from opcode numbers.

Classify findings:

CONFIRMED
INFERRED
UNKNOWN

==================================================
PART B — OPCODE 1402 PERIOD ACTIVATION
==================================================

Fully reconstruct the server notification that activates the real selection period.

Determine:

- exact notification name
- opcode = 1402
- gate index
- MessagePack wrapper
- parameters
- period enum/value
- player/member status changes
- timer fields
- whether timestamps/deadlines are absolute or relative
- AI period behavior
- whether roster member state is sent with it
- whether this is one-way
- resulting client visual/selection state

Use the smallest source-supported values.

Do not invent arbitrary long timers if source defines a period.

Add tests before live use.

==================================================
PART C — VERIFY THE CLIENT IS ACTUALLY SELECTABLE
==================================================

After 1402, confirm live that:

- visual remains SELECTHERO
- select_period is SELECT_HERO
- human member has correct active selection status
- Captain America remains available
- original UI accepts user input
- no traceback/crash appears

Do not count an open catalogue alone as success.

The client must genuinely be in the source-supported selectable period.

==================================================
PART D — ACCEPT OPCODE 1452
==================================================

When the user selects Captain America, validate:

- opcode 1452
- correct human GUID
- hero ID 1001
- auto_confirm false
- session owns the member
- member belongs to active roster
- member is human
- current select period allows selection
- hero is in current availability pool
- same-faction duplicate rules are respected
- hero is not invalid/banned
- current selection state allows the update

Do not modify PostgreSQL ownership.

Apply the selection only to temporary in-memory hero-selection / combat state.

==================================================
PART E — OPCODE 1405 ACKNOWLEDGEMENT / UPDATE
==================================================

Trace and reconstruct the exact source-backed message that informs the client the pick was accepted.

Phase 7C-2 identifies opcode 1405 PackSelectHeroInfo as the next acknowledgement/update.

Determine:

- exact notification name
- gate index
- wrapper
- payload structure
- member GUID
- hero ID
- member selection status
- faction/slot if present
- auto-confirm/lock state if present
- skin/default cosmetic fields if present
- timer / selection period fields if present
- whether payload is one member or whole selection model
- BIN vs INT vs BOOL wire types

Do not overpopulate optional state.

Send only the minimum contract proven by source.

==================================================
PART F — VERIFY REAL CLIENT ACCEPTANCE
==================================================

After 1405 verify:

- Captain America is visibly/statefully selected for the human
- observer state reflects hero 1001
- no exception/traceback
- selection state remains coherent
- roster remains 10 members
- AI remain temporary
- hall connection remains intact
- combat zlib remains valid
- no DB state changes

If client visually changes selection but internal state does not, do NOT call that success.

Verify both UI and runtime state.

==================================================
PART G — AI PICKS
==================================================

Source already shows AI picks are server-owned.

Audit when AI selection actually occurs relative to:

- 1402 period activation
- human selection
- 1405 update
- confirmation
- period completion

Do not implement generalized AI behavior.

If source requires AI hero assignment during this exact selection edge:

- reproduce only the source-backed hero-pick policy needed to make the selection state valid
- use temporary state
- respect duplicate/lane/pool restrictions
- document any randomness

Prefer deterministic testing even if runtime selection can be random.

If AI picks are not required before capturing the human confirmation request, defer them.

==================================================
PART H — CONFIRMATION / LOCK FLOW
==================================================

Trace the user-facing confirmation behavior after the accepted pick.

Determine:

- exact UI action
- whether clicking hero once selects and another button confirms
- whether double-click / auto_confirm changes flow
- exact outgoing request
- likely opcode 1453
- payload shape
- whether it carries GUID, hero ID, skin, or only member state
- whether it is user-triggered or automatic
- selection status required before sending
- expected server response
- whether acknowledgement would transition toward loading

Capture the first genuine confirmation/lock request.

Do not assume 1453 until confirmed by source/live capture.

==================================================
PART I — STOP BEFORE CONFIRMATION ACK IF IT STARTS LOADING
==================================================

If acknowledging the first confirmation request would immediately:

- complete hero selection
- transition periods
- send NotifyStartLoading 225
- enter loading
- trigger map initialization

then STOP after capturing and fully documenting the confirmation request.

Do not acknowledge it merely to make progress.

The intended Phase 7C-3 stop boundary is:

"real hero pick accepted + first confirmation/lock request captured"

not:

"loading started"

==================================================
PART J — DO NOT IMPLEMENT LOADING
==================================================

Absolutely do NOT implement:

- NotifyStartLoading opcode 225
- loading progress
- loading-complete requests
- map init opcode 409
- entity spawn
- game start opcode 228
- battlefield UI
- frame synchronization
- movement
- skills
- attacks
- damage
- buffs
- minions
- AI gameplay

Those belong to later milestones.

==================================================
PART K — STATE MODEL
==================================================

Extend temporary in-memory hero-selection state only as proven.

Possible fields:

- current period
- period deadline
- human member GUID
- hero ID
- selection status
- confirmation/lock status
- AI selected hero IDs if required
- selection-complete state

Do not add durable SQL state.

Disconnect must clean temporary selection state.

==================================================
PART L — LIVE ATTEMPT POLICY
==================================================

Use incremental live attempts.

Suggested progression:

Attempt 1:
- reproduce 7C-2 SELECTHERO
- add only proven 1402
- verify real selectable state

Attempt 2:
- user selects Captain America
- accept 1452
- send only proven 1405
- verify accepted hero state

Attempt 3 if needed:
- perform original confirmation/lock UI action
- capture first confirmation request
- leave unanswered if responding would begin loading

For every attempt record:

- responses enabled
- period state
- roster/member state
- user action
- incoming request
- exact change
- expected result
- actual result
- conclusion

Do not randomly mutate fields.

==================================================
PART M — TESTING
==================================================

All 169 existing tests must remain passing.

Add focused tests for:

- 1402 encoding
- period transition
- timer/deadline encoding
- valid/invalid member state
- 1452 validation
- hero pool validation
- duplicate hero rules
- wrong GUID/player/session rejection
- temporary selection mutation
- 1405 encoding
- hero 1001 application
- duplicate selection
- auto_confirm false handling
- malformed requests
- disconnect cleanup
- confirmation request decoding once known
- no SQL persistence
- hall/combat stream independence

Run the FULL suite before every new live response behavior.

Do not modify old fixtures merely to fit new code.

==================================================
PART N — ARCHITECTURE
==================================================

Keep hero-selection implementation modular.

Prefer extending:

server\combat_gateway\hero_select.py

or equivalent dedicated module.

Do not dump logic into gateway.py/server.py.

Keep separate:

- transport
- session
- bootstrap
- roster
- hero selection
- future loading
- future synchronization

==================================================
PART O — NATIVE / GHIDRA
==================================================

Use active recovered Python first.

Use matched ARM64 only if blocked by:

- hidden selection status transform
- native notify decode
- native-generated timer/token
- native crash
- opaque confirmation payload

Do not broadly reverse libclient.

If High reasoning genuinely cannot resolve an essential native ambiguity,
checkpoint evidence and escalate to Extra High.

==================================================
PART P — DATABASE SAFETY
==================================================

Do not reset PostgreSQL.
Do not create new human players.
Do not create bot accounts.
Do not persist selected hero as ownership/progression.

Take before/after DB snapshots.

Expected:

- same account/player
- same profile
- same timestamps
- same migrations

==================================================
PART Q — PRIVACY
==================================================

Continue current secret/privacy rules.

Do not publish:

- device UDID
- guest credential
- DB secrets
- SDK secrets
- raw tokens

Raw captures/logs/screenshots belong under ignored/private paths.

Run the existing secret audit before completion.

==================================================
PART R — STOP CONDITIONS
==================================================

Do NOT stop for:

- another traceable selection state field
- one more 1402/1405 nested field
- ordinary timer/state bugs
- deterministic AI hero selection if required
- normal test failures
- duplicate hero validation
- one additional tightly coupled selection update

Solve those autonomously.

STOP successfully when:

- 1402 activates the real SELECT_HERO period
- the real client sends 1452 for Captain America
- the server accepts/applies hero 1001
- 1405 updates the client successfully
- Captain America is genuinely selected in UI + runtime state
- first confirmation/lock request is captured and understood
- loading has NOT started

STOP early only for a genuine major blocker:

- essential server-only opaque selection state cannot be derived
- native transformation is required and remains unresolved
- binary patch becomes necessary
- persistent unexplained crash/corruption
- proceeding requires loading or combat synchronization

==================================================
PART S — ARTIFACTS
==================================================

Create:

D:\projects\superwar\analysis\phase7c3-hero-confirm\

Suggested:

REPORT.md

checkpoints\
    01-selection-period.md
    02-select-accept.md
    03-select-update.md
    04-confirm-request.md

Also maintain where useful:

selection_state_map.md
period_contract.json
select_request.json
select_update.json
confirm_request.json
ai_selection_policy.md
message_order.json
attempts.json
tests.json
phase7c4_readiness.md
unresolved.md
cleanup.json

Raw/private evidence must remain ignored.

==================================================
PART T — CLEANUP
==================================================

After testing:

- stop client
- stop hall gateway
- stop combat gateway
- stop watchers
- stop project PostgreSQL if consistent with current workflow
- retain DB
- retain guest credential
- restore staged overrides
- verify original hashes
- verify development ports are free
- preserve publishable evidence
- run secret audit

Do not remove unrelated/pre-existing files.

==================================================
PART U — DOCUMENTATION
==================================================

If Phase 7C-3 completes, update:

- HANDOFF.md
- ROADMAP.md
- combat gateway README

Document:

- exact 1402 contract
- selection period/state machine
- exact 1452 validation/application
- exact 1405 update contract
- Captain America accepted state
- AI selection behavior if relevant
- confirmation/lock request
- exact next loading boundary
- recommended Phase 7C-4 task

==================================================
FINAL REPORT
==================================================

At completion or genuine blocker report:

- whether Phase 7C-3 is complete
- live attempt count
- exact hero-selection period state machine
- opcode 1402 contract
- resulting member/period state
- exact 1452 Captain America request
- selection validation rules
- temporary state mutation
- opcode 1405 contract
- UI/runtime evidence that hero 1001 was accepted
- AI selection findings
- first confirmation/lock request
- opcode/method/parameters
- whether it was left unanswered
- exact stop boundary before loading
- what is CONFIRMED / INFERRED / UNKNOWN
- test totals
- historical regression status
- DB integrity status
- changed/new files
- checkpoints/artifacts
- secret audit result
- cleanup status
- exact recommended Phase 7C-4 starting task

Do NOT proceed into loading, battlefield entry, entity spawning, or combat synchronization.
