# Source shield lifecycle integration plan

2026-10-22. Research only, NOT implemented. Keep current shield gates closed.

CONFIRMED source references, read through unchanged K0 source.text:

- buff_system.ApplyBuffShield evaluates CalcTotalBonus, ON_BEFORE_MAKE_SHEILD (source
  spelling), ON_BEFORE_TAKE_SHIELD and the combined heal_shield_enhance/shield_enhance
  ratio. Each stack owns an Effect with its own GUID/value, registered newest first by
  buff_comp.buffAddShield. ApplyShieldEffect then changes the matching shield attribute.
- ModifyBuffShield adds/removes effects per amount. ClearBuffShield removes residual
  effect values during ordinary deletion. A same-ID refresh does not refill shields.
- damage_system.CalcVictimShield consumes physical/magic-specific first, then ALL,
  then SHUIJING; true damage still uses ALL/SHUIJING. NO_AGAINST is not in that sequence.
  The inherent resource shield is a later, separate stage. Lifesteal basis is pre-shield.
- _CalcVictimShield decrements effect values, aggregates attribute subtraction and calls
  statisticShieldDamage. DelBuffShields removes exhausted effects; last effect publishes
  ON_SHIELD_BREAK then deletes the owning buff. Surviving effects reduce buff amount and
  may publish ON_BUFF_AMOUNT_MODYFY/NotifyModifyBuffAmount. Conditional check_func has
  explicit exception/false branches and must not be silently ignored.
- statisticShieldDamage updates existing shield_record consumers; an empty record is a
  source no-op. The runtime currently has no effect-owned shield registry/stat lifecycle.

Actual generated 1001 buff1001512 has a shield and no extra buff-code module;1001112-
1001115 also carry sfx. Source server ALL_BUFF_COMPS_DICT contains only model/anim_hack/
buff_spell. The sfx tag therefore has no recovered server OnAdded/Deleted handler, but
requires the normal buff notification/client data. This does not prove dedicated-server
behavior or original-client presentation without a live receiver run.

Required integration work:

1. Owned effect registry with validated attribute totals, newest-first ordering and
   source value/ratio calculation. Keep opaque standalone shield fields refused.
2. Neutral buff add/stack/refresh/delete/death and effect expiry, source attribute
   notification/record updates, supported break callbacks and cleanup.
3. Preview damage without spending effects for existing multi-target attack preflight;
   consume exactly once at the source damage stage. Repeat fatal/interception checks
   where callbacks can alter state. No partial preflight mutation or double absorption.
4. Spell, existing hero/soldier/tower basic damage, inherent resource shield ordering,
   pre-shield vampire basis, floors, fully absorbed damage events and once-only death.
5. Real1001512 source-value tests, typed/true damage, multiple shields, partial/full
   break, refresh/no refill, amount changes, expiry/death, subscriber/refusal state,
   multi-target atomic preflight and existing goldens. Register legitimate production
   successors and full regression before claiming any implementation.

No shield functionality has been closed by this plan. Unknown native/original-server
behavior remains UNKNOWN; no new geometry approval or live ability is implied.
