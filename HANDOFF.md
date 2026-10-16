# MSW revival analysis handoff

Updated: 2026-10-16. Workspace: D:\projects\superwar.

## Current: bounded Phase 7D-1 closed

Read [the closure](analysis/phase7d1-dynamic-collision/CLOSURE.md),
[independent review](analysis/phase7d1-dynamic-collision/OPUS_REVIEW.md),
[the report](analysis/phase7d1-dynamic-collision/REPORT.md),
[review package](analysis/phase7d1-dynamic-collision/REVIEW_PACKAGE.md),
[remaining boundaries](analysis/phase7d1-dynamic-collision/unresolved.md) and
[7D-2 starting task](analysis/phase7d1-dynamic-collision/phase7d2_readiness.md).

F1 now fans out the owner's current authoritative human layer position, preserving
local AI/single-client behavior and idle12. Two-client early movement recheck passes.
The same exact installed ARM64 hash below matches438 cases/26,640 positions and168
recorded mutation cases/10,800 positions with error0/tolerance0. The 168 mutation
cases are 120 distinct native setups (48 present/restored pairs identical); the 24
mid-run cases all call InitUnitTrace explicitly, so mutation without a trace reset is
unproven. All42 actual placement footprints, overlap and faction doors are
native-derived, not guessed geometry.

The new dynamic registry is process-scoped in the analysis runner (one per process,
one match per accepted run; cross-match leakage not exercised). Bind a fresh registry
per match before non-analysis wiring. It supports counted add/remove/verified replacement
over immutable terrain. One shared lock and revision-based trace invalidation keep
both owners coherent. Radius2/factions1-2/layers0-3/known placements are supported.
One-human and two-real-human present/remove/restore proofs pass full-footprint
crossing only after removal, blocking after restore, both peer models/ownership and
survivor movement. Maximum stopped dynamic own/peer residual0.096931 world units.
Eight online attempts, including rejected setups/restore and a partial crossing,
are recorded. The analysis dev runner opts into dynamic assets; ordinary CLI is static.

Closure rerun: 332 run, 331 pass plus 1 intentional expected failure: 212 combat,
101 dev, 19 real PostgreSQL. All314 accepted tests/29
source files and252 historical tests/22 files unchanged. DB2/2 profiles/timestamps/
migrations and both guests unchanged. Fresh113/111 document hashes/configs/packages
restored, task services/DB stopped, nine binds free, secondary VM restored stopped.
Private evidence stays ignored; accepted7C-9 backups remain intact.

Exact stop: explicit dev RemoveBuilding/AddBuilding plus trace reset on building 27 /
unit 4054, which is `BUILDING_BASE` sub_type 61 (the faction-1 base, not a tower).
This is a mechanism proof; ordinary gameplay is not proven to remove this footprint,
and recovered Python source indicates tower/base release does not call RemoveBuilding.
Normal death/query-disable is not proven obstacle removal. Early-disconnect boundary
N1: a peer leaving before the 1 s/7 s intro deadline may leave the survivor without
that unit's later layer transition (expected-failure test `test_phase7d1_review.py`);
fix before reconnect/early-disconnect claims.
Next: commit and push 7D-1, then start re-scoped 7D-2 (do not assume "tower death ->
RemoveBuilding"): cross-reference native remove/destructor callers, settle whether any
catalogued footprint is removed in normal play, record persistence if none, and only
then trace a removable runtime subtype (68/35/73) and its InitUnitTrace, without damage.
Carry F2 before WAN/backpressure/>2 clients, F4 before arbitrary hero selection and
UDP/KCP lost-stop before transport changes. Dedicated server/arbitrary geometry/
radii/enemy fog/AOI and external SendGameLoaded effects remain unproven.

## Historical: bounded Phase 7C-9 complete

Read [the report](analysis/phase7c9-collision-replication/REPORT.md),
[review package](analysis/phase7c9-collision-replication/REVIEW_PACKAGE.md),
[remaining boundaries](analysis/phase7c9-collision-replication/unresolved.md) and
[next-task gates](analysis/phase7c9-collision-replication/phase7d_readiness.md).

Exact installed ARM64 SHA256:
63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f.
Matching headless Ghidra analysis was read only; ARM32 was excluded. Original map
bytes and native masks include42 static startup buildings. The reconstructed mapper
matches47 native cases/2670 sampled positions exactly. No guessed terrain rectangles.

Live evidence covers free motion, terrain-edge deflection, held wall stop,
fountain exit/reentry/speed decay, intro layer packets, idle12 and two actual1.3s
worker pauses. Catch-up is capped at five steps with dropped time recorded and
at most one overdue235. Native layer3 steering is proven by probes; live intro
touch produced no489 and is not claimed as steering evidence.

paired-08 proves two independent real guests aid/role2 and3 in one PvE Easy map,
actors1/2 and owned units11/12, Captain1001/IronMan1002, eight ephemeral AI.
Both original clients receive and render both moving humans.171/107 real inputs,
final residuals0.108/0.044, pong-age p95135ms each, zero receiver tracebacks.
After peer closure at135466ms the primary continued44.6s through180133ms,
including35 position packets,402 pongs,45 clock syncs and new own joystick input.
Cross-unit rejection has focused tests; no forged live attack packet was used.

314/314 tests pass:194 combat,101 dev and19 real PostgreSQL. All252 historical
tests/22 files remain byte-identical; all288 accepted cases pass. Three7C-8 test
files intentionally update idle/catch-up expectations;26 new focused tests.
Eight online attempts and eight separate native probe launches are accounted for.

Original account/player2, profile/timestamps/migrations are unchanged. Only proper
backend-created account/player3 was added; DB now2/2, no transient match SQL/reset.
Both guests retained. Primary113 and secondary20 original documents/configs/packages
restored; secondary91 original updater assets retained. Fresh closure/cleanup and
secret-audit machine records are under the phase folder. The accepted7C-8 backup
is intact. The second emulator is retained for future independent-client testing.

Limits: exact client native RUN_ENV_SERVER, not original dedicated-server parity;
static radius2 collision only; inferred native fountain-edge geometry/timer phase;
declared15Hz host schedule; TCP without UDP/KCP loss/reorder parity; all-visible
startup without authoritative enemy fog/AOI. General concurrent selection, WAN
backpressure, multiple matches/reconnect and dynamic obstacles require new gates.
SendGameLoaded remains external_callback_implemented=False; re-gate dependent
results/game-over/reconnect/hall lifecycle. No broad combat simulation was added.

## Historical: bounded Phase 7C-8 complete

Read [the report](analysis/phase7c8-sync/REPORT.md),
[final review package](analysis/phase7c8-sync/REVIEW_PACKAGE.md) and
[independent review](analysis/phase7c8-sync/OPUS_REVIEW.md).
Healthy one-human online free-space movement and synchronization are proven. The
accepted move-04 run remains180000ms/2700 frames,2700 full12 snapshots,180 recurring235
plus initial235,1610 pongs and14 real joystick489 inputs. Human11/actor1 moved16.896
world units and stopped; client/server residual0.1171, stable over100s, green10ms
display, pong-age p95135ms, no receiver tracebacks. No broad combat simulation was added.

Closure keeps C1: timer-send/reset or stale-owner failures close only combat, with
the original regression intact. Capture growth is fixed: complete private JSONL is
serialized/written by an ordered worker; combat_capture.json holds a256-event tail
at most every10s plus errors/disconnect/close. Gameplay state/progress are1Hz plus
final state before teardown; worker shutdown drains pending evidence. Its4096-record
queue reports overflow/write failures explicitly, and listeners close on those errors.
Valid unsupported489 actions3..9, nonzero turn deltas and null-unit re-sends are
captured/ignored without disconnect or movement mutation. Malformed/dangerous packets
and wrong owner/session still fail closed. Supported movement and wire encoding are
unchanged. No closure live rerun was needed.

Sync remains server-authoritative snapshots with client interpolation/extrapolation.
235 carries milliseconds/gold,489 angle/release intent,12 full position*10/heading*100,
wall time and move_id0. Replacement15Hz combines world/separate human schedules;
original cadence is UNKNOWN. Native collision/pathfinding and additional humans are
unproven. Original use_udp is not reproduced; visibility/AOI parity remains open.

SendGameLoaded(map_guid) is a compatibility gap, not a blocker for bounded7C-8 or
7C-9 collision/movement. Callsite/order and ignored return are confirmed; external
host effects are UNKNOWN. Keep external_callback_implemented=False. Re-gate before
results/game-over, reconnect or hall match lifecycle. Do not invent the missing glue.

Final suite:288/288, including168 combat,101 dev gateway and19 persistence tests with
PostgreSQL. All252 historical cases/22 test files unchanged;36 phase tests. Account,
player/profile/timestamps/migrations match the retained baseline. All113 original
document hashes, package/config hashes and guest credential freshly reverified.
Client/gateways/watchers/project DB stopped, five ports free, raw evidence ignored.
Tests, inventory, secret audit and closure integrity are refreshed in the phase folder.
The user's pre-existing .gitignore change is preserved.

This historical checkpoint's deferred collision and second-client work is now
covered by the bounded7C-9 evidence above. Original7C-8 artifacts remain unchanged.

## Historical: Phase 7C-7 post-409 startup to the pre-228 boundary complete

See [analysis/phase7c7-pre228-startup/REPORT.md](analysis/phase7c7-pre228-startup/REPORT.md).
Two live attempts. pregame-01 was closed by a pre-existing FINAL_PREPARE poll race,
which is now fixed and has a regression test. pregame-02 is the accepted checkpoint.

The 546/515 requests (plus a gate-4 CombatService.SetRedundancyCnt {rdcnt:0} that
7C-6 captured but did not report) all come from the 246 receiver. None has a reply,
and none can gate 228, because the original StartServerGame is synchronous. They are
applied in memory only. accurate_select is False, not True.

After 409 the source order is: MapInit components in CPython 2.7 dict order (spawn,
monster, res_buffer, res_occupy, building_boom, river; the same model predicted and
live-confirmed the client's own order), then quanshui, faction spell, rules,
world-view sound, dynamic data, MVP, hero interaction, then 228 and 388.

Required packets, in order: 591/556 for boss events 10007, 10008 and 10009; 245
helpers 63:4086 (F1) and 64:4099 (F2); 245 God 65:2085. Deferred: NotifyAddImmune,
faction buff 100161 with its 2 s timer, and all timers/coroutines.

228 is [228] (0700000008000a0391cce4). It closes the VS UI and moves the client to
PLAYING. It is not sent.

Live result: 175 packets, a single 235, no 228, 221 of 221 receivers completed with
zero tracebacks. The client held WAITING5/LOADING3 at VS 100% for 722 s, with 53 units,
building_dict 40, boss heads registered and clocks at 0.

252/252 tests pass (236 historical unchanged). The database is identical, the device
is restored, services are stopped, ports are free, and the secret audit is clean.
Next: [7C-8 readiness](analysis/phase7c7-pre228-startup/phase7c8_readiness.md).

## Historical: Phase 7C-6 bounded startup and online map visual initialization complete

See [analysis/phase7c6-startup-map-init/REPORT.md](analysis/phase7c6-startup-map-init/REPORT.md).
Five gateway runs, three live startup checkpoints: tick-01, actors-04, mapinit-05.
The two other actor runs expired in hall setup without combat. Same retained
aid2/role_guid2/region4, match6, one human Captain America1001 and nine temporary AI.

Genuine487 sets readiness only. A later selector poll follows CoreGameUpdate:
server LOADING3 -> PLAYING4, current/total ticks0, StartServerGame. One gate8
NotifyTickTimeSync235 is [0,[],true,1,235], force reset plus scalar multiplier1.
Then ten individual222 records in sorted positions1..10:
[INT actor_guid,BIN member_guid,INT faction,BIN name,BOOL computer,BOOL pc_engine,
INT hero_config,222]. Actor IDs1..10 are isolated deterministic positive integers,
not original global ID parity. Human actor1 remains computer=False even with the
original blank-name fallback 'Captain America (Bot)'. No new avatars or SQL rows.

Ten hero245 constructors use installed MapInfoProto born[position-1], negative
radian yaw rounded2; unit IDs11..20 bind actors1..10. Human-only246 [EXT43('11'),246]
sets main unit11. Then42 building245 records and350 delay metadata,100325 system
grasses, and exact gate8 [409]. Final startup is166 notifications. All receivers
complete without traceback. Runtime: ten hero models,50 registered units (two4077
doors43/44 are source-excluded),100 grasses and SPAWN/RES_OCCUPY/MONSTER/BUILDING_BOOM
visual map components. Original VS100%, client WAITING5/game LOADING3 remain.
Map initialization is proven; gameplay/UI entry has not started.

First C->S observed after409 is546 [EXT43('11'),six equipment IDs,546], followed by
four515 settings. Source cause is246 main-unit setup, not a409 acknowledgment.
They remain unanswered. Exact stop: after409 acceptance, before original core
MapSystem component constructors/Play_Init and later spring/faction-spell/rules/
sound startup. Exact next server packet remains UNKNOWN. Do not jump to228.
No228, recurring235, server update frame, movement, spells/buffs, damage or AI
simulation exists. Source continuous simulation begins at the next PLAYING
CoreGameUpdateFrame; server clocks stay0, client's own visual clock reaches33ms.

236/236 tests, all218 historical cases/18 test files unchanged. DB account/player/
profile/timestamps/migrations identical. All113 original document and package/
config hashes restored; client/gateways/watchers/project DB stopped; ports free.
Guest/database retained, raw evidence ignored, secret audit in phase artifacts.
Exact next task: [7C-7 readiness](analysis/phase7c6-startup-map-init/phase7c7_readiness.md).
Audit captured546/515 and required post409 core component initialization before
planning any separately authorized gameplay-start or synchronization milestone.

## Historical: Phase 7C-5 loading complete; map-init blocked by required startup scope

See [analysis/phase7c5-map-init-boundary/REPORT.md](analysis/phase7c5-map-init-boundary/REPORT.md).
Loading486/227 and genuine487 are live-proven. The full7C-5 success definition is
not claimed:409 acceptance/post409 capture would require prohibited pre409 tick
synchronization and actor/hero/building/grass spawning. Exact stop after487 with
temporary human100/created/readiness=True, before server PLAYING/tick reset/235.
Client WAITING5/game LOADING3, original ten-card VS UI100%; no235/222/409/228 sent.

Same retained aid2/role_guid2/region4 and original PvE Clash Easy. Seven gateway
runs, three authenticated combat attempts, two successful loading runs. Exact
gate7 request486 [BIN human_guid,INT or FLOAT percent,486]. Store min(99,pct),
broadcast gate8 [BIN human_guid,original pct,227] on every update, including repeats.
Source allows regressions/floats; bounded range/identity/session validation is
stricter. All33 broadcasts complete without traceback. Periodic99 is not observed;
both runs naturally send final486/100 then gate7 [BIN human_guid,487].

487 has no extra data or reply. It sets temporary human100 and records original
SetPlayerCreated(guid,True); no actor/avatar is created. AI start100, emit no
loading traffic and are excluded from the online-human/watcher all-loaded check.
Nonfake AI labels initialize100 locally. Human487 is the sole blocker here.

Active source and bytecode: CoreGameUpdate -> PLAYING/ticks0 -> StartServerGame ->
235 -> actors222 -> AI setup/heroes/buildings/grass -> MapInit409 -> remaining
startup ->228 later.409 is gate8 [409], zero arguments, plain frame
0800000008000a0491cd0199; no map/seed/tick/roster/entity payload. It reuses map
context and initializes visual components. It cannot be sent directly after487
without skipping the original order. First post409 wire edge remains UNKNOWN live.

218/218 tests, all202 historical cases/17 sources unchanged. DB account/player/
profile/timestamps/migrations identical.113 original document and package/config
hashes restored; raw evidence ignored; guest/data retained; task processes/DB
stopped and ports free. Secret audit is in phase artifacts. Existing changes kept.
Exact next task: [7C-6 readiness](analysis/phase7c5-map-init-boundary/phase7c6_readiness.md),
bounded initial235 then222/entity-chain audit with explicit startup/spawn scope.
Do not send409 alone or enable228/continuous simulation. No further loading-only
run is needed. New stages progress/complete preserve historical loading capture.

## Historical: Phase 7C-4 authoritative selection and first loading boundary complete

See [analysis/phase7c4-loading-boundary/REPORT.md](analysis/phase7c4-loading-boundary/REPORT.md).
Two live attempts, retained aid2/role_guid2/region4, original PvE Clash Easy controls.
Human 1453 [BIN human_guid,1001,true] validates current owner/session/allocation/map,
active human roster/role, SELECT_HERO3, unexpired deadline, SELECT1 and equal accepted
hero. Temporary status becomes CONFIRM2. Exact gate8 1406 is [EXT47(member_guid),
{BIN select_hero:1001,BIN select_status:2,BIN hero_info:{}},1406]. UI and runtime agree.

Deterministic source-valid AI pool/lane/duplicate policy: allies1002/1004/1018/1013,
enemies1001/1002/1004/1018/1013. Individual1405 then1406, all10 reachCONFIRM2.
Development initial delays2..4s and confirmation2s replace production randomness;
optional forge/loadout parity is deferred. No AI accounts or SQL selection state.
All-confirmed -> FINAL_PREPARE4/full20s, payload left_duration20000,
exchange_hero_list[],vote_left_duration10000. Actual20.213585s. END5 enters
StartLoading inside period entry, so225 precedes END1402 on the wire.

Exact gate8 NotifyStartLoading225 [BIN pvp_5v5_match_pre_com,BOOLfalse,INT1,225].
No roster/skin/tick in225; existing member updates supply heroes. Real client
LOADING step4/game status3 and ten-card VS loading UI proven. First genuine loading
request06:26:24.632045Z: gate7 NotifyPlayerLoadingPercent486 [BIN human_guid,INT0],
33.832ms after225, automatic/per-player, captured UNANSWERED. Expected227 broadcast
is not implemented. No409,228,entities or synchronization. Client-owned scene/resource
loading is part of225; laterWAITING5/99% after socket close is not readiness proof.

202/202 tests; all190 historical tests/16 source files unchanged. Database account,
player/profile/timestamps/migration identical.113 original document hashes and
package/config hashes restored. One loading-generated .dat file preserved privately
before removal. Client/gateways/watchers/project DB stopped, ports free, guest/data
retained; secret audit recorded in phase artifacts. Prior workspace changes preserved.
Exact next task: [7C-5 readiness](analysis/phase7c4-loading-boundary/phase7c5_readiness.md),
bounded486/227 progress then487 and first online map-init dependency audit.
No further7C-4 live run is needed.

## Historical: Phase 7C-3 accepted hero and first confirmation request complete

See [analysis/phase7c3-hero-confirm/REPORT.md](analysis/phase7c3-hero-confirm/REPORT.md).
Two live attempts, same retained aid2/role_guid2/region4 and original PvE Clash Easy.
Source order:1400 atNONE0 ->1402 WAITING1/0ms ->1402 SELECT_HERO3/45000ms,
active_player_list all10 BIN GUIDs. Server members becomeSELECT1; normal1402
receiver updates period/list/countdown while client member status stays0 until1405.

Original Captain America tile ->1452[human_guid,1001,false], accepted at
2026-10-15T05:44:42.609509Z. Exact session/allocation/human/roster/period/status/
deadline/pool/ban/duplicate validation; temporary member hero1001/status1 only.
Gate8 NotifySelectHero1405 [EXT47(human GUID),{BIN select_hero:1001,
BIN select_status:1,BIN hero_info:{}},1405]. EXT47 resolves the existing member.
Real UI model/tile/team portrait and runtime selected/display/member1001/status1
agree.49 distinct connected accepted sample ticks span25.277s; zero tracebacks.

Original Lock Hero button -> gate7 NotifyPlayerConfirmSelectHero1453
[human_guid,1001,true] at05:44:58.257165Z, captured/understood UNANSWERED.
UI's optimistic Unlock is not an authoritative lock; member remainsSELECT1.
No1406 lock ack, loading225, map409,spawn,228 or combat sync implemented.
Source next:1406 statusCONFIRM2, required temporary AI picks/locks, all-confirmed
or timeout ->FINAL_PREPARE4/aitrain20s ->END5 ->StartLoading225. Bytecode confirms
true lock skips cancellation, correcting misleading decompiled indentation.

AI timed lane/pool-based picks are server-owned and deferred because human1453
needs none. Same one human/four alliedAI/five enemyAI; no bot SQL/accounts/profile.
Combat gateway now has period and accept stages, preserving historicalselect.
accept freezes at1453; expiry disconnects without automatic continuation.

190/190 tests; all169 historical tests/15 sources unchanged. Both combat zlib
directions and independent hall stream verified, five hall pongs during selection.
Same database account/player/profile/timestamps/migrations.113 document and original
package/config hashes restored, guest/data retained, client/gateways/watchers/project
DB stopped and all development ports free. Secret audit: zero matches across704
publishable files, see phase7c3-hero-confirm/secret_audit.json. Raw evidence ignored.
No further7C-3 live run is needed.
Exact next task: [Phase7C-4 readiness](analysis/phase7c3-hero-confirm/phase7c4_readiness.md).

## Historical: Phase 7C-2 online roster and first hero-selection request complete

See [analysis/phase7c2-hero-select/REPORT.md](analysis/phase7c2-hero-select/REPORT.md).
Four live combat attempts, retained aid2/role_guid2/region4, original PvE Clash Easy.
Installed map rule is_ai_fill=True, faction slots(5,5). Server supplies one human
position1, four allied AI positions2..5 and five enemy AI positions6..10 in223.mem.
Client generates no extra participants. AI are ephemeral AI2 CombatMembers with
ai_fill_ plus24-hex GUIDs, empty name/icon41, no aid/role/account/credential.
Human identity/profile/group references preserved; position follows slot+1.
group_info={existing group:[existing human]} is required by the hero team panel.
Original proprietary queue population policy remains UNKNOWN; core fill is proven.

--stage select adds gate8 NotifyMessage [hero_select_info,1400], BIN keys/strings.
aitrain NORMAL1/NONE0 uses online SET pool91, temporary human availability87 with
value0; pay-only four excluded, no SQL ownership. AI pool benefitaihero, later
server lane-aware picks/timers remain unimplemented. Real client INITCOMBAT2 ->
SELECTHERO3, original catalogue, ten-member model, FSM[11,2,15,5]. First tile click
Captain America -> gate7 NotifyPlayerSelectHero1452 [human_guid,1001,false], captured
2026-10-15T04:48:56.221710+00:00, unanswered. Four total combat responses: CONNECTED,
session callback,223,1400. No speculative helper notification or native patch.

Stop: request captured, not applied. Client hero/status0 and selection periodNONE0
remain. Original1400 precedes WAITING; next milestone must audit1402 period activation
and1405 acknowledgment before claiming an accepted pick. No lock, loading or sync.
See [Phase7C-3 boundary](analysis/phase7c2-hero-select/phase7c3_readiness.md).

169/169 tests, all156 historical tests/14 sources unchanged. Sole DB account/player2,
profile/timestamps/migrations unchanged.113 original document/package/config hashes
restored; guest/data retained; client/gateways/watchers/project DB stopped; ports
free. Secret audit: zero matches, see phase7c2-hero-select/secret_audit.json. Raw evidence ignored.
Existing bootstrap/session/observe stages remain available. Combat gateway README
contains current startup and reversible staging commands.

## Historical: Phase 7C-1 first post-login battle bootstrap complete

See [analysis/phase7c1-battle-bootstrap/REPORT.md](analysis/phase7c1-battle-bootstrap/REPORT.md)
and four checkpoints. Two live combat attempts, same guest2 / role_guid2 / region4,
original HallUI -> PvE Clash -> Easy -> Match -> Accept. Passive75s reproduced
LOGIN1/no battle with only clock/ping follow-ups. One new source-backed response in
bootstrap-02: S->C IGateClient.notify_message gate8 / NotifyMessage.message bytes,
MessagePack [game_info,1,[1,2],223]. NotifyInitCombatGame opcode223 is not an entity
RPC hash. Dispatch is combat socket -> genv.player.SvrNotify -> NotifyManager.

Minimum game_info: allocated guid, type1 MATCH, stat1 LOGINING, slot5, match_id6,
map pvp_5v5_match_pre_com, mem containing only existing human GUID/MAN1/slot0/camp1,
existing name/hall_stub/group/role_guid, integer active COMBAT_MEMBER_MAP keys.
Original NotifyPlayerLogin explicitly sends this before PlayerLoginGame/rebuild.
Its proprietary CombatService adapter is inferred; recovered ordering and live
client contract are confirmed. No named login success result or empty rebuild needed.

Original InitVisualEnv/mapper5v5_marvel/InitCombatGame completed; LOGIN1 -> INITCOMBAT2,
correct map and human CombatGame, FSM[11,2,15,5].20 healthy connected samples cover19.26s.
Client derives visual selection type 'aitrain', map rules/resources, camera and unit
pools. It does not fill online AI in the unpack path. The original core/local
constructor can fill AI, but no AI is created here. Full roster is the next task.

Next captured client message: NotifyUploadVoiceState gate7/opcode1800 [human,0,0],
automatic CCTalk metadata, unanswered. Stop before NotifyStartHeroSelect gate8/opcode1400
(hero_select_info), which enters SELECTHERO3/gui.GotoHeroSelect. No hero request/UI,
loading, scene spawn, continuous sync or gameplay implemented. Existing match/team UI
remains while visual state waits at INITCOMBAT. No further live run belongs to7C-1.

156/156 tests, all148 historical tests/13 sources unchanged. DB sole account/player2,
profile/timestamps/migrations unchanged.113 original document and package/config hashes
restored, guest/data retained, client/gateways/watchers/project PostgreSQL stopped,
development ports free, secret audit0 matches. No new crash, binary patch or native work.
Use server/combat_gateway/README.md. Exact next task is
[Phase7C-2 roster/hero preparation](analysis/phase7c1-battle-bootstrap/phase7c2_readiness.md).

## Historical: Phase 7B combat handshake and session login complete

See [analysis/phase7b-combat-login/REPORT.md](analysis/phase7b-combat-login/REPORT.md)
and four checkpoints. Two live attempts, same persisted aid 2 / role_guid 2 / MAS 4 and
original HallUI -> PvE Clash -> Easy -> Match -> Accept. Dedicated
server/combat_gateway TCP listener validates NEW_CONNECTION / MSWLOGIN0001 /
private UDID / game_1 against the active hall allocation. First request is plain, 74 B;
connect_reply gate 2 CONNECTED 1 is already compressed: plain `0400000002001001` ->
wire `4889626160606062106004000000ffff`. Separate persistent zlib streams, encryption False.

Attempt 1: only CONNECTED, 20 s connected with hall active and no combat RPC.
Attempt 2: combat-stream ConnectCombatSuccCb (81488578) {map,stub 1,code,time} accepted
on existing PlayerAvatar -> RequestCombatServerTime (339456955) (no parameters) ->
PlayerLoginCombat (1790729274) -> automatic CombatPing (994814091). All unanswered.
Login gate 4 ServiceMessage / CombatService / service_subid 1 (native service_guid),
raw player id, reliable default True, hash_key 0; data {map_guid, is_reconnect=False,
is_watch=False, watch_guid=None, d_i=45-key DeviceInfo.Pack(), hs=0, use_kcp=False}. No code,
aid/role/mode/team field. UDID privately matches connect authmsg. Stop at login capture.

Code is a plain server-supplied string stored by the client, which appends -UDID
for future reconnects. No transformation or initial-login echo. Local deterministic
allocation label is sufficient; original server generation/expiry/reconnect validation
remain unknown. No new authentication or PostgreSQL session state. Hall remains
ONLINE through login (FSM [11,2,15,5]); valid hall pong after planned combat close,
then original reconnect-failure cleanup clears both connections. No KCP implemented.

148/148 tests (120 historical tests; their 12 source files unchanged). DB account/player 2,
profile, timestamps and migrations unchanged. 113 document/config and package hashes restored,
guest/data retained, client/gateways/watchers/PostgreSQL stopped, ports free,
Secret audit: 0 matches. No native crash/patch, roster, hero select, loading or sync.
Startup: [server/combat_gateway/README.md](server/combat_gateway/README.md).

STOP: Phase 7B complete. Exact next Phase 7C task is a bounded audit of the first
server battle bootstrap after the captured, unanswered PlayerLoginCombat. No named
PlayerLoginCombatResult was found. See phase7b-combat-login/phase7c_readiness.md.

## Historical: Phase 7A online match allocation and combat handoff complete

See analysis/phase7a-match-handoff/REPORT.md and five checkpoints. Persisted guest
aid2/role_guid2/MAS4 -> HallUI -> MATCH -> PvE Clash -> Easy (UI 121, match 6 COM5V0,
MatchProto type 3, computer enemy) -> team UI -> Match -> FIND MATCH -> Accept. All visible
online modes need a server team first; no hidden mode, revival path or local practice used.

Chain (C->S gate3 EntityMessage on PlayerAvatar; S->C gate5 typed CLIENT_STUB, named msgpack):
team_CreateTeam 1200695837 {mode_id:121, invite_list:[]} -> team_EnterTeamResult 1576973610
(ret0, group_data leader=self 1x5 slot0) -> RequestMatch 336729417 {match_id:6, match_args:
{version'1', combat_setting, match_setting}} -> RequestMatchResult 1228862504 (ret0,
need_match/need_confirm True, estimated_time0, params{}) -> MatchSuccess 1680144567 (map_guid,
start_tick0, confirm_info [[PackConfirm(self)], []]) -> ConfirmMatch 254487820 {map} ->
ConfirmMatchResult 185209989 -> CombatGameStart 2032088632 {combat_info:{subid1,
gate_ip(msgpack BIN),gate_port22105}}. After 1000ms the client builds a NEW
AsioUdpGateClient(is_combat=True).start_game(10,'game_1',player.id,udid): TCP (USE_KCP already
False), first plain frame connect_server: NEW_CONNECTION, fresh deviceid, entityid raw
MSWLOGIN0001, authmsg = 16-byte udid (private), dstn game_1; no encryption, zipped_enable=1.
Captured unanswered; hall stays connected. No token in handoff; verify code comes later in
ConnectCombatSuccCb (Phase 7B).

Three live attempts: passive-01 (team_CreateTeam unanswered, GROUP edge pending), handoff-02
(whole chain accepted, then native SIGABRT: gate_ip as msgpack str arrived as unicode; client
packs str as bin and unpacks encoding=utf-8), handoff-03 (only gate_ip -> bin; packet captured).
New in-memory modules server/dev_gateway room.py, matchmaking.py, allocation.py,
match_experiment.py, combat_capture.py (passive, never replies); --match-stage/--combat-port.
120/120 tests (102 historical unchanged + 18). DB identical to 6C. Cleanup verified 113 doc and
package hashes, PostgreSQL stopped with data/guest retained, ports free, MuMu running. Residual:
original crash-handler minidump from handoff-02 in app-private storage.

STOP: Phase 7A complete. Next Phase 7B: separate combat gateway — connect_reply on combat
stream, audit ConnectCombatSuccCb, stop at first CombatService.PlayerLoginCombat. See
analysis/phase7a-match-handoff/phase7b_readiness.md. Startup: server/dev_gateway/README.md.

## Historical: Phase 6C original Hero Training complete

See analysis/phase6c-practice/REPORT.md and five checkpoints. Real persisted guest
aid2/role_guid2/MAS4 LOAD -> stable HallUI -> Match -> Training -> Hero Training
-> Captain America1001 -> Start -> CombatUI/mapm1/match301 -> real joystick
movement -> original Quit/Leave -> connected HallUI [11,1,16,5].78 playing samples
cover155.517 device seconds. Bot/minions and core combat run locally, sync=false,
LOCAL=2/PLAYING=4. No hidden revival path, internal flag, observer FSM/state or
native patch was forced. Selected visible original path bypasses matching and
combat endpoints; shared local initializer is original client functionality.

First practice gate3 EntityMessage StartLocalGame=351309359, PlayerAvatar target,
parameters{} is a one-way hall notification, not a request awaiting a callback.
Passive entry exposed missing open_heroes/integrity: minimal profile cleared
public availability. Opt-in --practice adds exact installed openhero91 catalogue
to PlayerAvatar creation; original free training rules work with own_heros{}, no
ownership/progression grant. New practice.py records one ephemeral generation/
aid/role_guid LOCAL_REPORTED lifecycle; empty RPC reports no mode/map/hero.
LeaveCombatGame=1376388969 {'is_play_again':False} or disconnect clears it.
ClientCombatGameOver=749229985 {'gi':...} is one local result upload, unanswered;
no rewards, history or result persistence. No new S->C practice callback/service.

Five attempts (one observer preflight, passive hero blocker, battle-entry proof,
preconnection deadline, full control/teardown proof).296 requests/36 methods;
30 active source hashes and both persistent zlib directions verified.102/102
tests pass, all84 historical test sources unchanged. DB remains exactly one
account/player2, identical minimal profile/timestamps/migrations, no reset.

Cleanup verifies113 original document/config and APK/OBB/native/NPK hashes,
removes temporary overlays/staging, stops client/gateway/watchers/PostgreSQL,
22104 TCP/UDP and55432 free. Data and guest credential retained; MuMu running.
Start with server/persistence/README.md and server/dev_gateway/README.md.
Use prepare.py practice-observe, Phase6C device/proof tools and --practice
--project-guest-device 127.0.0.1:16384 --observation900 --duration3600. Legacy
persistent-hall remains unchanged. No separate game_server process is needed.

STOP: Phase6C complete. No continuous combat-network boundary appeared.
Recommended next milestone is a bounded online battle allocation/handoff audit,
from original RequestMatch/assignment to first actual combat connection packet.
Capture endpoint/session/framing before implementing online combat. Do not begin
general queues, multiple humans or authoritative combat from this local proof.
See phase7_readiness.md. Broad Phase7 work remains unstarted.

## Historical: Phase 6B persistent project guest complete

See analysis/phase6b-persistence/REPORT.md and five checkpoints. Real Session 1
CREATE and fresh Session 2 LOAD prove the same account PK=2/player PK=2,
aid=2/role_guid=2, account msw-guest-2, MAS/4 and minimal SQL JSONB profile through
the original Phase 5 login and stable Phase 6A HallUI. Counts stay one account
and one player, no duplicates. Both backend/client PIDs changed. PostgreSQL was
also stopped/restarted with data retained; row/lifecycle/migration values match.

Identity audit found no project credential slot in TryLoginGame and transient
per-gate deviceid. Project-owned random 256-bit credential lives separately in
Documents/project-guest-v1. Trusted local ADB adapter reads it; reversible observer
logs only SHA256 plus current original deviceid, verified before connect_reply.
No game protocol/auth/debug/SDK field repurposed. UID/UIN/SESSION/auth.u/t remain
absent; SAUTH unchanged. This is one-client local development association, not
public authentication. AccountAvatar remains its audited empty login coordinator;
SQL-backed PlayerAvatar uses committed rows. Fixed ObjectId routing handles are
separate from durable database IDs.

PostgreSQL 18.1 existing binaries, independent project cluster at 127.0.0.1:55432,
ignored .local/postgres/data and .env, SCRAM owner/app credentials. Existing host
5432 service untouched; no Docker/Compose/system install. Small accounts/players
schema, DB identity sequences start=2, unique hash/account relationship, atomic
creation/idempotent load. Versioned checksummed transactional SQL migrations.
DB/credential/orphan/profile errors never fall back to fixture identity.

Profile: base login_entry=950104/hall_stub=0/name=''/level=1, empty hero/combat/
rank/display maps; region stored in player row. No progression/ownership/content
grant. Server clock and LOAD_PLAYER=2 are current-session metadata.

Session 1: 180.768s connection, 34 healthy samples over165.703s, 18 pongs/time
refresh and settings navigation. Session 2: 161.347s, 30 samples over145.442s,
16 pongs/time refresh. Both original FSM [11,1,16,5], entry finished, loading
hidden, network wait false, final visible HallUI ping35ms. Original callbacks
and both persistent zlib directions independently validated. 84/84 tests pass,
including all60 prior test sources unchanged and real PostgreSQL integration.

Cleanup: original112 document/config and APK/OBB/native/NPK hashes verified,
temporary overlay/server-list/player-local/chat/combat files removed/restored,
client/backend/watchers stopped, TCP/UDP22104 free. PostgreSQL stopped with data
retained; dedicated guest credential remains on client. No raw project secret
in publishable files. Emulator stays running. See cleanup.json/secret_audit.json.

Startup: python -m server.persistence.dev_db start; then persistent gateway
--project-guest-device 127.0.0.1:16384 with prepare.py persistent-hall and original
account proof watcher. Full START/STOP/explicit RESET and staging workflow:
server/persistence/README.md and server/dev_gateway/README.md. Normal startup
never wipes accounts. Existing legacy proof modes remain available.

STOP: Phase 6B complete. Exact next Phase 6C milestone is a bounded source/wire
audit of one existing practice-entry path from the persisted player's HallUI,
identify its first request/response and battle-preparation dependencies before
implementing one source-supported practice creation response. No practice/match
button used or Phase 6C implementation started. See phase6c_readiness.md.

## Historical: Phase 6A stable minimal hall complete

See analysis/phase6a-hall-bootstrap/REPORT.md and checkpoints 01 through 04.
Three live iterations: instrumentation preflight, 60 s passive hall catalog,
181.018 s responsive hall observation. Original Phase 5 login is preserved.
Hall-only login_type=LOAD_PLAYER(2) lets original hall entry initialize FSM
[ONLINE=11, IN_HALL=1, OUTOF_GROUP=16, MATCH_IDLE=5]. No client FSM/UI assignment.

Confirmed GetHallActs=1110560292, C->S gate 3 EntityMessage, same PlayerAvatar.
S->C gate 5 GetHallActivityCb=121271383, MessagePack {'_': [[]]}, positional one
empty activity list. Callback completes once; later activity wait no longer times
out. HallPing=104647234 -> HallPong=24376704 echoes {'time': incoming integer};
18 original pong completions. RequestServerTime=213694837 -> UpdateServerTime=
755078075 uses {'t': current server epoch milliseconds}; 120 s timer live-proven.
Persistent zlib in both directions verified against exact captures.

34 healthy post-entry samples span 165.581 s of device wall time. HallUI loaded,
gate status 5/con_type 1, entry finished, common loading hidden, hall network wait
false; final ping 36 ms. Settings opens/closes through actual UI and returns to
visible hall. No critical hall dataset retry/error. 25 server frames / 512 bytes:
five login frames plus 20 hall responses. Later HOSTED/prompt follows planned
gateway deadline close. Raw legacy reason 'next_rpc_captured' is preserved;
deadline reporting fixed and socket-tested afterward.

30-method catalog covers 95 post-login TCP RPCs across both sustained runs.
Unknown optional response contracts were not guessed. Push/AppsFlyer/action/SDK
reporting, social/settings/mail, shop/race/talents/missions/battle-pass and combat
probe uploads remain unanswered. Store async timeout, product HTTP 404, absent
auth.u and optional channel/probe failures do not block minimal hall use.
No full inventory/ownership, progression, match/practice or combat service added.

60 tests pass, all 51 Phase 5 test sources unchanged. Modular activities.py/hall.py;
Phase 5 player profile untouched except hall-specific profile hook adds login_type.
163 active source hashes verified against fresh archive selection. No recovered
Python host execution, native patch/Ghidra, SDK authentication or database.

Cleanup verifies original 21 document hashes/neox and unchanged APK/OBB/native/
original NPKs, removes all staged development files, stops client/gateway/watchers,
port 22104 free. Normal client updater downloaded 91 extension NPKs; preserved with
hashes and left unchanged. Emulator remains running; no external chooser active.

STOP: Phase 6A complete. Exact next Phase 6B milestone is durable backend-owned guest
identity/minimal account-player profile and restart/reload proof into the existing
login/hall flow. Phase 6C practice/match creation remains separately scoped.
See phase6b_readiness.md. No persistence or match work has been started.

## Historical: Phase 5 development login success complete at actual lobby entry

See analysis/phase5-login-success/REPORT.md and five checkpoints. One real-client
run accepted PlayerAvatar promotion through inherited become_player, gate index
5/EntityMessage, inner 1487976255, target raw MSWLOGIN0001 (hex
4d53574c4f47494e30303031), omitted parameters/default reliable. Plain frame:
180000000500120c4d53574c4f47494e303030311a0610fedc858b0b.
Actual 13-byte compressed continuation: 42f215dcc5305f01000000ffff.

The proven 164-byte player creation continuation plus 13-byte promotion were
encoded with the same compressor and sent in one TCP write after actual
TryLoginGame/account proof. Original create callback at device 17:39:01.231,
promotion 17:39:01.232, sequence 3 -> 4. No client timer/dispatch/FSM patch.
Original PlayerAvatar.on_become_player and EventOnPlayerLogin completed. FSM
ONLINE=11, status [11,0,0,0], genv.player is exactly the registered player.

Original OnLoginSucc entered and returned, then hall_main.Start entered at
device 17:39:01.237 and completed at 17:39:03.348. GotoUi completed at
17:39:03.133: LoginUI -> HallUI, gui.login_ui=None, ui_type 3 -> 2, stage 0 -> 1
(HALL). login_step remains 3 by original behavior. This is real development
login success, not just entity/socket acceptance. Native SDK privacy UI appeared
over HallUI; it was not dismissed to continue testing.

Known limitation: SDK UID/UIN/SESSION and auth.u remain absent. OnLoginSucc skips
its local account-saving branch with the source-backed warning, while its caller
continues normally. No official SDK authentication or persistent account is
claimed. Compatibility player identity/profile is unchanged from the proven
minimal bootstrap. MAS=4 and original SDK SAUTH remain unchanged.

First actual lobby boundary is original hall_main.Start/InitHall and GUI switch.
First captured post-promotion RPC ngpush_RegisterService=457666973 is login-side
SDK push reporting, not GetHallActs. Gateway stopped without replying after
five frames/251 bytes; GetHallActs/lobby responses=0. Later ONLINE -> HOSTED is
the planned gateway disconnect. No broad lobby response/implementation followed.

49 tests passed before live send, 51 final tests pass, all 44 prior tests unchanged.
134 selected source hashes valid; no native patch/Ghidra work/recovered Python
execution/SDK recreation. Cleanup verifies all 21 document hashes and runtime
config restored, packages/native/NPKs unchanged, generated overlay/server list/
agreement/player local data/chat queue/combat marker/screenshot removed, client/
gateway stopped, TCP/UDP 22104 free. MuMu stays running. No further live attempt.

Phase 5 development login/bootstrap milestone is complete. Exact next separately
scoped milestone: Phase 6A minimal hall bootstrap audit, starting with GetHallActs
and the first hall datasets. No lobby response is implemented yet.

## Historical: login request and PlayerAvatar creation, early lobby boundary

See analysis/login-completion/REPORT.md and checkpoints/01 through 05. Original
SetDefaultLocation(ERegionCode.MAS=4) resolved the no-UID default lookup, without
changing SDK identity or SAUTH. Real TryLoginGame was captured: C->S gate index 3,
EntityMessage, inner index 1900374146, AccountAvatar target, ten-field MessagePack
map. entry=0, pid='', is_new=false, region=4, sauth=479 bytes unchanged, remaining
flags/defaults unchanged; auth.u/t absent. First plain frame 1841 bytes, compressed
1159 bytes. Full SDK/device data and exact bytes remain ignored private evidence.

Replacement backend's opt-in login experiment uses in-memory compatibility
identity and the accepted native create_entity path. PlayerAvatar class index
1873386716, raw ID MSWLOGIN0001/hex 4d53574c4f47494e30303031. Minimal init is
server milliseconds plus base/hero/combat/rank/display maps. Base identity is
project-owned msw-development/aid=1/role_guid=1, login_entry=950104,
hall_stub=0 and region=4; remaining records use client defaults. Original init
and creation succeeded, correct registry/proxy, received_seq=3, no init traceback.

STOP boundary arrived BEFORE promotion: original activity constructor schedules
RequestHallActivity, whose 100ms retry sends GetHallActs after proxy installation.
Actual C->S gate index 3/EntityMessage, inner 1110560292, PlayerAvatar target,
parameters=80 ({}), reliable default true. Host UTC 09:06:14.823381. Exact plain:
1b0000000300120c4d53574c4f47494e303030311a0610c8b88ea308220180.
27-byte compressed continuation:
92668057983efeee9e7ed00af3c48ebec51c4a8c0d00000000ffff.

No PlayerAvatar promotion or lobby response sent. genv.player absent, player
FSM NONE, login_step=3/stage=0; no ONLINE/EventOnPlayerLogin/hall_main.Start or
login UI exit observed. Login success is NOT complete. Do not interpret the early
lobby dataset request as successful login. Later disconnect was gateway-induced.

Two evidence-backed live runs; 44 final gateway tests pass with all 34 earlier
tests unchanged. Server changes stay modular and opt-in. Cleanup verifies original
neox/default queue/setup_config and all 21 document hashes restored, packages/
native/NPKs unchanged, overlay/server-list/agreement/screenshot removed, client/
gateways stopped, TCP/UDP 22104 free. MuMu stays running. No native patch, SDK
emulation, recovered Python host execution, database or lobby implementation.

Exact next bounded milestone: audit tightly ordered PlayerAvatar creation and
promotion before the constructor's 100ms activity retry, prove ONLINE/
EventOnPlayerLogin/genv.player/hall_main.Start, then stop with GetHallActs
unanswered. Minimal hall bootstrap belongs to a later milestone. No further
live send belongs to this stopped task.

## Historical: Phase 5D complete at the pre-request region boundary

The real installed ARM64 3.23.1327 client accepted exactly one AccountAvatar
become_player promotion. See analysis/phase5d-become-player/REPORT.md. Matched
native wire method is server-to-client IGateClient.entity_message index 5,
mobile.server.EntityMessage. Required method=3 Md5OrIndex; optional routes=1
bytes, id=2 bytes, parameters=4 bytes, reliable=5 bool/default true.
Inner become_player is the inherited CLIENT_STUB with no arguments, salt '0',
index 1487976255. Target is the registered AccountAvatar raw ID MSW5CACC0001,
hex 4d5357354341434330303031. Omitted parameters explicitly dispatch as {}.

Plain promotion: 180000000500120c4d53573543414343303030311a0610fedc858b0b.
Actual 22-byte wire continuation: 92004ab33208a1084bb109fcbbd3dacd0d000000ffff.
The same compressor follows accepted connect_reply and create_entity; encryption
remains false. All 34 gateway tests passed before live send, with all 25 prior
tests unchanged. New promotion/state/proof handling stays in server/dev_gateway.

Live host UTC 2026-10-14: promotion sent 07:14:07.568871; client EOF
07:14:07.598476; original promotion proof verified 07:14:08.106849.
Native dispatch delivered reliable=True, correct ID/index and empty parameter
bytes. Original on_become_player ran; received_seq 1 -> 2; genv.account was exactly
the entity at original AccountLogic.login entry, proxy owner/stub matched and
hall_net_status became NORMAL(1). Original callback completed without dispatch
or schema error. This is accepted promotion, not merely a successful socket send.

The active account was transient: AccountLogic.login read normal metadata and
SDK SAUTH_JSON, then region 0 invoked original GotoLoginStage. InitLoginStage/
ClearLoginConnection destroyed the account and proxy, emptied the registry and
cleared/disconnected the gate. genv.account/player end absent. At promotion the
normal discovery refresh had already moved login_step from LOGIN(3) to WAIT(2);
the region restart moved it to HTTP(1), stage remains LOGIN(0). No ONLINE event.

SDK UID/UIN/SESSION remain empty, native login false, initial account_info={}.
SAUTH_JSON is nevertheless a real SDK-generated 479-byte string, preserved
unaltered. account_login_region=0, account_region_dict={}, auth.u absent and
default-region queue empty, so GetLocationCodeByUid returns 0. Country MY is a
separate field. TryLoginGame was never invoked/sent: no outgoing entity RPC or
post-reply TCP bytes arrived. No first login/player request exists to answer.

Exact next bounded task: establish an explicit existing nonzero ERegionCode
through the original region/default API with a fresh backup, preserve absent
identity and unaltered SDK auth, then recreate/promote once to capture actual
TryLoginGame. Default-region fallback can satisfy the local no-UID guard;
MAS=4 is an existing active enum, but no region was assigned in Phase 5D.
Source prediction is C->S IGateService.entity_message=3, EntityMessage, inner
TryLoginGame=1900374146, ten-field MessagePack map. Stop at capture and answer
nothing. No PlayerAvatar/login-success handler has been implemented.

Cleanup verified: original neox.xml/setup_config and all 21 document hashes
restored; APK/OBB/native/document NPK hashes unchanged; override/server_list/
agreement/screenshot removed; client/gateway/logger/bounded Ghidra stopped;
TCP/UDP 22104 free; external Google chooser dismissed without account selection.
MuMu stays running. Normal logs and ignored local raw evidence/backups retained.
Recovered-client trees were not changed; recovered game Python was never executed
on the host or staged to the device. See phase5e_readiness.md and cleanup.json.

## Historical: Phase 5C complete

The real installed ARM64 3.23.1327 client accepted its first server-initiated
AccountAvatar creation. See analysis/phase5c-account-avatar/REPORT.md. Matched
ARM64 create_entity is IGateClient index 3, mobile.server.EntityInfo: optional
routes=1 bytes, type=2 Md5OrIndex, id=3 bytes, info=4 bytes, all wire 2.
Md5OrIndex.md5=1 bytes optional; index=2 sint32 optional/default -1, wire 0,
ZigZag encoded. Active messages match matched native descriptors.

Minimum bootstrap: type.index=1222445948 for AccountAvatar with live salt '0',
a unique canonical 12-byte ObjectId ID, info=80 (MessagePack {}). No UID,
region, name, avatar/profile or SDK field is required by creation. The active
AccountAvatar blob is unchanged by the updater; init_from_dict is a verified
no-op, native bytes 8f000006. ID MSW5CACC0001 is raw 12 bytes, represented as
ObjectId string 4d5357354341434330303031, and need not match device/session data.

Plain creation frame:
1b0000000300120610f8ade88d091a0c4d5357354341434330303031220180.
Sent compressed bytes:
9206d2cc0c426c023fd6bee8e594e2f10d0e37757674763630303054626c00000000ffff.
These 36 bytes continue the same zlib stream as connect_reply. Encryption
remains false. The bounded gateway now has separate entity payload/bootstrap
modules, fresh runtime proof gating, exact send logs and 25 passing tests,
including all 15 unchanged Phase 5B tests.

Live host UTC 2026-10-14: TCP accept 06:31:35.424981, connect_reply sent
06:31:35.457978, CONNECTED proof verified 06:31:35.981846, one create_entity
sent 06:31:36.216056, gateway closed at 06:31:51.216815 after 15 seconds.
Original constructor/init/on_entity_creation and success log ran. EntityManager
contains AccountAvatar with an AsioServerProxy whose stub is the live TCP gate
and owner is the entity. received_seq changed 0 to 1. genv.account/player stayed
absent, login_step=3/stage=0. No next TCP bytes/RPC or creation error appeared.
The login UI remained visible. Later disconnect is the deliberate harness close.

An earlier no-entity preflight timed out at the host guard because native opcode
bytes were compared with normalized bytecode. Observation hooks were corrected
to use raw bytes and retain class originals across KCP-to-TCP fallback. No
entity packet value changed, and only one creation was sent across all runs.

become_player was not attempted. Wire catalog/source identifiers are known,
but promotion enters AccountLogic.login with SDK/UID-region prerequisites not
established by the empty-identity diagnostic flow. Runtime region lookup has
no UID. Exact next step: audit matched ARM64 entity_message/become_player and
active SDK/UID-region prerequisites before one bounded promotion experiment.
See analysis/phase5c-account-avatar/become_player_readiness.md and
phase5d_readiness.md. Do not fabricate PlayerAvatar or answer TryLoginGame yet.

Cleanup verified: MSW, gateway, logcat and bounded Ghidra process stopped;
TCP/UDP 22104 free; original neox.xml/setup_config restored; all 21 document
hashes match fresh backup; override/server_list/agreement/screenshot removed;
APK/OBB/native/document NPK hashes unchanged. MuMu remains running. Normal logs
and ignored local evidence/backups are retained. Recovered-client was not edited
and recovered game Python was never executed on the host or staged to device.

## Historical: Phase 5B complete

The first replacement-server response was accepted by the real installed ARM64
client. See analysis/phase5b-connect-reply/REPORT.md. Matched ARM64 descriptors
are byte-identical to Phase 4 native dumps; connect_reply is IGateClient index 2,
ConnectServerReply with required field 2 type=CONNECTED(1), optional routes,
entityid and extramsg omitted. Bounded ARM64 Ghidra MCP evidence is preserved
with explicit ELF mapping and derived-image provenance; no ARMv7 addresses were
used as ARM64 evidence.

Critical transport refinement: enforce_encryption=False, but zipped_enable=1.
The initial connect_server is plain, then the original client enables persistent
zlib before receiving the reply. Native defaults are level -1, window 12, memory
5, strategy 0, Z_SYNC_FLUSH. The plain reply frame 0400000002001001 was sent as
16 wire bytes 4889626160606062106004000000ffff. No seed/RSA/ARC4 work was needed.

Live 2026-10-14: UDP probe at 04:21:50.709488 UTC; natural TCP accept at
04:21:55.863181; valid fresh connect_server at 04:21:55.898996; one reply at
04:21:55.899955. Native callback delivered type=1 with empty entityid/extramsg.
Original callback changed con_type 0 to 1 and removed its reply callback. The
client stayed connected for 15 seconds, sending no next TCP bytes/RPC. It
remained at login_step=LOGIN(3), stage=LOGIN(0), account/player absent. The later
disconnect followed the gateway's deliberate observation-boundary close.

Server code is server/dev_gateway with framing, connect schema/parser, persistent
zlib and one-response capture; 15/15 tests passed before live send. Passive
dev_gate_probe remains separate. The observation override logs original state
without changing converters/reply behavior. Its gate guard now checks selected
server number and exact endpoint pool, fixing discovery row-object replacement
that blocked an initial no-response preflight.

Cleanup verified: client stopped, listeners/logcat/task Ghidra backend stopped,
neox.xml restored, all 21 original document files match the fresh backup,
temporary override/server list/agreement/screenshot removed, APK/OBB/native/NPK
hashes unchanged. No development files remain on device; MuMu remains running.

Exact next step: audit matched ARM64 create_entity index 3 and active 3.23.1327
AccountAvatar initialization/promotion requirements before planning one bounded
entity-creation experiment. There is no new client RPC to answer yet. No
AccountAvatar or PlayerAvatar was fabricated, and no broad login/game work was
implemented. See analysis/phase5b-connect-reply/phase5c_readiness.md.

## Historical: Phase 5A complete

The installed ARM64 3.23.1327 client reached the original ConnectGate path and sent its first real RPC. See analysis/phase5a-unblock/REPORT.md. A harmless runtime marker was proven first via a discrete/sys script loader added to the backed-up loose runtime neox.xml, loading Documents/dev-phase5a/script/game_hall/__init__.nxs. Project-owned source was compiled by the client through an encoded NXS wrapper; no recovered modules were executed/recompiled on the host or copied to the emulator. APK, OBB, and every NPK stayed unchanged. Documents/engine.xml alone did not add the working loader.

The scoped hook handled only netease_global err_code=10/code=1002 in LOGIN with empty UID/UIN/SESSION and the validated dev gate. Native SDK login remained false; no identity was fabricated. The normal LoginChannelSuccCb/TryEnterGame continuation and Python IsLogin guard were used. The real UI setter selected 950104 reliably across discovery refreshes; normal gate selection picked its sole dev5a endpoint 192.168.1.42:22104. The SDK shutdown sentence is confirmed in LoginCallback.onFailure(code=1002, minor_status=102); its upstream remote/local/cache origin remains unknown.

Live initial UDP: 03:18:41.273849 UTC, 192.168.1.42:55678 -> 192.168.1.42:22104, 22 bytes `01000000000000000000000000000000000000000000`, followed by nine one-byte `01` retries. Natural TCP accept at 03:18:46.418947 UTC from 192.168.1.42:58162, 5145.0978 ms after first probe. First complete frame at 03:18:46.457011 UTC is connect_server index 2, 40-byte frame / 34-byte protobuf: `24000000020010001a1836616365663439333432316161396231633731626361653022002a003200`. NEW_CONNECTION=0, native-generated deviceid=6acef493421aa9b1c71bcae0, entityid/authmsg/dstn empty. Runtime explicitly disables encryption. Catalog decoding retains Phase 4 ARMv7 provenance; it is not a new ARM64 descriptor extraction.

The passive probe closed after that frame, sending zero UDP replies and zero TCP application bytes. No login response, account/player avatar, lobby or matchmaking was implemented. Client is stopped; listeners closed; original neox.xml restored; all 21 document files match the initial backup byte for byte; all test override/server-list/agreement files removed. Normal runtime logs are preserved. MuMu was running at this task's start and was left running. See cleanup.json and dev-overrides/README.md for the repeatable workflow.

Exact next Phase 5B step: audit matched-build session/method-table/ConnectReply compatibility for the observed unencrypted connect_server branch before planning any response experiment. Do not treat this capture as authenticated login success.

## Historical: earlier Phase 5A attempt

Phase 5A was attempted and remains incomplete. See analysis/live-transport/REPORT.md and test_runbook.md. Project-owned passive UDP/TCP tooling is in server/dev_gate_probe/probe.py; all eight parser/socket checks passed using separately labeled synthetic traffic. The real-client listener on 192.168.1.42:22104 ran 01:52:19.181710-01:55:19.185385 UTC and received zero UDP packets and zero TCP connections. No real first RPC or fallback timing exists. Do not substitute the synthetic seed-shaped reachability fixture for client evidence.

MuMu instance 0, Android Device, was initially stopped and contained no MSW installation. It was started using the installed mumu-cli, with ADB endpoint 127.0.0.1:16384. The original APK/OBB were installed unchanged and verified against device hashes. The client required its normal resource updater to reach login, so active script version is 3.23.1327, engine 3.23.0 (2.29.1), ARM64 native library hash 63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f. Phase 4's native analysis was ARMv7 with original script metadata 3.23.1293; retain this build/ABI distinction.

Actual document directory is /storage/emulated/0/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents, confirmed by engine/launcher paths and ADB access. The document server_list row `950104 Phase5A_DEV pub dev5a 192.168.1.42:22104` loaded: runtime valid_server=[18, 950104]. Server 18 remained auto-selected. The existing empty 7758521 manual-selection hook was staged, but selecting a server first invokes SDK login. The SDK guest path returns a service-shutdown notice. This pre-transport SDK session barrier, not the document hook or host reachability, is the exact blocker. Development-gate selection and real-client redirection are unproven.

Ethernet 192.168.1.42/24 is active; configured Wi-Fi 192.168.1.4 is disconnected. MuMu wlan0 is 10.0.2.15/24, routing to the PC through 10.0.2.2. Ping and separate synthetic UDP/TCP checks succeeded; NAT presents source 192.168.1.42 to the PC listener. No firewall, DNS, proxy, router, script overlay or native patch was used, and no APK rebuild was needed for setup. MSW was force-stopped and both test document hook files were removed after hash verification. Original discovery was never overwritten. The new installation and official updates remain for follow-up. No recovered game code was executed or copied to the emulator, and no gate/session/login response or account/player state was implemented.

Immediate next action: resume Phase 5A on an installation with a legitimate usable SDK session, prove dev gate selection, then capture the original KCP probe and natural TCP fallback's first RPC using the existing passive tool. If such a session is unavailable, separately investigate a newly authored transport-only diagnostic entry through a proven existing loader, without executing recovered modules or implementing authentication. Do not begin Phase 5B until the real first RPC is captured. Phase 5B should first audit matched-build session compatibility, based on the observed method and active compression/encryption behavior. See analysis/live-transport/phase5b_requirements.md.

Cleanup confirmed: MuMu instance 0 was gracefully shut down to its original stopped state; port 22104 has no remaining listeners. The original workspace APK and OBB hashes remained unchanged after the experiment.

Phase 4 bounded login investigation is recorded under analysis/protocol-login. It traced original HTTP discovery and the document server_list append hook through gate construction, native KCP/TCP transport, protobuf framing, AccountAvatar creation/promotion and TryLoginGame. The native descriptors, Ghidra pseudocode/instructions/xrefs, source excerpts, synthetic frames and input integrity checks are preserved. No recovered Python was executed, no server implemented and no APK/OBB/NPK or recovered source changed.

Confirmed native framing: LE32 body length excluding the prefix, LE16 service-local method index, then protobuf. Entity info/parameters inside protobuf use MessagePack. Native first KCP payload is 22 bytes, 01 followed by 21 zeros. First gate RPC is seed_request (0) when enforce_encryption is enabled, otherwise connect_server (2); start_game's 5 is a timeout. AccountAvatar creation needs a valid ObjectId and encoded map; promotion is the separate become_player entity RPC and triggers TryLoginGame. Actual login success is PlayerAvatar promotion -> ONLINE FSM -> EventOnPlayerLogin, not a fabricated TryLoginGameResult success code.

Phase 4 exit criteria remain partially open. Packaged conf/pub.conf and conf/local_test.conf were located in original res.npk, EXPK decoded and preserved, but Oodle expansion is unsupported by current tooling, so active session flags remain unknown. The native seed callback supplies an integer whereas Python expects seed.seed; client SessionKey wrapping and native server RSA expectations also differ. Installed document paths, overlay precedence and a complete KCP data transport remain unverified. Normalized bytecode corrects a misleading recovered _ConnectFailed source shape: jumps at offsets 387 and 480 skip final cleanup on retry/TCP paths. Do not repair recovered sources to hide this discrepancy.

Next bounded experiment is specified in analysis/protocol-login/phase5_requirements.md: establish a single selectable dev gate via local config or isolated discovery DNS/TLS, log its 22-byte UDP probe, let KCP timeout, accept the original TCP fallback on the same port and capture its first seed_request/connect_server frame. This phase did not run that experiment. Account response testing remains conditional on transport/session validation; full PlayerAvatar/profile and lobby work remain outside scope.

Phase 3 original-versus-revival analysis is complete. All 988 overlay inputs are accounted for: 7 identical source bodies, 960 modified, 21 revival-only, zero unresolved comparisons. Comparison excludes the four verified decompiler header lines; only redirect.py is byte-identical including headers. Mechanical changes total 61,257 added and 52,981 removed lines, including 2,120 lines in new files. See analysis/revival-diff/REPORT.md for definitions and algorithm limits.

The main finding is that login_main.py removes two internal-build restrictions on the existing offline map selector. That branch calls original StartLocalGame, which supports no online player, generates local IDs/default fields, and uses nonsync notification dispatch. Normal discovery/authentication, server-created player/profile, lobby entry, matchmaking and online combat still use server-facing code. No synthetic online account, fake lobby or mocked matchmaking response was found in the high-signal diffs or the 21 new scripts. connect_combat.py adds an ENTERED hall-state assignment only after real connection success. Most other changes are data/build updates and a coherent Tianmu cosmetic feature.

Attribution caveat: original named scripts carry global 3.23.1293 build metadata; overlay named scripts carry Taiwan metadata across 3.23.1277-3.23.1311. Differences cannot all be attributed to revival authors. New means absent from this supplied original, not proven newly authored. The installed APK, native code, archive precedence and runtime playability were not evaluated.

Active analysis artifacts: analysis/revival-diff/REPORT.md, file_mapping.json, diff_summary.json, category_inventory.json, high_signal_changes.md, revival_only.md/json, behavior_map.md, phase4_targets.json, investigation_scan.json, input_fingerprints.json, validation.json, and 981 unified diffs. Reproduction: .venv/Scripts/python.exe analysis/revival-diff/build_diff.py, then scan_and_targets.py, then verify_analysis.py. Validation checks all 12,473 input blobs, 12,473 .pyc and 12,472 .py against the manifests, verifies both manifests unchanged, and reconstructs every changed source exactly from both its diff and JSON regions. Recovered game code was never executed or modified.

Exact next action for Phase 4 investigation: start at game_hall/login_stage.py::ConnectGate, recovered-client/original/py/76eb299e.py:1070. Follow AsioUdpGateClient(..., proto='msgpack') and start_game(5, login_gs_name) into connection/session events and the first AccountAvatar creation/promotion. AccountAvatar.on_become_player then calls existing AccountLogic.login / TryLoginGame. Treat HTTP discovery as a prerequisite. Determine the bounded login handshake and entity event order before tracing lobby/matchmaking broadly. The 15 prioritized groups in phase4_targets.json include exact function lines and questions. No server implementation or broad protocol reconstruction was started; stop point remains completed Phase 3 analysis.

Full controlled recovery has processed both archives. The seven-gap follow-up recovered six more sources. Original source recovery is 11,484/11,485; revival source recovery is 988/988. Validated normalized Python 2.7 bytecode covers all 12,473 inputs. Only original lib/py_compile.py remains a source gap, with its noncanonical value-stack control flow documented. It is absent from the overlay and blocks none of the 988 comparisons. Server work has not started. Recovery history follows.

## Current artifacts

- Bootstrap: dump/redirect/redirect.py, redirect.marshal, redirect_tree.json. Unchanged.
- Original blobs: tools/denpk2/extracted-original-backup/blobs. Use these, not revival-extracted, for original-client recovery.
- Decoder: tools/msw_script_decoder.py.
- Usage: tools/MSW_SCRIPT_DECODER.md.
- Latest report: dump/script-decoder/coverage300/REPORT.md.
- Fixed 300-script manifest: dump/script-decoder/coverage300/manifest300.json.
- Final source/results: dump/script-decoder/coverage300/final300 and final35.
- Original 35 manifest: dump/script-decoder/sample_manifest.json.
- Exact commands, stage summary, coverage, failures, and hash integrity: coverage300/commands.json, summary.json, opcode-coverage.md, initial-failures.json, input-integrity.json.

## Proven pipeline

Raw AA 5B entry -> fixed-state EXPK RC4 -> historical rotor -> zlib -> XOR first 128 bytes with 0x9A -> reverse -> Python 2.7 marshal -> recursive NeoX normalization -> decompile -> independent Python grammar validation.

The EXPK stage is proven by FUN_00efc530/FUN_0100176c, fixed permutation at Ghidra 0x01ec5228. AA 5B becomes 1D 04 and then 78 DA after rotor. --input-stage nxs starts at rotor for content already obtained through native archive reading. No Python 2 runtime is required.

## Expanded validation

The new 300 scripts are disjoint from the original 35. Selection: 43 import/control-flow targets, 40 very small size quantiles, 164 medium, 45 large, and 8 additional largest entries. Only metadata of other files was inventoried. Filename hashing reproduced all 35 known paths before selecting import targets.

Final: 300/300 new scripts and 35/35 originals passed every stage and produced grammar-checked Python. The new set processed 6,041 code objects, 966,991 normalized instructions, and 571 occurrences of 0x94. Combined: 6,298 code objects, 1,048,166 instructions, and 592 super-instructions.

The new set includes 46 scripts with generators, 54 with closures, 109 with loops, 50 with exceptions, 15 with finally, 8 with with-statements, 109 with classes, and 15 initializers. Maximum nesting depth is five and maximum code-object count is 828.

All 30 tests pass. All 335 original hashes and final source hashes were checked and matched. Recovered MSW code was never executed.

## Issues resolved

Initial 300 run: 292 fully recovered, six normalization failures, two grammar failures.

- Line tables: CPython 2.7 (255, 0) continuation pairs may occur inside an instruction. Relocation now accumulates them until an actual line change, retaining real boundary and range validation. Unchanged offsets retain original lnotab bytes.
- Unicode: xdis 6.1.7's representation emits malformed strings and drops characters. A decompiler-only adapter escapes literals correctly. Normalized marshal data is untouched; a regression checks all 256 codec-table characters against the original constant.

Every initial failure and exact reason is recorded in coverage300/initial-failures.json. All pass after the fixes.

## Opcode status

The 118 regular mappings and explicit 0x94 expansion remain unchanged. Real-script coverage rose from 61 to 100 regular mappings, with 39 newly exercised mappings. No unmapped opcode, new super-instruction, or unresolved super-instruction appeared. No Ghidra handler change was needed in this stage.

ARMv7 binary SHA-256: 08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9. PyEval_EvalFrameEx: Ghidra 0x0131f094. Dispatch: 0x0131f516, opcode-1. Widths: one byte below 0x5A, three bytes otherwise. 0x94 expands to LOAD_FAST 0; LOAD_CONST arg, relocating jumps and line tables. 0x74 retains the following ordinary STORE_FAST after FOR_ITER normalization.

## Batch preparation

Normal mode allows up to 300 inputs. More requires explicit --batch. --batch-dir requires --batch. Every invocation requires --out and rejects output paths inside or enclosing source blob directories.

Batch mode uses isolated workers, per-file timeouts, atomic reports, and continues after failures. It resumes automatically only after matching input and source hashes, input stage, decoder fingerprint/dependency versions, and requested debug artifacts. Failed, changed, missing, or interrupted outputs are retried.

Preparatory smoke checks used two already validated copies plus a corrupt fixture: later valid files recovered after failure, verified outputs were skipped on rerun, and a changed output was regenerated. The subsequent full recovery also verified 20/20 resume skips against real checkpoint outputs.

## Reproduce validation

~~~powershell
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --manifest dump\script-decoder\coverage300\manifest300.json --out dump\validation300
.\.venv\Scripts\python.exe tools\msw_script_decoder.py --manifest dump\script-decoder\sample_manifest.json --out dump\regression35
.\.venv\Scripts\python.exe -m unittest discover -s tools -p 'test_msw*.py' -v
~~~

## Next action and remaining scope

Full recovery outputs are under recovered-client/original/py, original/pyc, revival/py, and revival/pyc. Read recovered-client/REPORT.md and both archive manifests before continuing. Blob stems identify published files; original virtual filenames and source/output SHA256 hashes are manifest metadata. All input hashes matched their pre-run inventories. Recovered game code was never executed.

The full run processed 112,155 code objects and 11,437,639 normalized instructions. Regular opcode coverage increased from 100/118 to 111/118, exercising eleven existing mappings for the first time. The known 0x94 super-instruction occurred 10,291 times. No unknown opcode, new super-instruction, or mapping change was needed. Seven regular mappings remain unobserved, including EXTENDED_ARG, which has synthetic coverage.

Final tests: 40/40 passed. Recovery now always preserves .pyc and verifies its hash on resume. Other fixes cover future print_function grammar, Unicode literal rendering under unicode_literals, Python 2.7 surrogate Unicode constants, and explicitly warned zero-only zlib suffix padding. The bootstrap payload matches the existing recovery exactly. Four large-module timeout cases recovered with 600-second isolated retries.

The seven-gap follow-up recovered achievement_util.py, cardplay_util.py, setting_switch_waitting.py, choose_friend.py, comp_hero.py, and revival login_main.py directly from preserved normalized .pyc. The six new sources are published with the existing blob-stem naming and manifest conventions. All normalized bytecode and original blobs remain unchanged.

Scoped uncompyle6 adaptations repair recursive lambda conditionals, absolute boolean-target checks, conditional decorator/ternary grouping, compound early returns, and optimized loop-return joins. They also represent a conditional jump to the next instruction as a truth test with an empty body, and a forward skip after a call as a retained local plus omitted unreachable instructions. The latter requires no external entry into the skipped block and a supported suffix whose stack operations never consume the retained value. Adaptations are attempted only after ordinary decompilation or source grammar validation fails. The opcode map, marshal reader, and normalizer were unchanged in this follow-up.

One source gap remains: original d2e42803.bin, lib/py_compile.py, function compile. At normalized offset 129, JUMP_IF_TRUE_OR_POP targets 132, its immediate successor. False removes dfile; true retains it. After loading file and 'exec', CALL_FUNCTION 3 at 138 therefore invokes __builtin__.compile(codestring, file, 'exec') on the false path, but codestring(dfile, file, 'exec') on the true path, retaining __builtin__.compile beneath the result. This is confirmed in native bytecode at offset 126, NeoX 0x77 targeting its successor 129. Relocation correctly maps these to normalized 129 and 132. Changing the target or emitting dfile or file would invent behavior. No partial source is published for this gap.

Follow-up tests: 54/54 passed, including 14 new static regressions. The regression sample covers the earlier 335 original scripts and 20 revival scripts; all 355 recovered sources match their previous published bytes. Detailed attempts, scanner-token captures, test logs, sample results, and integrity evidence are under dump/script-decoder/source-gaps. tools/msw_recover_sources.py retries from validated .pyc and publishes only newly recovered source. It never writes .pyc.

Revival source coverage is complete. Original coverage still has the one documented gap. Phase 3 comparison now accounts for all 988 overlay inputs because the gap is absent from the overlay. Grammar and static checks do not prove behavioral equivalence. See analysis/revival-diff for the completed source comparison and initial behavior map.

Commands, initial failures, retries, hash inventories, final decoder snapshots, test logs, resume evidence, and Ghidra control-flow evidence are under dump/script-decoder/full-recovery. tools/msw_recover_archives.py orchestrates inventory, isolated full batches, failure retries, and verified export. The prior recovery stage stopped at full recovery and reporting. Phase 3 subsequently completed mechanical source comparison and targeted behavior analysis under analysis/revival-diff. Broad protocol work and server implementation remain unstarted.
