# Source assist resolver and enhance-map integration (7K-1A)

2026-10-24. Source/integration tier only. Author work; independent review pending.
No native, device, live or original-client claim.

## Gap

The ACCEPTANCE_CHECKLIST "Full damage/cure pipeline" row listed "the assist resolver that
would consume the newly recorded take-buff maps" as unported. `ExtractAssistsInfo`
folds three recency maps into the assist list, but `_hero_reward_recipients` derived
assists from `victim.be_attacked` alone, so a hero that buffed or supported a kill
without dealing damage was never credited.

## CONFIRMED source

`gcore/systems/statistic_system.py:140-208` `ExtractAssistsInfo`:

- `assist_start_tick_time = total_tick_time - MAKE_DAMAGE_EFFECT_DURATION`, overridden by
  `victim.assist_start_tick_time` when that is not `None` (`:146-148`).
- Damage-history loop (`:149-154`): every `victim.be_attacked_dict` GUID at or after the
  window start.
- The attacker is appended when absent (`:156-157`), then `KillerSortCompare` orders the
  list (`:158`) and the head becomes the credited attacker (`:159-160`).
- `enhance_dict` (`:169-200`): the attacker's `take_recent_friend_buff`, the attacker's
  `be_supported_dict` and the victim's `take_recent_enemy_buff`, each filtered by the
  window, keeping the newest tick per GUID; sorted descending by tick and appended when
  not already present.
- Final pass (`:202-205`) removes same-faction and self entries.

`statisticSetAssistStartTickTime` (`statistic_comp.py:1131`) has exactly one caller in the
recovered tree, `wangrenheiya_passive.py` (three sites). That module is unported, so
`assist_start_tick_time` is always `None` in 7K-1A and the default window applies. The
override is implemented anyway so the contract is complete rather than silently wrong
once that module lands.

## Implementation

`CombatDamage._hero_reward_recipients` now runs the source order: damage history, then
`_assist_enhance`, then the existing proximity recipient expansion. `_assist_enhance`
folds the three maps, keeps the newest tick per GUID, sorts descending, and excludes
unregistered GUIDs, self and same-faction entries.

`HeroState.assist_start_tick_time` is added and honoured when set.

## Scope note: what is deliberately not copied

- **`KillerSortCompare` attacker re-election** (`:158-160`). Source can replace the
  credited attacker with the sort head. The accepted 7H-2 reward path credits the caller's
  attacker and has its own pinned ordering tests (`test_assist_order_and_reward_notification_order`
  asserts `[13, 12]`); re-electing here would change accepted kill rewards, so it stays
  as the accepted behaviour. This is a recorded divergence, not an inferred equivalence.
- **Proximity recipients.** Source `ExtractAssistsInfo` has no proximity expansion; the
  port's `recipients` list does, and the accepted 7H-2 tests pin it
  (`test_proximity_rewards_do_not_grant_damage_assist_statistics`). Kept unchanged.
- **Tie-break order.** Source sorts only by tick, so equal ticks fall back to Python 2
  dict insertion order, which is UNKNOWN. The port breaks ties by GUID ascending for
  determinism.

## Verification that the change is additive for accepted content

A probe wrapped `_hero_reward_recipients` across the whole accepted 7H-2 suite: **474
kills observed, zero non-empty enhance maps, zero kit-enabled matches**. The maps are only
written by the kit paths (`_statistic_take_buff`, `_take_cure`), which the accepted
non-kit fixtures never enter. So every accepted reward result is unchanged, and the
source logic activates only once kits populate the maps.

## Tests

`test_assist_enhance_k1a.py`, 11 cases: empty maps unchanged; each of the three maps
individually granting an assist; window filtering; newest-tick-wins and descending order;
same-faction/self exclusion; unregistered GUID ignored; the `assist_start_tick_time`
override both suppressing and admitting an entry; damage-history/enhance deduplication;
and an end-to-end kill proving the enhance assist is counted, published in
`deaths[0]['assists']` and rewarded.

Focused C 863/863 before the full. Full result is recorded in
`../phase7-autonomous-foundations/TEST_STATUS.md`.

## Boundaries

No module, hero allowlist, geometry contract, native domain or milestone approval
follows. Original dedicated-server parity is UNKNOWN.
