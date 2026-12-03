# Independent review: DeepSeek 7K-1A FX, statistics, assist and `atk1` batches

2026-10-25. Reviewer: Opus rotation (owner-authorized for this rotation). This reviewer
did not author any of the batches under review. Source/integration tier only. No native,
device, live or original-client claim; original dedicated-server parity stays UNKNOWN.

## Scope

Pending author work recorded in PROGRESS.md on 2026-10-24:

| Batch | Author doc | Verdict |
|---|---|---|
| Combined hit-FX producer and refusal-leak fix | HIT_FX_K1A.md | SOUND WITH ONE REQUIRED FIX (F1) |
| Damage/cure/buff/take-buff statistics | DAMAGE_CURE_STATISTICS_K1A.md | SOUND WITH REQUIRED FIXES (S1-S3) |
| FX/statistics census, reachability and attr-amount guards | census_fx_statistics.py, test_census_k1a.py | CLAIMS HOLD; GUARD STRENGTHENED (K1) |
| Assist resolver enhance maps | ASSIST_RESOLVER_K1A.md | SOUND WITH ONE REQUIRED FIX (A1) |
| `atk1` ordinary-attack switching | ATK_SWITCH_K1A.md | REQUIRED FIXES (W1-W3); the author's key claim was wrong |

Method: read each port against the pinned recovered source through the 7K-0 source view
(no execution of recovered code), then wrote a failing case for each suspected defect and
ran it against a byte snapshot of the pre-review production
(`private/opus-review-k1a-entry/`). Pre-fix result: 8 failures + 1 error out of 31 new
cases (`private/opus-review-preimplementation.txt`). After the fixes, all 31 pass.

## Findings

All findings below are CONFIRMED against pinned source. "Latent" means no loaded row
reaches it today, but the authored code contradicts source.

**F1 (latent): coexistence-only hit-FX frame published.** `sfx_system.py:51-59`
`UpdateFrame_NotifyCreateHitFx` returns immediately when `combine_hit_fx_dict` is empty,
so the coexistence list is published only in a frame that also has a dict row. The port
published the list on its own, and `test_hit_fx_k1a.py` asserted that wrong behaviour. No
loaded `hit_sfx` row has `is_coexistence` (51 rows checked), so nothing live changes.
Fix: early return in `CombatDamage.flush_hit_fx`. The successor `test_hit_fx_k1a_v2.py`
hash-pins the original and replaces only that case.

**S1 (reachable): soldier victims got `statisticTakeDamage` state.** `DoModifyHealth`
(`damage_system.py:416-426`) stamps `last_take_damage_tick` on every victim but calls
`statisticTakeDamage` only for a hero, building or boss victim. The port wrote take
totals, the recent-damage window, `take_damage_detail` and `be_attacked` onto every kit
spell's soldier victim, and added those fields to `SoldierState` on the claim that
"source has one statistic component". Fix: `_statistics` gates the take block on
hero/building, a soldier keeps only the tick stamp, and the unused `SoldierState` fields
are removed. Building and hero results are unchanged.

**S2 (latent): speed-down detection.** `Buff.IsSpeedBuff` (`buff.py:233-245`) returns the
value of the *first* `speed` attribute row. The port used `any(speed row < 0)`. No loaded
buff has two speed rows. Fix: one `_speed_buff_value` helper, used by both make- and
take-buff statistics.

**S3 (latent, internal API only): take-buff gate.** `buff_system.py:172` records the take
buff whenever the spell's caster is a hero. The port also required an explicit
`caster_guid`, so the internal self-buff convention (omitted owner) recorded nothing. Fix:
gate on the spell and the hero target only. Production command starts always bind
`caster_guid`, so live behaviour was unaffected.

**A1 (latent): `assist_start_tick_time` half applied.** `ExtractAssistsInfo`
(`statistic_system.py:146-150`) uses the same start for the damage history and the three
enhance maps. The port applied the override to the maps only and kept the default window
on the damage history, although its docstring says the override is honoured. Fix: filter
both with `tick >= start`. With the override `None` (the only reachable state) this is
arithmetically identical to the previous `tick + window >= now`.

**W1 (on the path this batch unblocks): no `atk1` auto-return.** `SPECIAL_ATI_INDEX` is
1, so Captain shield-go runs `SwitchAtkByIndex(caster, 1)`, which switches 100101 to
100102. 100102 pins `cancel_switch_time` 4000. `SwitchSpell` (`spell_system.py:218-224`)
then starts `_WaitForCancelSwitch`, which after 4000 ms calls `CancelSwitch` back to
`record[0]` and publishes `ON_AUTO_SWITCH_BACK`. The port reported 4000 to the client in
`NotifyUISwitchSpell` but never started the timer, so the server would stay on 100102.
The author's statement "no loaded C content switches `atk1` with a cancel requirement" was
false. Fix: `switch_atk` starts the timer with the QWER lock discipline, cancels a pending
timer for the previous spell, and implements the `CancelSwitch` return through a new
explicit `switch_id=` path with `use_cancel=False`.

**W2: combo reset dropped.** `SwitchSpell` zeroes `atk_index` and
`last_normal_attack_time` for `atk1` (`:172-174`). In the port these are
`BasicAttack.combo[guid] = (last_tick, index)`. Setting `(0, 0)` reproduces
`ProcNormalAttack`'s next index exactly (index 0 when `tick > 3000`, else 1). The author
had silently skipped the reset, and the function docstring wrongly said "the caller"
applied it. Fix applied. Still not modelled: `spellResetNormalAttack`'s
`spell_max_cooldown` and `normal_attack_count` writes. The basic-attack driver accepts
only 100101, whose three-animation count matches, so this is a recorded divergence, not a
claim.

**W3 (latent): switch-back reset flag.** `_spellSwitchBack` returns `False` unless the
initial spell has `is_reset_cd_on_switch_done`, and it bumps the cancel lock. The port set
`reset=True` on every switch-back and never bumped the lock. Fix: source semantics. A row
that has the flag now refuses explicitly, since no `atk1` row has it. The non-reset
cooldown branch now reports the previous spell's remaining cooldown, as source does for an
ordinary-attack target. Both `atk` rows share the `'atk'` cooldown key, so the reported
numbers are unchanged today.

**K1 (guard weakness): list-valued `buff_id`.** `Action_AddBuffByIndex` reads
`spell.proto['buff_id'][index]`, a list. `test_census_k1a`'s `applied()` checked only
integer `buff_id`. The reviewer re-ran a full deep walk of every loaded spell and buff
proto: 100111 and 100114 appear only as their own `_id`, so the author's reachability
claim **holds**. The new guard in `test_review_deepseek_k1a.py` covers list, tuple and
integer shapes, and asserts that list-valued rows exist, so it cannot pass vacuously.

## Checked and found sound

- Hit-FX site placement after the dead/invincible/immune skip, `crit_hit_sfx_index`
  promotion after `IS_NO_DIE`, cure/reduce placement after the zero-amount skip, and FX
  index forwarding through the cure/reduce dispatch (`damage_action.py:10-13`).
- The refusal-leak fix: `_victim` before `_hit_fx`.
- Make-damage totals, record types (`RECORD_TYPE_MAPPING` matches `'T%d'`), the
  recent-damage pruning predicate, make/take cure, `EImproveType` keys, shield record
  contents and self exemption.
- Assist enhance-map fold order, newest tick per GUID, descending sort, faction/self
  removal, and hero-only recipients (every map writer is hero-gated in source).
- The `atk1` forward/backward chain walk and record deletion, `SwitchAtkByIndex` depth
  conversion, and the `'atk'` cooldown key.
- Census tables: 73 statistic functions, each with exactly one disposition.

## Recorded, not fixed (UNKNOWN or divergence)

- `combine_hit_fx_dict.values()` order is Python 2 hash order. The port uses insertion
  order. Wire element order within one frame is UNKNOWN to matter.
- The `CombineCreateHitFx` sight branch (`NotifySetModelPosition`) stays a C-SIGHT
  dependency, as the author recorded.
- `KillerSortCompare` attacker re-election, the proximity recipient expansion, and GUID
  tie-breaking stay recorded divergences, as the author recorded.
- ATK_SWITCH_K1A.md says `KitCore.current_spell_id` was extended for `atk1`. Only
  `_cooldown_spell` was, so `start_cooldown` still refuses an ordinary-attack id. This is
  unreachable today because no `atk` row has a `switch_gcd`. The doc overclaims and is
  corrected below.
- `CheckSwitchCacheCommand` (the command cache) is not modelled for `atk1` or QWER.
- `test_inborn_k1a_v2`'s positive case checks only weapon visibility, not that the
  `atk1` switch happened. The new W1 cases cover the switch.

## Verification

- 31 new cases (2 in `test_hit_fx_k1a_v2.py` plus 15 inherited, 14 in
  `test_review_deepseek_k1a.py`): 8 F + 1 E pre-fix, all pass post-fix.
- The 10 directly affected modules passed except the one superseded assertion.
- Fresh full regression: see `../phase7-autonomous-foundations/TEST_STATUS.md`
  (`opus-review-k1a-v1`).

These corrections are reviewer-authored, so they need their own independent review before
acceptance. No module, allowlist, geometry, native or milestone approval follows.

## Independent review of these corrections, 2026-10-25

REVIEW_OPUS_CORRECTIONS_K1A.md (by a reviewer other than the corrector): **SOUND WITH
REQUIRED FIXES**. All nine findings were confirmed as real source divergences, and each
correction was judged faithful, minimal and non-weakening. That review ran 11 focused
modules (128/128) and 10 adversarial probes, including the Captain shield-go return to
100101 after 4000 ms with both buffs removed. Its required items have been resolved:

- **N1 (latent).** `switch_atk` changed the combo state, records and `current_atk1`
  before `start_cooldown` refused an ordinary-attack `switch_gcd`. Fixed: a non-zero
  `switch_gcd` now refuses with the other pre-mutation checks. The unreachable gcd branch
  was removed, and
  `test_switch_gcd_refuses_before_any_switch_state_changes` pins the fix.
- **N2 (docs).** HIT_FX_K1A.md, DAMAGE_CURE_STATISTICS_K1A.md and ATK_SWITCH_K1A.md now
  open with dated correction notes pointing here.
- **Fresh full on the current runner.** This is `opus-review-k1a-v3`; see TEST_STATUS.md.

Noted, no action: `switch_atk(switch_id=0)` refuses, where source would walk forward.
This is internal API only and an explicit refusal. The stale `kit_switching` manifest
reason was refreshed.
