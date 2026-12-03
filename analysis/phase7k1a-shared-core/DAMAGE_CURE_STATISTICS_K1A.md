# Source damage/cure/buff/assist statistics bookkeeping (7K-1A)

> **Corrected 2026-10-25 (REVIEW_DEEPSEEK_K1A.md S1-S3, reviewed in REVIEW_OPUS_CORRECTIONS_K1A.md):** `SoldierState` does **not** carry take-damage statistics. Source calls `statisticTakeDamage` only for hero/building/boss victims, so a soldier keeps only `last_take_damage_tick`. Speed-down follows the first `speed` row, and the take-buff statistic is gated on the spell alone. Statements below that conflict with this are superseded.

2026-10-24. Source/integration tier only. Author work; independent review pending.
No native, device, live or original-client claim.

## Gap

The ACCEPTANCE_CHECKLIST "Full damage/cure pipeline" row lists "remaining statistics
bookkeeping" as open. Incoming production recorded some damage statistics
(`burst_damage`, `make_damage_detail`, building totals) but:

- had no cure statistics at all - `statisticMakeCure`/`statisticTakeCure` had no port
  and `HeroState` had no fields for them;
- omitted the source `make_total_damage`, `make_hero_total_damage`,
  `take_total_damage`, `take_hero_total_damage` and `take_damage_detail` totals;
- created `take_damage_recent`/`take_damage_detail` only on buildings, so a hero
  victim's recent-damage window never existed.

## CONFIRMED source

- `statistic_comp.py:305` `statisticMakeDamage`: returns on self, then
  `make_total_damage`, `burst_damage = max(...)`, `last_make_damage_tick`,
  `make_damage_detail[record_type]`, `make_hero_total_damage` for a hero victim,
  `make_building_total_damage` for a building, then `statisticSpellDamage`.
- `statistic_comp.py:331` `statisticTakeDamage`: returns on self, then
  `take_total_damage`, `last_take_damage_tick`, the pruned `take_damage_recent` window,
  `take_damage_detail[record_type]`, `be_attacked_dict[attacker.guid]`, and
  `take_hero_total_damage` for a hero attacker.
- `statistic_comp.py:356` `statisticMakeCure`: always adds `make_total_cure`; returns
  early without a spell; otherwise `make_cure_detail[spell_id]`; hero target ->
  `make_hero_total_cure` and `EImproveType.HERO_CURE`; otherwise `EImproveType.CURE`.
- `statistic_comp.py:369` `statisticTakeCure`: records
  `be_supported_dict[caster.guid] = total_tick_time`, then the `e_cure` achievement
  branch.
- `cure_system.py:38` `DealHealthCure`: hero-caster `statisticSpellHit` before the
  health math; after the wire notification, hero-caster `statisticMakeCure` and
  hero-target `statisticTakeCure`; then `PackCureData`, which is a no-op (`:114`).
- `cure_system.py:64` `DealManaCure`: hero-caster `statisticSpellHit` only.
- `both/consts.py` `EImproveType`: `OTHER=0, HERO_CURE=1, CURE=2, ADD_BUFF=3`.

## Implementation

`HeroState` gains `make_total_damage`, `make_hero_total_damage`, `take_total_damage`,
`take_hero_total_damage`, `take_damage_detail`, `take_damage_recent`,
`make_total_cure`, `make_hero_total_cure`, `make_cure_detail`, `improve_detail`
(the three pinned integer keys) and `be_supported_dict`. `SoldierState` gains the
`statisticTakeDamage` fields, because source has one statistic component for both.

`kit_damage._statistics` now runs the make-damage block then the take-damage block in
source order. `_health_cure` calls `statistic_hit` before the health math, then
`_make_cure`/`_take_cure` after the wire notification. `_mana_cure` calls
`statistic_hit` only.

`kit_core._statistic_make_buff`/`_statistic_shield_add` run just before the
`ON_ADDED_BUFF` publication, matching `buff_system.py:174`. `shield_record` lives on
`HeroKit`, which is where the shield-absorb path already reads it.

`Combat.snapshot()` projects `take_damage_recent` to a list, like the existing
`pos_snapshot` projection, so the evidence writers' `json.dumps` keeps working.

## CONFIRMED source, buff/shield statistics

- `statistic_comp.py:849` `statisticShieldAdd`: returns when the caster is the target;
  else keys `shield_record[shield_type][buff.guid] = [tick, first effect value, caster,
  0, spell]`.
- `statistic_comp.py:959` `statisticMakeBuff`: `ADD_BUFF` for a debuff proto,
  `control_time_detail['speed_down'] += max_duration` when `IsSpeedDownBuff()`, and
  `target.statisticShieldAdd` when the proto has a `shield` row.
- `buff.py` `IsSpeedBuff`: resolves each `attr` id through `AttrProto` and returns the
  first `speed` value; `IsSpeedDownBuff` is `IsSpeedBuff() < 0`.
- `buff_system.py:174`: `buff.caster.is_hero and buff.caster.statisticMakeBuff(...)`,
  running before `_OnAddedBuff`.

## CONFIRMED source, take-buff statistics

- `statistic_comp.py:293` `statisticTakeBuff(attacker, buff)`: picks
  `take_recent_friend_buff` when the target and attacker share a faction, else
  `take_recent_enemy_buff`, and writes `[attacker.guid] = total_tick_time`; then, when
  `IsSpeedDownBuff()`, adds `buff.max_duration` to the **target's**
  `be_controlled_time_detail['speed_down']`.
- `buff_system.py:172-174` order: `unit.statisticTakeBuff(spell.caster, buff)` runs
  before `buff.caster.statisticMakeBuff(buff, spell)`, both before `_OnAddedBuff`. The
  take-buff call is gated on `spell and spell.caster and spell.caster.is_hero and
  (unit.is_hero or unit.is_boss)`.
- `statistic_system.py:169-200` `ExtractAssistsInfo` reads three recency maps to build
  `enhance_dict`: the attacker's `take_recent_friend_buff`, the attacker's
  `be_supported_dict`, and the victim's `take_recent_enemy_buff`, each filtered by
  `assist_start_tick_time`. Entries found there extend the assist list.

## Implementation

`HeroState` gains `take_recent_friend_buff` and `take_recent_enemy_buff`.
`kit_core._statistic_take_buff` records the caster's tick in the faction-selected map and
the victim-side speed-down control time, and is called just before
`_statistic_make_buff`, matching `buff_system.py:172-174`. The achievement consumers are
still not ported.

## Scope note on the assist resolver

`CombatDamage._hero_reward_recipients` currently derives assists from `be_attacked` only.
The source additionally folds in the three recency maps above. Those maps are now
populated, but the resolver itself is unchanged: wiring them in changes accepted hero
kill/assist rewards, which is a separate bounded group with its own review. This batch
records the source inputs; it does not claim assist-reward parity.


## CONFIRMED: the attribute-amount-hook refusal is unreachable

`kit_core.modify_buff_amount` refuses a buff that has both `on_amount_change_callback`
and `attr_changes` ("attribute buff amount callbacks are not ported"). Source
`ModifyBuffAmount` (`buff_system.py:278-286`) runs the callback and then
`ModifyBuffAttr`, so the refusal exists only because the port prepares attribute models
before the callback fires.

A loaded buff can reach that refusal only with `attr` present and `max_amount > 1`,
because `add_buff` routes a single-amount buff down the refresh/replace path instead of
`modify_buff_amount`. `census_fx_statistics.attr_amount_hook_rows()` reports **zero such
loaded rows**, so the refusal cannot fire from accepted C content today. The seven DOT
rows that do install `cb_buff_tick` all have `max_amount == 1`, and the two speed-DOT
rows carry one `attr` entry with `max_amount == 1`.

This is recorded as a reachability finding, not as completed functionality: the refusal
stays, and `test_census_k1a` now fails if a future loaded row gains both properties.

## CONFIRMED: the two remaining refused rows are unreachable

`census_fx_statistics.refused_loaded_buffs()` reports exactly two loaded buff rows that
still trip an `add_buff` refusal: 100111 (`immune_effect`) and 100114 (`is_damping`).
An exact-match reachability probe (``_base_id``/`buff_id`/`damage[].buff_id`, not
substring) finds **no loaded spell and no loaded buff that applies either row**. They
are present in the pinned `BuffProto` extraction because the extractor selects rows by
id range, not because any accepted C content casts them.

So neither refusal blocks an acceptance requirement today. They become actionable only
when a content consumer arrives, and each needs a contract this milestone does not have:

- 100111 `immune_effect: 11` needs `immune_system.AddImmune` with template 11. The
  ported `kit_effects.add_immune` supports templates 1/21/56 only, and template 11 is
  not in the loaded immune-template data.
- 100114 `is_damping` needs the `YieldUpdateBuffAttrRatio` coroutine that re-applies
  `ModifyBuffAttr` every 100 ms with a ramping ratio. That is a scaled-clock consumer,
  which the neutral-clock coroutine contract does not cover.

Both stay refused rather than approximated. This is recorded as a scope finding, not a
completed feature.

## Deliberately not ported

- The `e_cure` and shield achievement branches need `HeroAchievementParametersProto`
  (`e_cure` args) plus `statisticECureAdd/Update/Count`, `statisticShieldCount/Update`,
  `statisticNoHeroCommonAchTag`, `statisticSetHeroCommonAchTag` and
  `Action_AchievementECure`. None is ported. The support-recency and shield records they
  depend on **are** recorded, so the gap is explicit rather than silently absent.
- `statisticMakeEffect`/`statisticTakeEffect` control-time accumulation (the existing
  `kit_effects` path already records the debuff control time directly).
- The `NotifyHitedByHero` per-victim notify and the CHENGJIE achievement branch of
  `statisticSpellDamage`.
- `statisticShieldDamage`'s per-record accumulate is already performed inline by
  `kit_shields.absorb`; it is not duplicated here.

## Tests

`test_cure_statistics_k1a.py`, 20 cases across four groups: cure totals and the
non-hero CURE-vs-HERO_CURE split, per-spell accumulation, support recency with the
achievement record explicitly absent, mana-cure hit statistics, empty/dead-target
no-ops; hero make/take damage totals and detail, self-damage recording nothing, the
bounded recent-damage window; the buff group's `ADD_BUFF` counter, speed-down control
time, non-debuff no-op, shield record contents and self-shield exemption; and the
take-buff group's enemy-map, friend-map, victim-side speed-down control time and
self-cast recording. Every new snapshot field is checked for JSON serializability.

Focused C 845/845 before the full. Full result is recorded in
`../phase7-autonomous-foundations/TEST_STATUS.md`.

## Boundaries

No module, hero allowlist, geometry contract, native domain or milestone approval
follows. Numeric producers, non-hero cure targets and the achievement tier remain
refused or unported. Original dedicated-server parity is UNKNOWN.

