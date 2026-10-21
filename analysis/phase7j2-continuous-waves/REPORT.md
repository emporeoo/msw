# Phase 7J-2: Continuous Minion Waves

2026-10-21. Implementer: Sol. **READY FOR OPUS REVIEW**.

This is a reconstructed replacement server. CONFIRMED source findings refer to
recovered client Python/data read as text and accepted project evidence. Client
native in RUN_ENV_SERVER is a stand-in. Original dedicated-server behavior remains
UNKNOWN, and no parity is claimed.

## Baseline and preservation

Actual entry HEAD was `213347257fbb61f8634431d24cfa44169bc39489` on `main`, owner
commit "Complete 7J-1". The index and tracked working tree were clean. Pre-existing
untracked research and the unrelated PvE audit folder are recorded in
`implementation-entry.json`; the latter was not changed.

The new preflight verifies all 2,135 entry historical analysis/test paths, the
inherited 1,886 protected paths, 154 frozen 7J-0 files, source manifests and older
goldens without applying obsolete HEAD locks. Production changes use explicit
baseline/result hashes and reasons in versioned implementation pins. The combat
README has a separately recorded operational-document successor. Accepted tests,
source pins, evidence and previous goldens remain unchanged.

`wave_data.json` stays byte-identical:
`b5227556f4524dfefc284e2bdf4894b2633bf71055f4ef43dcba203c34f1351e`.
No Git staging, commit or push, database reset, retained credential change, or
original package modification is part of this implementation.

## Implemented behavior

Continuous waves are explicitly enabled with `--waves --wave-schedule continuous`
and `--stage move`, or `enable_waves(schedule='continuous')` before the match
advances. `--waves`, `waves_enabled=True` and `enable_waves()` retain the accepted
single first wave. Waves remain off by default.

The scheduler owns all 44 source events, firing counters, current soldier level,
next due time, limited-event completion and lane-specific super replacement. It
reuses the existing faction queues and round-robin creation, including mutable
queued event objects. Side waves start at 8 seconds; mid starts at 13 seconds only
for wave 0. From wave 1 all lanes synchronize every 30 seconds. From wave 10 each
lane has melee, siege and ranged soldiers. Level follows wave index, capped at 50;
existing soldiers never re-level.

The new hash-gated extractor independently derives production data from recovered
AST and accepted project readers. It never uses the research oracle as production
input or executes recovered Python. All 16 units have 51 precomputed attribute,
creation-template, speed and reward rows. Python-2 integer division is retained.
Creation sends level-scaled 245 mods, then permanent super attributes when eligible,
472 once per new faction/subtype, and the combined 261 speed mod after level 9.
The existing mover uses rounded scaled speed and WALK carries speed times 100.
Only a newly created melee soldier updates DirectKill damage.

Siege and super attacks use their own source spells and animation events. Missile
metadata selects the ranged path. Both use cooldown 1,000 ms and animation rate
1000/1100; 210 and 266 are animation offsets, not wall-clock delays. Siege reuses
core missile flight; super uses the existing 1.5-times-distance hit check. Towers
reuse priorities 9/10 and damage indices 2/3. Rewards retain sharing, EXP pool,
rounding and source level-difference handling with per-level unit rows.

Tier-3 death preserves the structure-protection callback and then invokes the super
subscriber by original unit id. Only the appropriate first melee event switches,
permanently. A new super receives buff 2043021 only when all three enemy tier-3
towers are dead: +30% maximum/current health and +100% attack. The buff has no
`notify_client`, so it sends no 661; its health hook sends 255 and its attributes
use the existing combined 261 flush. See `SOURCE_FINDINGS.md` for source locations
and hashes.

`soldier_enhance` evaluates once on the following frame, skips a soldier already
dead, and retains the source ratio branches. It multiplies make-damage before
resistance for non-hero victims only. CONFIRMED source quirk: the take-damage
callback returns a number that EventComponent discards, so no reduction applies.
All 78 recovered waypoint-building rows are lane towers; only 18 belong to this
map. Pedestals have no waypoint and contribute nothing.

Continuous event and runtime journals use absolute cursors. Registered human lanes
and explicit recorders retain unread output; compaction waits for every consumer.
Combat audience maps rebase their local indexes with the retained list. First-wave
and no-wave modes keep complete historical list storage. Continuous diagnostic
lists retain the latest 2,048 rows. Dead soldiers release AI/combat/mover/sight,
passive and attribution state; launched missiles may retain their dead caster until
arrival. Missile authorization checks the exact resolving object, shooter object
and victim object, so identical source magic GUIDs from shooters 10,000 apart
cannot cross-authorize. Teardown also releases diagnostics, notifications, queued
mods and the super-death subscription.

## Production changes

| File | Reason |
|---|---|
| `wave_schedule.py` (new) | Source continuous scheduler, soldier attributes and creation passives |
| `wave_schedule_data.json` (new) | Independent 44-event, 16-unit, 51-level production projection |
| `wave_spawn.py` | Shared queues with opt-in scheduling, scaled creation and cleanup |
| `soldier_combat.py` | Source special spells/animations and missile-based ranged selection |
| `wave_rewards.py` | Per-level validation and source settlement |
| `basic_attack.py` | Source radius/armour validation for scaled and special soldier victims |
| `combat_damage.py` | Opt-in construction, delayed passives, damage ratio, event retention and cleanup |
| `match_economy.py` | Existing combined-mod flush also handles living soldiers |
| `match_runtime.py` | Schedule option and absolute journal compaction |
| `gameplay_start.py` | Newly bound consumer starts at retained journal base |
| `building_entities.py` | Ordered secondary death subscribers |
| `tower_combat.py` | Attach continuous super trigger without displacing structure protection |
| `static_world.py`, `paired_match.py` | Pass schedule to the single match owner |
| `server.py` | CLI switch, dependency validation and phase-private evidence output |

Only the combat README changes operation. HANDOFF and ROADMAP own current status;
CLAUDE, master scope and architecture remain unchanged.

## Verification

`tests-final-6.json`: **979 run / 978 successful / N1 sole expected failure**,
zero failures, errors, skips, unexpected successes or exclusions, with the real
retained PostgreSQL. This includes 53 new phase tests. PostgreSQL
account, player and migration fingerprints match the entry record.

The authorized `golden_wave_v3.json` was written once using the historical tool.
It is byte-identical to v2: 1,480,226 bytes, SHA-256
`a30f76957fd9447a315f766f8783ae4a90aaa85d5b3f2d8484ff06aef63b1e42`.
Only the replay's `inputs` field differs. See `first-wave-successor-v3.json`.
Final `integrity-final-1.json` passes historical/source/golden checks, all three
fresh device backups/restorations, retained guest and database fingerprints.
`service-after-final-2.json` confirms the entry stopped database state and both gateways
stopped. `live-acceptance-attempt-3-final-v2.json` passes LW1-LW8 and packet
correspondence. `publication-audit-final-1.json` is the final secret/ignore/index
and historical-preservation audit. The complete gate map is in
`REVIEW_PACKAGE.md`; latest code/tool pins are `implementation_pins_v9.json`.
The earlier `tests-diagnostic-1.json` remains a failed diagnostic record: 967 run,
963 successful, three errors, N1 sole expected failure, zero exclusions. Two errors
were process-global mock-clock leaks through historical 7I-2 journal wrappers.
The new runner restores only these named Mock instances, as it already does for
the underlying historical fixture. No test body or expected output changes. The
third error was the old first-wave input manifest refusing changed production
hashes before the authorized successor was written.

Continuous golden v1 seals a natural 340-second match with objectives and real
MatchEnd ownership: 270 creations, including 12 siege soldiers; 235 soldier deaths
(208 soldier-attributed, 27 tower-attributed); 9,001 scoped journal records.
Two independent replays and the 37.933-second first-wave journal/position/state
prefix agree. Seal SHA-256:
`37a0c34883240968a347bcc1abd4265ef1897f6b81fce7102f2a35d2b31c0e51`.

`natural-lifetime-final-v1.json` separately records natural KILL_BASE at 571.066
seconds, 402 creations and 358 deaths, 20 seconds of frozen gameplay after OVER,
one game-over packet, once-only shutdown and empty teardown. This is integration
evidence, not a live-client balance claim.

The 30-minute stress benchmark explicitly raises both bases' current and maximum
HP to 1,000,000,000 in its fixture so the full workload can continue beyond natural
match end. Soldiers, towers, economy, AI and other stats retain production values;
the original ten heroes remain stationary. This staging is confined to performance
tooling and is never used in live proof. Historical tests and timing budgets are
unchanged. `performance-final-v2.json` passes with stable input hashes on AMD
Ryzen 5 7535HS, 12 logical CPUs, Windows 11, Python 3.13.16: mean 7.511719 ms,
p99 29.0233 ms and maximum 45.3689 ms, under the 10/33/66-ms budgets. It advances
all 27,000 frames, creates 1,140 soldiers, records 804 deaths (709 soldier and
95 tower attributed), and peaks at 339 live soldiers. Current live counts at
5/10/20/30 minutes are 36/49/185/336. Journal, combat events and audience maps are
zero after draining at every checkpoint; diagnostics cap at 2,048. Every measured
teardown structure is empty, including passive queues, death subscriptions and
notification history. Private commit rises from 22,433,792 to 31,805,440 bytes.

Earlier performance smoke/draft records are preserved and excluded: no-objective
runs, an early-frozen objective run, a run whose input manifest changed during
cleanup edits, and a teardown-smoke check. A measurement whose tool failed to
write its final record is not acceptance evidence.

## Original-client evidence

Three fresh device sessions used the original APK/native/NPKs and reversible passive
observers. All original receiver and movement handlers were called. The human
initial position was disclosed: attempt 1 used (-320,-350), attempts 2/3 used
(0,-30). Genuine Android rocker/attack/settings inputs drove the human. No soldier
spawn, level, stat, reward or visibility entitlement was staged.

Attempt 1 reached natural base victory at 507.666 seconds after a disclosed top
lane tier-3 death at 170 seconds. It lacked a levelled human last hit and surrender.
Attempt 2 proved model-6/model-7 render, an exact level-1 39/57 last hit, soldier
attributed human death and respawn, natural base victory at 393.200 seconds, then
surrender in a second unstaged generation at 496.066 seconds. A later selection
window was missed; that attempted third allocation never became fresh-wave proof.
Both attempts are preserved in `live-acceptance-attempt-1-final.json` and
`live-acceptance-attempt-2-final-v2.json` with their failed/incomplete gates.

The passive observer initially kept sampling after the client unloaded visual_env
for results. That caused observer-only errors between matches, so the strict health
gate of those logs remains failed. The phase-local observer now waits while the
scene is absent. No production packet or client gameplay code changed. Attempt 3
verifies the corrected observer through results, hall and another match with zero
observer, receiver or movement-handler exceptions.

The evaluator also corrected two evidence-schema issues: gold info is nested as
[[current,total],add], and the original decoder resolves references to already
removed units to None. Only 662/670 reference slots with a prior 249 in the same
match may normalize; all other fields and emitted record counts must match exactly.
Regression tests reject wrong amounts, malformed nesting, missing earlier deletion,
other opcodes and cross-match staging. A final boundary check also rejects a later
match's surrender being combined with an earlier natural-end requeue. Attempt 2's
initial final evaluation incorrectly credited LW6 on that combination; the preserved
v2 record correctly fails it. Attempt 3 still passes with its own surrender followed
by its fresh allocation. This evaluator-only correction and its regression test are
pinned in v9; production inputs and performance measurements are unchanged.
No acceptance tolerance was widened.

Final attempt 3 gameplay results, from preserved original-client callbacks:

| Gate | Observation |
|---|---|
| LW1 | Waves 0/1/2 source positions, exact creation frames and bytes on all three lanes; every calibrated receipt within +/-67 ms, no outliers |
| LW2 | Through 439.066 seconds; three active lanes, 1,761 attack loops, 3,670 damage batches, 241 soldier-attributed deaths/deletions across waves 0-13, tower-on-soldier hits |
| LW3 | 330 created soldiers across levels 0-14 with exact 245 mods; 139 level-10 WALK records at 2240; 90 combined speed mods; own 472 once each for subtypes 41/42/43/44; siege vehicle visibly rendered |
| LW4 | Two level-1 melee last hits at 63.866/65.866 seconds, each exactly 39 gold and 57 EXP, zero pool bonus; original 248 values match source row and authoritative before/after totals |
| LW5 | Disclosed enemy top tier-3 death at 250.000 seconds; first super on next due firing 278.000 seconds, no premature super; six supers, six motion proofs, original attack loops and rendered model-7 robot |
| LW6 | Original surrender accepted at 433.133 seconds, OVER at 439.133, shutdown once; original results/hall/requeue; next match starts with empty queues and fresh objects/allocator, first creations at 8.066 seconds all level zero |
| LW7 | Zero errors, malformed records, unmatched receiver entries or unmatched movement handlers from wave start through scene unload and requeue; all 18,193 receiver completions correspond to emitted packets |
| LW8 | All three 113-document/config sessions restored, guest and original packages unchanged; final DB/service records confirm retained rows/migrations and entry service state |

The stage control remained present for the fresh second allocation, so its top
tier-3 tower also received the same disclosed 250-second staging. Each staged
proof is generation-tagged, and only generation 1 supplies LW5. No second-match
event is counted as primary-match super evidence.

The source first wave and no-wave tests are separate from this live tier. Paired
session races/stale polling, all six lane triggers, all enhancement branches,
super-enhance after all three towers, KILL_BASE freeze during queued creation/cast/
missile flight, and additional reward/pool branches have integration evidence.
Attempt 2 supplies live soldier-on-human death; enhancement damage ratios remain
integration tier. No live evidence is promoted to native crowding, sight or
original dedicated-server parity.

Raw videos, original logs, packet captures and screenshots remain ignored/private.
Attempt 3 records 600 seconds in four verified segments, with disclosed segment
boundaries; the later requeue also has screenshots and complete receiver/server
records. Every pulled segment was hash-verified and its temporary device copy
removed. The final acceptance and integrity JSON records carry raw evidence hashes.

## Evidence limits

CONFIRMED: reconstructed source schedule, stats, spells, passives, rewards, packet
shape and tested integration behavior. INFERRED: CPython-2 event dictionary order,
generalized native speed formula outside the accepted 22/30 cases, radius-based
sight, polled trigger edges, chase geometry and straight-line guided missile flight.
UNKNOWN: original dedicated-server behavior, native crowding/push-out and broader
pathfinding/AOI parity. Towers remain at base level while soldiers scale; the
source tower-level-over-time work is explicitly deferred. Late balance therefore
diverges from the recovered source's full game.

N1, F2 WAN, F4, UDP/KCP, reconnect, D1-D3/door-68 and other previously carried gates
are unchanged. No 7K, equipment, jungle, computer-hero AI or matchmaking expansion.
Optional fresh native probes were not run; original-client validation and unit tests
are separate evidence tiers.


## Completion and independent review

**READY FOR OPUS REVIEW.** All mandatory G1-G8, R1-R7, V1-V5 and LW1-LW8 gates
have the specified evidence tier. This is an implementation completion verdict;
independent Opus review and owner acceptance remain pending. No genuine STOP
condition occurred. Historical artifacts and unrelated phase work remain intact.
No staging, commit or push was performed.

The latest full suite, continuous/first-wave replays, final performance run and
three original-client sessions are recorded above. Optional fresh native probes
were not rerun; existing native-oracle fixtures ran in the full suite. WAN,
UDP/KCP, reconnect, jungle, equipment, computer-hero AI and N-human matchmaking
were not expanded or validated as part of this phase.
