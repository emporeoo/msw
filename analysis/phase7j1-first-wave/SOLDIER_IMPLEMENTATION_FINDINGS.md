# Soldier AI, attack and tower findings

CONFIRMED recovered source reconstruction, not original dedicated-server parity.
All recovered modules were read as text. Supplementary source fingerprints are in
`soldier_source_hashes.json`; the initial research source hashes remain unchanged.

## Attack timing and packets

`a5e7d797.CalcSpellAnimRate` (516-546), `f3484e0b.spellGetMaxCooldownReal`
(661-686), `e650c5e3.Action_PlaySimpleMainAnimation` (89-113): the default speed type
uses `1000/min(atk_speed,6)` milliseconds. The cooldown truncates to an integer. Only
when animation end is at least that interval does the animation rate become
`end/(interval+100)`. Thus melee uses cooldown 800 and rate 1000/900; ranged uses
cooldown 1499 and rate 1.0. Slowing the ranged animation to 1000/1599 would be wrong.

`fb4e547b._UpdateAnimControl` (322-337) truncates the animation position each frame,
adding one when the integer does not advance. Soldier combat accepts frame deltas to
retain that accounting. The scaled melee hit is animation position 414, the ranged
missile is position 256. Recasting is possible after the animation's break event and
the cooldown, without waiting for animation end.

`6026da12.SoldierAttackTarget` (255-304) sends 127 on attacks 1, 6, 11 and so on,
and immediately when the target changes. Its cooldown field is the untruncated
interval multiplied by 100, not seconds. Its animation-rate field truncates rate
times 100. Soldier and target are unit references (ExtType 43). Opcode 128 carries
the raw soldier GUID. `4734ca0b` defines no packet-argument override for either;
`5c357121` and `85a212ac` provide the default sender packing.

`61300108.unitGenMagicBulletGuid` (207-216) starts a refresh at
`-(guid % 10000)*1000`, advances ten on subsequent refreshes and wraps near 1000.
Each missile increments this counter once. `cd2eae89` marks soldier missiles
ONLY_CORE, so production emits no 601/602 for them. Their straight-line travel
time remains INFERRED, matching the existing 7I-1 reconstruction.

`7d81771c.GetDistanceUnitToUnit` (77-86) subtracts only the target model radius
when `need_both_radius=False`. Melee uses this distance for the 1.5 times spell-range
hit check. Spell damage uses other/building/hero indices 0/1/2 before resistance.

## AI nodes and triggers

`6026da12.SoldierSelectNearestTarget` prefers the attack set over the sight set.
It preserves an already selected target at equal priority. A current soldier in
attack range remains selected; a current non-base building remains selected.
Base lock lasts 2000 ms. New equal-priority selection uses nearest squared centre
distance and retains iteration order for exact distance ties.

`ab306e84` callbacks wake sleeping AI on sight enter/leave and on damage. The attack
trigger is polled at 100 ms and ticks the tree immediately on first valid entry.
The periodic scheduler takes `max(1,len(active)//5)` queue entries per frame and
ticks each only when elapsed time is strictly greater than 300 ms. Trigger edge
geometry remains an explicitly INFERRED radius-polling model.

Hate begins on first use, lasts 2000 ms, and a hero attacker supersedes a soldier
hate target. Opcode 296 batches raw soldier GUIDs to the hated hero's recipient.
The leash is checked at 1500 ms intervals for a valid non-building target. The
`c5f71ae7` helper chooses its return segment using squared distance to the segment
plus squared remaining segment distances, rather than just the nearest segment.
The running return branch retains its chosen point until within 15 units or back
near the lane with an unobstructed segment.

## Towers and lifecycle

`1a331826.FindAttackTargetInEnemySet` retains a current selectable hero, then hate
heroes. With soldiers present it suppresses nearest-hero selection, retains the
current soldier or selects by descending soldier priority and nearest distance.
Both ordinary wave subtypes have priority 8. Soldier hit indices are melee 0 and
ranged 1. Non-hero hits remove the hero stacking buff and receive no hero-only
additional damage. The time-varying soldier damage powers are interpreted by a
restricted arithmetic shape, with no recovered-code execution.

Soldier entry removes the building-defense damage-reduction multiplier and sends
260 with attribute code 30 and the actual packed attribute result. `_ModBDState`
adds buff index 2 (2051003) only while hostile heroes, but no soldiers, are present.
Its source `notify_client=True` requires the corresponding 661/662 lifecycle.
`84b05cb8.PackNotifyData` defines integer-thousand scaling and the optional
`(original,calculated)` pair. `7f32f5ca` and `3bf1b4b8` supply buff identity and notify
fields. These wave-specific transitions are disabled in historical non-wave matches.

`_OnTownBeforeTakeDamage` applies its extra guard reduction only to hero attackers.
Soldier attackers still face ordinary building protection and damage reduction.
`7d99c710.KillTower` increments a destruction statistic only for a hero killer;
nearby hero assists and faction tower counts still apply to soldier kills.

Building destruction originally refused all non-hero/non-building attacker GUIDs.
The scoped `building_entities.py` successor accepts a hostile soldier only from the
match's authoritative registered wave dictionary. The binding is made only after
`TowerCombat.after_tower_hit` validates that exact registered soldier identity.

## Verification

New focused contracts: 33 soldier AI/combat tests and 13 wave/tower integration tests,
all successful. No skips or expected failures in these focused groups. Full-suite,
native-oracle and original-client validation are separate evidence tiers performed
by the milestone owner. Direct standalone execution of 62 historical tower tests
produced 61 successes and the old F1-protection contract failure; that original is
replaced by an already accepted versioned successor in the authoritative runner.
The original test and evidence were not edited.


## Live and autonomous-approach corrections

CONFIRMED source: opcode 472 sends one soldier unit reference. The `(faction,
sub_type)` pair controls once-only scheduling; it is not the packet's argument list.
The original client exposed this error as `int has no attribute faction` in attempt 4.
The corrected packet completes without exceptions in attempt 5. Creation orientation
uses the source PackParms two-decimal wire rounding. The server retains level-0
attributes; a non-hero's client `lv` stays at its constructor default 1 because
`59510414.PackBaseData` sends `lv` only for heroes. No extra level field is invented.

The polled building-trigger edge includes the target model footprint (INFERRED).
A centre-only melee trigger could never enter its 12-unit attack set after approaching
a tower's 15-unit model boundary. A real-grid reproduction from 45 units away showed
zero casts before the soldier died. The corrected bounded predicate subtracts building
model radius for sight and attack queries, consistent with the source spell's distance
measurement. The autonomous approach now casts and damages the real tower before death.
Soldier/hero trigger edges retain the documented centre-distance model; native trigger
geometry remains UNKNOWN. Historical tests and fixture behavior are unchanged.
