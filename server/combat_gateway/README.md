# Bounded combat startup, movement, melee attack and structures

## Assignment 1: opt-in shared kit core

Add `--kits` to a movement-stage run for opcode124 learning and recall on the human1001
hero. Other ability casts remain gated. Existing basic, soldier and tower damage paths
consume the supported effective attributes when this flag is enabled. This is recovered
client-source reconstruction; original dedicated-server parity is unknown.

The match owns cooldown/charge timers, bounded attribute buffs and damage/cure services.
Offline spell services support registered wave soldiers and attackable buildings through
their existing death/reward paths, plus source-scaled lifesteal and simple buff stack
decrement/zero-delete and per-amount timers on the neutral unit clock. Monsters refuse.
Owned shield buffs now support typed absorption, amount changes, break/deletion,
expiry/death cleanup, source creation-ratio callbacks and the existing attack paths.
Single-amount combined attribute/shield buffs support represented attributes, including
source1007413-1007416 armor and magic resistance. Stacked combined buffs, conditional
shields, scaled clocks and unported callback paths refuse.
Attribute buffs also support constant-power caster-level bonuses, frozen at creation,
including source10846104 and4001808. Other bonus sources and dynamic powers refuse.
Supported buff services retain explicit source caster ownership and replace cross-caster
instances with source amount/timer rules; targets still require a registered kit hero.
Shield/notify-only amount callbacks publish in source order. Attribute-buff amount hooks,
same-buff callback mutation and conditional shield checks remain gated.
Supported buffs publish source caster/target post-add events after effects and notification;
same-ID refreshes publish the target event only. Source pre-add duration hooks can
adjust supported neutral-clock buffs.
Eight pinned periodic DOT buff rows support source immediate-first ticks, neutral
unit-bound waits, debuff vetoes and existing damage/death cleanup. The two speed-reduction rows use the human lane speed consumer and retain source
slow-count bookkeeping. These are internal buff services and
do not activate their hero modules or add live casts.
The represented kit animation clock runs source events and interruption cooldown reentry.
animation action callbacks can use match-owned neutral coroutine waits. Kit teardown
closes pending coroutine and animation callbacks. Neutral unit-bound waits are supported;
live scaled-clock rebasing remains gated. The actual recall module owns its source TIME
coroutine and callbacks. Internal neutral charge/pre/main/cancel/refund, guide/timeout,
parallel ownership/promotion and command-cache mechanisms are supported; real charge and
parallel ability activation, native displacement/geometry and projectile consumers remain gated.
Human kit speed modifiers update the lane mover with source soft limits and rounding.
Late lanes bind at the current effective speed. The historical fountain keeps its
bytes and trigger clock through a kit adapter; real damping buffs and AI speed remain gated.
Actual silence buffs own effect membership, interruption and native-independent immunity
templates1/21/56. Hostile control durations and control_reduce retiming follow source rules;
owned silence permits existing normal attacks. Other control handlers remain gated.
Spell-distance modifiers update known slot/switch ranges and notify their owner; learning
notifications use current source ranges. Attack-distance triggers remain gated.
Default QWER switching now supports source variant notification, shared cooldowns and
neutral-clock automatic return through the internal kit API. Attack/passive switching,
custom switch overrides and scaled unit clocks remain gated.
With kits enabled, existing Captain100101 organic hits now use source spell damage,
including critical wire flags and primary-hit lifesteal. Secondary range hits suppress
lifesteal; numeric soldier/tower helpers still refuse unsupported crit/vamp inputs.
Source-shaped spell and organic100101 damage also support the early veto, attacker/victim
pre-defense adjustments, post-resistance observer, final ratio, reduction before shields
and post-absorption reduction stages. Source health-calculation ratios and fatal proxy
vetoes suppress later observers, bookkeeping and death. Source critical/attack-effect,
post-health and healing/vampire callbacks are supported. DOT/debuff/text/exposure/nonlethal
options and extra_info reach the source callbacks and wire owner. Direct, repeated-target,
noncritical-extra and addition actions retain their source calculation order. Captain's
ordinary attacks apply the source AP magic addition only to buildings and siege units.
Death-only checks evaluate final unsuppressed reductions; callback-free ordinary paths
retain early refusal before shield spending. Numeric helpers retain missing-context guards.
These services do not enable additional live ability casts.
The roll service retains its
replacement-server seed and draw count in the kit snapshot and in gameplay evidence
under `combat.kit_random`; the original seed policy is
unknown. `combat.enable_kits(seed=<unsigned 64-bit integer>)` gives a repeatable local
stream for offline fixtures. No command-line seed option is provided.

See [shared-core evidence](../../analysis/phase7k1a-shared-core/REPORT.md) for exact current
coverage, independent reviews and separate original-client verification.

## Assignment 1: opt-in tower levels

Add `--tower-levels` to a movement-stage combat gateway run to enable source map-unit
level scaling. It is off by default and works with either wave schedule. The shared
match owns the timer, level50 cap and yielding attribute updates. The first batch
reinitializes four buildings, then five per frame; level assignment precedes the
yield. Empty boss level changes send267, and tower attributes share the combined261.
This is reconstructed source behavior; original dedicated-server parity is unknown.

Current full regression runner, with retained PostgreSQL running and a fresh label:

```powershell
.\.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py review-new-label
```

See [tower scaling evidence](../../analysis/phase7j3-tower-scaling/REPORT.md).

## EQ-1: bounded equipment candidate

Online 496/497 now support exactly 1001,1004,1011,1027,1029,1030,1031. Buy,
composition and sell use six match-local slots, authoritative gold, flat attack/armor/HP,
the existing match lock/journal and modifier flush. Other items fail closed. Dead heroes
may buy/sell as in recovered source; OVER/teardown refuses mutations. No SQL, bots,
passives, actives, hall inventory or reconnect support is added.

265 carries inventory/gold; 261 supplies stats. Equipment HP changes send an immediate
255 with explicit True before 265. The historical economy 255 contract remains unchanged.
Final results copy six slots for units that transacted; untouched units retain historical
empty [] results. Original-client staged proof covers 1001 -> 1004 -> sell, two real
193-damage hits, 1029 HP receivers and its results icon. See the
[EQ-1 report](../../analysis/phase-eq1-equipment-core/REPORT.md) and
[review entry point](../../analysis/phase-eq1-equipment-core/REVIEW_PACKAGE.md).

Historical EQ-1 runner, superseded by Assignment 1 above:

```powershell
.\.venv\Scripts\python.exe analysis/phase-eq1-equipment-core/run_tests.py review-new-label
```

Use a fresh label. Older commands below are historical; the new runner preserves all
fourteen already approved successor slots and adds no historical replacements.

## Phase 7I-2: protection, wells and base victory (reviewed and corrected candidate)

Ordinary single/paired world startup enables the source placement graph. Same-lane
tower predecessors gate tier 2/3; any one tier-3 death unlocks its base. The 12
BUILDING_FLAG pedestals with a predecessor are protected and unlock with it, too.
Protected buildings reject selection and damage. Notifications 669/670 use original unit
refs and matching buff keys. Each 669 is followed by the protection buff's 661, and
each 670 by its 662. Map spell 10016 adds permanent .2 faction-1 building reduction.

Bases share building HP/lifecycle, tower attacks and 500_3 regeneration. A real lethal
base hit settles once, sends 248 then KILL_BASE/230 with the losing faction, freezes
simulation and uses existing results/hall release and requeue. Wells attack enemies
through the existing bullet/death path, remain immune, and heal allied heroes only
inside the source circles with delayed 10% HP/mana pulses. Source parameters are pinned
in structure_data.json. No waves, bot AI or persistent result settlement is added.

Original-client proof uses disclosed positions and pre-hit HP fixtures. It confirms
protection, attacks, well receivers, WIN/results/hall and a fresh allocation. Full-health
balance, result-statistics parity and native trigger/flight/sight boundaries remain limits.
See [report](../../analysis/phase7i2-structure-victory/REPORT.md) and
[limits](../../analysis/phase7i2-structure-victory/unresolved.md).

Historical 7I-2 runner, superseded by EQ-1 above:

```powershell
.\.venv\Scripts\python.exe analysis/phase7i2-structure-victory/run_tests.py review-new-label
```

Use a fresh label. Five accepted 7H-2 and nine separately owner-authorized 7I-2 slots
use versioned assertions; all originals remain immutable. Older phase commands below
are historical records and must not be run for current acceptance.

## Phase 7I-1: tower combat (reviewed, owner-accepted; extended by 7I-2)

Every ordinary tower (`sub_type` 631/632/633) starts its pinned `tower_atk` spell inside
the match runtime. The target-form spell is registered in `building_spell_dict`, which
populates the 7E-1 hook. The warn and attack radii come from `shape[0]`/`shape[1]`, and
the guard-town hook is subscribed.

Each frame follows the source `CoreGameUpdateFrame` order: bullet arrival, timers
(warm-up, stack expiry), enemy-set refresh, then `UpdateFrame_Buildings`. Targeting:

- Towers keep a still-selectable current hero, then hate heroes, then the nearest
  selectable hero. Hate is set when an enemy hero inside the tower damages an allied hero
  in range.
- An emptied enemy set re-arms the 350 ms warm-up.
- The cooldown is `1 / min(atk_speed, 6) * 1000`.

Each shot sends the source `EBulletData`-keyed `NotifyCreateBullet`. The type is smart
guided, 3, ARM64-confirmed. The bullet arrives at the source missile speed of 100. Its
damage is:

- the HERO proto (tower AD) × the stack ratio, which caps at 3 stacks and expires 3 s
  after the last;
- hero armour, against the tower's effective `pene_phy_percent` of 0.5;
- plus the merged REAL addition of 2 % of the target's max HP.

A tower kill sends 461 with the tower as killer and no bounty, unless a hero damaged the
victim recently. In that case that hero takes the kill through the 7H branch.

A client attack on an enemy tier-1 tower (no `pre_die_list`) chases into melee reach and
hits through the accepted 252/253 path. The tower takes:

- its `damage_reduce` (the added no-soldier `pctr` 0.7, plus the opening 180 s
  protection buff);
- its armour 200;
- the guard-town share.

Zero HP settles tower gold once and sends `462` to both factions, then runs the accepted
7E-1 destruction (`248` cure, `362`, `248` tower, deferred `249`). The tower's `248` carries
the same gold breakdown and current EXP infos. For tier 1, 250 gold is split among faction
heroes within centre distance 80 and 150 among all faction heroes, including dead heroes.
Each pool truncates separately per recipient. Current tower templates grant zero EXP.
Protected tier-2/3 towers are refused until their 7I-2 dependencies clear. Tower state, HP, bullets and destruction live
in the single `MatchRuntime` frame. Tower spell GUIDs are derived from the tower identity.

**Limits.**
- Full-health tower destruction and the new reward/banner path have source/integration
  evidence only. The later 7I-2 authorization adds a staged HP-fixture live destruction
  and banner proof; it does not establish natural full-health balance.
- The sight, trigger and native building-assist circle-edge models are INFERRED.

See [unresolved](../../analysis/phase7i1-tower-combat/unresolved.md) and the
[review](../../analysis/phase7i1-tower-combat/FINAL_REVIEW.md).

The historical 7I-1 runner pins earlier production bytes. Use the 7I-2 runner above.

## Phase 7H-2: organic hero combat (independently reviewed; repairs applied)

The move stage accepts original owned 489/atk1 requests for human Captain America
1001/current 100101 in either registered faction, against genuine opposing heroes.
The existing lane handles short collision-aware chase; casts retain source animation
timing, cooldown, repeats and 297. As in the source rocker handling, an original joystick
press or release more than 200 ms after a chase starts breaks the chase; inside that
cooldown the rocker input is ignored. Physical primary and secondary hits use each victim's
armor and shared health/death state. Secondary selection uses the source fan and rear
rectangle with ARM64 model-radius bounds. Heroes never use the soldier execution rule.

Hero settlement supports repeat kills, bounty/combo/streak state, the existing 500_2
combat-status phase, damaging assists and separate proximity gold/EXP shares. Human
death cancels intent and movement; reborn resets the same lane/mapper at the source well.
Other caster kits, shields/buffs/interceptors, general navigation, towers and bots remain
unsupported. The ordinary gateway does not create the analysis positioning fixture.

The final one-client proof uses two existing full-health enemies with disclosed initial
position overrides. It confirms authentic attacks, chase, secondary damage, two kills,
reward/respawn receivers and returned models at the enemy well through the original
minimap. Damaging assists and third+ kills remain source/integration evidence. See the
[report](../../analysis/phase7h2-organic-hero-combat/REPORT.md) for limits and reproduction.

Historical 7H-2 regression command, superseded by the current runner above:

```powershell
.\.venv\Scripts\python.exe analysis/phase7h2-organic-hero-combat/run_tests_approved.py review-new-label --pins 5
```

Use a fresh label. Exactly five owner-approved historical contracts use versioned
replacement assertions; every historical file remains unchanged. Older phase runners
and the pre-approval diagnostic runner are historical records, not current acceptance.
This 7H-2 runner is now historical too: it pins 7H-2 production bytes, so it correctly
refuses after later production changes. Use the 7I-2 runner above.

## Phase 7G-2B: passive economy, level-up, regeneration and spell points

The match runtime now owns the source 1000 ms salary and 500_3 regeneration phases.
Salary pays every hero (computer, dead or disconnected alike) from match time 39 000 ms:
gold starts at 300, gains 3/s and 4/s after 481 000 ms; EXP gains 3/4/5/6/7 per second
from 39/61/241/361/601 s. EXP drives the shared `AddUnitExp`, so a salary payout sends one
366 per phase and no 258, and a soldier kill keeps its 258 unless it levels the hero up.
Level 2 lands at 89 000 ms and level 3 at 161 000 ms in an undisturbed match.

Each hero carries an authoritative attribute model built from `HeroUnitProto` `attr` and
`lv`. Level-up applies the single accepted growth shape and updates attack damage, attack
speed, attack cooldown, max HP, max mana and the regeneration rates; `BasicAttack` derives
its cooldown and animation rate per cast from the current attack speed. Notifications:
262 per level-up, 255/256 when max HP or mana grows, one combined 261 per frame, and 92
only to the owning human. Regeneration uses `delta/5000` and never notifies.

Data is project-owned and re-derivable: `server/combat_gateway/economy_data.json` is
written by `analysis/phase7g2b-economy-leveling/extract_economy_data.py` from the recovered
tables with the constrained AST literal reader, and the phase runner pins both.

The owner-approved continuation retains legacy combat-before-salary ordering as
an explicit reconstruction policy. A stalled phase pays its accumulated delta;
subsequent sub-period time remains pending for the next firing. This is not a
claim of original dedicated-server timing or source phase-order equivalence.

Historical 7G-2B closure command (superseded by the current runner above):

```powershell
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/run_tests_closure.py review-new-label
```

Use a fresh label for every run. Historical runners and seals stay unchanged;
`run_tests_rescoped.py` is superseded and fails its pin after the publication redaction.
The full run needs local-only inputs (DB, private map assets, recovered client data,
the private entry snapshot); see
[closure/DEPENDENCIES.md](../../analysis/phase7g2b-economy-leveling/closure/DEPENDENCIES.md).
7G-2B is bounded-complete after independent review; see the
[final review](../../analysis/phase7g2b-economy-leveling/FINAL_REVIEW.md).

## Phase 7G-1: bounded match end

The move stage accepts owned original surrender 511/512 notifications. Match 6
enables surrender at 428000 ms, uses a 120000 ms cooldown and source vote thresholds.
Success sends 236, then 237 after resolution plus 1000 ms, then 230 after 5000 ms.
OVER stops simulation; shutdown follows after 3000 ms. A small match-end timer
survives socket close. The paired match shares one vote/end state and posts teardown
to each connection's owner thread. A peer whose hall loop has exited gets no
callbacks; teardown waits only on live owner threads and releases once.

The hall keeps transient loaded/billing/results/return state. Its result handler
echoes callback IDs; allocation release waits for shutdown and LeaveCombatGame.
No SQL settlement, history, rank/MMR or progression was added. Normal client results
consume 230's payload; the separate hall results query is a recovery/detail flow.

One original client confirms authentic surrender, results rendering, normal hall
return and fresh second combat without gateway restart. Paired voting and recovery
queries remain source/test tier. The phase-local live driver extends the inherited
three-minute capture boundary to its bounded 1800-second proof duration. That
180 s `entry`/`sync`/`move` boundary is a production gateway limit (table below), so
the stock gateway closes combat before surrender unlocks at 428 s; it is unchanged.
See the [7G-1 report](../../analysis/phase7g1-match-end/REPORT.md), including the
legacy cosmetic percentile/badge limitation. Independently reviewed (SOUND WITH
REQUIRED FIXES, all applied).

## Phase 7F-2: one organic melee basic attack

This paragraph records the accepted 7F-2 boundary; active hero support is described above.

The move stage accepts the original owned 489/BTN_SPELL two-item atk1 request for
human Captain America 1001, level 1, current 100101, against one opted-in stationary
enemy 4039. It drives source cast/animation timing, physical damage, cooldown/repeat,
real 297 stop and movement recovery through the shared HP/death/reward state. Active
unsupported modifiers, other heroes/spells/targets, non-root layers and chase reject.
No 516 occurred in the supported flow, so it remains unimplemented. Null-unit resend
is inert. The ordinary CLI still creates no target.

The explicitly opted-in analysis driver only places and observes the fixture:

```powershell
.\.venv\Scripts\python.exe analysis/phase7f2-organic-basic-attack/run_live.py --prove-organic-attack --out analysis/phase7f2-organic-basic-attack/private/new-attempt
```

Use fresh reversible backups, the phase observer and the retained-account proof
watcher, then original attack/joystick controls. The watcher takes the attempt's
directory name, not its full path. Restore all device/config/package bytes after
the run. Read immutable attack-state files when monitoring; polling gameplay.json
can block Windows atomic replacement by the private evidence writer. The final
proof's capture limitation is recorded in the [report](../../analysis/phase7f2-organic-basic-attack/REPORT.md).

Attack state is transient and match-owned, including the bounded paired path.
NB-1 retains blocked death candidates with bounded diagnostics until current
supported reward state becomes valid. There is no SQL or collision-mask mutation.
General skills, chase, waves/AI and broader combat remain deferred. Independently
reviewed; see the [final review](../../analysis/phase7f2-organic-basic-attack/FINAL_REVIEW.md).

## Phase 7F-1: controlled direct damage

The move-stage match now owns a bounded combat state and one GUID allocator shared
with tower cures. `CombatDamage` supports one opted-in, stationary 4039 fixture and
source-backed type-7 direct actions from an existing human hero. It owns mutable HP,
frame damage batches, ordinary soldier death/release, deferred deletion, and the
one-recipient gold/EXP state used by later sync packets. Unsupported active guards,
interceptors, reward branches and cross-layer use fail explicitly. State is transient
and shared by the bounded paired match; no SQL state is added.

This controlled type-7 API remains separate from the organic path above. General
skills, lane waves, AI, towers and hero death remain deferred. The opted-in
analysis driver queues controlled damage into the production scheduler:

```powershell
.\.venv\Scripts\python.exe analysis/phase7f1-direct-damage/run_live.py --prove-direct-damage --out analysis/phase7f1-direct-damage/private/new-attempt
```

Use fresh reversible device backups and the phase observer, run the established
account proof watcher, and restore device/config/package bytes afterwards. The driver
waits for ordinary joystick movement into isolated space and a stopped hero before
creating the fixture. Its source spell metadata identifies provenance; it does not
execute the hero's configured attack. See the [7F-1 report](../../analysis/phase7f1-direct-damage/REPORT.md),
[review package](../../analysis/phase7f1-direct-damage/REVIEW_PACKAGE.md) and
[packet contract](../../analysis/phase7f1-direct-damage/notification_order.md).

## Phase 7E-1 lifecycle: complete, independently reviewed

Read the [report](../../analysis/phase7e1-combat-entity-lifecycle/REPORT.md),
[review package](../../analysis/phase7e1-combat-entity-lifecycle/REVIEW_PACKAGE.md) and
[ordering contract](../../analysis/phase7e1-combat-entity-lifecycle/notification_order.md).
Current state and test totals live in [HANDOFF.md](../../HANDOFF.md).

The ordinary **move** stage now drives the source-backed building lifecycle:

- 350 metadata for all 36 delayed placements, followed by **per-faction 351**. An early
  hostile hero informs only its faction; timer completion informs the remaining factions
  plus the owner. Autocard skips the source construction/delay path.
- Ordinary 245 creates cure 4999 only for the six subtype-631 towers, 20 units behind
  each tower. Radius is zero. Zero orientation is rejected without a source-backed
  visual hero fallback; all six current towers have nonzero orientation.
- A tower-spell ownership entry is required for cure clearing. The nested sequence is
  248(cure), 362, 248(tower), then the 249 list removals next scheduler tick. Death
  without a spell leaves the cure; in source a tower's started attack spell normally
  holds the entry (INFERRED), so a future damage caller must populate this hook.
  No ClearAllTowerCure runtime call is added.
- Building release zeroes sight in the transient mapper registry. Python SetDisableQuery
  is a native building no-op; targetability is unit state. There is no mapper
  query-disabled building field. Static registrations and footprints remain until
  teardown. Cure removal deletes its radius-zero registration without changing grids.

The lifecycle is match-owned, including one shared instance for the bounded paired
match, with independent faction-filtered cursors. It adds no SQL state. The existing
**sync** diagnostic remains clock-only. Native trigger boundary/tie ordering and full
fog/AOI are not claimed; see [unresolved](../../analysis/phase7e1-combat-entity-lifecycle/unresolved.md).

7E-1 added no damage, attacks, healing, tower targeting or skill engine.
`BuildingEntities.kill_tower` is the common lifecycle entry point for a future damage
caller. Only the explicitly opted-in analysis gateway invokes it in this phase:

```powershell
.\.venv\Scripts\python.exe analysis/phase7e1-combat-entity-lifecycle/run_live.py --prove-lifecycle --out analysis/phase7e1-combat-entity-lifecycle/private/new-attempt
```

This is a **mechanism proof**, using the retained client and normal reversible backup,
observer staging and restoration. It is not a general gameplay/death command. The
[review package](../../analysis/phase7e1-combat-entity-lifecycle/REVIEW_PACKAGE.md) describes
its exact tower/spell/time bounds and evidence limits. Raw attempts must stay private.

Historical 7F-2 suite command, superseded by the current runner above:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7f2-organic-basic-attack/run_tests.py review
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
```

Stop the cluster only if it was stopped before your work. Never reset it. A label writes
an independent rerun record; no label writes this phase's accepted tests.json. Do not
run an older phase runner. Native probes and live runs are separate evidence tiers.

Static persistence and radius-zero collision neutrality retain the accepted
[7D-2 evidence](../../analysis/phase7d2-removal-lifecycle/REPORT.md). Collision/movement
implementations and D1/D2/D3 are unchanged. Before any authentic collision-changing
summon door 68: align those deviations, add native OBB differentials and bind a fresh
per-match dynamic registry. No later milestone is started here.

## Historical Phase 7D-1: dynamic building collision

Bounded Phase7D-1 is closed. Read the [closure](../../analysis/phase7d1-dynamic-collision/CLOSURE.md),
[report](../../analysis/phase7d1-dynamic-collision/REPORT.md),
[review package](../../analysis/phase7d1-dynamic-collision/REVIEW_PACKAGE.md) and
[next lifecycle boundary](../../analysis/phase7d1-dynamic-collision/phase7d2_readiness.md).

`DynamicMapperAssets` verifies exact native base masks and42 known placement
footprints through dynamic_mapper_data.json, reproducing accepted startup bytes.
`DynamicObstacles` provides in-memory counted add/remove/replace, preserving
terrain/overlap/faction/layer rules. One shared grid lock makes replacement atomic
to movement; changed revisions clear steering traces before the next substep.
Supported catalog is radius2, factions1/2, layers0/3. Arbitrary shapes/radii need
new native evidence. The ordinary CLI below still uses static MapperAssets.
The registry is process-scoped: `run_dynamic.py` builds one per process, and each
accepted run served one match, so cross-match leakage is not exercised. Bind a fresh
registry per match before any non-analysis or reusable server wiring.

The analysis-only run_dynamic.py entrypoint supplies the same dynamic assets to
one/two retained clients. Its explicit dev RemoveBuilding/AddBuilding/native trace
reset proves full crossing after removal and restored blocking without damage. The
obstacle is building 27 / unit 4054, `BUILDING_BASE` sub_type 61 (the faction-1
base), so this is a mechanism proof; ordinary gameplay is not proven to remove it, and
recovered source indicates tower/base release does not call RemoveBuilding.
Normal death/query-disable is not assumed to remove obstacles. The dev control
files/native overlay are proof plumbing, not a new gameplay protocol.

F1 owner-current human layer fanout is fixed without duplicate AI notifications.
A peer that disconnects before the 1 s/7 s intro deadline may leave the survivor
without that unit's later layer transition (N1, expected-failure test
`tests/test_phase7d1_review.py`); fix before reconnect/early-disconnect claims.
438 native cases/26,640 positions plus168 recorded mutation cases (120 distinct
setups; mid-run cases call InitUnitTrace explicitly)/10,800 positions match
exactly. One/two-client dynamic proofs pass with maximum stopped own/peer rendered
or native residual0.096931 world units, isolated ownership and peer closure.
332 run, 331 pass plus 1 intentional expected failure: 212 combat, 101 dev, 19 real
PostgreSQL. All29 accepted test sources
for314 cases and22 historical files for252 cases remain unchanged.

Use fresh backups and the current complete suite before new behavior:

```powershell
.\.venv\Scripts\python.exe analysis/phase7d1-dynamic-collision/run_tests.py
```

Start7D-2 by settling whether any catalogued footprint is ever removed natively, then
(only if needed) one removable runtime subtype (68/35/73), not a broad damage engine.
Do not assume tower death calls RemoveBuilding.
F2 send locking, F4 duplicate selection and UDP/KCP lost-stop remain their prior gates.

## Historical Phase7C-9 and static entrypoints

Bounded Phase7C-9 is complete. Read the [report](../../analysis/phase7c9-collision-replication/REPORT.md),
[review package](../../analysis/phase7c9-collision-replication/REVIEW_PACKAGE.md) and
[remaining gates](../../analysis/phase7c9-collision-replication/unresolved.md).

The exact installed ARM64 client mapper was traced using matching read-only Ghidra
analysis. The port matches47 cases/2670 native positions exactly with42 source
static buildings. Original map bytes and native query masks remain private and are
hash-pinned by mapper_data.json. No terrain rectangles are guessed. Static radius2
movement is implemented; dynamic buildings, flight and arbitrary radii need new work.

| Stage | Current behavior | Bounded gameplay observation |
|---|---|---|
|entry|One228 after the existing source startup chain|180s|
|sync|Entry,388,loaded bookkeeping,15Hz clock,235 and801/802|180s|
|move|Owned489, native-derived collision, intro layers, fountain speed, full12 idle policy|180s|
|paired runner|Exactly two independent real guests, same map, owned11/12 and bidirectional fanout|180s primary; deliberate peer closure at135.5s in accepted proof|

Movement uses owned489 direction/release intent; the bounded attack forms are above.
The server owns position. Opcode12 sends
first full, all moving frames including held walls, one stop, then silence while
stopped. Catch-up executes at most five recent frames, drops older movement time,
advances the logical clock and emits at most one overdue235. The15Hz combined
world/human schedule is a declared development choice; original host cadence is unknown.
Elapsed frames drain before new input. Lost-release timeout remains2s.

Intro100044/100045 changes layers0->3 at1s ->0 at7s. Actual PvE fountain buff100025
controls the narrow movement speed implementation. Exact native trigger-edge/body
geometry and host timer phase remain inferred. No full buff/combat engine was added.

paired_match.py coordinates two real requests/confirmations and both actual487
loading completions, one canonical two-human/eight-AI roster, shared epochs and
capped256-record recipient queues. Each connection simulates only its owned unit.
Main246,235 clocks and802 pongs stay local. Queue/send failures close the affected
combat connection. General multi-match/party/reconnect and conflicting concurrent
hero picks are outside this bounded coordinator's proof.

Snapshots still use ordered compressed TCP. Original NotifyManager sets use_udp
for12, and original KCP/redundancy needs a separate packet-loss/reorder gate before
production or timing parity. Startup245 remains all visible; automatic804 reports
are captured without authoritative enemy fog/AOI. Both proven humans are allies.

SendGameLoaded remains external_callback_implemented=False. Its call order is
recorded; external host effects are unknown. Re-gate results/game-over/reconnect or
hall lifecycle. No skills, damage, AI movement, minions, tower combat, salary or respawn.

Complete events use the existing ordered private JSONL worker,4096-record queue,
256-event tail/10s and1Hz gameplay summaries. The tail is not the full transcript.
A read-only1Hz observer records both human models and positions. All live489 inputs
came from original joystick controls.

314 tests pass:194 combat,101 dev,19 real PostgreSQL. Historical252 cases/22 files
are unchanged; all288 prior cases pass with explicit7C-8 idle/catch-up expectations
updated. The accepted pair had171/107 inputs, low pong ages, zero receiver tracebacks,
and44.6s healthy primary continuation after the second original client closed.

Use fresh reversible device backups and observers for new runs. Preserve the
accepted7C-8 backup. Start the retained project PostgreSQL, then run:

```powershell
.\.venv\Scripts\python.exe analysis/phase7c9-collision-replication/run_tests.py
```

The verified maps/masks must exist in the ignored private assets directory. A single
client command after staging is:

```powershell
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage move --mapper-assets analysis/phase7c9-collision-replication/private/maps --out analysis/phase7c9-collision-replication/private/NEW-RUN
```

For exactly two independently provisioned/staged clients, the paired runner uses
hall/combat22104/22105 and22114/22115. Never copy the primary guest credential:

```powershell
.\.venv\Scripts\python.exe -m server.combat_gateway.paired_server --bind 192.168.1.42 --devices 127.0.0.1:16384 127.0.0.1:16416 --mapper-assets analysis/phase7c9-collision-replication/private/maps --out analysis/phase7c9-collision-replication/private/NEW-PAIR
```

The phase helper handles the retained local promotion proof epochs. Both original
UI flows still need guest continuation, privacy confirmation, PvE Easy, Accept,
distinct hero picks and Lock. Observe current screens before acting; an overlay
covered Accept in a rejected attempt. New attempts require the full suite first.

## Historical Phase7C-7 pre-228 startup

Phase 7C-7 adds `--stage pregame`. It runs the same chain as `mapinit`, then
`pregame.py` continues in the same poll with the post-409 MapInit components and
StartServerGame subsystems. That emits 591/556 for the three boss events and 245 for
helpers 4086/4099 and God 2085. It then stops with 228 withheld
(`pregame_boundary.json`).

After the boundary, the client's 546, four 515 and gate-4 SetRedundancyCnt are
validated and applied in memory with no reply. An invalid request disconnects. The
observation window is 30 s. The stage never sends 228 or a recurring 235.

See the [7C-7 report](../../analysis/phase7c7-pre228-startup/REPORT.md). A command for
a fresh evidence cycle:

```powershell
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage pregame --out analysis/phase7c7-pre228-startup/private/NEW-RUN
```

The gateway also fixes a FINAL_PREPARE race: the selection-expiry stop no longer fires
while a loading-capable stage is in FINAL_PREPARE.

## Historical Phase 7C-6 startup and map visual initialization

Phase7C-6 is complete. See the [report](../../analysis/phase7c6-startup-map-init/REPORT.md)
and [next boundary](../../analysis/phase7c6-startup-map-init/phase7c7_readiness.md).

| Stage | Added behavior after genuine487 | Stop |
|---|---|---|
| tick | Later readiness poll -> server PLAYING4/ticks0 -> one235 [0,[],true,1,235] | Before actors |
| actors | Same initial235, then ten ordered individual222 actors | Before hero units |
| mapinit | Same actors, ten245 heroes/human246,42 building245/350,100 grass325, exact [409] | After visual map init, before remaining core startup/228 |

All stages have an8s observation tail and12s hall cleanup tail. They do not
advance server clocks or run a recurring update loop. startup.py owns the edge,
actors.py owns actor identity/encoding, static_world.py owns constructor packets,
map_init.py enforces the final ordering/duplicate guard, and session.py clears
temporary state on disconnect. No database schema/profile change exists.

Exact222: [INT actor_guid,BIN member_guid,INT faction,BIN name,BOOL computer,
BOOL pc_engine,INT hero_config,222]. Actor IDs1..10 and hero unit IDs11..20 are
isolated deterministic replacement allocations. Hero245 has21 source-backed
arguments; human246 is [EXT43('11'),246]. Positions come from installed born data.
Static construction includes42 placements and100 system grasses. Two original
4077 doors are not registered in the client's unit dictionary, leaving50 units.

One409 is gate8 [409], plain frame0800000008000a0491cd0199. Runtime confirms four
map visual components, ten hero models, main unit11 and100 grasses. Client stays
WAITING5/game LOADING3/VS100%; gameplay has not started. First observed post-send
client traffic is546 then four515, caused by246 setup, not a409 acknowledgment.
They remain unanswered. Remaining core map/spring/faction-spell/rules/sound startup
and228 are outside this implementation. Passive/buff/AI behavior is deferred.

236/236 tests pass;218 historical cases/18 files are unchanged. Before a new live
response behavior run the full suite, including local PostgreSQL integration:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7c6-startup-map-init/run_tests.py
```

For a new milestone create a fresh private device backup/wrapper following the
historical reversible workflow below. Never overwrite/reuse this completed
phase's backup for staging. After fresh staging, a bounded gateway command is:

```powershell
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage mapinit --out analysis/phase7c6-startup-map-init/private/NEW-RUN
```

The phase's start_attempt.py can start this gateway and proof watcher with private
console output. Navigate original login/HallUI/PvE Easy controls after observing
their screens. selection_input.py NEW-RUN match operates original Match/Accept/
Captain America/Lock controls after real events; it changes no client game state.
Automatic menu timing is not a verified reusable workflow.

Current cleanup restores113 document/package/config hashes, retains guest/DB and
stops client/gateways/watchers/PostgreSQL with development ports free. Raw captures
remain ignored. See phase artifacts for contracts, source/bytecode, three accepted
checkpoints, all five run outcomes and the secret audit.

## Historical Phase7C-5 loading boundary

Phase7C-5 loading/completion is live-proven. Full map-init completion is blocked
by required pre409 startup outside the allowed scope. See the
[report](../../analysis/phase7c5-map-init-boundary/REPORT.md) and
[next task](../../analysis/phase7c5-map-init-boundary/phase7c6_readiness.md).

| Stage | New behavior after225 | Stop |
|---|---|---|
| progress | Validate486; store min(99,pct); broadcast exact227 with original pct | Genuine487 captured unapplied,8s combat/12s hall tail |
| complete | Same227; apply genuine487 as human100/temporary created flag | Readiness captured before PLAYING/ticks/235/actors/409/228 |

486 gate7 is `[BIN human_guid,INT or FLOAT percent,486]`.227 gate8 is
`[BIN human_guid,original numeric percent,227]`. Every repeat/regression follows
the original handler; server progress stays at most99 until487. The adapter
validates current owner/session/allocation/map/roster/MAN1/role, finite0..100 and
exact wrapper shape. BOOL, stale identities and malformed duplicate fields fail.

487 gate7 is `[BIN human_guid,487]`, automatic after final486/100. It has no
separate reply/final227. It sets temporary progress100 and records the original
SetPlayerCreated(guid,True) call without creating an actor/avatar. AI start100,
emit no486/487 and require no227; nonfake AI labels initialize100 locally.
Original all-loaded checks online humans/watchers, excluding AI. This allocation
has one online human and no watchers. Disconnect clears all temporary flags.

The real client accepts33/33 broadcasts across two loading runs and remains
WAITING5/game LOADING3 with100% VS UI. No tracebacks. Exact409 is gate8 `[409]`,
zero parameters, plain frame0800000008000a0491cd0199. Original startup first sends
235, then creates actors222/heroes/buildings/grass before409. There is no live409
sender because skipping those prerequisites would violate the source order.
No235/222/409/228, entity startup or continuous synchronization is implemented.

218/218 tests;202 historical cases/17 files unchanged. Run the full suite before
enabling a new response. For a new experiment create a fresh backup/wrapper;
the completed phase backup must not be reused for staging. After fresh staging:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7c5-map-init-boundary/run_tests.py
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage complete --out analysis/phase7c5-map-init-boundary/private/NEW-RUN
```

loading.py owns progress/completion; gateway.py only dispatches and captures the
startup stop. No map_init.py is needed while its sender remains disabled.
Historical stages and their captured boundaries remain available below.

## Historical Phase 7C-4 loading-entry workflow

Phase 7C-4 is complete at the first genuine loading request. See the
[report](../../analysis/phase7c4-loading-boundary/REPORT.md) and
[next boundary](../../analysis/phase7c4-loading-boundary/phase7c5_readiness.md).

| Stage | New behavior | Stop |
|---|---|---|
| lock | Accept original1453; send1406 authoritative human CONFIRM2 | 10s lock observation, no AI/loading |
| loading | Same lock, timed deterministic AI1405/1406, all-confirmed completion, full20s final preparation,225 then END1402 | Capture first486/487 unanswered;3s combat tail,12s hall tail |

1453 must match the current owner/player/allocation/map/member, activeSELECT_HERO3,
SELECT1, accepted nonzero equal hero and BOOLtrue before the45s deadline. aitrain
disables cancellation. Invalid requests disconnect; duplicate confirmation never
mutates/sends twice. 1406 is gate8 `[EXT47(member_guid),{BIN select_hero:1001,
BIN select_status:2,BIN hero_info:{}},1406]`, one member broadcast, no period change.

AI picks use benefitaihero intersected with the public pool, bans/duplicate rules
and remaining primary lanes. Fixed preferences1..5 and lowest eligible hero replace
source randomness. Timers pick2..4s afterSELECT_HERO, confirm2s later. Optional forge
parity and general re-picking are deferred. All9 AI use individual1405/status1 then
1406/status2. Same-faction duplicates forbidden; opposing duplicates allowed.
Temporary allies1002/1004/1018/1013 and enemies1001/1002/1004/1018/1013 are live-proven.
No AI accounts, SQL ownership, selection, progression or loading persistence.

All active confirmed enters period4: `[4,{BIN left_duration:20000,
BIN exchange_hero_list:[],BIN vote_left_duration:10000},1402]`. Its full20s expires
intoEND5. BaseEnd starts loading before the period notification, so send gate8
`[BIN pvp_5v5_match_pre_com,BOOLfalse,INT1,225]`, then `[5,{BIN left_duration:0},1402]`.
225 has no roster/hero/skin/tick; it reuses existing member state. Loading.start
sets temporary status3/AI progress100/human0. Disconnect clears selection/loading.
Missing genuine human lock still closes at expiry; no synthesized human lock.

Client stepLOADING4/status3 and ten-card VS UI are confirmed. First loading request
is automatic gate7 NotifyPlayerLoadingPercent486 `[BIN human_guid,INT0,486]`.
It remains unanswered; no227/409/228/entities/sync is served. A30s maximum loading
capture window applies if no request arrives. Original client scene/resource loads
are intrinsic to225; later99%/WAITING5 after disconnect is not ready/gameplay proof.
202/202 tests, all190 historical tests/16 files unchanged.

No further7C-4 live run is needed. For a new milestone use a fresh wrapper/private
backup, following the established device_session.py backup -> prepare.py combat-observe
-> device_session.py stage workflow below. Never reuse this completed phase backup.
Run the full suite before enabling a new response. Startup example after fresh
staging, with NEW-RUN a new directory:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7c4-loading-boundary/run_tests.py
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage loading --out analysis/phase7c4-loading-boundary/private/NEW-RUN
```

Modules: hero_select.py owns locks/AI/periods, loading.py owns225 and capture-only
486/487 validation, gateway.py schedules transport/events, session.py clears memory.
hero_lines.json derives from audited installed HeroUnitProto; verify with
analysis/phase7c4-loading-boundary/extract_hero_lines.py. The new success stop reasons
are recognized by the hall runner. Historical stage behavior remains below.

## Historical Phase 7C-3 workflow

Phase7C-3 is complete through an accepted Captain America1001 pick and the first
original Lock Hero request captured unanswered. See the
[report](../../analysis/phase7c3-hero-confirm/REPORT.md).

New explicit stages preserve all historical behavior:

| Stage | New responses after1400 | Stop |
|---|---|---|
|period|1402 WAITING1/0ms, then1402 SELECT_HERO3/45000ms|capture1452 unanswered|
|accept|same periods, then1405 after valid1452|capture1453 unanswered|

1402 gate8 NotifyMessage is `[period,period_info,1402]`. WAITING has onlyBIN
left_duration0; SELECT_HERO hasBIN left_duration45000 andBIN active_player_list
containing all10 BIN GUIDs. Duration is relative milliseconds. Server member
status becomesSELECT1; the normal client receiver updates period/list/countdown,
leaving replica status0 until1405. There is no per-member state inside1402.

1452 gate7 `[human_guid,hero_id,false,1452]` validates the exact owner session,
current hall allocation/player/map, active human roster member/role_guid,
gameSELECTHERO2/period3/status1, unexpired deadline, public and temporary human
pools, actual bans and faction duplicate policy. Duplicate same pick is a no-op;
auto_confirm=True is rejected at this boundary. Selection mutates only temporary
member hero/status/empty hero_info. No SQL/profile/ownership or AI account changes.

1405 gate8 NotifySelectHero is `[EXT47(human_guid),{BIN select_hero:1001,
BIN select_status:1,BIN hero_info:{}},1405]`. Extension47 resolves the existing
CombatMember. No skin/faction/slot/timer fields are required. Original UI model,
tile,team portrait and runtime member1001/status1 agree. AI choices remain deferred.

The original Lock Hero button emits1453 `[human_guid,1001,true,1453]`, BIN/INT/BOOL.
accept verifies/captures it without1406 or authoritativeCONFIRM2. The UI changes
optimistically. Dispatch freezes; combat closes after10s, then12s hall tail.
The source45s deadline closes the experiment if no boundary is reached; it never
auto-confirms, advances toFINAL_PREPARE/END or sends225. Disconnect clears state.
Full suite190/190, all169 historical tests/15 sources unchanged.

For a fresh evidence cycle, make a new phase wrapper/private backup so existing
backups are never overwritten. The completed7C-3 cycle is already cleaned up.
Commands, with NEW-RUN replaced by a fresh directory name:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7c3-hero-confirm/run_tests.py
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage accept --out analysis/phase7c3-hero-confirm/private/NEW-RUN
```

Use the established reversible staging, original visible match controls and proof
watcher described below with the new wrapper. Run the full suite before every new
live response behavior. Phase7C-4 begins at1406 and required temporary AI picks/
locks, then auditsFINAL_PREPARE20s ->END ->225. No loading/map/spawn/sync is served.
See [readiness](../../analysis/phase7c3-hero-confirm/phase7c4_readiness.md).

## Historical Phase7C-2 capture workflow

Phase7C-2 is complete at the first original hero-tile request, captured without
acknowledgment. `--stage select` applies installed map-rule AI fill to the existing
single-human PvE Easy allocation: one MAN1, four allied AI2, five enemy AI2. Global
positions1..10 follow UnpackMatch(slot+1). AI GUIDs are ai_fill_ plus24 opaque hex
characters; no aid/role/account/SQL data exists for AI. Human references and required
group_info stay attached to the existing team. No participants are client-generated.

After223, select sends one gate8 NotifyMessage `[hero_select_info,1400]`, BIN
keys/strings, select_id=aitrain, NORMAL1, periodNONE0. Online SET policy derives
91 public heroes and87 temporary human permissions with value0, excluding pay-only
heroes. No ownership grant. AI hero choices and cosmetic/loadout state remain empty;
the recovered later policy is server-owned benefitaihero lane selection/timers.

Real client: INITCOMBAT2 -> SELECTHERO3, original catalogue. First actual action is
Captain America tile -> gate7 NotifyPlayerSelectHero1452 `[human_guid,1001,false]`.
Gateway validates/captures it and freezes application dispatch. No ack or hero
mutation, no lock/selection completion, loading or synchronization is implemented.
1400's initial periodNONE0 is original ordering;1402 WAITING/SELECT_HERO activation
and1405 first-pick acknowledgment are the exact next boundary. Source policy and
its production-queue limits are in the [7C-2 report](../../analysis/phase7c2-hero-select/REPORT.md).

Modules: roster.py owns fill/validation, hero_select.py owns temporary state,
encoding and first request capture; session.py clears both records on disconnect.
hero_catalogue.json is extracted by analysis/phase7c2-hero-select/config_audit.py
from audited installed tables. Transport and persistence remain separate.

Fresh evidence cycle, using the retained project guest/database:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7c2-hero-select/device_session.py backup
.\.venv\Scripts\python.exe dev-overrides/prepare.py combat-observe
.\.venv\Scripts\python.exe analysis/phase7c2-hero-select/device_session.py stage
.\.venv\Scripts\python.exe analysis/phase7c2-hero-select/run_tests.py
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage select --out analysis/phase7c2-hero-select/private/NEW-RUN
```

Backup intentionally rejects an existing evidence-cycle snapshot. Preserve/move
the completed phase private directory before starting a new cycle, or use a new
phase wrapper; never overwrite an original backup. Use original visible match
controls and release_promotion.py NEW-RUN player after fresh startup as below.
Select observes up to300s, then closes; a captured request shortens the tail to10s
plus12s hall cleanup. No authoritative selection timer runs. Tests169/169, all156
historical sources unchanged. Cleanup: device_session.py cleanup, project DB stop,
verify_cleanup.py and secret_audit.py. Current completed evidence is already clean.

## Historical Phase7C-1 workflow

Phase 7C-1 is complete through the first battle initialization after validated
PlayerLoginCombat. `--stage bootstrap` adds one source-proven notification:
S->C IGateClient.notify_message gate8, NotifyMessage field1 bytes containing
MessagePack `[game_info,1,[1,2],223]`. Opcode223 is NotifyInitCombatGame, not a
salted entity method index. The combat socket implicitly targets the existing
genv.player through SvrNotify and NotifyManager.

`game_info` supplies allocated guid, MATCH type1, LOGINING stat1, map
`pvp_5v5_match_pre_com`, match_id6, five slots per camp, and only the allocated
human member. Integer COMBAT_MEMBER_MAP fields bind GUID/MAN1/position0/faction1,
existing name/hall_stub/group/role_guid. VisualEnv derives `aitrain` from static
mode config and reads its local mapper/rules/events. No AI roster is invented.

Real client acceptance: LOGIN1 -> INITCOMBAT2, exact map/human CombatGame created,
both sockets connected for19.26s sampled. Next client packet is voice metadata
NotifyUploadVoiceState gate7/opcode1800, unanswered. Hero selection begins with
the separate NotifyStartHeroSelect1400 contract, which is not implemented. Loading,
scene spawning, frame synchronization and gameplay are not implemented.

New module `battle_bootstrap.py` owns only the one-shot payload and progress.
Session holds it in memory and clears it on disconnect; no SQL/profile changes.
The gateway checks the same active allocation/player/team/match before sending.
Duplicate login or later application packets cannot trigger a second response.

Stages retain historical behavior:

| Stage | Responses | Stop |
|---|---|---|
| connect | CONNECTED |20s handshake observation|
| session | CONNECTED, ConnectCombatSuccCb |login capture,3s tail|
| observe | same as session |login capture,75s passive tail|
| bootstrap | same plus NotifyInitCombatGame223 |20s init observation,12s hall tail|

For a new private run after the established reversible backup/staging workflow:

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage bootstrap --out analysis/phase7c1-battle-bootstrap/private/NEW-RUN
.\.venv\Scripts\python.exe analysis/phase7c1-battle-bootstrap/run_tests.py
```

156 tests pass, all148 historical tests and13 source files unchanged. See the
[7C-1 report](../../analysis/phase7c1-battle-bootstrap/REPORT.md),
[contract](../../analysis/phase7c1-battle-bootstrap/checkpoints/02-bootstrap-contract.md)
and [7C-2 boundary](../../analysis/phase7c1-battle-bootstrap/phase7c2_readiness.md).
Do not reuse/overwrite an existing device backup when starting a new evidence cycle.

## Historical Phase 7B workflow

Phase 7B accepted the original TCP combat connection after the existing hall match
handoff and stops at the first real PlayerLoginCombat. It implements only compressed
connect_reply and ConnectCombatSuccCb. Its session stage still sends no login response.

Modules: transport.py (plain first frame, then independent persistent zlib),
session.py (active hall allocation/player association), rpc.py (callback and login
contract), gateway.py (TCP listener/dispatch/lifecycle), server.py (development CLI).
Shared framing and matched ARM64 protobuf stay in dev_gateway; team/match allocation
stays there too. The old hall and Phase 7A commands continue to work independently.

Use the retained PostgreSQL cluster and existing guest. For a fresh evidence cycle,
take device_session.py backup before staging. Its private backup must not already
exist; preserve prior evidence rather than overwrite it.

```powershell
.\.venv\Scripts\python.exe -m server.persistence.dev_db start
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/device_session.py backup
.\.venv\Scripts\python.exe dev-overrides/prepare.py combat-observe
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/device_session.py stage
.\.venv\Scripts\python.exe -m server.combat_gateway.server --bind 192.168.1.42 --project-guest-device 127.0.0.1:16384 --stage session --out analysis/phase7b-combat-login/private/NEW-RUN
```

`--stage connect` sends only CONNECTED and observes for 20 seconds. `session` also
sends the proven session callback and captures login unanswered. Both sockets use
separate zlib streams, encryption disabled. connect_server is plain; connect_reply
is already compressed: `4889626160606062106004000000ffff`.

Launch with device_session.py launch. Start release_promotion.py NEW-RUN player
near Enter Game after the fresh log replaces the old one. Use original HallUI ->
Match -> PvE Clash -> Easy -> Match -> Accept. The observer records state and RPC
names; it changes no combat parameters, FSM or transport flags.

The first service calls are RequestCombatServerTime (339456955) (unanswered),
PlayerLoginCombat (1790729274) (captured), then automatic CombatPing (994814091).
The callback ConnectCombatSuccCb (81488578) uses named map/stub/code/time, target the
existing PlayerAvatar. Code is an ephemeral plain session label; client adds UDID
for future reconnects. Fresh login carries no code and validates d_i.udid against
connect authmsg. Original server code generation and reconnect validation are unknown.

After capture, dispatch freezes. Combat closes after 3 seconds; hall remains open
briefly for cleanup evidence. The original client may clear both connections after
its combat reconnect fails. No hero selection/loading/synchronization is served.

```powershell
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/run_tests.py
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/snapshot.py after-db
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/device_session.py cleanup
.\.venv\Scripts\python.exe -m server.persistence.dev_db stop
.\.venv\Scripts\python.exe analysis/phase7b-combat-login/secret_audit.py
```

148 tests pass with all 120 historical test sources unchanged. Tests need local
socket and project PostgreSQL access. Raw packets/device values remain under ignored
private evidence directories. Reports/catalogs redact them. See the
[Phase 7B report](../../analysis/phase7b-combat-login/REPORT.md) and
[Phase 7C boundary](../../analysis/phase7b-combat-login/phase7c_readiness.md).


## First-wave reconstruction (7J-1)

Assignment1 checkpoint E has an internal `CombatDamage(..., roster_shells=True)` path for
offline all91 pre-passive birth packets, source state models and active slot learning.
StaticWorld also accepts this internal mode for actor/selection birth integration; shared
matches refuse it. No gateway or live selection route enables it. New metadata permits
learning only and refuses casts.
It does not provide complete K0 scenarios, attacks, passives or additional playable kits.
See [roster evidence](../../analysis/phase7k2-roster-shell/REPORT.md).

Add `--waves` to the ordinary `--stage move --mapper-assets <verified-maps>` server
command to enable the source first wave: 24 soldiers across all three lanes, both
factions, one pass. Evidence output may use a fresh directory inside
`analysis/phase7j1-first-wave/private/`. Waves are off by default, preserving the
accepted non-wave matches and GUID stream. `CombatDamage(..., waves_enabled=True)`
or `MatchRuntime(..., waves_enabled=True)` is the equivalent construction API.

This is a source reconstruction, with measured mid-lane obstacle corners. Moving
chase, sight eligibility, trigger edges and core missile travel retain explicit
INFERRED bounds. It does not claim original dedicated-server parity. Wave 2 and
later, crowding and computer-hero AI remain outside this switch. See
[7J-1 evidence](../../analysis/phase7j1-first-wave/REPORT.md).

## Continuous waves (7J-2)

Add `--waves --wave-schedule continuous` with `--stage move` and verified mapper
assets to run the source 30-second schedule on all lanes. Continuous mode includes
per-wave levels, stats and rewards, speed scaling, siege soldiers from wave 10,
and lane-specific super soldiers after the enemy tier-3 tower dies. It compacts
fully drained event journals using absolute consumer cursors, and only once every
human lane has bound, so a late paired peer still replays from the start. Evidence output may
use a fresh directory inside `analysis/phase7j2-continuous-waves/private/`.

The equivalent API is `CombatDamage(..., waves_enabled=True,
wave_schedule='continuous')` or `combat.enable_waves(schedule='continuous')`
before the match advances. `--waves` alone retains the accepted single first wave;
waves remain off by default. The production combat capture window remains 180 seconds.
The phase-local live driver extends its own window for evidence. Tower level-up,
crowding, full native sight/pathfinding and computer-hero AI remain carried limits.
See [7J-2 evidence](../../analysis/phase7j2-continuous-waves/REPORT.md).
