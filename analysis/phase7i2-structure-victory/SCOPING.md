# Phase 7I-2: structure protection, wells and base victory

Source-derived reconstruction, not original dedicated-server parity. This scope is
bounded by master sections 3, 5, 12-14, 19-20 and 23. Baseline is committed 7I-1,
`3b47b2a0936a527c448855bd562278973ee9361b`, main, clean index and tracked tree.
The owner explicitly accepted that baseline in this chat and authorized continuing.
Entry hashes protect 1,700 historical analysis/test paths (`entry.json`).

## Contract refinement and owner decision

CONFIRMED: spell 10016 is `computer_map_passive`, not a guessed handicap. Its
SpellStart reads only buff_id[0] = 100161. It applies that buff immediately to all
faction-1 buildings and every 2000 ms to living faction-1 soldiers lacking it.
The buff adds damage_reduce pctr 0.2, permanently. Buff 100162 is present in the
spell data but unused by this code. No heroes, dependency lists, or victory reasons
are modified. Sources: `02cb45cc.py:190`, `0efc1434.py:81`, `bc59530a.py:7`,
`8b1f8dec.py:263`, `3054e21d.py:125`, under recovered-client/original/py.

The owner authorized including this source behavior and exactly ONE additional
versioned historical replacement, preserving the original defence test. The five
7H-2 replacements remain unchanged. The in-memory probe (`map-spell-impact.json`)
ran 41 tower cases: the one prior all-tower defence assertion conflicts; all four
tower golden scenarios remain byte-identical. This explicit owner decision overrides
the supplied prompt's zero-new-supersession constraint only for that named assertion.
No source spell scheduler for soldiers is added before waves exist.

## Actors and dependencies

CONFIRMED placement graph (GUIDs, not placement IDs). Each sequence is tier 1,
tier 2, tier 3. A tier-2/3 tower requires its same-lane predecessor to die.

| Faction | Lane chains | Base and prerequisites | Well |
|---|---|---|---|
| 1 | 23 -> 22 -> 21; 30 -> 29 -> 28; 37 -> 36 -> 35 | 27: [21,35,28] | 41, unit 4075 |
| 2 | 24 -> 25 -> 26; 31 -> 32 -> 33; 38 -> 39 -> 40 | 34: [26,40,33] | 42, unit 4076 |

All current all_pre_die fields are false: ANY one dead tier-3 tower unlocks its
base. It is wrong to require all three lanes. Other lanes stay protected. Pedestals
are BUILDING_GOD and skipped, as are doors. Wells are permanently immune by
template 102, not dependencies. `InitTowersAttackOrder` adds buff 100036/template
104; `OnBuildingDie` removes the dead GUID from dependent lists, then deletes the
buff when the list is empty OR all_pre_die is false (`1a331826.py:145-220`).

Protected buildings cannot be selected or damaged by the real 489 attack path.
Revalidate at hit time; no reward, HP change or 462 can precede an allowed lethal
hit. Dependency removal is once-only and follows the placement/list iteration order.
Preserve 7I-1 rewards, 461, 462, bullets, hate, cooldown and lifecycle ordering.
Tier-3 tower_passive1 is an opening cosmetic trigger (`02621879.py`), not an
additional numerical HP shield. Earlier U6 wording is not proof of a damage shield.

## Well attack, healing and respawn

CONFIRMED: 4075/4076 start well_atk 207510/207610, which registers the same
building spell/trigger pipeline (`3f1f4d42.py:8`). Attack speed .83, AD 9999;
warn radius 100, attack radius 55, missile speed 100. Hero main damage is physical
AD, effective penetration .5, plus merged REAL 2% max HP. It has the inherited
user_defined stack ratio .4, and buff 2051101 resolves to max_amount 3, max_duration 3000 ms, with refresh timing. Same warm-up, enemy
selection and 461/death/respawn pipeline; no friendly attacks or attacks after OVER.
Native sight, trigger edges and guided flight remain the existing INFERRED models.

Healing is a separate map trigger (`2a7b0d3f.py:256-365`): faction circles
(-500,-500,r70) and (500,500,r70), 200 ms membership checks. Allied heroes only.
Entry sends 408 immediately; the first iteration does not heal. Every 500 ms
afterwards, add min(missing HP, max HP * .1), with 259 containing integer HP and
cure; mana .1 is inside the same NO_REGEN/fake_dead/first-iteration guard.
Leave sends 408 false and cancels recurring healing. Dead heroes do not receive
health changes; reborn starts fresh membership. Source speed buff and its damping
remain the existing lane fountain component. Respawn remains the 7H well-position
contract and must not be conflated with either healing or well attacks.

## Base damage and match end

CONFIRMED bases 4054/4062: HP 11000, armour 200, no-soldier damage_reduce pctr .8,
health_regen 500, AD 640 + 36*int(level/2), attack speed .83, attack radius 90.
Faction-1 additionally receives the map pctr .2. Preserve guard-town user_defined[1]
.1 and the shared physical rounding. Bases start the ordinary tower_atk spell.
The existing shared HP store owns bases as well as towers. Source base regeneration
must be traced at the 500_3 phase; do not invent a second timer or heal under OVER.

`6832c884.py:724-782`: lethal damage, reward/statistics, OnBuildingDie, release,
248, THEN combat_system.OnKillUnit. `916b9d2b.py:358-370`: BASE produces reason
KILL_BASE = 1, event NONE = None, victim base unit, [victim.faction], GameOverInfo.
The destroyed base's faction loses. Snapshot current match-local result fields,
set OVER once, stop simulation, shut down at over_tick + 3000 ms. Base kill returns
before yield-1 deletion: no post-OVER 249 or settlement. Reuse 7G-1 ordinary direct-230
results/UI, hall return and clean new allocation, with surrender retained unchanged.
Do not assert that GetCombatGameOverInfo is required for ordinary results: 7G-1
corrected that assumption. Existing skeletal result statistics stay disclosed.

## Receiver contracts

Every listed class inherits pass-through PackParms/UnpackParms from `5c357121.py`.
`7bee0c97.py:12-35` maps CombatUnit to ExtType 43 decimal GUID bytes and resolves
it via FindUnit(..., True). A bare int is not an equivalent unit argument.

| Opcode | Arguments before opcode | Receiver |
|---|---|---|
| 669 | unit ref, buff GUID integer key, immune template integer | a5449be1.py:173, unit.immuneAdd |
| 670 | unit ref, same buff GUID key | a5449be1.py:188, unit.immuneDel |
| 408 | unit ref, bool | 01913d0a.py:2815, unit.is_in_well |
| 259 | unit ref, HP integer, cure integer, optional display/crit defaults | 01913d0a.py:920 |
| 230 | reason 1, None, base ref, [failed faction], result dict | b5abcd99.py:336 |
| 462 | attacker ref, building ref, faction counts and gold_obtain_info | existing reviewed contract |

Initial protection notifications follow unit creation; removal follows the source
building death bookkeeping and precedes that building's 248. 462 precedes both.
Receiver-aware tests must resolve refs to unit objects and invoke the fields/methods
the original receivers use; dictionary equality alone is inadequate.

## Implementation boundary and proof gates

Reuse MatchRuntime's 15 Hz clock, CombatDamage lock and HP, TowerCombat spells and
bullet delivery, BuildingEntities lifecycle, RuntimeGuids and the journal. A small
map-structure component is necessary for dependency/buff keys and map healing; it
is activated by ordinary world combat initialization. Historical component fixtures
that deliberately construct only TowerCombat retain their narrower scope. No special
test-ID branches, separate clocks, HP stores, generic interpreters or socket routes.

Required tests: exact two-faction graph; protected/out-of-order/duplicate deaths;
cross-lane isolation; no unauthorized/duplicate rewards; base HP/regen and production
489 chase/hit/lethal; well target/timing/heal boundaries, death/reborn; wire refs;
once-only KILL_BASE, paired cursors, no post-OVER frames/settlement, +3000 shutdown;
results/hall/new allocation and surrender; all historical tests, sealed goldens and
source pins. Only the five old replacements plus the one specifically authorized
defence replacement may run. Fresh labelled 7I-2 runner, real retained PostgreSQL.

Live gate: retained original MuMu client, autonomous guest watcher, no new credential.
Disclosed reversible HP/position/prerequisite fixtures are allowed for a bounded lane
chain. Attempt one protected target, destroy each staged lane structure via actual
client attack, observe unlocks, supported well attack/heal, kill enemy base via a
production melee hit, observe win/results/hall/re-queue with one gateway process.
Never inject 230 or call a base-kill helper to manufacture the outcome. Restore all
113 retained documents/config/package items and record byte identity. Report precise
blockers rather than dropping any live gate. Native work only for a demonstrated
blocker; no ARMv7 evidence.

Excluded: 7J, waves/AI, general skills, jungle, reconnect, UDP/KCP, progression/SQL
settlement, full result-statistics parity, dedicated-server parity. Carry N1, F2,
F4, D1-D3/door-68, stock 180s capture boundary, F1 cooldown UI and native trigger/
sight/assist edges. No stage, commit, push or publishing. Restore actual entry DB
state, which was healthy/running with 2 accounts and 2 players.

## Owner-authorized contract successors

The later owner reply authorizes the bounded proposal in CONTRACT_CONFLICT.md.
Active approval is owner_approval_v2.json: eight further method successors and a
15-scenario full-world stream seal, in addition to the one map-spell defence successor.
All originals remain immutable. Historical replay is explicitly component-isolated;
current production bytes use golden_structures_v1.json. No packet filtering is used.
The earlier zero-additional-supersession gate is superseded only by these nine
specific owner-authorized slots. The five accepted 7H-2 slots remain unchanged.
