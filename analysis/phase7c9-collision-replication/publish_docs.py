"""Assemble the bounded milestone's review documents from verified evidence."""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0,str(ROOT))
from summarize_attempt import packet


def save(name,value):
    path = OUT/name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n')


if __name__ == '__main__':
    pair = json.loads((OUT/'paired-08.json').read_text())
    tests = json.loads((OUT/'tests.json').read_text())
    assert pair['status']=='PASSED' and tests['passed'] and tests['tests_run']==314
    rows = [json.loads(l) for l in (OUT/'private/fidelity-04/events.jsonl').read_text().splitlines()]
    responses = [r for r in rows if r['event']=='combat_response']
    bursts = {}
    for name in ('NotifyPosToAllList','NotifyTickTimeSync'):
        selected = [r for r in responses if r['method']==name]
        ticks = [datetime.fromisoformat(r['timestamp_utc']).timestamp()*1000 for r in selected]
        bursts[name] = max(sum(0<=other-tick<50 for other in ticks) for tick in ticks)
    save('movement_replication.json',dict(idle_policy='first full; while moving always; stop once; stopped silence',
        world_hz=15,native_fps=30,native_substep_ms=33,max_catchup_steps=5,
        drop_policy='oldest overdue frames; advance logical clock without replaying movement',
        one_stall_clock_sync_limit=1,live_stalls=2,live_dropped_frames=30,live_dropped_ms=2000,
        maximum_responses_in_rolling_50ms=bursts,transport='TCP',original_scheduler='UNKNOWN'))
    assets = json.loads((ROOT/'server/combat_gateway/mapper_data.json').read_text())
    oracle = json.loads((OUT/'native_oracle_validation.json').read_text())
    save('collision_contract.json',dict(native_sha256=assets['native_sha256'],
        map='pvp_5v5_match_pre_com',radius=2,model_radius=5.5,
        static_buildings=42,layers=[0,3],factions=[1,2],floating_point='float32 at native stores',
        path_pool=32,neighbor_order=['NW','N','NE','E','SE','S','SW','W'],
        corner_cutting=False,root_grid=dict(width=281,height=281,cell=4,xmin=-560,zmin=-560),
        fountain_grid=dict(width=282,height=283,cell=4,xmin=-564,zmin=-568),
        native_oracle_cases=oracle['cases'],native_oracle_positions=oracle['positions'],
        maximum_sampled_position_error=oracle['maximum_position_error'],
        dynamic_obstacles=False,dedicated_server_native_parity='UNKNOWN'))
    save('multi_client_runtime.json',pair)
    attempts = [
        dict(name='collision-01',outcome='FAILED',reason='selection helper acted after deadline; no movement proof'),
        dict(name='collision-02',outcome='PASSED',scope='180s free space, terrain edge and held wall stop'),
        dict(name='fountain-03',outcome='PASSED',scope='180s fountain exit/reentry, speed decay, idle12'),
        dict(name='fidelity-04',outcome='PASSED',scope='180s with two actual 1.3s worker pauses and regular movement'),
        dict(name='second-readiness-05',outcome='FAILED',reason='proof epoch helper excluded current build marker; connection only'),
        dict(name='second-readiness-06',outcome='PASSED',scope='independent guest CREATE account3/player3; original HallUI'),
        dict(name='paired-07',outcome='FAILED',reason='primary privacy overlay covered Accept; one real confirmation only'),
        dict(name='paired-08',outcome='PASSED',scope='two original clients, owned movement, bidirectional fanout, isolated disconnect')]
    save('attempts.json',dict(online_attempt_count=len(attempts),attempts=attempts,
        native_probe_launches=8,native_final_comparison='47 cases / 2670 positions / exact sampled equality',
        setup_boot_retries_counted_as_online_attempts=False,
        rejected_stall_records='Two fountain-03 pauses were outside active worker gameplay and prove nothing',
        timing_limit='Second fidelity-04 pause duration planned1300ms; recorded total included gesture wait; server dropped15 frames'))
    order = [dict(name=n,opcode=o,scope=s) for n,o,s in (
        ('NotifyInitCombatGame',223,'same canonical two-human/eight-AI roster'),
        ('NotifyStartHeroSelect',1400,'own connection'),('NotifyUpdatePeriod',1402,'shared selection epoch'),
        ('NotifySelectHero/NotifyConfirmSelectHero',[1405,1406],'fanout both'),
        ('NotifyStartLoading',225,'own connection'),('NotifyLoadingPercent',227,'fanout actual per-human progress'),
        ('NotifyPlayerFinishLoading',487,'both genuine client reports required'),
        ('NotifyTickTimeSync',235,'initial force tick0'),('NotifyCreateActor',222,'ten identical actor assignments'),
        ('NotifyCreateUnit/NotifySetMainUnit',[245,246],'ten heroes; own main246 exactly once'),
        ('static buildings / grasses / delay',[245,325,350],'source startup'),
        ('NotifyInitMapVisual',409,'one per client'),('pregame boss/helpers',[591,556,245],'source order retained'),
        ('NotifyStartGameGo',228,'one per client'),('NotifyStartCombatVX',388,'one per client'),
        ('NotifySetParentTile',4,'ten heroes layer3 at1s; layer0 at7s'),
        ('NotifyQuanshuiStatus/NotifyCombineUnitMod',[408,261],'actual per-owner well/speed state fanout'),
        ('NotifySetInputAction',489,'own unit intent from original joystick'),
        ('NotifyPosToAllList',12,'full authoritative snapshots fanout both'),
        ('NotifyTickTimeSync',235,'recurring milliseconds/gold each1000ms; bounded after stalls'),
        ('NotifyPing/NotifyPong',[801,802],'own connection; no cross-client reply'))]
    save('message_order.json',dict(path='paired-08',ordered_startup=order,
        parallel_gameplay_notifications_interleave=True,external_SendGameLoaded_implemented=False))
    save('runtime_evidence.json',dict(accepted_single_client=['collision-02.json','fountain-03.json','fidelity-04.json'],
        accepted_multi_client='paired-08.json',native='native_oracle_validation.json',
        attempts='attempts.json',database='database_integrity.json',closure='closure_integrity.json',
        claims_limited_to_recorded_build_map_and_scenarios=True))
    docs = {
'REPORT.md': '''# Phase 7C-9: bounded collision and two-client replication complete

The exact installed ARM64 mapper now backs server-authoritative movement on the original PvE Easy map. Original clients live-prove free movement, terrain-edge deflection, a held wall stop, fountain exit/reentry, idle position suppression, bounded catch-up, two distinct human owners and bidirectional movement fanout. No broad combat systems were added.

## Evidence and scope

Native target: `com.netease.g104na.gb`, versionName3.23.0/versionCode164, resources3.23.1327, AArch64. SHA256 `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`. Both installed packages match. Headless Ghidra used the matching ARM64 mapped image at base0, read only. The open ARM32 program was excluded. Both devices' installed script.npk/res.npk match as well.

`native_oracle_validation.json`: 47 deterministic cases, 2670 positions, maximum sampled error0.0, with all42 actual static startup buildings loaded. This invokes the exact client's mapper in RUN_ENV_SERVER. It does not prove parity with an unavailable original dedicated-server binary or every possible path. Maps and derived obstacle masks are private, pinned by hashes in mapper_data.json. No guessed terrain rectangles are used.

## Accepted live results

| Attempt | Result |
|---|---|
| collision-02 |180000ms,375 real inputs,2700 snapshots under the then-current always-send policy. Free motion, terrain-edge deflection and40 held stationary moving snapshots at the map boundary. All168 root progress samples walkable; no receiver tracebacks.|
| fountain-03 |180000ms,270 inputs,135 snapshots after idle suppression. Exit, speed decay to36, return and renewed fountain boost. Final position residual0.371; no receiver tracebacks.|
| fidelity-04 |180000ms,161 inputs,59 snapshots. Two actual worker pauses skipped15 frames/1000ms each, total30 frames/2000ms. End frame2700, monotonic timestamps, final residual0.0477. No receiver tracebacks.|
| paired-08 |Two real guests aid/role2 and3, same map, human actors1/2 and units11/12, eight ephemeral AI. Captain1001 and IronMan1002,171/107 genuine owned inputs. Both original clients receive and render both humans moving. Primary180133ms, second135466ms before deliberate closure. Final residuals0.108/0.044; pong-age p95135ms on both. No drops or receiver tracebacks.|

After the second client closed, the first continued44635.5ms, producing35 position updates,402 pongs and45 clock syncs. Its own joystick moved unit11 again. Cross-unit rejection is covered by focused tests, not a forged live client packet. Full numerical evidence and hashes are in paired-08.json. Runtime samples are filtered to each active connection interval, excluding post-boundary stale pong ages.

Eight online attempts total: five passed their stated scope and three failed before movement evidence. Eight separate native probe launches include exploratory failures. attempts.json distinguishes every attempt and rejects two ineffective early pause experiments. The second effective pause's exact duration measurement included a gesture wait; the server's15 dropped frames remain directly recorded.

## Verified behavior and limits

Original intro buffs100044/100045 cause mapper layer0 ->3 at1s ->0 at7s. Release removes the layer key; it does not select flying layer2. Neither buff forbids movement. Live clients accept20 layer notifications; an attempted intro gesture produced no489, so layer3 steering is native-probe evidence only.

Actual PvE fountain trigger uses buff100025, not the commonly assumed100002. Entry/exit408 and speed261 are implemented narrowly, including refresh/damping and the speed soft cap. Exact native trigger-edge overlap geometry and original host timer scheduling remain unproven. The replacement uses source center/radius tests sampled by the15Hz loop.

Original opcode12 sends the first full snapshot, always while moving (including blocked movement), once on stop, then suppresses stopped snapshots even if position changes. Catch-up executes at most five recent steps, drops older movement time, advances logical clock and emits at most one overdue235. This scheduler is a documented development choice, not recovered host cadence.

Original NotifyManager sets use_udp only for NotifyPosToAllList. This implementation retains ordered compressed TCP for the bounded healthy two-client proof. Packet loss, reordering, UDP/KCP redundancy and production latency require a new transport gate. Visibility remains the earlier all-visible constructor behavior. Both humans are allies; this proves replication and rendering, not enemy fog/AOI parity.

## Validation and retention

314/314 tests pass:194 combat,101 dev gateway,19 real PostgreSQL tests. All252 historical cases and22 files remain byte-identical. All288 accepted tests still pass; three7C-8 files deliberately update scheduler/idle expectations. There are26 new focused tests across collision, replication and paired-match modules. No historical252 test was weakened.

The original account/player2, profile, timestamps and migrations are unchanged. A proper independent backend-created guest/player3 is the only added account/player; database now2/2. No transient movement/match/AI SQL rows were added. No reset occurred. Primary113 and secondary20 original document hashes, original configs, APK/OBB/native hashes and both guest credentials are restored/retained. Secondary91 original updater assets are retained. See cleanup.json, closure_integrity.json and secret_audit.json for final machine checks.

Recommended next milestone: Phase7D-1, dynamic building collision parity. Trace native building add/remove/update queries, compare collision before/after removal against the exact native oracle, and validate the change on both original clients without adding a damage engine. Static startup masks cannot follow destroyed buildings. Competitive visibility, packet-loss transport and external SendGameLoaded effects remain separate gates before dependent features.
''',
'architecture.md': '''# Architecture

The existing hall and combat TCP streams remain independent. PostgreSQL owns only proper guest/account/player state. A paired launch uses two GuestBridge credentials, two hall endpoints and two combat endpoints. No fake persistent AI/player identity is introduced.

## Modules

| Surface | Responsibility |
|---|---|
|mapper.py / mapper_data.json|Fail-closed hash validation, cached map/mask queries, intro layer transitions. Raw assets stay ignored/private.|
|collision.py|VANT grids, float32 native stepping,32-node rocker search, steering smoothing and correction.|
|movement.py|Validate owned489 direction/release; drain elapsed frames before applying new input; update one owned actor.|
|fountain.py|Narrow source-backed100025 speed state,408/261 notifications.|
|replication.py|Original idle12 policy; full position encoding.|
|frame_loop.py / gameplay_start.py|Declared15Hz clock, at most five catch-up steps, dropped-time accounting and one overdue235.|
|paired_match.py|Exactly two independently authenticated humans, match/confirmation/loading barriers, canonical roster and bounded per-recipient queues.|
|paired_server.py|Explicit two-device runner with fixed separate endpoints and required private mapper assets.|
|session.py / actors.py / pregame.py|Connection-specific entity/member/role and owned main unit.|
|gateway.py|Wire dispatch, local send and coordinator fanout, combat cleanup. Native pathfinding stays outside this file.|

The match stores a common map GUID and monotonic/wall epochs. Each connection runs its own unit simulation and sends that authoritative unit to its peer. Other humans' logical actor records are not a general synchronized world simulation. State is in memory and destroyed on connection/runner teardown. This is one bounded development match, not a general lobby/match service.

Shared notifications are selection1405/1406, actual loading227, position12, movement modifier261 and fountain408. Main246, ping802, clocks235 and startup chains stay local. Both clients instantiate the same two humans/eight ephemeral AI and own exactly one main hero. No simulated AI movement, skill, damage, salary, minion or tower loop exists.

Each recipient queue is capped256 records; overflow fails that recipient. Local scheduled-send errors close only combat. Source and recipient operations use a lock and connection-local threads/queues. A send timeout can temporarily hold the coordinator lock; there is no WAN/backpressure stress claim. Selection uses local roster copies and peer updates, so simultaneous conflicting picks need a wider concurrency audit before a general multiplayer service.

Private capture keeps the established ordered4096-record worker,256-event tail and1Hz gameplay summaries. Complete JSONL is the source of truth; the tail is not a full transcript. Temporary UI helpers only operate original controls. The read-only observer adds bounded1Hz human position/model samples; it does not synthesize489.
''',
'arm64_mapper_notes.md': '''# Exact ARM64 mapper evidence

CONFIRMED target/library and ELF mapping are in arm64_mapper_target.json. Source native SHA256 is `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`. Mapped analysis SHA256 is `cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`; AARCH64:LE:64:v8A, image base0. Both PT_LOAD segments, BSS and relocations are represented; instruction bytes remain unchanged. Ghidra arm64-final/arm64-mapped.bin was processed read only/noanalysis. The open ARM32 MCP program was not evidence.

| Native surface | Address |
|---|---|
|PyMethod table / mapper vtable / singleton|0x28fd5c0..0x28feec0 /0x276bd10 /0x2e57500|
|MoveOneStep binding / implementation|0xa170d0 (ifi,slot+0x1b8) /0xa28560|
|unit step / steering|0xa6bf50 /0xa6c04c|
|static classifier / raw query / IsObstacle2 binding|0xa54cd4 /0xa5a558 /0xa1a638|
|rocker search / A* / heuristic / stop|0xa57a80 /0xa82984 /0xa62414 /0xa624f8|
|smoothing / grid LOS / floating LOS|0xa513dc /0xa5a9f8 /0xa59efc|
|SetTile / reparent / nearest walkable|0xa30214 /0xa6bb88 /0xa57ec4|
|mapper update binding / implementation|0xa19da8 (slot+0x300) /0xa2df88|
|Create / loader / header / grid ctor|0xa255b4 /0xa251ec /0xa52ad0 /0xa52bb4|
|AddGadgets binding / implementation / factory|0xa13234 /0xa26374 /0xa494e4|
|UpdateTrigger binding / implementation / query|0xa214a8 /0xa3062c /0xa49074|

Narrow exports are retained privately with disassembly and decompilation. The speculative0xa1ac5c trigger export was excluded; trigger-binding-correct.txt and trigger-native.txt contain the verified binding. ExportMapper.java checks exact language/hash before any requested export. No analysis of unrelated native subsystems was needed.

CONFIRMED native numerical details: FPS30 produces integer33ms substeps, speed/30 per full step, remainder/33, float32 stores, and repeated DOWN resets trace. The rocker search has32 nodes despite a512 field elsewhere. Neighbor order NW,N,NE,E,SE,S,SW,W; cardinal/diagonal costs10/14; diagonal corner cutting disallowed; directional heuristic and strict native heap ties matter. Stop heuristic<=6; exhaustion uses lowest-heuristic fallback. Smoothing uses grid/float LOS and2cell lookahead, x5 on nonroot layers,150/120/90-degree segment thresholds at8/16/32 units and path length cap400. Heading change>5 degrees clears the trace.

Native update clamps delta to100000ms and iterates33ms steps. This is not evidence for the external scheduler. Parent changes clamp toward an inset map bound and find a walkable cell, using radius*8 on parent changes and1000 on blocked movement. Chebyshev rings scan top/bottom rows then side columns.

CONFIRMED bounded oracle: exact client native RUN_ENV_SERVER,42 source buildings, radius2/SetNoObstacleTrue, both faction masks/layers0and3;47 cases/2670 positions match the port exactly. INFERRED broader equivalence follows traced code and these samples. UNKNOWN: original dedicated server parity, unseen geometry/angle cases, dynamic unit/building collision, native gadget body-overlap thresholds and external timer cadence.
''',
'collision_model.md': '''# Collision model

The map is MapInfoProto pvp_5v5_match_pre_com -> mapper5v5_marvel. Original NPK records use Oodle compression3, unsupported by the existing extractor. The original client's C_file.get_res_file recovered the actual map bytes. Size and Murmur3(seed0x9747B28C) match the archive index; the checksum is not CRC32. map_assets.json records the initial archive/extractor diagnostic; successful bytes and masks are pinned in server/combat_gateway/mapper_data.json and collision_contract.json.

VANT version5 has a96-byte header. Root: cell4,281x281,x/z minimum-560. Fountain layer3:282x283,xmin-564,zmin-568. Header byte62 bit1 selects half-cell offset; it is clear in both maps. Native queries impose a two-cell blocked border.

Native AddUnit loads42 real startup building circles/OBBs with source radius/orientation/faction/obstacle class. Faction doors subtype65/68 use classes12/13 and allow their own faction according to the original obstacle table. Native IsObstacle2 then samples every cell for actual radius2 hero parameters in each faction/layer. Root masks change1966 faction1 /1893 faction2 cells versus raw flags and differ at73 faction-door cells. No additional fountain mask changes occur.

The Python mapper reads actual bytes and pinned native obstacle results, preserving static high obstacle flags while SetNoObstacleTrue ignores dynamic low unit flags. It advances at native float32 substeps and reconstructs the bounded32-node rocker search, LOS smoothing and correction. It does not emulate all native mapper services. Destroying/moving a building, another radius or collision mode requires new asset/query support before being served.

Captain1001 and IronMan1002 both have radius2/model_radius5.5. Their source base speeds are36 and34.5. The native oracle uses Captain's radius/speed36; live Iron Man proves the second source speed through the same radius mask. Arbitrary heroes and airborne/layer2 movement remain out of scope.

Live collision-02 begins(-495,-519), first free gesture ends near(-478.018,-519). A right hold ends near(-378.488,-487.329), showing terrain-edge deflection rather than free straight movement. Downward holds end(-510,-550), with40 continued moving snapshots at the same wall position. All recorded root progress positions are walkable. This proves those original terrain paths and edges, not exhaustive traversal of the whole map.

Fountain-03 proves original exit and return. Fidelity-04 and both paired-08 paths remain walkable at recorded root progress samples. Full path/wire/runtime data stay private; public summaries contain numerical outcomes and hashes.
''',
'movement_fidelity.md': '''# Movement fidelity

CONFIRMED active CoreGameUpdate normalized bytecode (61ccb70a) resolves a misleading reconstructed else indentation. need_send is first full; moving+moving always full, even when blocked; transitions full; stopped+stopped silent even if position changed. PositionSender follows this policy. No guessed heartbeat or positional deadband was added. This will need explicit handling before teleports or non-rocker position changes are introduced.

Opcode489 is owned quantized angle/release intent, without client position/tick/sequence. Opcode12 remains [[unit,heading,[int(x*10),int(z*10),1],wall_ms,move_id0]], opcode last. heading is int(radians*100); input radians=wire/10000. Full snapshots remain the only implemented format. Valid unsupported controls are captured/ignored; malformed data and wrong units fail closed. Lost release still stops after2s, a retained development policy.

Native stepping uses33ms and float32, so speed36 advances36.3636 units per logical second at repeated33ms steps. The replacement host loop is15Hz with66/67ms logical frames; this combines original world/human scheduling that is unknown outside recovered Python. It drains due frames before new intent so old time never uses future input.

At most five due frames execute per poll. Older due frames are dropped and recorded, logical time jumps over them, and movement is not retroactively replayed. Startup/layer/fountain age follows elapsed logical time; at most one overdue235 is emitted. Wall timestamps use the shared wall anchor plus logical elapsed time and remain strictly increasing per unit. In the pair, distinct units can interleave with equal timestamps.

Fidelity-04: two real worker pauses planned1.3s each,30 frames/2000ms dropped total, end frame2700/tick180000,59 snapshots and180235 including initial. See movement_replication.json for measured rolling50ms maxima. No position/235 storm occurs. One pause has an imperfect duration measurement; the skipped-frame counters and event times are direct evidence. Two earlier pauses were ineffective and excluded.

Fountain source: active map trigger2a7b0d3f uses radius70 and centers(-500,-500)/(500,500), buff100025. Entry/exit both refresh; while inside refresh500ms;6000ms buff damping1->0 and100ms ratio updates. Speed pct+0.7, soft cap52 then half excess; speed36 reaches56.6. Wire packing truncates float*1000 (56599 in the observed Python float case). Implementation is narrowly movement-only.

The100044/100045 callbacks change layer0->3 at1s ->0 at7s through a priority key. Release ignores its nominal layer argument and deletes that key. Native four-angle cases cover these transitions exactly. Both clients accept20 layer packets. Live intro steering is unproven because the attempted intro touch emitted no489. Exact native trigger edge/body overlap and original host timer phases remain unknown; source center test with combined15Hz sampling is an explicit approximation.

Final stopped reconciliation residuals: collision-02 exactly0 in the sample; fountain-03 0.3705; fidelity-04 0.0477; paired primary0.10775/secondary0.04366. The original client deliberately tolerates small speed-relative errors (MAX_DIST_SPEED_SQUARE_NEW144, force threshold6400); a subunit residual is not evidence of exact prediction parity. All accepted active-interval p95 pong ages are about134-135ms, except the deliberate stalls' maximum1235ms.
''',
'replication_model.md': '''# Two-client replication and ownership

paired-08 uses two independent emulator kernels and real backend guests. Existing account/player2 is retained. The new emulator was created fresh, installed from the exact original APK/OBB and public script/resource archives, then used its own GuestBridge credential. Original guest flow created account/player3 in second-readiness-06. Credentials, SDK state and player files were never cloned. Both installed native and active script/resource hashes match.

Each hall connection owns a distinct PlayerAvatar entity MSWLOGIN0001/MSWLOGIN0002. Callback/create/promote/match/combat login/ping/selection/loading checks are parameterized by that identity while legacy defaults retain their original bytes. Backend aid and role GUIDs must both differ. Shared match6 maps both allocations to one map GUID after two real requests; both actual confirmation callbacks are required before handoff. Both original487 loading reports are required before startup. A late227 cannot downgrade a finished human.

Canonical bootstrap contains two faction1 humans in positions1/2, roles2/3, eight source-rule AI, identical ephemeral AI GUIDs across clients and ten consistent actor/unit references. Human246 is sent only for the recipient's own unit: client0 actor1/unit11/Captain1001, client1 actor2/unit12/IronMan1002. No SQL stores actor, movement, roster or match state.

Each connection validates its own unit's489 then advances only that unit. Selection1405/1406, loading227, positions12, speed261 and well408 fan out to the other connection through a capped256-record queue. Peer flush waits for the required local startup stage. Snapshot timestamps are monotonic per authoritative unit. Ping, clocks, own246 and startup chains stay local. Shared clocks do not turn the module into a complete common combat simulation.

Live proof:171/107 real original joystick inputs. First receives84 unit11 and56 unit12 snapshots (including disconnect stop); second receives50 unit11 and55 unit12 snapshots. Read-only1Hz observer samples show both human models and changing positions on both clients. The second closes at tick135466; first remains through180133 with35 more position packets,402 pongs and45 clock packets over44.6355s, plus fresh own movement. No receiver tracebacks, no scheduler drops. Both active-interval pong p95 values135ms.

Cross-unit and identity rejection, canonical roster separation, queue overflow, ordered stage waiting, late loading updates, disconnect stop and stable epochs have focused tests. The live proof does not inject a forged cross-unit packet. No leak into SQL or another map was observed. Runner supports exactly one pair; more matches, reconnect, simultaneous conflicting hero picks, spectator/party flows and adversarial backpressure need a new audit.

On disconnect, only that gateway/queue closes, peer receives a final stopped full12 and continues. Hall/device shutdown also ends its original one-client runner. Timing and lifecycle stress beyond the recorded bounded run are unproven. This is real two-human movement replication, not whole-game multiplayer parity.
''',
'transport_model.md': '''# Transport choice and explicit re-gate

CONFIRMED: active NotifyManager85a212ac.NotifyPlayers/NotifyPlayersNotSendToWatch sets use_udp when notify_name is NotifyPosToAllList, then calls core_env.SendNotifyToPlayer. NotifyPosToAllList is no_cache_flag=True. Gate2a773c5f selects its AsioUdpChannelClient/KCP or ChannelClient2 path through mobilecommon.use_kcp; get_rdcnt returns zero outside KCP. ServerProxy947ac97c.call_notify_method forwards send_notify_message. Source and normalized bytecode are recorded in source_evidence.json and bytecode_audit.json.

Existing input redundancy repeats recent requests, including null-unit re-sends that the original ignores. The original UI network preference/visual startup can issue SetRedundancyCnt (source3695e340/ef2ad4c2); the adapter records its bounded preference without claiming native packet redundancy. Neither those settings nor use_udp can be reproduced by changing a boolean in a TCP serializer. Original native sequence/reliability/retransmission behavior remains unimplemented.

Decision: retain ordered compressed TCP for this milestone. The existing local-only development continuation uses original ChannelClient2 and use_kcp=False. Two genuine clients now complete the same match and maintain low active-interval pong ages, monotonic full12 updates, bounded catch-up and isolated disconnect. This is sufficient for the requested bounded replication proof, not transport parity.

TCP preserves delivery/order and may buffer stale data or cause head-of-line blocking when a packet is lost. The1.3s worker-pause experiments measure scheduler recovery, not network loss or UDP behavior. No loss/reorder/duplicate/WAN experiment has been performed. The per-peer256-record queue and socket timeout bound memory but do not establish production latency guarantees.

Mandatory re-gate before production, packet-loss tolerance, competitive timing, higher client counts or general reliability claims: recover native UDP/KCP framing/sequence/redundancy/ack handling for this exact build, distinguish12 routing from reliable state/control, then test loss/reorder/duplicates and stale snapshots with both real clients. Preserve existing hall/combat stream isolation. No UDP/KCP packet format was invented here.
''',
'visibility_notes.md': '''# Visibility and AOI limits

CONFIRMED source distinction: mapper_system7d81771c maintains per-faction sight IDs, sets native in-sight faction, and emits NotifyFaction('NotifyUnitSight',...) when adding/removing a faction sight reference. Removing the last reference clears it. Terrain water/jungle/grass tests and sight-spot creation are separate mapper services. Source and normalized methods are retained in this phase audit.

The existing245 constructor passes [True,True], so current startup remains all visible. Original client automatic804 sight reports are captured without a fabricated acknowledgement. A report's arrival does not mean the replacement calculated authoritative sight or filtered recipients. The replacement has no authoritative enemy fog, brush reveal, stealth, sight-radius, occlusion or AOI interest management.

paired-08 places both humans in faction1. Both original clients instantiate and render both allied human models at the replicated positions. This validates the own-unit assignment and bidirectional movement fanout required here. It cannot validate enemy visibility transitions, fog correctness or competitive information hiding. The per-pair queue is match membership fanout, not spatial AOI.

No visibility module was added because implementing guessed fog would hide replication defects and exceed the needed evidence. Before opposing humans, competitive combat or fog claims, trace native sight queries and authoritative faction recipient rules, reconstruct sight-state notification lifetime and test enter/leave/occlusion on two clients. Dynamic terrain/building destruction also requires the static collision model to change.
''',
'unresolved.md': '''# Remaining boundaries

The bounded Phase7C-9 success definition is met. These are explicit re-gates, not hidden parity claims.

| Classification | Boundary and next required evidence |
|---|---|
|UNKNOWN|Original dedicated-server native implementation and external scheduler cadence. Current oracle is exact client ARM64 RUN_ENV_SERVER.|
|INFERRED beyond samples|Collision steering/LOS/smoothing equivalence outside47 cases and radius2. Expand native differential cases before new radii, flight or complex paths.|
|UNIMPLEMENTED|Dynamic building/terrain/unit obstacles. Current42-building masks describe static startup only; do not enable destructive combat against them.|
|INFERRED|Fountain center-distance predicate and15Hz timer phase. Exact native gadget body-overlap edge and host timing need a narrower differential probe if edge parity matters.|
|UNPROVEN live|Layer3 steering during intro. Four-angle native probes pass; original intro UI emitted no489 in the live attempt.|
|UNKNOWN|Original UDP/KCP sequence, redundancy, retransmission, loss/reorder and native send binding behavior. TCP is an accepted bounded compatibility route only.|
|UNIMPLEMENTED|Enemy fog/AOI/stealth/occlusion. All-visible startup and automatic804 are not authoritative sight.|
|UNPROVEN|General multi-match/party/reconnect/spectator and concurrent conflicting hero picks. Current coordinator supports exactly two clients in one match.|
|RISK|Coordinator holds a lock during local sends, so a slow send can stall peer work up to the socket timeout. Real normal/disconnect behavior passed; WAN/backpressure stress is untested.|
|KNOWN compatibility gap|SendGameLoaded external host implementation is absent. Internal call order/flag remains recorded with external_callback_implemented=False; re-gate results/game-over/reconnect/hall lifecycle.|
|NOT IMPLEMENTED|Skills/damage/AI movement/minions/tower combat/economy/respawn/results. No speculative substitutes were added.|

The original client tolerates small stopped prediction residuals; exact matching of every rendered position is not claimed. The second client's comparison to unit11 is limited to the shared active interval because primary moves again after it closes. One effective pause's duration log includes gesture wait; its planned pause and directly observed dropped frames are distinguished.
''',
'phase7d_readiness.md': '''# Next bounded work

Collision-aware owned movement and two-client replication now have evidence. A future task should select one dependent subsystem and state its success criteria before adding it. Do not start broad combat by filling missing behavior with guesses.

Keep the exact build/map provenance, all314 regressions, real PostgreSQL guest identity and existing stream isolation. Create fresh backups and private attempt directories for another evidence cycle. Accepted7C-8 originals and this phase's restored backups must remain intact.

If the next subsystem destroys/moves buildings, implement dynamic native-faithful collision updates first. If it relies on enemy visibility, prove authoritative sight/AOI and recipient filtering first. If it needs real network resilience, open the UDP/KCP/loss/reorder gate first. If it introduces results, reconnect or hall lifecycle, resolve the absent external SendGameLoaded glue first.

Recommended next milestone: Phase7D-1, dynamic building collision parity. Audit exact native add/remove/update queries, implement only the source-backed collision-state changes, compare pre/post removal paths against the exact native oracle, and validate propagation with both original clients. Do not add skills/damage or guess building destruction rules to demonstrate the mapper update. Authoritative sight remains the next separate gate before opposing-human fog claims. This readiness note does not itself authorize new feature work or deployment.
''',
'REVIEW_PACKAGE.md': '''# Phase7C-9 review package

Read REPORT.md first, then collision_model.md, movement_fidelity.md and replication_model.md. changed_files.json is the exact changed/new publishable file inventory with hashes. Source and raw native/runtime material are private; public artifacts identify their provenance and numerical outcomes.

## Change map

New production modules: collision.py, mapper.py, mapper_data.json, fountain.py, replication.py, paired_match.py, paired_server.py. Movement/gameplay/frame-loop/gateway integrate collision, intro/fountain, idle12, bounded catch-up and pair fanout. Session/actor/roster/selection/loading/pregame/static-world/sync and hall login/player/match callbacks now carry a connection-specific owner. Legacy single-client defaults preserve earlier protocol behavior except intentional idle/scheduler policy changes. Exact filenames and hashes are in changed_files.json; no migrations, native binaries or raw assets are publishable.

## Evidence classification

CONFIRMED: exact matching ARM64 hashes/mapping; native binding/vtable targets; actual map bytes/checksums and static buildings;47 native cases/2670 exact positions; bytecode-correct idle12; intro layer releases; source100025 speed behavior; original two-client callback/ownership/loaded barriers; own main246, both units moving on both clients, peer disconnect isolation;314 passing tests and historical252 file hashes; restored device/retained DB state.

INFERRED: port equivalence outside sampled inputs; center-distance fountain predicate as replacement for the incompletely traced native gadget query;15Hz combined timers as a development host schedule. Small rendered residuals are tolerated by original reconciliation, not zero-error native prediction.

UNKNOWN/UNIMPLEMENTED: original dedicated server binary/scheduler, dynamic collision, layer2/arbitrary radii, live intro steering, native trigger boundary overlap, UDP/KCP loss/reordering/redundancy, authoritative enemy visibility and external SendGameLoaded effects. unresolved.md provides exact gates.

## Highest-risk areas and tests

| Area | Tests / direct evidence |
|---|---|
|Native mapping, masks, float32 and edge search|test_collision9 cases; native_oracle_validation47/2670; collision-02 live paths|
|Fountain/layer order and speed|test_collision layer cases; test_replication fountain; native layer probes; fountain-03 live entry/exit|
|Idle first/move/wall/stop and dropped-time235|test_replication7; updated7C-8 frame/movement/sync assertions; fidelity-04 two actual pauses|
|Identity, canonical two-human roster and cross owner|test_paired_match10; real aid/role2/3, own246 and171/107 live inputs|
|Fanout, delayed peer startup, loading race, queue overflow, disconnect|test_paired_match; paired-08 bidirectional observations and44.6s survivor interval|
|Retained persistence and stream isolation|101 existing dev +19 PostgreSQL tests; historical combat tests; database_integrity and closure artifacts|

All288 accepted tests pass.252 historical cases/22 files are unchanged. Three7C-8 files update explicit always-idle-send/unbounded-catch-up assumptions to the evidence-backed policy; they are listed in tests.json. No test was deleted to make314 pass. Tests do not claim live adversarial packet injection or WAN reliability.

## Timing and reviewer challenges

Check that32-node A* exhaustion, heap tie rules, LOS sampling, float32 casts and parent-tile correction match the listed addresses, especially outside the47 sampled cases. Confirm static masks cannot silently survive building destruction. Challenge the fountain native trigger edge approximation and combined timer phase before claiming broader fidelity.

Check every old hardcoded PlayerAvatar/member GUID was replaced only where ownership demands it. Challenge simultaneous conflicting hero selection and locked send backpressure before generalizing the one-pair coordinator. Loading requires actual487 from both; late227 cannot downgrade100. Peer initial/full snapshots wait until gameplay exists. Local sends and failures must not leak into another connection's state or close hall.

Challenge the accepted TCP boundary before any production/packet-loss claim. Verify all-visible245 masks and804 captures are not described as AOI. Re-open SendGameLoaded before dependent lifecycle work. Check runtime sample cutoffs: primary log contains post-boundary samples with stale pong ages, excluded from active metrics. The second client's unit11 cannot be compared to the primary's later final position.

## Reproduction and cleanup

Use .venv/Scripts/python.exe analysis/phase7c9-collision-replication/run_tests.py with retained project PostgreSQL running. Native comparison: verify_native.py with ignored private assets and oracle present. Public tests reject wrong asset hashes; proprietary data is intentionally not in Git. Live commands and required private assets are described in server/combat_gateway/README.md. A new run needs fresh backups, observers, two independent device credentials and current proof epoch handling.

Eight online attempts are accounted for in attempts.json, including selection timeout, a proof-helper epoch bug and privacy-covered Accept failure. There were eight separate native probe launches. The second emulator initially failed under Vulkan; matching the working DirectX renderer and enabling its standard root ADB access resolved setup without cloning credentials or changing the primary emulator.

Original account/player2 is unchanged; new account/player3 came from the real backend guest flow. Both credentials and DB data are retained. Primary113/secondary20 original documents and both packages/configs are restored; secondary91 original updater assets are retained. Final cleanup and secret-audit machine records must pass before delivery. The new emulator is retained for future independent-client work; the game processes, local gateways and project database are stopped.
'''}
    checkpoints = [
        ('01-arm64-mapper.md','Exact ARM64 mapper','Confirmed exact target/mapped-image provenance; binding, update, classifier, pathfinding, smoothing and layer/correction addresses traced.47 native cases/2670 positions exactly match. See arm64_mapper_notes.md and native_oracle_validation.json.'),
        ('02-fountain-layers.md','Fountain and intro layers','Confirmed100044/100045 release ordering0->3at1s->0at7s. Native layer probes exact; live packets accepted, live intro steering unproven. Actual map100025 fountain speed/entry/exit reconstructed and live-proven, native edge geometry remains inferred.'),
        ('03-collision-proof.md','Collision proof','collision-02 proves free movement, edge deflection and held wall stop on original terrain.42 static buildings are native-loaded in masks. All recorded root progress points walkable. No guessed terrain rectangles or dynamic obstacle claim.'),
        ('04-movement-fidelity.md','Movement fidelity','Bytecode-correct idle12 implemented. Fidelity-04 proves two actual worker pauses with30 dropped frames/2000ms, monotonic timestamps and bounded235/12 recovery. Host cadence remains a declared15Hz compatibility schedule.'),
        ('05-second-client.md','Second original client','Independent guest/account/player3 created through backend. Paired-08 proves two humans in one map with owned11/12 inputs, both clients rendering both movements, and44.6s survivor behavior after peer closure. Cross-unit rejection is a focused test, not live packet forgery.'),
        ('06-transport-visibility.md','Transport and visibility','Original use_udp/KCP and sight surfaces source/bytecode-audited. Retain TCP for healthy bounded two-client proof. No loss/reorder or competitive fog/AOI parity; all-visible construction and automatic804 remain explicit limits.')]
    for name,title,body in checkpoints:
        docs['checkpoints/'+name] = '# '+title+'\n\nStatus: PASSED within the documented bounded scope.\n\n'+body+'\n'
    for name,body in docs.items():
        path = OUT/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(body,encoding='utf8')
    print('Wrote',len(docs),'review documents and eight structured evidence artifacts')
