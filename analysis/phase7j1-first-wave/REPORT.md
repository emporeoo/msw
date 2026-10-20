# Phase 7J-1 implementation and evidence

2026-10-20. **READY FOR OPUS REVIEW.** The owner authorized this milestone
through `SOL_IMPLEMENTATION_HANDOFF.md`. The full first wave remains **24 soldiers**;
the 16-soldier fallback was not used. This report describes reconstructed replacement
server behaviour. Original dedicated-server parity is UNKNOWN and is not claimed.

## Implementation

The default-off `--waves` switch requires `--stage move`. It reaches both ordinary and
shared match construction. Each match owns its queues, soldiers, AI, sight, attacks,
reward pool and lifecycle. `max_waves=1` deliberately caps scheduling at the source
first firing; later waves and scaling remain 7J-2 work.

CONFIRMED recovered-source data: side lanes have melee/melee/ranged/ranged due at
8/9/10/11 seconds per faction; mid has the same composition at 13/14/15/16 seconds.
The map phase pushes due events and the next spawn phase creates them, round-robin
by lane, F2 before F1. Creation uses the shared GUID allocator, level-0 attributes,
source positions, two-decimal wire yaw, computed faction visibility, packet 245 and
one packet 472 per faction/subtype. The 472 payload is a single unit reference.
The original non-hero PackBaseData omits `lv`; the client's display default of 1
does not change the source level-0 server attributes.

`wave_spawn.py` and `wave_data.json` own creation; `wave_sight.py` owns eligibility;
`soldier_ai.py` ports the source tree; `soldier_combat.py` owns source attack cadence,
animation events and core missiles; `wave_rewards.py` owns sharing and EXP pools.
The existing mover, attacks, towers, damage and runtime have narrow integration changes.
No recovered Python is executed as host game code. Extraction parses literals as data.

AI follows source target priorities, attack-set preference, hate, leash, active/sleep
queues, >300 ms throttle and len/5 work. Melee timing is 800 ms at anim rate 1000/900;
ranged timing is 1499 ms at rate 1. Packet 127 starts on a new target and every fifth
attack; 128 stops an abandoned loop. Ext43 caster/target references and raw stop GUIDs
follow source receivers. Ranged missiles have no 601/602 packets. Damage uses the
source other/building/hero index and normal resistance/rounding. Human attacks can
chase a registered soldier and apply DirectKill. Towers acquire soldiers through their
existing priority/hate rules. Monster rewards include computer heroes, radius 103,
level ratios, kill/share ratios, rounding and the faction EXP pool.

Creation and movement visibility are separate: own faction is always entitled;
enemy AOI-enter precedes current-state refresh. Hidden movement is suppressed and
neutral output is empty. Sight refresh/fade are 100/350 ms. Geometry is an INFERRED
radius model, including active hero sight 135, soldier sight 100 and building sight_day.
The accepted 7J-0 fixture's explicit visibility entitlement is unchanged.

## Native tier and explicit residuals

`NATIVE_FINDINGS.md`, `native_wave_oracle.json` and `wave_movement_replay.json` record
ten fresh-mapper cases across 2,650 frames on the exact installed ARM64 image
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
The original client native mapper in RUN_ENV_SERVER is a stand-in, not the dedicated server.

CONFIRMED measured mid detours, (-302,-278) and (278,302), carry both complete lanes
around the tower footprints. They are an explicit bounded route table. Six of ten new
replays are exact. F1 mid has a 0.000030517578125-unit maximum position residual and
one-ULP heading difference; its packed own-faction records are exact. The old eleven
trajectories and 34 own records remain exact. No tolerance was weakened.

INFERRED chase uses an eight-unit endpoint gap and 300 ms repathing. Native grid
quantization and crowding leave 2 units in centered stationary chase and maximum
9.252026280140187 / 6.018140848639504 units in the two moving cases. This uses the brief's
permitted primitive fallback, not a reduced wave objective. CheckMoveLocation returned
integer 1, the successful PREPARE state, rather than False. Command records follow issue
order; update records follow AddUnit order. Trigger edges, native sight eligibility and
guided bullet flight were not established by this oracle and remain INFERRED/UNKNOWN.

## Corrections and unsuccessful attempts

All earlier attempt records remain available; failures were diagnosed rather than erased.
Attempts 1-3 did not reach waves: a Windows evidence snapshot sharing failure, duplicate
SDK entry, and a missed match-accept deadline. The phase-local UI helpers now read the
append-only capture and send actual buttons on the retained-guest PvE Easy path.

Attempt 4 rendered movement and combat but raised four 472 receiver exceptions. The
source sender and receiver showed that 472 takes one unit reference, not faction and
subtype arguments. Production and the independent packet assertion were corrected.
Attempts 5 and 6 have zero post-wave receiver errors. Their raw captures retain the
pre-final building-trigger implementation; the final client run separately validates
the resulting production bytes.

The source audit found launched ranged bullets were incorrectly discarded on shooter
death. Global core bullets now finish through their exact retained arrival callback,
even after mapper deletion. Incoming dead-target bullets and unfinished casts are cleared.
Copied/early projectile arguments are refused; retained provenance expires after frame
settlement. Native RemoveUnit bullet side effects remain UNKNOWN. See `PRE_REVIEW_AUDIT.md`
and `projectile_source_hashes.json` for the source reasoning and lifecycle interpretation.

A real-grid integration repro found melee soldiers stopped at a tower's 15-unit model
footprint outside a center-only 12-unit attack trigger. The bounded INFERRED building
trigger edge now subtracts that footprint, consistent with the source hit-range edge.
Heroes and soldiers retain center-distance trigger checks. A regression test proves
real approach, cast and tower HP loss. The ordinary 90-second full-wave golden is unchanged.

## Integration tier

`tests-final-1.json`: **918 run, 917 successful, N1 sole expected failure** on the retained
PostgreSQL database. Zero failures, errors, skips or unexpected successes. This is 826
inherited tests plus 92 new tests. The runner verifies earlier source hashes and the
fourteen established historical successor slots, with no exclusions and no older runner.
The twelve accepted movement tests are included. Accepted tests, seals and goldens
were never edited. The 180-second waves-disabled match emits no wave GUIDs or wave packets.

The 90-second seal has 1,350 frames, all 24 creations, 20 soldier deaths, four survivors,
962 journal records, 512 casts, 482 hits, 308 missile launches, and EXP pool 468 per faction.
Two independent simulations reproduce its complete bytes, positions and journal:
`golden_wave.json`, SHA-256 `3fc154b23d2af25b6c1dd67dc6c045ba60b7a2e8e2634042dd3354147329ae20`.
This is an integration reconstruction, not native combat or dedicated-server proof.

Reward tests cover lone human last hit, computer ally sharing, non-hero +24 gold share,
no-recipient pool, later pool bonus, level ratios, rounding and tower attribution.
Lifecycle tests cover death during walk/cast/flight, next-frame deletion, OVER, teardown,
forged provenance refusal and two-match isolation. Tower interaction and soldier damage
to heroes have integration evidence; live observations are identified separately.

## Original-client tier and preservation

The live acceptance and video-review records own the final measured gate results.
All videos and logs remain under ignored `private/live/attempt-N`; public records contain
hashes and sanitized measurements. The pass-through observer records actual receivers,
positions, animations and economy. It assigns no gameplay state and synthesizes no packets.
The disclosed server-side initial human positions are (-20,-20) for combat and
(-305,-355) for the additional spawn/walk observation. Wave scheduling, positions, stats,
damage and rewards were never staged. Attack/rocker actions use the original UI.

Attempt 5 independently demonstrated four exact human last hits: melee 38 gold/52 EXP
twice and ranged 33/39 twice. Post-EXP accounts for passive salary and level-up reset.
Its L1/L2/L3/L4/L6 and captured server/client packet correspondence passed. Attempt 6
adds a visible home-lane spawn recording and genuine rocker movement; it supplies no
human last-hit or nearby share claim. Mid-lane motion has client samples and combat proof.

Final attempt 7 uses all final production corrections. `live-acceptance-final-1.json`
passes L1-L6 and server/client packet correspondence: 655 completed notifications,
122 attack loops, 20 soldier-attributed deaths, two human last hits and two nearby shares.
Human melee/ranged last hits pay exactly 38/52 and 33/39. Soldier kills pay the nearby
human exactly 24 gold/52 EXP at source 43,533 ms and 21/39 at 60,466 ms, distances
32.7924 and 19.9914 units. **L5 is proved live; its integration fallback was not needed.**
The source final deaths are 20 soldier, two human and two tower kills, all 24 removed.
Seven completed tower damage batches from tower 38 prove live tower-on-soldier damage.
Soldier-on-human damage remains integration tier; no positive live HP-loss claim is made.

The four observed own mid soldiers have 59/73/86/88 distinct client positions across
22.068/41.688/48.825/48.020 seconds, with run/idle animations. L1 checks source spawn
position and calibrated receipt within the unchanged 67 ms frame criterion. The first
attempt-7 evaluator compared client simulation tick with server clock and reported L1
incomplete. That diagnostic is retained. Simulation tick is not a wall receipt clock.
Seven independent adb epoch brackets, without clock adjustment, bound device-minus-host
offset to [-3.2735,33.2458] ms. Log receipt minus server emission for the observed lane
is 17.476/40.604/24.851/25.572 ms. Every conservative calibrated interval is within
+/-67 ms. No tolerance was widened or offset fitted to those packets.

The final log was pulled after force-stop and scanned from line 4,766 through 17,819:
zero tracebacks, observer/receiver exceptions, malformed records or unmatched callbacks.
The final video SHA-256 is
`d3a3262ac1a3431ee1fb7279b0a2f937a372bb661a48ee7f2eda051e6c586060`.
Implementer visual review of actual screenshots and video contact sheets is recorded in
`completion.json`; this does not replace independent Opus review.

Every gameplay session restores all 113 document/config hashes, neox.xml, APK/OBB/native,
NPKs and retained guest byte-identically. Both native sessions have separate restoration
records. Final integrity compares every fresh backup, the retained DB rows/migrations,
all 1,886 protected paths and all 154 frozen public 7J-0 files. No reset, staging, commit
or push is performed. The final service record owns database and gateway shutdown.

`integrity-final-1.json` passes all seven gameplay restorations and confirms all nine
fresh gameplay/native backup inventories are identical. `service-after.json` confirms
PostgreSQL and both gateway sockets are stopped. `dev_db status` opens a DB connection,
so its failure after stopping is expected; pg_ctl and a refused socket independently
establish the stopped state. `completion.json` joins L7 to L1-L6. Final publication
audit and the latest numbered pins cover the review candidate. The full suite was not
rerun for subsequent evidence-tool/documentation edits; its production hashes still match.

## Boundaries

Full fog/AOI rasterization, trigger physics, smart-guided flight, general pathfinding,
crowding, waves 2+, soldier scaling, hero kits, computer-hero AI, reconnect and UDP/KCP
are outside this milestone. Existing N1, F2/F4 and other historical gates are retained.
No next milestone was started. The candidate awaits an independent review, not an
implementation claim of independent acceptance.
