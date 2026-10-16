# Phase 7C-5: loading verified; map-init stopped at required startup scope

**Full Phase7C-5 completion: no.** Loading486/227 and completion487 are implemented
and verified live. The exact409 contract and original dependency order are proven
from active source and bytecode. Live409 acceptance and the first post409 edge
remain blocked because tick synchronization and entity creation occur before409,
and this prompt explicitly forbids both. No235,222,409,228, battlefield spawn or
continuous combat synchronization was implemented or sent.

Seven gateway runs produced three authenticated combat connections and two
successful loading runs. The retained player is aid2/role_guid2/region4, using
the original HallUI -> Match -> PvE Clash -> Easy -> Match -> Accept controls.
The final accepted human is Captain America1001; the same nine temporary AI
confirm the established1002/1004/1018/1013 and1001/1002/1004/1018/1013 lineups.
No new human/AI account or persistent loading/battle state exists.

218/218 tests pass, including all202 historical cases with their17 source files
unchanged. Database account/player/profile/timestamps/migrations match exactly.
Cleanup restores all113 original document hashes and package/config hashes,
retains the guest/database, stops task processes/PostgreSQL and verifies ports.
The final secret audit finds zero raw-secret matches across788 publishable files;
see secret_audit.json. Private evidence, credentials and local DB files are ignored.

## Exact loading wire contracts

All three notifications use native NotifyMessage field1 bytes and MessagePack
arrays with the opcode last. GUIDs here are BIN containing the24-byte ASCII
player identifier, rather than EXT47 CombatMember references used by selection.

| Notification | Direction/gate | Exact wrapper |
|---|---|---|
| NotifyPlayerLoadingPercent486 | C->S/gate7 | [BIN player_guid, INT or FLOAT percent, INT486] |
| NotifyLoadingPercent227 | S->C/gate8 | [BIN player_guid, same numeric percent, INT227] |
| NotifyPlayerFinishLoading487 | C->S/gate7 | [BIN player_guid, INT487] |

486 is automatic, per human and one-way. The source handler in active
85d433af visual_notify requires game LOADING3 and FindCombatMember without
include_ai. It assigns member.load_progress=min(99,reported), then broadcasts
227 with the **original reported value**. It broadcasts on every update,
including repeats, and does not enforce monotonicity. Floats are valid. This
corrects the prompt's integer-only/monotonic assumptions and the earlier shorthand
that suggested the227 wire value itself was clamped.

The bounded adapter additionally validates current owner/session/player,
allocation/map, roster membership, MAN1 type, role GUID, game LOADING3, exact
array/protobuf shape and finite numeric0..100. BOOL and malformed/duplicate
wrappers are rejected before mutation. It retains source repeat/regression
behavior before completion. Tests distinguish server stored99 from broadcast100.
The range/identity guards are adapter validation, not claimed original guards.

227 is one per-member update broadcast to human players, with original watcher
forwarding flags in the source. This match has one network recipient. Receiver
NotifyLoadingPercent updates the existing human CombatMember.load_progress and
calls gui.UpdateLoadingPercent. It changes both that member's client state and
the UI, without changing game status or client_step. No roster aggregate is sent.

## Genuine progress and completion

progress-05 sends only the new227 behavior and captures487 unapplied:

```text
0,1,1,5,5,10,15,15,40,49,49,49,73,76,80,86,92,100
```

complete-07 also applies genuine487 to temporary state:

```text
0,1,1,7,7,10,10,15,30,49,49,74,81,90,100
```

All33 reports produce exactly33 matching227 broadcasts. All33 receiver calls
complete, with zero tracebacks. Neither run reports99 periodically; the client
instead sends its normal final486/100 after resources finish. No completion is
forced early. UI captures show the original ten-card VS screen at100%.

LoadVisual.StartLoading naturally sets is_loaded=True/client_step WAITING5 and
calls NotifyFinishLoad. That method marks has_send_finish=True and sends486/100
then487. Genuine487 timestamps are07:49:18.157323Z and08:12:18.801110Z respectively,
on2026-10-15. The latter is consumed by the adapter with the same exact GUID-only
contract. It has no callback/service wrapper, progress, token or reconnect flag.

The original487 handler calls CombatSystem.PlayerFinishLoading(guid,False).
During LOADING this sets member progress100 and invokes SetPlayerCreated(guid,True)
on the original server. There is no final227 or distinct completion acknowledgment.
The adapter records that flag in an in-memory set; it creates no actor or avatar.
The native implementation behind SetPlayerCreated is not reproduced.

No preceding99 report is required. In progress-05, the final486 leaves server
human99, created set empty and readiness=False. In complete-07,487 changes human
progress to100, created flag True and readiness=True. Its acknowledgment metadata
means the server applied the one-way request, not that an extra reply was sent.
Duplicates/later reports are frozen at this bounded observation stop. Disconnect
clears progress, completion, created flags and existing session/selection state.

## Human and AI readiness

Original StartLoading marks AI progress100. AI send no486/487 and require no227.
The active common_vs code initializes nonfake AI progress labels to100 locally.
Only fake AI use FakeLoadingPercent animation. These temporary AI have fake=False.
No fabricated AI network traffic or accounts are introduced.

CombatGame.IsMemberFinishLoading requires every ONLINE member in the human
dictionary to reach100 and all watcher statuses to be finished. It excludes the
separate AI dictionary. With one online human and no watchers, that human487 is
the sole blocker. The original synchronized-server timeout alternative is traced,
but the adapter never uses it to fabricate completion. General reconnect while
PLAYING rebuilds combat and marks an actor reconnecting; it is outside this adapter.

## Exact first dependency and409 contract

25 active modules were selected against the fresh installed script archive and
the base archive, with blob/source/archive hashes in source_evidence.json. Ten
essential methods were checked through normalized Python2 bytecode without
executing game code. Existing native gate descriptors suffice; no Ghidra work,
native transformation or binary patch was needed.

The ordered source continuation is:

1. 487 changes readiness only.
2. A later CoreGameUpdate checks all-loaded, sets server PLAYING4 and resets
   current/total ticks to0, then calls CombatSystem.StartServerGame.
3. First notification is NotifyTickTimeSync235, using total_tick_time, empty
   tuple,True,multi_tick_times. It has not been sent or accepted live here.
4. CreateActorForPlayer sorts all ten positions and broadcasts actors222.
5. AI waypoint/statistic initialization and CreateHeroForPlayer create hero units
   using the selected heroes and map born positions.
6. CreateBuildings and InitGrasses run.
7. MapSystem.MapInit first broadcasts NotifyInitMapVisual409, then initializes
   core map components.
8. Spring triggers, faction spells, rules, sound and other startup systems follow.
   NotifyStartGameGo228 appears later; it is not proven immediately after409.

409 is gate8 NotifyMessage containing **[INT409]**, with zero parameters.
MessagePack is91cd0199; the plain frame is0800000008000a0491cd0199. There are no
map GUID/name, configuration, scene, player/member, faction, entity/unit,
tick/time, seed, reconnect, BIN or EXT fields in it. Its active RunNotify has
argcount0 and calls MapVisual.MapInit(visual_env.map_name), reusing223/225 context
and installed map data. This is the original online source chain, not a copied
local-training packet.

For this5v5 map, the receiver constructs visual SPAWN, RES_OCCUPY, MONSTER and
BOOM components and invokes inherited empty Play_Init. BOOM construction loads
its sound bank.409 itself has no explicit client acknowledgment or game-status/
client_step change. Exact encoding is tested; no production map-init sender is
added because it cannot be reached within this scope. The socket boundary test
also proves extra completion or forged map-init packets emit no235/222/409/228.

Sending409 directly after487 would skip required original startup. Implementing
its prerequisites would violate the prompt's no-sync/no-spawn stop. This is the
genuine major scope blocker. The exact stop is **after applied487/readiness=True,
before CoreGameUpdate's PLAYING/tick reset and first235**. Client state remains
WAITING5/game LOADING3 with100% VS UI. There is no post409 capture; its first wire
dependency remains UNKNOWN live in first_post_map_init.json.

## Attempts, transport, tests and integrity

attempts.json preserves all seven gateway runs and their enabled behavior,
hypotheses, changes, stops, progress and readiness. progress-01 reached selection
but expired before the human pick/lock. progress-02 stopped during stale-log proof
handling. progress-03 reused an old AccountAvatar and correctly failed promotion
proof. progress-04 exhausted hall/UI timing without authenticated combat.
complete-06's input helper stopped on a preexisting empty TCP disconnect and then
an expired matching UI; no loading response was reached. These are failed setup/
selection runs, not loading acceptance evidence.

The corrected proof watcher uses only records since the current observer epoch.
The bounded UI helper operates the original Match/Accept/tile/Lock controls after
real server events, preserving the45s deadline and full20s FINAL_PREPARE. It
ignores pre-helper empty TCP events. It injects no client state or wire request.
Actual final preparation lasts20.207702s and20.085737s in the successful runs.

Both successful combat zlib directions and the independent hall outbound stream
are reconstructed and verified. Each run has three valid hall pongs during loading.
Six distinct connected WAITING5/human100 samples are captured in each run, spanning
about2s before planned closure. Those are the healthy acceptance samples; later
disconnect UI is not readiness evidence. Captures contain no unexplained crash.

The full218-test suite passed before live227 and again before enabling487.
202 historical tests/17 files retain their original hashes. The16 new tests cover
numeric decoding, exact227/BIN GUID encoding, range/malformed/identity/session
validation, repeat/regression source behavior, AI readiness,487 capture/application,
all-loaded gating, terminal duplicates, cleanup, no persistent-player mutation,
409 zero-argument encoding and the real-socket stop before all startup packets.
No historical fixture was changed. No new409 rejection/scheduling subsystem is
invented for a sender that stays disabled.

Before/after DB snapshots show exactly one retained account/player, identical
profile/timestamps/migration records, and no battle/loading schema or row changes.
The project PostgreSQL cluster is stopped with data retained. Cleanup preserves
the new loading-generated.dat privately before removal, restores113 document and
original APK/OBB/native/NPK/config hashes, removes staged overlays/generated files,
stops client/gateways/watchers, retains the guest/emulator, and verifies22104/22105
TCP/UDP plus55432 TCP are free. Raw logs/screenshots/captures remain ignored.

Modified implementation: loading.py, gateway.py and server.py under combat_gateway;
two new success names in dev_gateway/server.py; read-only combat_observe.py.
New test: test_loading_progress.py. Documentation: HANDOFF.md, ROADMAP.md,
combat gateway README and this phase's contracts/checkpoints/tools/evidence.
Preexisting workspace changes and unrelated files are retained.

## Evidence classification and exact next task

CONFIRMED live:486/227 progress, genuine487 capture/application, temporary100/
created/readiness,100% VS UI, healthy WAITING5, transport and database integrity.
CONFIRMED source/bytecode: loading semantics, AI behavior, startup ordering and
409 zero-argument receiver. INFERRED: existing replacement allocation/session
adapter, stricter input validation and temporary representation of the original
created flag. UNKNOWN live:235,222/entity startup,409 acceptance and post409 order.

The exact next Phase7C-6 starting task is in phase7c6_readiness.md: audit/test the
initial235 and then222/required entity chain under an explicitly permitted bounded
startup/spawn scope. Preserve the completed loading proof. Do not send409 alone,
enable228, or implement movement, frame loops, skills, damage or combat simulation.
