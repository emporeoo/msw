# Non-hero spell damage integration

2026-10-22, Assignment 1 checkpoint C. Source-guided reconstruction.

## Source contracts before implementation

CONFIRMED from hash-gated K0 source.text reads:

- damage_action.Action_DealDamage dispatches PHYSIC/MAGIC/REAL through DealDamage then
  DoModifyHealth. It skips dead/invincible/immune victims and retains computed totals.
- damage_system._CalcBuildingRatio defaults to 0.5 for hero spells hitting buildings;
  explicit turret_damage_ratio overrides it. Normal attacks preserve their self AD part.
  Extra damage uses the spell=None branch and is scaled as well.
- LimitDamage applies generic max/min, then only the victim's category max/min.
  _SoldierMonsterDamageRatio uses the soldier or monster row ratio after limits.
- Buildings cannot critically strike as victims. They give no lifesteal. Their dynamic
  damage_reduce and armour apply before ON_ALL_DAMAGE_CALC_OVER guard-town reduction.
  Existing tower spell state represents these hooks and REAL immunity without soldiers.
- DoModifyHealth publishes damage, records attacker statistics, calls statisticTakeDamage
  only on heroes/buildings/bosses, exposes vision and queues death. Ordinary soldiers do
  not receive statisticTakeDamage assist tracking.
- statisticTakeDamage records actual HP removed, recent (tick,attacker,spell,type,damage)
  tuples, per-attacker totals and be_attacked timestamps. Existing building assists use
  that timestamp map. statisticMakeDamage records actual removed HP, including building
  totals, and statisticSpellDamage adds to spell_detail[spell_id][2].

## Required integration scenarios

1. Registered first-wave and continuous soldiers: physical/magic/true damage, category
   limits/ratios, source armour/resistance and immunity, then real source rewards.
2. Lethal multi-target and duplicate-target hits: one death/reward per unit, mapper and
   movement cleanup; repeated queued processing cannot grant rewards twice.
3. Tower: ratio (including extra), no critical draws/lifesteal, dynamic defence/REAL
   immunity, guard-town residual, protections and once-only destruction/assist rewards.
4. Base/objective buildings: protection chains, base match-end ownership and destruction
   through existing structure lifecycle. Other non-attackable buildings refuse.
5. Foreign/stale/forged identities and unsupported callbacks/proxies refuse before HP,
   resource or reward mutation. Preserve existing attacks, tower and continuous goldens.
6. Actual HP statistics differ from overkill/action totals; building assist timestamps
   feed the existing reward settlement.

OPEN: the project has no authoritative monster entity/death/reward system. An arbitrary
SoldierState with a monster type is not such a system. Monster damage remains refused
until source-backed lifecycle integration exists; no monster completion claim is allowed.
No new targeting/range/geometry is introduced by this damage entry point.
