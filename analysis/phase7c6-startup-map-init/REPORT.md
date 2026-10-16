# Phase 7C-6 complete: bounded startup through online map visual initialization

**Complete within the requested bounded scope.** The real client accepts the
initial235, all ten222 actors, the required static constructor subsequence and
409 in original order. Runtime structures prove map initialization and coherent
human/AI/hero associations. The first direct409 state edge and first client
traffic observed after409 are captured. No228, recurring235, server frame update
or gameplay simulation is implemented.

Five gateway runs produced three authenticated combat/startup attempts: tick-01,
actors-04 and mapinit-05. actors-02/03 timed out during hall setup without reaching
combat or emitting new startup packets. The former spanned an approval-review
usage-limit interruption; the latter outlasted the hall observation during source
work. These are not actor failures. attempts.json records hypotheses, enabled
stages, changes, expected/actual results, state and conclusions for every run.

The retained identity remains aid2/role_guid2/region4, match6/map
pvp_5v5_match_pre_com. One human selects Captain America1001 through the original
PvE Clash Easy UI. Allies are1002/1004/1018/1013; enemies1001/1002/1004/1018/1013.
AI remain temporary CombatMembers, with no accounts, avatars or SQL rows.

## Loading readiness and one-shot transition

Existing486/227 loading and genuine487 are preserved.487 sets temporary human
progress100/created/readiness only and emits no extra reply. A subsequent gateway
poll performs the source CoreGameUpdate all-loaded edge: server LOADING3 to
PLAYING4, current/total tick reset to integer0, then StartServerGame. Source
PLAYING status prevents re-entry; explicit startup/session guards prevent repeated
allocation or sends. The adapter uses the existing at-most250ms selector poll,
not a claimed reproduction of native scheduling. Final487-to235 is5.377ms.
The server status change has no separate notification. Reconnect and synthetic
loading-timeout completion are unsupported. Disconnect clears all startup state.

## Initial tick packet

S->C gate8 NotifyMessage field1 bytes:

```text
[INT0, ARRAY[], BOOLtrue, INT1, INT235]
plain frame: 0b00000008000a07950090c301cceb
```

Arguments are server_tick_time,sync_list,is_force,multi_tick_times.
More precisely, server_tick_time is0, sync_list is the source empty tuple encoded
as an empty MessagePack array, is_force isTrue and multi_tick_times is scalar1.
The multiplier is initialized in CombatEnv; it is not a list of tick times.
The original receiver sets the multiplier and total_tick_time, runs timers at0
and returns before changing sync_server_tick_time. There is no acknowledgment.
The live tick-only receiver completes with total0/multiplier1/sync_server_tick=None
and no actors/tracebacks. Later visual processing reaches33ms; server ticks remain0.

Only one initial235 is sent per run. Original recurring235 occurs inside
CoreGameUpdateFrame's1000ms accumulator with is_force=False and gold-sync data.
That entire frame path, including world time, movement, AI, spawns, damage and
other simulation, is absent from this replacement startup.

## Actor contract and identity

222 is one gate8 notification per actor, not a batch:

```text
[INT actor_guid, BIN member_player_guid, INT faction, BIN actor_player_name,
 BOOL is_computer, BOOL is_pc_engine, INT selected_hero_id, INT222]
```

ActorSystem sorts positions1..10 and broadcasts each record. No coordinates,
orientation, slot, account, role or hero-unit GUID is present. UnpackParms finds
the existing member with include_ai=True for avatar information and creates the
actor. The original GuidMgr increments positive integers. This isolated adapter
reserves actors1..10, matching type/uniqueness with deterministic allocation;
it does not claim original global GUID consumption by timers/spells.

Actor1 is the original human member, faction1, hero1001, is_computer=False.
Actors2..5 are allied AI and6..10 enemy AI, all is_computer=True. All is_pc_engine
flags areFalse. The original blank-name fallback is installed English hero name
plus ' (Bot)', including the blank human name; this does not change human type.
All ten receivers and runtime actor associations are verified without duplicates.
actor_roster.json preserves the actor checkpoint; the final allocation has fresh
AI member GUIDs in message_order.json/map_init_live.json's runtime relationships.

aid, role_guid, raw PlayerAvatar ID, CombatMember GUID, actor ID, unit ID, selected
hero config ID, map GUID, slot/position and faction are kept separate. Human slot0
corresponds to source position1, actor1, hero unit11 and config1001. No fake
PlayerAvatar or SQL actor identity is created.

## Heroes, buildings, grasses

CreateHeroForPlayer constructs ten units in sorted member-position order.245 has
21 arguments, detailed in hero_unit_contract.json: unit GUID/config/faction,
FLOAT32 x/z/rounded yaw, visibility array, integer-key base/mod maps,
ignore_mapper, actor GUID, born flag, summoner spells, replace/subtype/skin/master/
original-ID fields, born animation, root tile0 and head-UI flag.

Installed MapInfoProto born[position-1] supplies every spawn, including human
(-495,-519), yaw -0.17. Enemy yaw rounds to -2.53. Hero units11..20 bind actors1..10.
Initial hero level1, gold300, mana/resource, health and modifier encoding come
from installed tables and recovered packers. Extraction reads AST data and only
the necessary numeric formulas; recovered game modules are never executed on
the host. Human-only246 immediately follows its245:
[EXT43(ASCII '11'),246]. The original client sets main unit11 and actor1's main GUID.
AI receive no246; their245 PostNotify establishes control-hero associations.

CreateBuildings contributes42 installed static placements, IDs21..62, then
350 delay-show metadata. All42 receivers complete. Two4077 doors, IDs43/44, follow
the original client branch excluding BUILDING_DOOR from the registered unit
dictionary. The correct runtime total is50: ten hero models and40 registered
buildings. There is no missing packet or duplicate actor.

InitGrasses contributes100325 records from installed GrassProto, sorted by grass
ID. Type1 SYSTEM, EXT44 position containing integer hundredths, BIN proto ID and
radius16 are source-backed. The client already constructed these during loading;
its original duplicate guard retains100 grasses. Static mapper grasses are
scene-owned and need no server notification.

The minimum client-facing constructor subsequence is implemented. Server-only AI
statistics/waypoints, tower attacks/triggers, passive casts/buffs and cosmetic
spring SFX are not dependencies of409's receiver and are deferred. No production
loadout/passive parity or authoritative simulation is claimed. See static_startup.md.

## 409 acceptance and first post-map edge

After these prerequisites, exactly one gate8 [INT409] is sent, plain frame
0800000008000a0491cd0199. It carries no map, GUID, entity, seed, time or reconnect
field. Original NotifyInitMapVisual calls MapVisual.MapInit using the existing
map context. Receiver entry/completion and direct runtime state prove acceptance:
the empty play_comps dictionary becomes SPAWN, RES_OCCUPY, MONSTER and
BUILDING_BOOM. Ten hero models,50 registered units,100 grasses and human main11
remain coherent. All166 startup receiver completions are verified, with zero
tracebacks and connected sockets on both sides of the checkpoint.

The visible UI remains the original VS loading screen100%, client WAITING5 and
game LOADING3. Battlefield gameplay/UI entry has not occurred.409 alone does not
change those states;228 remains disabled. The milestone proves runtime map visual
construction, not a playable battle or a visible camera transition.

First client packet observed after the409 send is gate7 NotifySetRecommendEquipments
546 at2026-10-15T12:01:35.900861Z:

```text
[EXT43('11'), [1060,1051,1071,1075,1093,1076], 546]
```

Four515 messages follow for low_health_first,free_target_mod,cast_spell_by_rocker
and accurate_select, allTrue. Source traces these to246's equipment recommendation
and RefreshBattleSetting paths. They are unanswered and are not409 acknowledgments
or proof of a causal409 request. The direct post409 state edge is the four map
components. first_post_map_init.json records both facts without conflating them.

The exact stop is after visual409 acceptance, before original core MapSystem
component constructors/Play_Init. Its exact next wire packet is still UNKNOWN.
Core building-boom startup, for example, creates4086/4099 helper units and learns
spell208001. After core MapInit, spring triggers/faction spells/rules/worldview
sound/dynamic data/MVP/hero interaction precede228. None is run here. Continuous
synchronization begins at the later original PLAYING update frame, not at235.

## Tests, integrity, artifacts and next task

236/236 tests pass. All218 existing cases and18 historical test source hashes
remain unchanged, including the earlier202. New tests cover transition/tick reset,
one-shot/owner guards, exact235/222/245/246/325/350/409 encoding, actor order and
human/AI identity, invalid members, ID uniqueness, installed born positions,
static ordering, duplicate prevention, cleanup, no profile mutation and real
socket stop/no-recurring-sync behavior. Full suites passed before each new live
response behavior. Both combat zlib directions and independent hall outbound
stream are reconstructed; hall pongs continue after loading completion.

Before/after DB accounts, player/profile, timestamps and migrations are identical.
No tables or rows were added. Cleanup restores all113 original document hashes
and APK/OBB/native/NPK/config hashes, removes staged/generated files, stops client,
gateways/watchers/project PostgreSQL and verifies22104/22105 TCP/UDP and55432 TCP
are free. Database, guest credential, emulator and ignored private evidence remain.
The final secret audit finds zero matches across842 publishable files in
secret_audit.json; raw logs/screenshots,
device/SDK identity and credentials are not published.

Implementation is separated into startup.py,actors.py,static_world.py,map_init.py;
session owns only ephemeral lifecycle and gateway dispatches explicit stages.
changed_files.json lists new/modified files without conflating prior workspace
changes. Six checkpoints, exact contracts, spawn data, source/25-method bytecode
audit, attempts, message order, runtime/transport evidence, tests and cleanup live
under this phase directory. HANDOFF.md,ROADMAP.md and combat gateway README are
updated. No unrelated/preexisting files were removed.

CONFIRMED facts are the source contracts and live checkpoint results. INFERRED
replacement choices are isolated deterministic IDs, selector scheduling and
bounded static templates/all-visible mask for this no-fog map. UNKNOWN facts are
native cadence/global IDs, exact next post409 server notification and all228/
combat/synchronization behavior. See unresolved.md.

Recommended Phase7C-7 starts at the captured546/515 requests and original post409
core map component initialization. Audit the next required contract and remaining
pre228 chain before a separately authorized gameplay-start experiment. Do not
send228 directly or add a recurring update loop. See phase7c7_readiness.md.
