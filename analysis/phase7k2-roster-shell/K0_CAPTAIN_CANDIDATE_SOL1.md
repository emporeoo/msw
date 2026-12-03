# Captain America K0 integration candidate

2026-10-23, Sol1. CONFIRMED offline scenario; **pending independent review**.
Owner-accepted K0 count remains zero. No K1/K2 or new live exposure follows.

The accepted scope section3.2 defines K0 as spawn, max-level growth, regeneration,
source basic attack, death/respawn and buy/sell, with an integration scenario and
zero UnsupportedCombat. Captain America already has the historical source attack
consumer, so this candidate joins those requirements in one continuously owned
match instead of counting isolated model checks as completion.

`test_roster_captain_k0.py` constructs the source roster through the actual
`CombatDamage(roster_shells=True)` path, registers human lanes in MatchRuntime,
enables the existing kit service and verifies source birth/auto-learn metadata.
It grants EXP through the authoritative economy API, verifies all level18
attribute modifiers against the pinned roster model and spends upgrade points
through decoded124 input until the source spl1/spl2/spl4 chains finish.

Decoded496 buys source EQ1 item1001; the real modifier increases attack damage.
Decoded489 schedules the existing source-timed normal attack against a registered
enemy hero. Decoded297 stops repetition. Decoded497 sells the item and restores
the exact base attack value and empty inventory. Opposing human normal attacks
deplete health, stop for scheduler health regeneration, then continue to actual
death without injected kill/damage or a reduced-health kill fixture. The source
reborn countdown returns the human to its faction well, restoring health/mana,
resetting movement/cast state and retaining max-level attributes. Journal checks
include learning, equipment, animation, death and reborn notifications. All attack
results are checked for refusal/rejection, and teardown releases kit work.

CONFIRMED source nuance: Captain America's res_type is0, despite populated mana
and mana_regen attributes. An authoritative mana decrement stays unchanged through
resource regeneration, because UpdateFrame_HeroResourceRegen skips res_type0.
Respawn restores max_mana. No mana regeneration is invented.

## Limits

Spawn here is source pre-passive constructor/registry/lane integration. Initial
creation replication is not re-proven. Passives and the actual combat skills remain
open. This does not validate the other90 heroes, full equipment, monsters, new
projectiles, arbitrary geometry or client rendering. Positions use the retained
historical organic attack fixture; no native contract or bound changes.

`record_captain_k0_sol1.py <fresh-label>` writes an exclusive, hashed machine record
with death/reborn ticks, hit count, learned levels and notification classes. The
new test is also registered in the latest assignment runner. Independent review
must assess this candidate's spawn boundary before any K0 acceptance claim.

New-test development errors were corrected against existing source/API contracts:
atk1 has no need_lv learning entry,297 returns applied, and the equipment class is
NotifyModifyEquipment. The initially proposed mana-increase expectation was wrong
for source type0 and is replaced by an explicit no-regeneration assertion. These
were new tests only; no historical assertion or acceptance gate changed.

## Concrete remaining spawn seam

CONFIRMED code inspection: StaticWorld.create_heroes validates actor/selection identity
and emits245 through static_world.unit_frame using startup_data.json. StaticWorld
.init_combat constructs the legacy CombatDamage path without roster_shells=True.
The new scenario uses direct source-roster construction and therefore does not exercise
that existing245/actor creation seam. Next closure should bind a creation-frame/source
state comparison into the scenario, then assess actual world construction for the
source-roster option before broadening exposure. Original-client245 evidence remains
historical. This is a concrete open integration boundary, not a waiver or K0 acceptance.
