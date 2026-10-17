# Phase 7F-1: authoritative direct damage and one non-hero death

2026-10-17. Baseline: `20fa26e829a6946b6977dbc38dac73acdfb25622`.

## Verdict

**BOUNDED-COMPLETE, independent review pending.** One controlled, stationary 4039
fixture is created by ordinary 245. Match-owned direct damage changes authoritative
HP from **1226 to 1126 to 1026 to 0**. The original client receives 252, 252, 253,
258, 248 and next-tick 249. One hero receives **38 gold and 52 EXP**, once; later
235 snapshots retain the reward and bounty counters.

The fixture placement and explicit type-7 inputs are controlled instrumentation.
This does not implement organic player attacks, configured attack formulas, skill
casts, attack animations, lane spawning or minion AI. Original dedicated-server
parity remains **UNKNOWN**.

## Prerequisites and owner exception

**CONFIRMED:** 7E-1 is committed at the baseline above. All 44 tracked 7E-1 evidence
files match the commit through Git's existing clean/line-ending filters. Actual-byte
hashes also match every inherited source/data/test manifest checked by preflight.
The 17 accepted recovered sources and the scoping package's 61 files verified.
See `prerequisites.json`, `source_hashes.json` and `inherited_test_hashes.json`.

The tracked tree initially differed only in HANDOFF.md. Its two-line correction
states that 7E-1 is committed. The owner explicitly authorized proceeding despite
that clean-tree precondition, preserving the correction exactly and keeping all
7F-1 edits distinguishable. `preexisting_handoff.diff` records the pre-existing
change. HANDOFF.md remains byte-identical to its preflight snapshot, SHA-256
`85a8469656eeaa43c96fd9f6c9590d4489f194c73ac2d9b9bdbf18489ef9c8ad`.
Its stale next-action text is deliberately left untouched under that instruction;
the new milestone status is recorded in ROADMAP and this report. The untracked
`analysis/next-combat-scope/` package also pre-existed and was not edited.

Required operating, handoff, milestone, architecture, operations, scoping and 7E-1
closure documents were read. Recovered client Python was read as text or restricted
AST data, never imported or executed as host game code. No commit or push was made.

## Source and data derivation

**CONFIRMED from pinned recovered sources:** `source_hashes.json` contains 54 files,
including all 17 accepted 7E-1 sources, `cf552240.py`'s YARD_TO_METER, damage/action,
mod, combat update, unit, notification, statistics, EXP, reward/UI and sync sources.
Four additional spell tables provide real metadata for the five startup heroes;
`7d81771c.py` supplies the reward selection distance implementation.

`extract_damage_data.py` hash-gates inputs, uses the earlier restricted literal and
arithmetic readers, and extracts the minimal `damage_data.json`. `data_hashes.json`
pins that data and the three extraction/reader files. `derivation.json` records:

- 4039: SOLDIER 4, SOLDIER_CLOSE 42, level 0, HP/max HP 1226; constructor base HP
  122600. Actor 0, ordinary non-hero base/mod packing, root-layer placement.
- Level-indexed reward keys `4039/time_diff_0`: 38 gold and 52 EXP. One-recipient
  ExpGoldShareProto 11/16 last-hit ratios and GlobalExpBonusProto 17 give 1.0.
- Level-1 threshold 180. No level transition occurs. Soldier EXP pools stay empty.
- Source spell metadata is retained without executing its configured damage proto.
  In the live case, hero 11/config 1001 carries spell ID 100101, NORMAL type 1,
  passive false. The explicit proof action is DIRECT_DAMAGE 7, subtype ADDITION 5.
  It is not that configured physical attack. No fabricated spell ID is introduced.
- The target does not initialize spells/passives; soldier passive 204303 is not
  executed. There is no lane controller or autonomous movement/attack.

The source checks use recovered Python contracts for the retained ARM64 client. No
Ghidra session or fresh native probe was used. The installed ARM64 image was freshly
hash-checked during device backup and restored package verification.

## Production changes

Exactly these production files changed:

| File | Responsibility |
|---|---|
| `server/combat_gateway/combat_damage.py` | Bounded authoritative HP, action provenance, guards, frame batch/death queues, rewards, ordinary mapper release and deferred deletion |
| `server/combat_gateway/damage_data.json` | Minimal derived 4039 constructor, rewards, thresholds and source spell metadata |
| `server/combat_gateway/runtime_guids.py` | One non-reusing runtime namespace above reserved startup IDs 1 through 65 |
| `server/combat_gateway/building_entities.py` | Allocate cures through the shared allocator; lifecycle behavior otherwise unchanged |
| `server/combat_gateway/static_world.py` | Match combat ownership/init/teardown and ordinary 245 tile packing |
| `server/combat_gateway/gameplay_start.py` | Advance combat in move-stage frames and deliver independent combat cursors outside locks |
| `server/combat_gateway/paired_match.py` | Share combat/allocator/positions; preserve disconnected peer state; final teardown |
| `server/combat_gateway/sync.py` | Read authoritative reward/bounty values for subsequent 235 packets |

No changes to `building_lifecycle.py`, collision/movement/fountain implementations,
dynamic grids, persistence code, SQL schema, original packages or recovered masters.
The ordinary CLI creates no target. The opt-in analysis gateway only constructs a
fixture and schedules direct-action inputs; production performs HP/death/reward work.

## Damage, guards and ordering

**CONFIRMED from source, tests and bounded live proof:** positive integral base-only
type-7 damage bypasses physical/magic/crit/shield/vamp formulas. The supported action
uses no hit FX, DOT/debuff or vision exposure. It retains a non-null, match-owned
source context. Immediate source, exclusive owner and credited killer are hero unit
GUID 11 for the unsummoned supported hero. Soldier assists are source-correctly `[]`.

Missing, stale, cross-match, detached actor/unit identities and unsupported victim
identities reject explicitly. Dead, game-over, IS_NO_DIE, INVINCIBLE, IMMUNE_DAMAGE
and different-space cases return explicit bounded no-ops. HP floors and
make_death=False preserve source reductions. Type 7 does not inherit REAL/type-3
true-damage immunity. Cross-layer fixtures, bonuses, shields, health/fatal/death
interceptors, reward proxies, support equipment, Chengjie penalties, nonempty EXP
pools, multiple recipients, wrong levels and level transitions reject explicitly.
The isolated constructor accepts only root layer 0. Guard and overkill coverage is
source/test evidence; those rejected branches were not individually exercised live.

HP mutates synchronously. Cached nonlethal hits flush before death drain. Exact zero
sends 253 immediately; overkill retains signed HP and goes through 252. Death sets
health zero, DIE status 1 and dead state, removes the ordinary mapper registration,
emits 258 then 248, and schedules one 249 for the next strictly later scheduler
advance. A hit before drain can add another lethal candidate; the dead guard permits
one payout/release/deletion. A hit after death returns `already_dead`, including after
list deletion. See `notification_order.md` for exact wire values and same-frame order.

Gold and total gold become 338, current/total EXP become 52, own soldier bounty becomes
38, and opposing heroes' enemy bounty becomes 38. 235 uses centi-gold/counter scaling.
It contains no EXP fields; EXP remains in authoritative state and the 258 receiver.

## Shared ownership and regression evidence

**CONFIRMED by tests:** paired peers bind one combat object and allocator, advance each
controlled event once and consume independent journals. Delayed/diverged cursors see
the correct complete sequence; equal or lagging peer ticks do not repeat application
or deletion. Registered peer positions are used. The first disconnect retains state
and last positions; final disconnect clears combat/lifecycle state. Frame creation
and cursor reads occur under locks; socket sends follow their release.

Allocator tests interleave minion and cure construction, cover startup IDs and
cleanup, and prove allocation does not rewind. The live six cures occupy 66 through
71 and the proof target is **72**. No GUID is reused during the match.

All inherited tower/cure ordering and conditional clear tests remain unchanged. The
7E-1 review's NB-2 coverage now includes actual peer registration, positions, delayed
cursors and survivor/final teardown. NB-3 compares 350 deadlines with the independent
accepted inventory. Static mask and movement source hashes remain unchanged; the
inherited suite retains its accepted cure-crossing traces. This is static-grid
isolation/regression evidence, not a new moving-minion native collision differential.

## Tests

**418 run: 417 pass, one intentional N1 expected failure.** 298 combat, 101 dev
gateway, 19 real PostgreSQL. **44 new tests**. Zero failures, errors, skips or unexpected
successes. `tests.json` is the final accepted result; use the new runner with a label
for future independent reruns. Earlier accepted test/evidence files were not edited.

The initial 417-test full run exposed a static-world snapshot regression: diagnostics
included changing hero combat positions. Combat diagnostics now belong to the gameplay
snapshot; the unchanged inherited static-world expectation passes. `tests-initial.json`
preserves that failure. The next full run passed all 417, then a final identity-drift
guard and regression test produced the accepted 418 result.

The last guard hardening was after live proof: it rejects mutated attacker config,
actor or faction before HP changes, and restricts fixture construction to root layer 0.
The live positive-path identities and root-layer placement were stable;
damage, rewards, packets and fixture behavior were unchanged. The full suite was
rerun after that change. The device proof and native probes were not rerun for it.

## Live proof

Three attempts used the same retained original client in one reversible backup cycle:

1. **Setup failure before combat.** The account proof watcher was absent. Connection
   stopped before account creation. This is not combat evidence.
2. **Packet/state proof, insufficient visual framing.** The watcher initially raced
   creation of its output directory; retry succeeded after waiting for the current
   connection response and tolerating failed pulls. The client accepted target 72 and
   all HP/reward/death packets. The moving hero took the target off-camera, so this
   attempt is not used to claim visible bar reduction.
3. **Successful stationary visual proof.** The driver waited for the hero to stop in
   isolated playable space, then created target 72 at fixture position
   `(-273.38,-368.97)`, yaw -0.17, faction 2. This is not lane placement. The original
   model was visible and stationary. Full HP was read as 1226; the full-health bar was
   initially hidden by the client. The first hit showed a partial red bar at 1126;
   the second showed a shorter bar at 1026. The measured red run on screenshot row
   432 shrank from 84 to 77 pixels. Death animation, floating +38 gold and HUD gold
   338 are visible. `visual_qa.json` hashes the private screenshots.

**CONFIRMED in attempts 2 and 3:** ordinary 245; HP sequence 1226/1126/1026/0;
252/252/253/258/248/249 order; hero 11 attribution; empty soldier assists; EXP 52/52;
one reward; native mapper absent after 248 and unit absent after 249; post-death
repeat returns `already_dead`. Each has six server 235 reward snapshots and five
later client 235 observations retaining 338 gold/52 EXP. Attempt 3's client death and
deletion ticks are 39373 and 39440; source-relative order is preserved despite clock
skew. Server damage/death processing used tick 39400 and the following frame.

Zero receiver traceback, custom observer error, unresolved unit reference or malformed/
protocol error. Joystick movement, clock progression and all six ordinary cures
remain healthy. All four server mask hashes remain identical. The existing client
361-cell static window, including 98 blocked cells, remains identical. The window is
the accepted tower-area sample, not a moving-unit collision probe around the minion.
Accepted 7E-1 tower-release live evidence is reused, not rerun.

**UNKNOWN:** why the native position-info observer reports radius 4 for this unit
while the recovered 4039 input radius is 3. In attempt 2 only, the initial native
mapper position differed from the constructor coordinates ((−389.61, −419.01) became
(−398, −426)). In attempt 3 it matched exactly; this correction comes from the
[independent review](FINAL_REVIEW.md), RF-1. No radius-3 movement or crowding parity is
claimed. These observations do not change the packet-derived HP/reward proof or the
static-grid checks. They are recorded for review, not silently treated as matching
native geometry. No new native investigation was opened outside scope.

`live_proof.json` contains the sanitized machine checks. Raw screenshots, logs,
packet/session captures and device/account evidence remain ignored under `private/`.

## Integrity and documentation

**CONFIRMED:** device cleanup restores all **113** documents, neox configuration,
APK/OBB/NPK/native package hashes byte-identically; retained guest unchanged. Generated
staging is removed. Client/proof processes are stopped and project ports are free.
PostgreSQL returns to its initial stopped state with **2 accounts / 2 players** and
identical profiles/timestamps/migrations. No reset or transient combat persistence.
See `device_integrity.json`, `db_integrity.json`, `integrity.json`, `secret_audit.json`.

ROADMAP records this bounded milestone. Combat README documents the supported API/
opt-in driver and new test runner. ARCHITECTURE records durable ownership and sync
responsibilities. HANDOFF is intentionally byte-preserved under the owner's exception;
CLAUDE and unrelated operating docs remain unchanged. `changed_files.json` separates
the pre-existing HANDOFF correction and scoping package from this implementation.

## Gates and next action

Carry N1, F2, F4, UDP/KCP, reconnect, SendGameLoaded/results/game-over/hall return,
D1/D2/D3, door-68 OBB, full fog/AOI and concurrent production-match architecture.
Organic attack validation/timing, broader damage formulas, skills, shields, buffs,
waves/AI, towers, hero death/respawn, objectives and match ending remain deferred.

The next action is **independent review of 7F-1**. No further implementation milestone
is proposed or started. Review especially spell-metadata provenance, signed HP and
same-frame behavior, reward maps/235 retention, paired ownership and allocator reuse,
the native radius/placement observation, and the private visual/restoration evidence.
