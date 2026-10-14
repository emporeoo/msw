# Phase 6C: original Hero Training complete

One real persisted player reached the active client's intended practice battle,
controlled Captain America and returned to connected HallUI. **Phase 6C is
complete.** The selected original flow uses the client's local simulation.
No hidden revival entry or internal-build flag was forced; no combat server,
generalized matching or Phase 7 combat synchronization was implemented.

The retained PostgreSQL guest remains account/player2, aid2, role_guid2, MAS/4,
one account and one player. Saved minimal profile and lifecycle timestamps are
identical before/after every attempt. PostgreSQL data and project credential are
retained. See [database before](before-db.json), [after](after-db.json).

## Selected entry and why

Real UI: **HallUI -> Match -> Training -> Hero Training -> Captain America ->
Start**. UI mode330 opens Training Camp; the selected child uses match301,
mapm1 and hero-select configuration test_pick_formal. UI330 must not be confused
with the Galactus tutorial's match330.

Installed archive selection verifies30 relevant modules, including updated
OpenHeroProto, MapHeroListProto, hero_display and native-facing notification
handlers. The original visible entry calls Panel.OpenHeroesTraining ->
visual_main.StartLocalGame(301) without an internal-build guard. Its checks are
the original out_of_jade/local-entry and existing group-battle restrictions.
It bypasses RequestMatch, queues, room allocation and game-server assignment.
This is the smallest exposed single-player path: no tutorial progression,
event state, ownership grant or online team service. All other source-defined
training entries/aliases and their constraints are in
[practice_paths.md](practice_paths.md) and [chapter IDs](practice_paths.json).

The revival overlay historically removed restrictions on a hidden login map
selector. That selector and the visible original hall entry share the underlying
local initializer. Phase6C used the visible original entry and its real protocol;
the hidden selector, flags and revival bypass were unused. ORIGINAL ACTIVE FLOW,
REVIVAL CLUE and PROJECT IMPLEMENTATION remain separately documented.

## First request and actual blocking contract

First practice request: passive-02, hall order45, hostUTC
2026-10-14T12:41:06.518469+00:00. **C->S IGateService.entity_message gate3**,
mobile.server.EntityMessage, inner **StartLocalGame=351309359**, PlayerAvatar raw
MSWLOGIN0001 / hex4d53574c4f47494e30303031, MessagePack **{} / 80**,
default reliable=true. [Exact safe frame](first_practice_request.json).

The source allocates the local battle before sending this request. It is a
one-way hall notification and awaits no reply. The same-named S->C CLIENT_STUB
requires match_id/combat_info and launches another local battle. Sending that
callback merely to answer the notification would be incorrect. Consequently
there is **no new S->C practice RPC** in this implementation.

Passive capture reaches original SelectUI but its hero candidates are empty.
The minimal Phase6B PlayerAvatar profile omits open_heroes; original init calls
SetOpenHeroList([]), clearing availability while leaving the prior integrity
digest. CheckOpenHeroListValid fails, and original selection empties the UI pool.
This is the first blocking dependency, not ownership or a ready callback.

The smallest proven fix supplies the installed **OpenHeroProto.openhero91-ID
catalogue** in the opt-in PlayerAvatar bootstrap. That active table has no disable
list. Literal AST extraction preserves exact order and source hashes without
executing game code. Original SetOpenHeroList computes its digest and populates
ordinary per-hero default settings. Persisted hero_comp and runtime own_heros
remain empty. Public availability is distinct from player ownership. Original
SET hero-selection rules allow configured training heroes and exclude the
pay-only list unless owned. No inventory/progression system or data-check bypass.

Bootstrap response remains **S->C create_entity gate3**, EntityInfo typefield2
Md5OrIndex(index1873386716), idfield3 bytes, infofield4 MessagePack map.
Only open_heroes is added to the existing SQL-backed outgoing profile. Account
proof/committed LOAD precede player creation, then contiguous promotion on the
same persistent zlib stream. Legacy persistent-hall mode is unchanged.
[Response catalogue](response_catalog.json).

## Session, hero, team and bots

New practice.py separates request decoding, temporary lifecycle state and the
practice-specific profile from the gateway transport/persistence. StartLocalGame
creates one ephemeral record with generation ID, persisted aid/role_guid and
LOCAL_REPORTED state. Duplicate starts are idempotent; membership is enforced.
The empty RPC supplies no mode/map/hero, so the initial backend record claims
none. LeaveCombatGame or connection close clears it. No match tables or results
are persisted. [Session state](session_state.json).

Actual client session: original-generated map ID; F1 human initial slot0,
global member position1, same PlayerAvatar routing ID; F2 one original AI fill,
global position2, ai_fill_ ID. CombatGame uses MapRuleProto/is_ai_fill to create
the bot locally. No project-created bot account, persisted player or PlayerAvatar.
The user selects Captain America **1001**, default skin; original training
behavior selects the same opposing bot hero. The hall's original Thor display
is unrelated to ownership or this hero-selection contract.

Server public availability permits practice selection. Original client owns
map/roster, hero selection, confirmation, preparation, loading and combat.
[Full dependency map](practice_dependency_map.md) explicitly distinguishes HALL,
PRACTICE SESSION, ROOM, MATCHMAKING, BATTLE PREPARATION, GAME SERVER and COMBAT,
with CONFIRMED/INFERRED/UNKNOWN classifications.

## Preparation, handoff and runtime proof

Original sequence:

1. StartLocalGame builds local roster/config and initializes core/visual nonsync.
2. NotifyPlayerData and NotifyPlayerLogin execute locally; hall receives empty
   StartLocalGame notification; original player enters IN_BATTLE.
3. SelectUI exposes the source-supported practice pool. Real Captain America
   selection and Start dispatch local SelectHero/ConfirmSelectHero notifications.
4. Final preparation completes. CombatSystem.StartLoading sets LOADING and
   locally emits NotifyStartLoading; AI loading progress is100.
5. Original resources load. NotifyPlayerLoadingPercent and FinishLoading execute
   locally; CombatSystem.PlayerFinishLoading starts the local simulation and
   NotifyStartGameGo.
6. CombatUI displays mapm1, LOCAL game_type2, PLAYING status4 and advancing clock.

No combat endpoint is supplied, no new combat socket/handshake is requested or
observed, and no token/crypto field is guessed. NotifyManager directly executes
RunNotify when sync=false. The function name StartServerGame denotes local core
simulation startup here. [Handoff](battle_handoff.json),
[preparation checkpoint](checkpoints/04-battle-preparation.md).

practice-03 first reaches battle but the gateway's300-second deadline interrupts
the later control check. The final practice-05 run uses a900-second observation
window and a3600-second listener wait. First sampled playing at device
**21:36:46.085**: Captain America1001 at[-165,1,-165]. Real joystick input moves
the hero, first sampled at **21:37:44.516** at[-151.0889,1,-155.0188], then about
[-94.1021,1,-120.2542]. Gate staysCONNECTED=5; visual_sync=false; game_type2.
**78 playing samples cover155.517 device seconds**. Original bot/minions are
active, map visible and clock initialized. Local spell upgrade and attack
notifications are observed; damage was not separately measured.
[Runtime proof](battle_runtime.json), [samples](runtime_samples.json).

Original Settings -> Quit Game calls local NotifyGmForceGameOver and displays
the ordinary practice results screen. This original exit behavior is not an
observer callback or proof of winning combat objectives. It sends one
**ClientCombatGameOver=749229985**, gate3, {'gi':local result dictionary}, including
match_id301/is_local_gametrue. No reply is awaited. On Leave, it sends
**LeaveCombatGame=1376388969**, gate3, {'is_play_again':False}. Result/reward
processing is unimplemented and no reward was granted. The session clears,
core/visual release, and the original hall returns to **[11,1,16,5]**, gate5,
loading hidden and network waitfalse. Final HallUI is visible through real input.

## Combat boundary and attempts

**No Phase7 combat-network boundary was encountered**. Movement/upgrade/attack
notifications ran locally; no continuous movement/ability/damage/frame/snapshot
replication arrived on the gateway. The one-time result report is not combat
replication. This proves the intended practice slice, not an online match server.

Five attempts, four connected sessions and three practice entries:

- passive-01: observer preflight, module/built-in hall timer lookup corrected;
  stable hall, no practice action.
- passive-02: passive original entry; StartLocalGame, empty-hero blocker and
  original Back/Leave capture. Zero practice replies.
- practice-03: exact catalogue/bootstrap accepted; battle loaded; planned gateway
  deadline interrupted later movement proof.
- practice-04: listener expired before connection, zero packets/responses.
- practice-05: same guest LOAD; original preparation, control, short local combat
  observation, result upload, teardown and connected hall return complete.

Each attempt's state/blocker/evidence/hypothesis/change/expected/actual/conclusion
is in [attempts.json](attempts.json). No random field variation. Only observed
contracts and harness fixes changed. Host and device clocks remain distinct.

Recommended exact Phase7 starting milestone: **one bounded online allocation and
combat handoff audit from original RequestMatch through assignment to the first
combat connection packet**, selecting a source-supported one-human AI path in
that audit. Capture endpoint/session/framing before implementation. Do not start
general matching, public rooms, multiple-human or authoritative combat work.
[Phase7 readiness](phase7_readiness.md).

## Tests, changed files and artifacts

**102/102 tests pass**, zero skips: unchanged84 plus18 new regressions. All60
pre6B tests/fixtures and the24 Phase6B tests remain unchanged by hash. Full suite
passed before every new live bootstrap response. Real PostgreSQL tests use only
independent temporary schemas. Coverage includes method/schema/target, binary
MessagePack keys, catalogue/profile/identity encoding, all compressed-stream
split points, absent/invalid mode arguments, idempotency, membership, teardown,
hall replies during practice and bounded CLI behavior. [Tests](tests.json),
[historical hashes](historical_test_hashes.json), [validation](validation.json).

Server files added: **practice.py**, **practice_catalogue.json**,
**tests/test_practice.py**. Changed: **server.py**, **README.md**.
No persistence implementation/migration changed. Persistence README adds the
current full-suite command. No room.py, battle_prep.py or game_server service was
needed because those responsibilities remain in the original local client.

Development tooling: dev-overrides/prepare.py adds practice-observe;
src/practice_observe.py wraps original functions and logs state/notifications;
README explains the read-only scope. No practice state, room, hero, callback,
FSM transition or internal flag is assigned by the observer.

Analysis includes five checkpoints, paths,296-request/36-method catalogue,
dependency map, response catalogue, attempts/tests/session/handoff/runtime,
database snapshots, cleanup, unresolved limits and repeatable source/device/
proof/test/publishing tools. Raw credentials/SDK traffic/screenshots/backups stay
ignored under private. Original recovered sources and archives remain unchanged;
active replacements are decoded as data only. No Ghidra/native patch was needed.

## Cleanup

Verified all **113** original document hashes, original loose neox.xml and
APK/OBB/native/NPK hashes. Removed staged overlay/server list, generated local
player/settings/chat/combat files and screenshot; restored changed original
configuration bytes; removed host generated staging files. Zero new updater
archives were created; existing normal archives were retained.

Client, gateway and proof watchers stopped; TCP/UDP22104 free. PostgreSQL stopped,
55432 free, data/migrations and sole project guest credential retained unchanged.
MuMu remains running. Secret audit checks publishable files against actual
project/DB/SDK secrets. [Cleanup](cleanup.json), [secret audit](secret_audit.json).
Known limits are explicit in [unresolved.md](unresolved.md).
