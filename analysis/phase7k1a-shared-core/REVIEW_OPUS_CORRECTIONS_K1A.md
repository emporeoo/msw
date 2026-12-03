# Independent review of the reviewer corrections to DeepSeek 7K-1A (REVIEW_DEEPSEEK_K1A.md)

2026-10-25. Reviewer: an independent Opus agent that did not author the DeepSeek batches or
the corrections. This is source/integration tier only. It makes no native, device, live or
original-client claim, and original dedicated-server parity stays UNKNOWN.

## Scope

The corrections recorded in `REVIEW_DEEPSEEK_K1A.md` (F1, S1, S2, S3, A1, W1, W2, W3, K1), as
applied to:

- `server/combat_gateway/combat_damage.py`: `flush_hit_fx` early return, `SoldierState`
  take fields removed, `_hero_reward_recipients` start filter.
- `server/combat_gateway/kit_damage.py`: `_statistics` take-block gate.
- `server/combat_gateway/kit_core.py`: `_speed_buff_value`, take-buff gate.
- `server/combat_gateway/kit_switching.py`: `switch_atk` rewrite and `_atk_id`.
- Tests: `test_hit_fx_k1a_v2.py`, `test_review_deepseek_k1a.py`.
- Runner: the module list and the `checkpoint_c_hit_fx_successor` record.
- The regenerated `random_acceptance_source_k1a.json`.

## Method

1. I diffed every changed production file against the pre-correction byte snapshot
   (`private/opus-review-k1a-entry/`), ignoring CR. `kit_inborn.py` is byte-identical to the
   snapshot.
2. I read each hunk against the pinned recovered source through the read-only source view.
   No recovered code was executed. Source read:
   - `sfx_system.py:51-97`
   - `damage_system.py:390-434`
   - `statistic_comp.py:293-354, 959-968`
   - `buff.py:223-245`
   - `buff_system.py:145-183`
   - `statistic_system.py:140-208`
   - `spell_system.py:164-248, 479-492`
   - `spell_comp.py:682-693, 1012-1135, 1237-1244`
   - `meiguoduizhang_shield_util.py`, `meiguoduizhang_passive.py:18-91`, `meiguoduizhang_spl1.py`
   - `buff_action.py:21-29`
3. I reproduced the "8 F + 1 E pre-fix" claim. I loaded the snapshot production as the
   `server` package from a scratch mirror, then ran the two new modules from the real test
   directory. Nothing in the repository was modified.
4. I wrote adversarial probes (listed below) in the scratchpad only.
5. I ran the focused modules listed in the brief. The phase runner was not run.

## Per-finding verdicts

| ID | Finding genuine? | Correction | Verdict |
|---|---|---|---|
| F1 | CONFIRMED. `sfx_system.py:52-53` returns before the list when `combine_hit_fx_dict` is empty. | The early `return` in `flush_hit_fx` matches source order: dict frame, clear, then list frame, clear. The coexistence list stays buffered, as in source. HEAD had no `hit_fx` producer, so no accepted behaviour changes. No loaded `hit_sfx` row has `is_coexistence` (probe). | CONFIRMED defect, correction SOUND |
| S1 | CONFIRMED. `damage_system.py:416-421` stamps `last_take_damage_tick` when `attacker is not victim`. `:425-426` calls `statisticTakeDamage` only for `is_hero/is_building/is_boss`. | The gate `victim.unit_type in (HERO, BUILDING)` comes after the tick stamp, and the `attacker is victim` early return is kept. A boss is never a kit-damage victim (`_victim` accepts only hero, soldier and building), so omitting boss is unreachable. The fields removed from `SoldierState` were added only by the DeepSeek batch (HEAD's `SoldierState` has none of them). No reader uses a soldier's take fields. `_trim_diagnostics` uses `getattr(..., None)`. | CONFIRMED defect, correction SOUND |
| S2 | CONFIRMED. `buff.py:238-245` returns the first `speed` row's value. | `_speed_buff_value` is exact, including `attr['value']` (a KeyError exactly where source would raise). No loaded buff has a speed row without a value or an unknown attr id, and none has two speed rows (probe). It is used by both make-buff and take-buff, which matches `statistic_comp.py:296, 962`. | CONFIRMED (latent), correction SOUND |
| S3 | CONFIRMED. `buff_system.py:172` gates on `spell and spell.caster.is_hero and (unit.is_hero or unit.is_boss)`. | In `add_buff`, `caster` always comes from `combat.heroes` and `KitDamage._hero(caster)` validates it. So "spell's caster is a hero" holds whenever `spell is not None`, and the omitted-owner convention resolves the caster to the target hero. All three production `add_buff` callers (`kit_inborn:264`, `kit_lifecycle:68`, `kit_recall:34`) pass hero kit spells. INFERRED: no non-hero spell can reach this gate today. | CONFIRMED (latent), correction SOUND |
| A1 | CONFIRMED. `statistic_system.py:146-150` applies one `assist_start_tick_time` to `be_attacked_dict`. | The port now uses `tick >= start` for both. With the override `None`, `tick + W >= now` is equivalent to `tick >= now - W` for integer ticks. The pre-fix mirror fails only the override case, and the default case passes both before and after. | CONFIRMED (latent), correction SOUND |
| W1 | CONFIRMED. `spell_system.py:218-224, 229-247`: 100102 pins `cancel_switch_time` 4000 (in both `kit_switch_data.json` and `SPELLS`). | The lock discipline, `delay = cancel + gcd`, cancelling the previous spell's timer (`:214-217`), the `CancelSwitch` return to `record[0]` with `is_use_cancel=False`, and `ON_AUTO_SWITCH_BACK` published even when nothing was returned all match source. My end-to-end Captain probe: shield-go gives 100102 at index 1 with speed/effect buffs 1001111/1001117. At +4000 the hero is back on 100101 and `_OnSwitchSpell` has deleted both buffs and unsubscribed, as in `meiguoduizhang_passive.py:44-55`. | CONFIRMED defect, correction SOUND (see N1) |
| W2 | CONFIRMED. `spell_system.py:172-174`. | `combo = (0, 0)` reproduces `ProcNormalAttack` (`:479-492`) under the port's `tick - last > 3000` predicate: index 0 after 3000 ms, otherwise 1 (100101 `normal_attack_count` = 3). The divergence for `spellResetNormalAttack` is recorded honestly. A refusal leaves combo untouched (probe P5). Source zeroes before `spellSwitchSlot` even on its silent failure paths. The port refuses instead, which is an explicit refusal, not a silent divergence. | CONFIRMED defect, correction SOUND |
| W3 | CONFIRMED. `spell_comp.py:1121-1135`; `spell_system.py:192-200` (`elif pre_slot_spell and switch_spell.is_normal_attack`). | The switch-back now bumps the lock only when the key exists, gives no reset without the flag, and refuses explicitly when the flag is present (no atk row has it). The non-reset branch reports the previous spell's cooldown. Both atk rows use the `'atk'` key, so wire numbers are unchanged. The pre-fix mirror passes the W3 test too, so the test does not discriminate. That is acceptable for a latent fix, but noted. | CONFIRMED (latent), correction SOUND |
| K1 | CONFIRMED as a guard weakness. `buff_action.py:24` indexes a list. | The new guard reads list, tuple and integer shapes and asserts that list rows exist. My own deep walk of every value in `SPELLS`, `BUFFS` and all `server/combat_gateway/*.json` found buff 100111/100114 only as their own `_id`. The other hits are spell-id uses of the same integers: hero 1001's `spl1` = spell 100111, and `SPELLS[100113].next_learn_spell` = spell 100114. `meiguoduizhang_spl1` adds buffs only through `buff_id[index]` = [1001116, 1001118]. So the reachability claim holds. The record's wording "appear only as their own `_id`" is true for buff references only (minor imprecision). | CONFIRMED, correction SOUND |

Nothing was weakened:

- No accepted assertion was relaxed.
- `test_hit_fx_k1a_v2.py` hash-pins the original (`c0afbe1b…`) and nulls exactly one inherited
  case. The null is a non-callable attribute, so it is not counted as a skip.
- The runner lists `test_hit_fx_k1a_v2`, not the original. The original now fails only that one
  superseded case, which is expected.
- The RNG inventory diff is exactly two line numbers (`kit_core` 1505→1512, `kit_damage` 956→961)
  and two runtime pins. Both pins equal the current file hashes, and the call texts are
  identical.

## New findings

**N1 (latent, required fix): `switch_atk` refuses after mutating state when the target has a
`switch_gcd`.** CONFIRMED by probe.

- What happens: `kit_switching.py:131-145` resets the combo, rewrites `records` and sets
  `hero.current_atk1 = target`. Only after that does `:156-157` call
  `core.start_cooldown(guid, target, gcd)`. That call still refuses ordinary-attack ids
  ("cooldown for an unlearned spell"), as the corrector recorded.
- Scenario: `patch.dict(SPELLS[100102], switch_gcd=500)`, then `switch_atk(11, 1)`. It raises
  `UnsupportedCombat`, but `current_atk1` is now 100102, `records` is `{(11,'atk1'): [100101]}`
  and combo is `(0, 0)`. No `NotifyUISwitchSpell` is sent.
- Reach: none today. No atk row has `switch_gcd`. But the corrections deliberately moved timing
  validation ahead of mutation to keep refusal-before-mutation, then left a known-refusing call
  after it, and added the combo reset before it.
- Fix: refuse `gcd` for `atk1` together with the other pre-mutation checks (around `:126-129`).
  The alternative is to extend `start_cooldown` to the `'atk'` key. Either way, add a
  refusal-before-mutation test.

**N2 (documentation, required fix): author docs left stale by the corrections.** CONFIRMED.
CLAUDE.md requires fixing docs your work makes stale. These pending (not accepted) author docs
now state the opposite of production, with no forward pointer to `REVIEW_DEEPSEEK_K1A.md`:

- `HIT_FX_K1A.md:66-68` ("dict frame first, then the list frame") and `:108-110`
  ("coexistence rows … publish in their own frame").
- `DAMAGE_CURE_STATISTICS_K1A.md:46-47` ("`SoldierState` gains the `statisticTakeDamage`
  fields").
- `ATK_SWITCH_K1A.md:50` (`current_spell_id` extended) and `:61-63` (no auto-return timer; "no
  loaded C content switches `atk1` with a cancel requirement").

The record says the `ATK_SWITCH` overclaim "is corrected below", but it is corrected only
inside the review record. Fix: add a short "superseded by REVIEW_DEEPSEEK_K1A.md F1/S1/W1"
note to each, or correct the lines.

**Observations, not required:**

- O1. `switch_atk(switch_id=0)` refuses. Source treats a falsy `switch_id` as absent and walks
  `depth=1` (`spell_comp.py:1025`). This is internal API only, and it is an explicit refusal,
  not a silent divergence. INFERRED harmless.
- O2. `production_successors_c.json` gives the `kit_switching.py` reason as
  "attack/passive/custom switching gated". That has been stale since the DeepSeek `atk1` batch,
  not because of these corrections.
- O3. Provenance: the current tree has moved past the `opus-review-k1a-v2` record. The record
  was written at 10:08 with `runner_sha256 f7f316a2…`. After that, `run_tests.py` became
  `3a35e5a5…` (it now loads a 7K-1B `test_kit_triggers_k1b.py`, line 115).
  `server/combat_gateway/kit_triggers.py` was added (10:06), and `production_successors_c.json`
  and `golden_continuous_replay_c.json` gained `kit_triggers.py` entries (10:09). That is
  concurrent 7K-1B work outside this review. So the v2 PASS covers runner `f7f316a2`, not the
  current runner. The snapshot-to-current diffs of those JSON files cannot be attributed to the
  corrector alone. Their K1A-file hashes (`combat_damage`, `kit_core`, `kit_damage`,
  `kit_switching`) do equal the current files. INFERRED: concurrent writer.
- O4. The coexistence list can now grow without bound if no dict row ever arrives. This
  matches source and is unreachable with loaded rows.

## Adversarial probes run

All probes are scratch only, under `…/scratchpad/review1/`.

| Probe | Result |
|---|---|
| Pre-fix reproduction: snapshot production as `server`, run `test_hit_fx_k1a_v2` + `test_review_deepseek_k1a` | 31 run: 8 F + 1 E (TypeError: `switch_id`). This matches the record. The W3 case and the A1 default-window case pass before the fix (non-discriminating, as expected for latent fixes). |
| P1: forward 100101→100102 at 1000, forward again at 3000 | Now on 100103, record `[100101, 100102]`, the 100102 timer is cancelled, and nothing returns by 20000. Matches `spell_system.py:214-217`. PASS. |
| P2: switch, manual return at 1100, re-switch at 1200 | The old 5000 deadline does not fire, and the return happens at exactly 5200. PASS. |
| P3: auto-return, then switch again | The second timer re-arms and returns. PASS. |
| P4: depth +2 then −2 | Back on 100101 with no record. PASS. |
| P5: refused switch (depth −1 with an empty record, depth 0) | Combo untouched. PASS. |
| P6: `switch_id=0` | Refused (O1). |
| P7: event order on auto-return | One `NotifyUISwitchSpell` with cancel 0, then `ON_SWITCH_SPELL`, then `ON_AUTO_SWITCH_BACK`. Matches `:225, :235-236`. PASS. |
| P8: `close()` with a pending timer | No return after close. PASS. |
| Captain end-to-end (`SetHasShield(False)`, then +4000 ms) | Auto-return to 100101. Speed/effect buffs removed and `ON_SWITCH_SPELL` hook unsubscribed. PASS. |
| `switch_gcd` patch on 100102 | Refusal after mutation (N1). |
| Data census: coexistence rows, multi-speed buffs, attr rows without id/value, falsy `shield` keys, atk rows with `is_reset_cd_on_switch_done`, deep walk for 100111/100114 | All empty except the spell-id references described under K1. |

## Focused test counts

Run from `analysis/phase7k1a-shared-core` against the current tree, with
`.venv\Scripts\python.exe -X utf8 -m unittest`:

| Module | Result |
|---|---|
| `test_hit_fx_k1a_v2` | 17 OK |
| `test_review_deepseek_k1a` | 14 OK |
| `test_cure_statistics_k1a` | 20 OK |
| `test_assist_enhance_k1a` | 11 OK |
| `test_atk_switch_k1a` | 11 OK |
| `test_inborn_k1a_v2` | 5 OK |
| `test_inborn_review_k1a` | 3 OK |
| `test_census_k1a` | 5 OK |
| `test_nonhero_spell_damage` | 17 OK |
| `test_kit_switching_sol1` | 14 OK |
| `test_random_acceptance_k1a` | 11 OK |

That is 128 run, 128 OK, with no failures, errors or skips. The superseded
`test_hit_fx_k1a` alone gives 16 run with 1 failure (the superseded coexistence case),
as expected.

Not run: the phase runner (`run_tests.py`), PostgreSQL, native probes, and device or live
client.

## Overall verdict

**SOUND WITH REQUIRED FIXES.** All nine findings are genuine divergences from pinned source, and
each correction is source-faithful, minimal and non-weakening.

Required fixes:

1. **N1.** Move the `atk1` `switch_gcd` refusal ahead of every mutation in `switch_atk`, and add
   a refusal-before-mutation case. This is latent: there is no loaded trigger.
2. **N2.** Annotate or correct the stale claims in `HIT_FX_K1A.md`,
   `DAMAGE_CURE_STATISTICS_K1A.md` and `ATK_SWITCH_K1A.md`.

Before acceptance, also run a fresh regression on the current runner, because O3 means the
`opus-review-k1a-v2` record predates the present runner and successor files. No module,
allowlist, geometry, native or milestone approval follows from this review.
