# Phase 7C-2: online roster and first hero-selection request complete

The real retained player reached the original online hero-selection catalogue.
NotifyStartHeroSelect1400 moved visual INITCOMBAT2 -> SELECTHERO3. One Captain
America tile click emitted the first genuine NotifyPlayerSelectHero1452 request,
which was captured and understood without acknowledgment. **Stop boundary met.**
No pick was applied or locked, no selection completion or loading was served,
and no battlefield initialization, entity spawning or combat synchronization exists.

Four live combat attempts;169/169 tests pass, including all156 historical tests
with their14 source files unchanged. Database account/player/profile/timestamps/
migrations match the before snapshot. Cleanup restores all113 document hashes,
original packages/configs and guest, stops client/gateways/watchers/project DB,
and verifies all five development port binds are free. Raw evidence stays private.
Secret audit found zero raw-secret matches; details are in secret_audit.json.

## Roster and ownership

CONFIRMED installed match6 is aitrain on pvp_5v5_match_pre_com. Its inherited map
rule sync_5v5_basic_com has faction_slot_num=(5,5), is_ai_fill=True. Recovered
CombatGame._InitCombatGame_Template fills each vacant slot in both factions
before selection. Original online UnpackCombatGame only unpacks supplied members.

The bounded replacement server applies that source rule to [[existing human],[]]:
one human/MAN1 at position1/faction1, four allied AI2 at positions2..5, five enemy
AI2 at positions6..10. All10 records arrive in223.mem; client generates zero extra
participants. AI are CombatMembers in ai_combat_member_dict, not full PlayerAvatar
entities or persistent player accounts. They have no aid, role_guid, credentials,
ownership or invented social profile. Source fill fields are only GUID, empty
name, icon41, type2, global position and faction; default fake=False.

AI GUID is ai_fill_ plus24 lowercase hex characters, matching IdManager's opaque
ObjectId-string shape. The adapter uses fresh token_hex(12), not the proprietary
generator's timestamp/counter implementation. Human entity handle, combat member
GUID, durable aid/role_guid, group and map handles stay distinct. Human profile
references are copied unchanged; prior bootstrap pos0 is corrected to source
UnpackMatch(slot+1). Human group_info={existing group:[existing human]} is required
by panel_utils.InitItemHead. See [roster_model.md](roster_model.md).

INFERRED: the replacement adapter's use of the recovered core fill policy.
UNKNOWN: whether the original production queue ever allocated a solo human
without four other matched humans. The unavailable proprietary matching policy
is not claimed as reconstructed. The recovered core allows the bounded roster,
and the real selection client accepts it. No SQL bots were created.

## Hero contract and availability

CONFIRMED S->C IGateClient.notify_message gate8, matched NotifyMessage required
field1 bytes, MessagePack **[hero_select_info,1400]**, opcode last. All named keys,
select_id and GUID strings use BIN/Python2 str; hero keys/IDs use integers.
No entity method hash, callback ID or service/subid is inside this notification.
The combat socket implicitly targets genv.player through SvrNotify/NotifyManager.

Implemented minimal info: select_id='aitrain', select_type=NORMAL1,
select_period=NONE0, can_cancel_confirm=False, can_exchange_hero=False,
can_hero_repeat_in_game=True, can_hero_repeat_in_faction=False, ban_hero_pool=[],
select_hero_pool91, own_hero_dict87 with value0. Optional best-player/history,
combat-cancel, per-period extras and other state use audited defaults. No roster,
assigned heroes, skins, loadouts, lock state or timer belongs in this initial
payload. Original StartHeroSelect sends1400 before entering WAITING1, so NONE0
is intentional. Exact payload: [hero_select_info.json](hero_select_info.json).

aitrain -> test -> default uses SET2, allhero, pay_hero_list and benefitaihero.
InitSelectHeroPool intersects MapHeroListProto with the installed openhero list.
InitSelectOwnHeros exposes87 unowned heroes with permission value0 and excludes
pay-only1054/1057/1121/1122. Online UI consumes this server selection model.
This was independently traced, rather than assuming the Phase6C training pool.
No persistent hero ownership was granted. See [hero_availability.md](hero_availability.md).

AI use benefitaihero intersected with that open pool. Original normal selection
chooses heroes server-side using lane coverage/randomness after SELECT_HERO
starts, respecting same-faction duplicate restrictions. Opposite-faction repeats
are allowed. Allied/enemy AI share that path; initial heroes are not preselected.
AI cosmetic forging and timers are source-traced but unimplemented. See
[ai_policy.md](ai_policy.md). No generalized AI intelligence was added.

## Attempts, live state and first request

1. passive-01: unchanged human-only bootstrap,20s INITCOMBAT, no selection request.
2. select-02: source-backed ten-member roster plus1400 reached visual3, but
   missing group_info caused original team panel KeyError. Partial UI rejected.
3. select-03: only group_info added; original catalogue initialized without
   traceback. Delayed native SDK privacy UI blocked input before90s deadline.
4. select-04: unchanged payload, external observation extended to300s. SDK overlay
   dismissed first; original catalogue and Captain America tile click proved1452.

All response changes were tested first. There was no guessed supporting packet,
new native analysis, binary patch or new native crash. An initial launcher tool
approval review timed out; opening the visible game icon succeeded. No permission
block remains. Full records: [attempts.json](attempts.json) and four checkpoints.

Exact successful combat order: C->S connect_server2 -> S->C CONNECTED2 -> S->C
ConnectCombatSuccCb gate5/81488578 -> C->S RequestCombatServerTime gate4/339456955
-> C->S PlayerLoginCombat gate4/1790729274 -> S->C NotifyInitCombatGame gate8/223
-> S->C NotifyStartHeroSelect gate8/1400 -> C->S automatic voice gate7/1800 ->
C->S CombatPing gate4/994814091 -> C->S user-triggered selection gate7/1452.
The successful voice/ping order differs from earlier runs; neither is a selection
continuation. Full timestamps: [message_order.json](message_order.json).

223 was672 plain/356 compressed bytes;1400 was836 plain/502 compressed bytes.
Four total combat responses. Independent persistent zlib decoding verifies both
directions against the exact captured frames. Hall retains separate ping/pong.
52 distinct recorded sample ticks span30310ms with SELECTHERO3, selection UI,
FSM[11,2,15,5], ten members/nine AI/87 available heroes, no combat UI. Observer
subscriptions repeat some samples; this is not52 independent seconds. Original
CombatGame.status remains LOGINING1, select_period remainsNONE0 and every member
hero/status stays0. The observer changes none of these values.

CONFIRMED first action: panel_heros.OnChecked -> HeroSelectVisual.SelectHero ->
NotifyServer -> CallCombatNotifyMethod. Gate7 IGateSvr.notify_message, field1 bytes:

    [human_guid='4d53574c4f47494e30303031',1001,false,1452]

Method **NotifyPlayerSelectHero**, hero1001 Captain America, auto_confirm=False.
BIN/INT/BOOL arguments, implicit current combat connection, no service route,
callback ID, map parameter or entity RPC hash. Captured host UTC
2026-10-15T04:48:56.221710+00:00. Exact safe frame is in
[first_selection_request.json](first_selection_request.json).

The gateway validates and records that request, freezes dispatch, then closes
after10s with a12s hall tail. **The pick is not acknowledged or applied.** The
original handler needs SELECT_HERO3, active-player membership and SELECT status;
this milestone stops at initialNONE0. No claim of an accepted/locked hero is made.

## Implementation, tests, integrity and next boundary

New server files: roster.py, hero_select.py, hero_catalogue.json and
tests/test_hero_select.py. Existing battle_bootstrap/session/gateway/server modules
integrate the explicit select stage and cleanup. combat_observe.py adds read-only
roster/selection samples. Historical stages/fixtures/tests stay unchanged. No
persistence module, schema, migration or profile mutation was added. Existing
pre-task workspace modifications were preserved. See changed_files.json.

Thirteen focused new tests cover core fill, human preservation, AI identities,
factions/positions, duplicate/malformed rejection, wrong context/map/player,
1400 encoding/BIN keys, temporary state, duplicate start, no profile mutation,
disconnect cleanup, first request decoding and exact socket response/stop order.
Full suite169/169; all156 historical tests/14 sources unchanged, including real
PostgreSQL integration. Before/after snapshots show exactly one account/player2,
region4, identical empty ownership/profile and all original timestamps/migrations.

Cleanup and privacy evidence: cleanup.json, secret_audit.json, before-db.json,
after-db.json, transport_verification.json. Restored113 original document hashes,
APK/OBB/native/NPK/config hashes; guest/data retained; zero new updater assets;
client, both gateways, watchers and project PostgreSQL stopped; TCP/UDP22104/22105
and TCP55432 free. Emulator left running. Private captures remain ignored.

Exact Phase7C-3 starting boundary: activate the original1402 WAITING ->
SELECT_HERO period/member state, then accept the captured1452 and audit1405
PackSelectHeroInfo acknowledgment. No1402/1405, confirmation1453, loading225,
map initialization409 or synchronization was implemented here. See
[phase7c3_readiness.md](phase7c3_readiness.md) and [unresolved.md](unresolved.md).
