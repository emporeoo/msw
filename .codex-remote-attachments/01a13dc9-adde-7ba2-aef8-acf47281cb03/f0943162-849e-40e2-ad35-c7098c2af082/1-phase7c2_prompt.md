You are continuing the MARVEL Super War revival project.

Workspace:
D:\projects\superwar

PHASE 7C-2 — ONLINE ROSTER / AI + HERO SELECTION

You own this milestone.

Work autonomously through minor and medium blockers.
Do not broaden into loading, battlefield synchronization, movement, skills, damage, or full combat.

==================================================
READ FIRST
==================================================

Before modifying anything, read:

- HANDOFF.md
- ROADMAP.md

Phase 7C-1:
- analysis\phase7c1-battle-bootstrap\REPORT.md
- analysis\phase7c1-battle-bootstrap\phase7c2_readiness.md
- analysis\phase7c1-battle-bootstrap\unresolved.md
- analysis\phase7c1-battle-bootstrap\bootstrap_candidates.md
- analysis\phase7c1-battle-bootstrap\bootstrap_state_map.md
- analysis\phase7c1-battle-bootstrap\next_boundary.json
- analysis\phase7c1-battle-bootstrap\checkpoints\

Phase 7B as needed:
- analysis\phase7b-combat-login\REPORT.md
- analysis\phase7b-combat-login\phase7c_readiness.md
- analysis\phase7b-combat-login\player_login_combat.json

Also inspect:

- server\combat_gateway\
- server\dev_gateway\
- server\persistence\
- dev-overrides\
- current tests
- active recovered client runtime source
- relevant schema/descriptors
- hero/selection/AI-related active client modules
- installed match/map/hero config data

Treat the current workspace as source of truth.

==================================================
CURRENT PROVEN STATE
==================================================

Phases 1–7C-1 are complete.

Current test status:

156 / 156 passing

All 148 tests that existed before 7C-1 remain unchanged.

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
→ NotifyInitCombatGame
→ CombatPing
→ NotifyUploadVoiceState

==================================================
PROVEN 7C-1 BOOTSTRAP
==================================================

The first required battle bootstrap is:

NotifyInitCombatGame

S->C
IGateClient.notify_message
gate index = 8
notification opcode = 223

Accepted payload:

[
  game_info,
  this_faction = 1,
  combat_factions = [1, 2],
  223
]

Minimum accepted game_info includes:

- guid = allocated map GUID
- type = 1
- stat = 1
- slot = 5
- match_id = 6
- map = pvp_5v5_match_pre_com
- existing human member
- faction 1
- slot 0
- persisted role/player/group references

The client accepted this and transitioned:

LOGIN 1
→ INITCOMBAT 2

It created:

- correct map
- CombatGame
- existing human CombatMember
- map visual environment

No hero selection was sent.

No loading was started.

No map entities were spawned.

No continuous synchronization exists yet.

==================================================
IMPORTANT 7C-1 FINDING
==================================================

Only the real human was supplied.

The synchronous online receiver unpacked supplied members and did NOT generate AI.

A separate local/core path can generate AI under is_ai_fill,
but that path is not used by this online receiver.

Therefore:

DO NOT assume that 5vAI means the client automatically creates all remaining AI.

DO NOT create persisted fake bot accounts.

DO NOT invent nine arbitrary roster members just to make the UI open.

The correct online roster / AI policy is still UNKNOWN.

==================================================
NEXT PROVEN EDGE
==================================================

The next explicit original server-side edge is:

hero_select_system.StartHeroSelect

which sends:

NotifyStartHeroSelect

notification opcode = 1400

The client receiver:

- transitions INITCOMBAT → SELECTHERO
- unpacks selection state
- unpacks player/roster selection data
- opens hero selection UI

An alternative rebuild path can also enter the same subsystem.

No NotifyStartHeroSelect packet has been sent yet.

==================================================
PHASE 7C-2 PURPOSE
==================================================

Determine the correct online roster / AI representation for the selected:

5 players vs computer
match_id = 6
aitrain-style PvE flow

Then reconstruct the minimum valid hero_select_info contract and make the real client enter SELECTHERO.

Target:

accepted INITCOMBAT state
→ audit original roster / AI construction
→ audit hero_select_info
→ determine minimum valid online roster
→ implement only source-backed temporary members / AI representation
→ send NotifyStartHeroSelect opcode 1400
→ real client enters SELECTHERO
→ capture first actual hero-selection request or selection action
→ STOP

Do NOT continue into loading.

==================================================
SUCCESS DEFINITION
==================================================

Phase 7C-2 is complete when:

- correct roster/AI ownership is understood enough for this mode
- server-side vs client-side participant construction is classified
- minimum valid roster is implemented
- no fake persistent accounts are created
- exact NotifyStartHeroSelect contract is reconstructed
- real client accepts opcode 1400
- client transitions INITCOMBAT → SELECTHERO
- hero selection UI/state is genuinely reached
- first real client hero-selection request/action is captured
- exact method/opcode/parameters are documented
- no loading/bootstrap-after-selection is implemented
- no combat synchronization is implemented
- all historical tests remain passing

==================================================
PART A — SOURCE TRACE ROSTER / AI FIRST
==================================================

Before implementing hero selection, trace how the original online 5vAI flow obtains its participant roster.

Audit:

- hero_select_system
- combat_member
- combat_game
- AI subsystem
- aitrain-specific branches
- match_id 6 data
- map pvp_5v5_match_pre_com
- team/camp setup
- slot allocation
- bot/AI construction
- member type fields
- hero-select participant construction
- reconnect/rebuild equivalents

Answer:

1. Who creates human teammates?
2. Who creates enemy AI?
3. Are bots represented as CombatMembers?
4. Are bots represented as full player-like members?
5. Are bots created before hero select?
6. Are bots inserted inside hero_select_info instead?
7. Are missing human slots filled automatically?
8. Does aitrain imply a special AI-fill policy?
9. Does the selected mode require 1 human + AI allies + AI enemies?
10. Can hero selection proceed with only one human?

Classify each finding:

CONFIRMED
INFERRED
UNKNOWN

==================================================
PART B — DO NOT INVENT BOT ACCOUNTS
==================================================

AI/bots must remain ephemeral unless source proves otherwise.

Do NOT:

- create PostgreSQL bot accounts
- create persistent player rows
- assign fake aid values as if they were real users
- create fake guest credentials
- persist hero ownership for bots
- create arbitrary social/team profiles

Acceptable temporary data may include:

- combat GUID
- slot
- faction
- AI flag/type
- hero ID
- display placeholder if required
- local temporary selection state

Only create fields proven necessary.

==================================================
PART C — AUDIT HERO_SELECT_INFO
==================================================

Trace the complete NotifyStartHeroSelect receiver and sender-side source.

Determine exact hero_select_info shape.

Map:

- container type
- keys / positional fields
- player/member list
- faction/team grouping
- slot ordering
- selectable heroes
- assigned heroes
- default selections
- lock state
- timers
- selection phase
- random/AI selection fields
- skins
- loadout / talent / power-core references if present
- whether ownership/open_heroes matters
- whether AI gets preselected heroes
- whether captain/leader has special state

Do not assume Phase 6C's local hero catalogue directly applies.

==================================================
PART D — HERO AVAILABILITY
==================================================

Determine what hero availability source the online selection UI uses.

Possible sources:

- persisted ownership
- open_heroes
- server-provided hero list
- match-specific whitelist
- config-defined public pool
- AI-specific hero pool

Phase 6C used the installed public OpenHeroProto catalogue only to unblock local Hero Training.

Do NOT automatically reuse that mechanism unless the online source path supports it.

If online hero selection requires a server-provided availability pool:

- source-trace it
- use smallest source-supported set
- avoid granting ownership in SQL

==================================================
PART E — AI HERO POLICY
==================================================

If AI requires hero selection, determine:

- who chooses hero IDs
- when selection happens
- whether AI heroes are pre-filled
- whether client requests bot selection
- whether server chooses randomly
- whether config defines fixed pools
- whether duplicate heroes are allowed
- whether skins are needed
- whether AI allies and enemies follow same path

Do not implement generalized bot intelligence.

This phase is only roster + hero selection.

==================================================
PART F — NOTIFYSTARTHEROSELECT CONTRACT
==================================================

Fully reconstruct:

NotifyStartHeroSelect
opcode = 1400

Determine:

- gate index
- exact MessagePack wrapper
- hero_select_info type/shape
- required vs optional fields
- field types
- string BIN vs STR behavior
- member GUID representation
- faction/slot representation
- timer fields
- initial state enum
- any nested config/maps/lists

Trace the receiver all the way to:

- visual state update
- selection model creation
- GUI transition
- first outgoing client request

Do not send until tests cover the known contract.

==================================================
PART G — PASSIVE / MINIMUM LIVE ATTEMPT
==================================================

First live 7C-2 attempt should preferably:

- reproduce accepted INITCOMBAT
- stop there long enough to observe whether any client request appears naturally
- verify no hidden roster/selection request is emitted before opcode 1400

If nothing happens, proceed with the source-proven NotifyStartHeroSelect implementation.

Do not send speculative supporting notifications.

==================================================
PART H — IMPLEMENT MINIMUM VALID ROSTER
==================================================

Build only the minimum roster required to make the original selection subsystem operate correctly.

Prefer source-supported structure such as:

- existing human
- temporary AI members
- faction/slot records
- temporary hero-selection state

if proven.

Keep:

persistent player identity
≠
combat member identity
≠
AI participant identity

separate.

Do not overload role_guid/aid as generic battle GUIDs.

==================================================
PART I — CAPTURE FIRST HERO-SELECTION REQUEST
==================================================

Once the client reaches SELECTHERO:

capture the FIRST genuine client action/request belonging to hero selection.

It may be something like:

- hero select
- hover/preselect
- lock hero
- request selectable heroes
- random selection
- select skin
- ready/confirm

Do not assume the method name.

Capture:

- direction
- gate
- service/notify route
- method/opcode
- target
- parameters
- ordering
- state change
- whether automatic or user-triggered

If user input is needed, use the simplest original UI action.

==================================================
PART J — STOP BEFORE LOADING
==================================================

STOP after:

- SELECTHERO is reached
- first real selection request/action is captured and understood

Do NOT implement:

- selection completion
- all players ready
- final hero lock
- loading transition
- NotifyStartLoading
- loading progress
- map initialization
- entity spawn

unless one tiny acknowledgement is strictly required to prove the first selection request is valid.

If handling that acknowledgement immediately triggers loading,
capture the boundary and stop.

==================================================
PART K — NO COMBAT SYNC
==================================================

Absolutely do not implement:

- CombatSync
- frame/tick synchronization
- movement
- skills
- attacks
- damage
- buffs
- cooldowns
- minions
- jungle entities
- AI behavior
- position replication
- reconciliation
- battle authority

Those are later milestones.

==================================================
PART L — SERVER ARCHITECTURE
==================================================

Keep combat modules separated.

Possible new module:

server\combat_gateway\hero_select.py

or equivalent.

Do not dump roster/hero logic into server.py or gateway.py.

Keep separate:

- transport
- session
- battle bootstrap
- roster
- hero selection
- future loading
- future synchronization

==================================================
PART M — STATE MODEL
==================================================

Define an explicit temporary in-memory selection state.

Possible fields only if proven:

- combat/session ID
- map GUID
- match ID
- participant GUID
- faction
- slot
- member type
- AI flag
- available heroes
- selected hero
- lock state
- selection timer/state

Do not persist selection state in PostgreSQL.

Disconnect should clear temporary selection state.

==================================================
PART N — DUPLICATES / GUIDS
==================================================

Be especially careful with identifiers.

Audit distinctions between:

- aid
- role_guid
- PlayerAvatar entityid
- combat member guid
- group guid
- map guid
- temporary AI guid
- hero guid/config id
- slot index
- faction id

Do not reuse one identifier for another merely because the client accepts an integer.

If temporary AI GUID generation is source-defined, reproduce only that required shape.

==================================================
PART O — LIVE ATTEMPT DISCIPLINE
==================================================

For every attempt record:

- starting state
- roster used
- AI representation
- hero_select_info sent
- exact client transition
- UI state
- first outgoing selection RPC/notify
- blocker
- hypothesis
- exact change
- expected result
- actual result
- conclusion

Change one evidence-backed behavior at a time.

Do not randomize:

- member counts
- GUIDs
- slots
- factions
- hero pools
- timer values
- nested fields

without source evidence.

==================================================
PART P — TESTING
==================================================

All 156 existing tests must remain passing.

Add focused tests for:

- roster construction
- human member preservation
- AI member representation
- faction/slot validation
- duplicate slot/GUID rejection
- hero_select_info encoding
- opcode 1400 encoding
- string wire types
- selection state transition
- duplicate StartHeroSelect
- malformed roster
- wrong allocation/map/player
- no SQL persistence
- disconnect cleanup
- first hero-selection request decoding

Run the full suite before every new live response behavior.

Do not modify historical fixtures merely to fit new code.

==================================================
PART Q — NATIVE / GHIDRA
==================================================

Use active recovered Python first.

Use matched ARM64 only if blocked by:

- hidden hero-select descriptor
- native notification decode
- native-generated AI/member value
- binary selection payload
- unexplained native crash

Do not broadly reverse the client.

==================================================
PART R — DATABASE SAFETY
==================================================

Do not reset PostgreSQL.

Do not create another persistent human player.

Do not create persistent AI/bot accounts.

Take before/after DB integrity snapshots.

Expected result:

same single account/player
same profile
same timestamps
same migrations

unless source-backed durable behavior explicitly requires otherwise.

==================================================
PART S — PRIVACY
==================================================

Continue existing privacy rules.

Do not publish:

- device UDID
- guest credential
- DB secrets
- SDK secrets
- raw tokens

Raw captures/screenshots/logs belong in ignored/private directories.

Run the existing secret audit before completion.

==================================================
PART T — STOP CONDITIONS
==================================================

Do NOT stop for:

- one more traceable roster field
- one more source-backed temporary AI member field
- a missing opcode/method index
- deterministic GUID generation
- ordinary selection-state bugs
- hero pool encoding
- normal test failures
- one tightly coupled callback required to expose the first selection request

Solve those autonomously.

STOP successfully when:

- the client enters SELECTHERO
- the hero selection subsystem is genuinely active
- the first real client hero-selection request/action is captured and understood

STOP early only for a genuine blocker such as:

- correct AI roster requires unknown unavailable server-only state
- essential opaque field cannot be derived
- native transformation is required and unresolved
- binary patch becomes necessary
- persistent unexplained crash/corruption
- proceeding requires loading or combat synchronization

==================================================
PART U — ARTIFACTS
==================================================

Create:

D:\projects\superwar\analysis\phase7c2-hero-select\

Suggested:

REPORT.md

checkpoints\
    01-roster-ai-audit.md
    02-hero-select-contract.md
    03-selecthero-live.md
    04-first-selection-request.md

Also maintain where useful:

roster_model.md
ai_policy.md
hero_select_info.json
hero_availability.md
combat_request_catalog.json
combat_response_catalog.json
attempts.json
tests.json
first_selection_request.json
phase7c3_readiness.md
unresolved.md
cleanup.json

Raw/private evidence must remain ignored.

==================================================
PART V — CLEANUP
==================================================

After testing:

- stop client
- stop hall gateway
- stop combat gateway
- stop watchers
- stop PostgreSQL if consistent with current workflow
- retain DB
- retain guest credential
- restore staged overrides
- verify original hashes
- verify ports are free
- preserve publishable evidence
- run secret audit

Do not remove unrelated/pre-existing files.

==================================================
PART W — DOCUMENTATION
==================================================

If Phase 7C-2 completes, update:

- HANDOFF.md
- ROADMAP.md
- combat gateway README

Document:

- exact roster model
- AI ownership/policy
- temporary bot/member identity model
- hero_select_info contract
- NotifyStartHeroSelect opcode 1400
- client SELECTHERO transition
- available hero source
- AI hero policy
- first outgoing hero-selection request
- exact Phase 7C-3 boundary

==================================================
FINAL REPORT
==================================================

At completion or genuine blocker report:

- whether Phase 7C-2 is complete
- live attempt count
- exact roster model
- number/type of real humans and AI participants
- which participants are server-supplied vs client-generated
- AI GUID/member rules
- hero availability source
- AI hero-selection policy
- NotifyStartHeroSelect gate/opcode/encoding
- hero_select_info minimum valid contract
- exact live message order
- resulting FSM / visual state / UI
- first actual client hero-selection request
- method/opcode/parameters
- what is CONFIRMED / INFERRED / UNKNOWN
- test totals
- historical regression status
- database integrity status
- changed/new files
- checkpoints/artifacts
- secret audit result
- cleanup status
- exact recommended Phase 7C-3 starting boundary

Do NOT proceed into loading, battlefield entry, or combat synchronization.
