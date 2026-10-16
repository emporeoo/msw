# Phase 7C-1: first battle bootstrap complete

The real client accepted the first complete battle initialization after the proven
PlayerLoginCombat. **NotifyInitCombatGame, notification opcode223**, delivered on
the existing separate combat TCP connection, moved visual **LOGIN1 -> INITCOMBAT2**
and created the correct map and existing human CombatGame. This is the pre-hero
roster-preparation boundary. No hero selection, loading, map entity spawning or
continuous synchronization was implemented. No hero UI is claimed.

Two live combat attempts, both using the retained aid2 / role_guid2 / region4 and
original HallUI -> Match -> PvE Clash -> Easy -> Match -> Accept. All156 tests pass,
including all148 historical tests and unchanged hashes for their13 source files.
PostgreSQL account/player/profile/timestamps/migrations are unchanged. Device and
process cleanup are verified; secret audit has zero matches. See cleanup.json and
secret_audit.json for the final machine-readable checks.

## Source path and first response

The requested handoff, roadmap, all7B catalogs/checkpoints/session/login evidence,
current gateway/persistence/override/test code and matched descriptors were read.
**26 active modules** were selected against the installed script archive, with blob
and source hashes in source_evidence.json. Active patched game_notify, visual_notify,
combat_member, consts and opcode sources were used. Recovered Python was inspected
as data, never executed on the host. No Ghidra/native transformation was needed.

Exact original logical path:

1. `mb/components/player_combat_logic.py::ConnectCombatSuccCb` calls InitCombatData,
   then CallCombatServiceMethod('PlayerLoginCombat', {'data':...}), then MATCH_IDLE
   and IN_BATTLE. No callback ID, blocking result or named PlayerLoginCombatResult.
2. InitCombatData installs the combat proxy, synchronous VisualEnv, player_guid,
   LOGIN1, disconnect callback and periodic time generator. The time request can
   precede login and is not a bootstrap prerequisite.
3. `gcore/notifys/visual_notify.py::NotifyPlayerLogin.RunNotify` finds the existing
   member, marks it online/login, PackCombatGame, and **explicitly sends
   NotifyInitCombatGame before PlayerLoginGame**. The proprietary CombatService
   RPC adapter is unavailable, so its mapping to this internal handler is INFERRED.
   The recovered handler ordering and receiver contract are CONFIRMED.
4. `mbengine/client/AsioUdpGateClient.py::notify_message` forwards to the existing
   `genv.player.SvrNotify`, then `gcore/bases/notify_manager.py::RecvNotifyMessage`.
   ProtoEncoder decodes the list, pops its final opcode, and runs the registered
   `gcore/notifys/game_notify.py::NotifyInitCombatGame.RunNotify`.
5. That handler sets INITCOMBAT2, initializes local map/mapper/unit-pool data and
   calls `gvisual/visual_env.py::InitCombatGame`. This constructs CombatGame(None)
   and calls `gcore/entities/combat_game.py::UnpackCombatGame`, which unpacks the
   human through active CombatMember/COMBAT_MEMBER_MAP. It finishes by calling
   CCTalkGameStart. No hero/loading transition is part of this handler.

PlayerLoginGame -> rebuild_system.Rebuild is the next internal server action.
At LOGINING its payload is an empty [False,{}], with no state effect or callback.
Live initialization completed without that message; no speculative empty rebuild
was sent. At SELECTHERO the rebuild contains hero data and belongs to the next phase.

All candidates considered are classified in [bootstrap_candidates.md](bootstrap_candidates.md):
NotifyInitCombatGame223, NotifyRebuildSystem441, NotifyStartHeroSelect1400,
NotifyRebuildSelectHero442, NotifyRefreshSelectHero443, NotifyStartLoading225,
NotifyInitMapVisual409, NotifyStartGameGo228, existing ConnectCombatSuccCb,
UpdateCombatServerTime, CombatPong, CombatSync, ReconnectCombatGameSuccCb,
CombatGameCancel, the absent/UNKNOWN PlayerLoginCombatResult, and internal
NotifyPlayerLogin/NotifyPlayerData. Ordering is based on call bodies, not names.

## Exact minimum wire contract

S->C **IGateClient.notify_message index8**. Matched ARM64 NotifyMessage has one
required field, **message=1, bytes, wire2**. MessagePack body:

```text
[game_info, this_faction=1, combat_factions=[1,2], opcode=223]

game_info = {
  guid: allocated map GUID,
  type:1, stat:1, slot:5, match_id:6,
  map:'pvp_5v5_match_pre_com',
  mem:[{
    0: existing human GUID, 1: persisted name '',
    4:1, 5:0, 11:1, 14: persisted hall_stub0,
    15: allocated group GUID, 28: persisted role_guid2
  }]
}
```

Strings and game_info keys are msgpack BIN/Python2 str; member keys are integers,
not positional array offsets. Type1=MATCH, stat1=LOGINING, member type1=MAN,
slot0 and faction1=F1. The map and five-slot camp capacity follow installed
MatchIdProto6 ->13 and map/rule inheritance. This is a bounded first-camp assignment,
not reconstruction of original server balancing. Session/allocation checks reject
a stale allocation, wrong mode/team/member/map or wrong player before sending.

This is a one-way notification with **no entity method hash, callback ID, service
subid or explicit entity target inside the notification**. Its combat connection
selects the existing genv.player. Incoming login still uses gate4 ServiceMessage,
CombatService service_guid1 / PlayerAvatar, inner1790729274. The notification was
183 plain bytes and127 compressed continuation bytes in the live run.

## Live observations

| Attempt | Exact responses enabled | Actual result |
|---|---|---|
| passive-01 | Only7B CONNECTED + ConnectCombatSuccCb;75s open after login |75 healthy both-socket samples across74.648s. LOGIN1, no map/CombatGame/member, no retry or local construction. CombatPing and periodic RequestCombatServerTime only |
| bootstrap-02 | Add only gate8/opcode223 after validated login |Original init completed in73 device ms.20 healthy both-socket samples across19.26s. Correct map/human, INITCOMBAT2, game LOGINING1. No further bootstrap required |

The first proof watcher expired while the first run was still at SDK/login UI;
it released no additional response and was restarted at the actual entry controls.
The same preserved development SDK bypass was used, without account selection,
credential recreation or a protocol change. There were two combat attempts total.
The first pre-implementation test run intentionally failed the new module import;
after implementation153 tests passed, then all156 passed before the bootstrap send
and again at completion. No historical fixture was edited.

Complete bootstrap-02 combat wire order:

| Direction | Message | Routing |
|---|---|---|
| C->S | connect_server |gate2, plain first frame|
| S->C | connect_reply CONNECTED1 |gate2, compressed|
| S->C | ConnectCombatSuccCb |gate5 /81488578, map/stub/code/time|
| C->S | RequestCombatServerTime |gate4 /339456955, unanswered|
| C->S | PlayerLoginCombat |gate4 /1790729274, validated|
| S->C | NotifyInitCombatGame |gate8 /opcode223|
| C->S | automatic CombatPing |gate4 /994814091, unanswered|
| C->S | NotifyUploadVoiceState |gate7 /opcode1800, [human_guid,0,0], unanswered|

Host UTC init send03:27:31.097134, following login03:27:31.095133. Device notify
enter11:27:31.099, original InitVisualEnv/map5v5_marvel/CombatGame/member completed,
then notify return11:27:31.172. No initialization exception/crash. Hall stays ONLINE,
FSM[11,2,15,5]; its pongs continue independently. Incoming/outgoing combat streams
were reconstructed and checked against every captured frame. Existing separate
hall stream behavior is unchanged. Encryption remains disabled.

The new client notification is automatic voice state from
`game_hall/ccmini_mgr.py::CCTalkGameStart -> UploadVoiceState`. Hall also receives
PushUpdateSetupData and UploadCCVoiceState, unanswered and unpersisted. No hero or
roster request follows. The existing match confirmation view counts down and
returns to the team view, while visual state stays INITCOMBAT. The visible screen
is not evidence of selection. Planned gateway close after20s then12s hall tail
causes original reconnect attempts, which remain unserved.

## Ownership, roster and next boundary

[bootstrap_state_map.md](bootstrap_state_map.md) classifies every data category.
Server supplies existing allocation/map identity, mode/map, current game type/status,
camp/slot and existing human identity. No separate battle GUID, seed, new timestamp,
AI, actor IDs or entity spawn is needed for this edge. Client derives visual
selection type **aitrain**, map/rules/scenario resources, camera and visual unit pools.
Its CombatGame.select_type remains the omitted/default None until later updates.
Original code appends camps to the supplied camp list, producing duplicate F2 masks;
this source behavior was observed and not patched. PlayerAvatar.map_guid remains
None after session reset; playing_map_guid and visual map GUID identify the battle.

The synchronous online receiver unpacks members and **does not generate AI**.
The separate core/local InitCombatMembers can fill AI under is_ai_fill and generate
ai_fill GUIDs. It is not called by this receiver. Human-only initialization is
accepted but does not claim a complete playable five-player-vs-computer roster.
Full AI/human-slot policy is UNKNOWN and belongs to roster preparation in7C-2.
No PostgreSQL bot account or temporary battle row was created.

**Stop: INITCOMBAT2, immediately before roster/hero preparation.** Next explicit
server edge is `hero_select_system.StartHeroSelect`, which initializes its AI/period
subsystems and sends **NotifyStartHeroSelect1400(hero_select_info)**. Its receiver
sets SELECTHERO3, unpacks selection/players and calls gui.GotoHeroSelect. No such
packet was sent; no first hero request was emitted. An alternative nested rebuild
can enter the same subsystem. Loading225, MapInit409 and gameplay228 are later.

Recommended Phase7C-2: audit the complete 'aitrain' roster/AI and hero_select_info
contract from this accepted INITCOMBAT state, then implement the minimum source-backed
NotifyStartHeroSelect edge and capture its first actual client request. Stop before
loading or synchronization. See [phase7c2_readiness.md](phase7c2_readiness.md) and
[next_boundary.json](next_boundary.json). No additional7C-1 live attempt is needed.

## Tests, integrity, privacy and files

156/156, zero failures/errors/skips. All148 historical tests and13 test source hashes
remain unchanged, including all120 pre-7B tests. Eight focused new tests cover exact
gate/opcode/encoding/member binding, wrong allocation/player/mode/team/slot/map,
duplicate send/login, strict stop, no profile/allocation mutation, separate hall
lifecycle and disconnect cleanup. Real PostgreSQL integration passes using temporary
test schemas. [tests.json](tests.json), historical_test_hashes.json.

Before/after DB snapshots retain one account and one player, PK2/aid2/role_guid2,
region4, exact profile and creation/update/migration values. No DB reset, durable
battle state, duplicate guest or new migration. Session.bootstrap is in memory only
and clears on disconnect. Guest document hash is unchanged.

Changed implementation: new combat_gateway/battle_bootstrap.py and tests/test_bootstrap.py;
bounded gateway/session/server integration; matched NotifyMessage schema and shared
runner stop outcome; read-only combat observer. HANDOFF, ROADMAP and combat README
updated. Existing uncommitted7B work is preserved. Full inventory: changed_files.json.

Artifacts: this report, four checkpoints, candidates, state ownership, request/response
catalogs, complete message order, attempts, tests, source evidence, live state,
transport checks, before/after DB, next-boundary/readiness/unresolved, cleanup and
secret audit. Raw runtime/device/socket bytes and screenshots stay ignored/private.

Cleanup verified original113 document hashes, original neox.xml, APK/OBB/native/NPK
hashes, unchanged guest; removed temporary overlay/server-list/local files; stopped
client, hall/combat gateways, proof watchers and project PostgreSQL with data retained.
TCP/UDP22104/22105 and project PostgreSQL55432 are free. Emulator remains running.
No new updater assets; unrelated/pre-existing files and original7A crash dump retained.
The existing secret audit checks actual guest/DB/SDK secrets, device UDID raw/hex
and session labels against all publishable Git candidates: **zero matches**.
