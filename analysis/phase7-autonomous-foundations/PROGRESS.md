## Current: Opus rotation - DeepSeek review, Ghidra correction, C-TRIGGER prep, 2026-10-25

The owner explicitly authorized Opus for implementation in this rotation. 7K-1A remains
ACTIVE and INCOMPLETE; 7K-1B is ACTIVE on its native prerequisites. Nothing was waived or
marked complete, and there was no staging, commit, push or self-approval.

1. **Independent review of the pending DeepSeek batches** (REVIEW_DEEPSEEK_K1A.md, in
   C/). Nine CONFIRMED findings were corrected:
   - F1: the coexistence-only hit-FX flush.
   - S1-S3: soldier take-damage statistics, first-speed-row speed-down, and the
     take-buff gate.
   - A1: the assist start override applied to the damage history.
   - W1-W3 (`atk1`): the 4000 ms auto-return for 100102, which shield-go actually
     reaches; the combo reset; source switch-back semantics.
   - K1: the reachability guard now reads list-valued `buff_id`.
   - The census reachability claim itself holds under a full deep walk.
   - Fresh full `opus-review-k1a-v2` PASS 1963/1962/N1, 874 C, 47 production hashes.
     (v1 failed only on the derived RNG line-number inventory, regenerated; see
     TEST_STATUS.md.)
   - These corrections are reviewer-authored, and a separate independent review is in
     progress (C/REVIEW_OPUS_CORRECTIONS_K1A.md).
2. **Ghidra access CORRECTED.** Ghidra 12.1.4 is installed at `tools/ghidra_12.1.4_PUBLIC`
   and is the running GUI. The MCP session is ARMv7 and is not used. A fresh hash-gated
   read-only ARM64 headless export reproduced a preserved export byte-identically
   (`../phase7k0b-native-contracts/trigger_k1a/GHIDRA_ACCESS_K1B.md`). The 2026-10-24
   "no Ghidra install" blocker was wrong: it checked only PATH/`GHIDRA_HOME`.
3. **7K-1B C-TRIGGER (unblocks 10018 `home_speed_refresh`).**
   - The static chain is bound (`trigger_k1a/STATIC_BINDING_K1B.md`): argument block,
     radius/owner/sub_type/interval fields, candidate `+0x34` = `model_radius` for both
     grids with the native fallbacks, faction `+0x38`, a strict float32 predicate, the
     128 cap, ascending enter/leave, and storage-order output. It also corrects the
     earlier unreviewed factory note (`+0x7c` is read). Independent scrutiny is in
     progress.
   - The unwired replacement model `server/combat_gateway/kit_triggers.py` refuses every
     UNKNOWN branch. 13 unit cases pass.
   - A 32-case/97-update held-out oracle is prepared (`trigger_k1a/EXPERIMENT_K1B.md`),
     but **not frozen and not captured**. Its tooling review must come first.

Next: incorporate both review verdicts; tooling review of the trigger oracle; freeze;
device capture with byte-identical restoration; post-capture review. An exact result is a
GX candidate only. A consumer for 10018 would follow, and inborn activation still needs
the spl2 crash acceptance. Then C-TELEPORT/C-SIGHT/spl1 bullets by the same cycle.

## Previous: 7K-1A source-ready work exhausted; switching to 7K-1B, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. This rotation closed the source-ready requirements that had
loaded content behind them: the assist resolver, `atk1` switching, the hit-FX producer at
all four reachable sites, damage/cure/buff/assist statistics bookkeeping, and RNG review
corrections R1/R2.

Every remaining 7K-1A row is now blocked, and each blocker was measured rather than
assumed (full table in C/unresolved.md):

- **No loaded row reaches** the stacked-combined, conditional-shield, or
  attribute-amount refusals (census counts 0 for each).
- **No summon subsystem exists**, so `return_end`'s lifecycle cannot be built from the
  current tree (no loaded spell has a `summon` row).
- **No source content subscribes** the two refused pre-calculation stages;
  `_CheckCanDodge` is defined but never called anywhere in the recovered tree.
- **Native contracts** (C-TRIGGER, C-TELEPORT, C-SIGHT, spl2 crash, spl1 bullets) are
  7K-1B work, and the ARM64 oracle cannot run on this host (no Ghidra install).
- **Live/original-client tiers** need the device and a real client.

Per the owner's sequential policy this rotation now proceeds to 7K-1B. No 7K-1A
requirement is reduced or marked complete.

## # Previous: source assist resolver integrated, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Closes the "assist resolver" item the previous batch recorded
as follow-up. Evidence: ASSIST_RESOLVER_K1A.md.

CONFIRMED gap: `ExtractAssistsInfo` folds three recency maps into the assist list, but
`_hero_reward_recipients` derived assists from `victim.be_attacked` alone, so a hero that
bufffed or supported a kill without dealing damage was never credited.

Implemented in source order: damage history, then `_assist_enhance` (the attacker's
`take_recent_friend_buff`, the attacker's `be_supported_dict`, the victim's
`take_recent_enemy_buff`; window-filtered, newest tick per GUID, descending), then the
accepted proximity recipient expansion. `HeroState.assist_start_tick_time` added and
honoured; its only source setter is the unported `wangrenheiya_passive`, so it stays None
and the default window applies.

Recorded divergences, not inferred equivalence: `KillerSortCompare` attacker re-election
and the proximity recipient expansion are both left as accepted 7H-2 behaviour because
changing either would alter accepted kill rewards; the source tie-break falls back to
Python 2 dict order (UNKNOWN) and the port breaks ties by GUID for determinism.

Additivity proven, not assumed: a probe across the whole accepted 7H-2 suite observed
474 kills, zero non-empty enhance maps and zero kit-enabled matches, so every accepted
reward result is unchanged; the 48-test accepted suite passes untouched.

11 additive cases. Focused C863/863. **Fresh full `assist-enhance-k1a-v1` PASSES:1952
run /1951 successful /N1 sole expected failure,863 C/35 E,47 production hashes, zero other
failures, errors, skips or unexpected successes.** PostgreSQL started for the regression
and restored stopped; retained accounts2/players2.

Independent review of this group is pending (author work is not self-approved).

## Previous: attribute-amount-hook reachability, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Extends the census to the last named refusal that a loaded row
could plausibly reach. Evidence: DAMAGE_CURE_STATISTICS_K1A.md.

CONFIRMED: `kit_core.modify_buff_amount` refuses a buff with both
`on_amount_change_callback` and `attr_changes`. Source `ModifyBuffAmount`
(`buff_system.py:278-286`) runs the callback then `ModifyBuffAttr`, so the refusal exists
only because the port prepares attribute models before the callback. A loaded buff can
reach it only with `attr` and `max_amount > 1`; `census_fx_statistics.attr_amount_hook_rows()`
reports zero such rows. The seven `cb_buff_tick` DOT rows and both speed-DOT rows all have
`max_amount == 1`.

The refusal stays; `test_census_k1a` now fails if a future loaded row gains both
properties, so the gap cannot silently become live.

1 additive case (5 in `test_census_k1a.py`). Focused C852/852. **Fresh full
`attr-hook-census-v1` PASSES:1941 run /1940 successful /N1 sole expected failure,
852 C/35 E,47 production hashes, zero other failures, errors, skips or unexpected
successes.** PostgreSQL started for the regression and restored stopped; retained
accounts2/players2.

Independent review of this group is pending (author work is not self-approved).

## Previous: hit-FX refusal-leak defect fixed, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Self-review of the hit-FX batch found a CONFIRMED defect in
that same authored code. Evidence: HIT_FX_K1A.md.

CONFIRMED defect: `deal_damage` called `_hit_fx` before the port's `_victim` fail-closed
gate, copying the source order where `_DamageHitSfx` precedes `DealDamage`. Source
`DealDamage` returns on a failed check; the port raises `UnsupportedCombat`. A refused
victim therefore left its row in `hit_fx_by_target`, and the next `flush_hit_fx()` would
publish an FX frame for a victim the damage path rejected. Reproduced: an unregistered
soldier raised the lifecycle refusal and still left `{999: (11, 999, 100101, 0)}`
buffered.

Fixed by running `_victim` before `_hit_fx`. Accepted-target behaviour is unchanged (the
gate raises or passes before any buffering); only the refusal path differs. Checked the
sibling actions for the same bug: cure validates all targets before its loop, and
reduce-resource buffers only after its zero-amount skip, so both were already correct.

2 additive regression cases (16 in `test_hit_fx_k1a.py`). Focused C851/851. **Fresh full
`fx-leak-fix-v1` PASSES:1940 run /1939 successful /N1 sole expected failure,851 C/35 E,
47 production hashes, zero other failures, errors, skips or unexpected successes.**
PostgreSQL started for the regression and restored stopped; retained accounts2/players2.

Independent review of this group is pending (author work is not self-approved).

## Previous: refused-row reachability verified, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Establishes that the two remaining refused loaded buff rows
block no acceptance requirement today. Evidence: DAMAGE_CURE_STATISTICS_K1A.md,
unresolved.md.

CONFIRMED: an exact-match reachability probe (``_base_id``/`buff_id`/`damage[].buff_id`,
not substring) finds no loaded spell and no loaded buff that applies 100111
(`immune_effect`) or 100114 (`is_damping`). Both are in the pinned extraction only
because the extractor selects rows by id range. Each would need a contract this milestone
lacks: 100111 needs immune template 11 (the port supports 1/21/56 and 11 is absent from
the loaded template data); 100114 needs the `YieldUpdateBuffAttrRatio` ramped
scaled-clock coroutine.

Both stay refused rather than approximated. `test_census_k1a` now guards the finding so
a future content consumer that reaches either row fails loudly instead of silently
skipping.

1 additive case (4 in `test_census_k1a.py`). Focused C849/849. **Fresh full
`reachability-k1a-v1` PASSES:1938 run /1937 successful /N1 sole expected failure,
849 C/35 E,47 production hashes, zero other failures, errors, skips or unexpected
successes.** PostgreSQL started for the regression and restored stopped; retained
accounts2/players2.

Independent review of this group is pending (author work is not self-approved).

## Previous: FX/statistics census guard, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Adds a self-verifying census so the FX/statistics coverage
cannot silently drift. Tool: `census_fx_statistics.py`, guarded by `test_census_k1a.py`.

CONFIRMED census results: the source has exactly four `CombineCreateHitFx` sites
(`_DamageHitSfx`, `Action_DealCure`, `Action_AddCardRage`, `Action_ReduceResource`);
`statistic_comp.py` has 73 statistic functions, of which 21 now have a declared port or
inline counterpart and 52 remain unported in three named groups (28 achievement-tier, 17
match-summary/anti-idle, 7 extended control-time). Exactly two loaded buff rows still
trip an `add_buff` refusal: 100111 (`immune_effect`) and 100114 (`is_damping`).

The tool asserts that every source statistic has an explicit disposition, so a future
source or port change that leaves a function unclassified fails the guard rather than
going unnoticed.

3 additive cases. Focused C848/848. **Fresh full `census-k1a-v1` PASSES:1937 run /1936
successful /N1 sole expected failure,848 C/35 E,47 production hashes, zero other
failures, errors, skips or unexpected successes.** PostgreSQL started for the regression
and restored stopped; retained accounts2/players2.

Independent review of this group is pending (author work is not self-approved).

## Previous: source take-buff statistics, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Adds the last unported source statistics function that a
ported consumer already reads. Evidence: DAMAGE_CURE_STATISTICS_K1A.md.

CONFIRMED: `statistic_comp.statisticTakeBuff` (`:293`) was unported, so the victim's
`take_recent_friend_buff`/`take_recent_enemy_buff` recency maps and the victim-side
speed-down control time were never recorded, even though
`statistic_system.ExtractAssistsInfo` (`:169-200`) reads exactly those maps alongside
`be_supported_dict`. `buff_system.py:172-174` fixes the order: the target's take-buff
statistic runs **before** the caster's make-buff statistic.

Implemented: `HeroState` gains both maps; `kit_core._statistic_take_buff` writes the
faction-selected map and the victim-side `be_controlled_time_detail['speed_down']`, and
runs immediately before `_statistic_make_buff`. The achievement consumers remain
unported.

Scope limit recorded, not silently changed: `_hero_reward_recipients` still derives
assists from `be_attacked` only. Folding in the three source recency maps changes
accepted hero kill/assist rewards and is a separate bounded group. This batch records
the source inputs; it claims no assist-reward parity.

4 additive cases (20 total in `test_cure_statistics_k1a.py`). Focused C845/845. **Fresh
full `take-buff-stats-k1a-v1` PASSES:1934 run /1933 successful /N1 sole expected
failure,845 C/35 E,47 production hashes, zero other failures, errors, skips or
unexpected successes.** PostgreSQL started for the regression and restored stopped;
retained accounts2/players2.

Publication audit `take-buff-stats-k1a-v1` PASSES: 1271 files scanned, zero secret or
binary hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged.

Independent review of this group is pending (author work is not self-approved).

## Previous: extended hit-FX coverage verified, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Extends the hit-FX producer to the two remaining reachable
source sites. Evidence: HIT_FX_K1A.md.

CONFIRMED: `damage_action.py` has four `CombineCreateHitFx` sites - `_DamageHitSfx`
(:98, from `Action_DealDamage`), `Action_DealCure` (:151), `Action_AddCardRage` (:190)
and `Action_ReduceResource` (:228). The first was ported previously; the cure and
reduce-resource sites were still dropped, and `Action_DealDamage` forwards
`fx_proto_index` positionally into `Action_DealCure`, so the index must survive the
dispatch. Both sites emit only after the `if not cure / not real_reduce: continue` skip,
which differs from the damage path. `Action_AddCardRage` stays unreachable because
card-rage damage is refused for want of a modelled match resource.

Implemented: `deal_cure` and `reduce_resource` take and validate `fx_proto_index` and
call `_hit_fx` at the source position; `deal_damage`'s cure/reduce dispatch forwards it.
4 additive cases (14 total in `test_hit_fx_k1a.py`). Focused C841/841. **Fresh full
`hit-fx-k1a-v2` PASSES:1930 run /1929 successful /N1 sole expected failure,841 C/35 E,
47 production hashes, zero other failures, errors, skips or unexpected successes.**
PostgreSQL started for the regression and restored stopped; retained accounts2/players2.

Publication audit `hit-fx-k1a-v3` PASSES: 1262 files scanned, zero secret or binary
hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged.

Independent review of this group is pending (author work is not self-approved).

## Previous: source combined hit-FX producer (damage path only), 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Closes the ACCEPTANCE_CHECKLIST "complete producer FX/selection
bookkeeping" gap for kit spell damage. Evidence: HIT_FX_K1A.md.

CONFIRMED gap: kit `Action_DealDamage` never published `NotifyCombineCreateFxTypeHit`, so
a kit-driven hit was invisible to the client hit-effect layer even though every loaded
attack spell carries `hit_sfx` rows (100101 and 100121 each have two). The plain
basic-attack path already publishes opcode 58, so only the kit producer was missing.

CONFIRMED source: `damage_action.py:96` `_DamageHitSfx` is called inside the
`Action_DealDamage` target loop after the dead/invincible/immune skip and before the
damage branch; `:23` promotes `crit_hit_sfx_index` once for a pre-rolled critical.
`sfx_system.CombineCreateHitFx` returns on a missing caster/target, a missing `hit_sfx`
row or an out-of-range index, and buffers a replacing per-target row or an appended
coexistence row. `UpdateFrame_NotifyCreateHitFx` (:51) publishes the dict frame then the
list frame, clearing only what it sent.

Implemented: `KitDamage.deal_damage(..., fx_proto_index=None)` validates the index,
promotes it for a critical, and calls `_hit_fx` at the source position.
`CombatDamage` gains `hit_fx`/`hit_fx_by_target` and `flush_hit_fx()`, called once per
frame after the accepted `attacks.flush_fx()`. A malformed row `id` is refused rather
than packed.

Deliberately NOT modelled: the `unitIsInSight` branch (which would send
`NotifySetModelPosition`) needs C-SIGHT and is skipped, not faked; `fx_ori` (5-tuple) is
not plumbed because no loaded C content passes it and the schema marks that element
domain INFERRED/UNKNOWN.

`test_hit_fx_k1a.py` adds 10 cases; registered in the runner. Focused C837/837.
**Fresh full `hit-fx-k1a-v1` PASSES:1926 run /1925 successful /N1 sole expected failure,
837 C/35 E,47 production hashes, zero other failures, errors, skips or unexpected
successes.** Record: tests-hit-fx-k1a-v1.json. PostgreSQL started for the regression and
restored stopped; retained accounts2/players2.

Publication audit `hit-fx-k1a-v2` PASSES: 1255 files scanned, zero secret or binary
hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged. Tool: `audit_k1a.py` (hash-guarded successor of the
frozen `audit_c3.py`; only the `runner_change` prose differs).

Independent review of this group is pending (author work is not self-approved).

## Previous: source damage/cure/buff statistics bookkeeping, 2026-10-24

Extends the same checklist gap with the source buff/shield statistics that the incoming
tree never ported: `statisticMakeBuff` (`statistic_comp.py:959`) and
`statisticShieldAdd` (`:849`), called at `buff_system.py:174` before `_OnAddedBuff`.
`HeroKit.shield_record` was previously only validated and read by the shield-absorb
path and never populated. Implemented as `kit_core._statistic_make_buff`/
`_statistic_shield_add`: the caster's `ADD_BUFF` counter,
`control_time_detail['speed_down']` (resolved through `AttrProto`, matching
`Buff.IsSpeedBuff`) and the shield record, with self shields exempt per source. One
defect found and fixed during focused work: the record lives on `HeroKit`, not
`HeroState`. 5 additive cases (16 total in `test_cure_statistics_k1a.py`). Focused
C827/827. Fresh full `buff-statistics-k1a-v1` PASSES:1916 run /1915 successful /N1 sole
expected failure, 827 C/35 E,47 production hashes. PostgreSQL restored stopped.

## Previous: source damage/cure statistics bookkeeping, 2026-10-24
## Previous: source damage/cure statistics bookkeeping, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. The RNG/healing batch is closed as verified (below). This
batch implements the "remaining statistics bookkeeping" gap named in the
ACCEPTANCE_CHECKLIST "Full damage/cure pipeline" row.

CONFIRMED source gaps: production recorded some damage statistics but no cure
statistics at all, and it omitted the source `make_total_damage`,
`make_hero_total_damage`, `take_total_damage`, `take_hero_total_damage` and
`take_damage_detail` totals. `take_damage_recent`/`take_damage_detail` were created
only on buildings, so a hero victim had no recent-damage window.

Implemented in source order per `statistic_comp.py` (`statisticMakeDamage` :305,
`statisticTakeDamage` :331, `statisticMakeCure` :356, `statisticTakeCure` :369) and
`cure_system.py` (:38 `DealHealthCure`, :64 `DealManaCure`). `HeroState` gains all
eleven source fields; `SoldierState` gains the take-damage ones because source has one
statistic component for both. `Combat.snapshot()` projects `take_damage_recent` to a
list so the evidence writers keep working.

Deliberately NOT ported: the `e_cure` achievement branch (needs
`HeroAchievementParametersProto` plus `statisticECureAdd/Update/Count` and
`Action_AchievementECure`), the `ADD_BUFF` counter (buff path), `NotifyHitedByHero` and
the CHENGJIE achievement branch. Their support-recency input is now recorded, so the
gap is explicit. Evidence: DAMAGE_CURE_STATISTICS_K1A.md.

`test_cure_statistics_k1a.py` adds 11 cases; registered in the runner. Focused C822/822.
**Fresh full `damage-cure-statistics-v2` PASSES:1911 run /1910 successful /N1 sole
expected failure,822 C/35 E,47 production hashes, zero other failures, errors, skips or
unexpected successes.** Record: tests-damage-cure-statistics-v2.json.
PostgreSQL started for the regression and restored stopped; retained accounts2/players2.

Publication audit damage-cure-statistics-v2 PASSES:1243 files, zero secret/binary hits,
no historical drift, index empty,284 incoming analysis Python files unchanged. Tool:
audit_k1a.py, a hash-guarded successor of the frozen audit_c3.py that only corrects the
stale 
unner_change prose; the predecessor hash is recorded in the result.

Independent review of this new group is pending (author work is not self-approved).

## Previous: RNG review corrections and milestone acceptance assessment, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. The pending `random-acceptance-v1`/`random-recording-v1`
batch is independently reviewed and now verified: REVIEW_RNG_ACCEPTANCE_K1A.md.
Entry state verified before any edit:47/47 production hashes matched
random-recording-v1; index empty; PostgreSQL stopped. Note the incoming record
`tests-random-recording-v1.json` was written at16:01:49 and its test file changed at
16:02:49, so that record does **not** cover the final `test_real_slow_buff_mutex_*`
case; the batch had an unverified case at handoff.

Two defects reproduced and corrected:

- **R1 CONFIRMED production defect.** `Combat.snapshot()` published
  `KitAttrMod.mutex`, whose keys are `(mutex, field)` tuples, so any hero with a
  mutex-masked speed/heal attribute made the snapshot non-JSON-serializable. The
  dev gateway writes it with `json.dumps`, so a real evidence record could not be
  produced. Fixed by projecting `mutex` to an ordered `{key, values}` list in the
  snapshot only; live models and arithmetic are untouched.
- **R2 CONFIRMED source-fidelity defect.** Incoming `deal_damage` forwarded
  `extra_info` into `deal_cure`, but pinned `Action_DealDamage` does not
  (`0e910edd.py:10`); only a direct `Action_DealCure` caller supplies `extra_crit`
  (`e28b19dd.py:35`). The dispatch no longer forwards it and the unaccepted fixture
  was re-based onto source behaviour. Direct-cure `extra_crit` is retained.

Registration/golden companions were re-derived with the declared latest tool
`register_hit_statistics_k1a.py`; the earlier `register_c.py` attempt failed closed on
unscoped production and wrote nothing. Focused C811/811 passes.

**Fresh full `rng-review-corrections-v2` PASSES:1900 run /1899 successful /N1 sole
expected failure,811 C/35 E,47 production hashes, zero other failures, errors, skips
or unexpected successes.** Record: tests-rng-review-corrections-v2.json.
PostgreSQL running for the regression; restore stopped afterwards.

Original C content/native dependencies remain binding. No new module/allowlist,
milestone approval, staging/commit/push or self-approval. OD-A1a authorization stays
within its documented bounds. Cross-milestone trigger, teleport, sight and bullet
dependencies are blockers, not completed functionality.

## Previous: stop/snap and source continuation, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Incoming handoff independently verified within bounds:
47 production hashes matched speed-dot-review-v1 (1869 run/1868 successful/N1),
13 crash checker tests and saved28-case diagnostic reproduced. No incoming full
regression was rerun solely for unchanged production.

Prepared held-out experiment COMPLETED as diagnostic evidence only:
../phase7k0b-native-contracts/stop_k1a/REPORT.md. Independent tooling18 tests+10
adversarial probes;51 dependencies;56 native runs/0 exceptions/two identical reps.
All28 ordered identities/frames/raw lists and all prefix/stop/snap hypotheses
match proposed unapproved bounds. Independent post-capture review SOUND AS
CAPTURED DIAGNOSTIC EVIDENCE ONLY. No accepted crash contract or consumer.
Query residual0.00048828125, positive-x nearest outcomes and full teleport-action
fidelity remain open; Update integer0/16 meanings UNKNOWN.

113 device Documents/config/package hashes restored byte-identically; guest
unchanged; primary MuMu left running as found; task ADB stopped; project DB stayed
stopped during native work. Frozen diagnostic evidence and accepted tests intact.

Source hit-accounting group VERIFIED WITHIN REVIEWED SOURCE DOMAIN:
REVIEW_HIT_STATISTICS_K1A.md in C,793 focused cases+8 adversarial probes. Fresh full
hit-statistics-v1 PASS1882 run/1881 successful/N1 sole expected failure,793 C/35 E,
zero other failures/errors/skips/unexpected successes. All47 production hashes
matched at that checkpoint; the later cure correction below now changes kit_damage. Retained rows match entry/exit; PostgreSQL restored stopped,55432 closed.
Secret/preservation audit passed1209 publication files and284 incoming Python
files with no secret/binary/historical drift hits; index empty. No reset.
No original-client/gateway tier rerun for source-only hit accounting; native
stop/snap is a separate diagnostic tier, not a replacement for live proof.

RNG service/consumer audit exposed a concrete Action_DealCure extra_crit defect.
Corrected metadata forwarding and the shared roll now pass11 new cases; existing
793 focused cases also pass. Source/lifecycle inventory and interleaved seed trace
are in C/RNG_ACCEPTANCE_K1A.md. Independent review pending. Fresh full
random-acceptance-v1 RUNNING804 C/35 E,47 production hashes. Prior1882 record does
not verify the changed cure path. Retained rows match entry; PostgreSQL running
for this regression, restore stopped afterwards. No seed policy change.
Read-only/noanalysis ARM64 trigger-binding/implementation exports are new native
prerequisite research only; no trigger contract or new device run.

Original C content/native dependencies remain binding. No new module/allowlist,
milestone approval, staging/commit/push or self-approval. OD-A1a authorization stays
within its documented bounds. Choose the next original acceptance gap after an independent closure/dependency
assessment; do not infer milestone completion from the verified source batch. Cross-milestone trigger,
teleport, sight and bullet dependencies are blockers, not completed functionality.

## Previous Opus rotation state (batch 1), 2026-10-24

7K-1A ACTIVE, INCOMPLETE. The owner authorized Opus for implementation in this
rotation. Entry check: no file changed after the continuation3 handoff; all 42
production hashes matched the 1818 full; handoff document hashes matched; empty
index. There was no unreviewed incoming code to review.

Batch 1, implemented and pending independent review (C/INBORN_CONTRACT_K1A.md):
source FastCastSpell/CastPassiveSpellInborn, the real common_lv_up module, the
Captain passive and shield_util modules, cast statistics in StartCastSpell, and a
source-exact `cannot_forbid` check that needs no parent-tile read when the result
cannot depend on it (the registered-root candidate stays unconsumed). Inborn
activation is not enabled anywhere: Captain's inborn set is 100151/10013/10018 and
10018 home_speed_refresh needs C-TRIGGER (7K-1B) and the native speed path.
CONFIRMED finding: this map's home refresh row is 10018 (buff 100024), not 10014.

Full `opus-inborn-v1` PASSES: 1838 run / 1837 successful / N1 sole expected
failure, 749 C / 35 E, 44 production hashes, no other failures/errors/skips/
unexpected successes. Retained DB rows match before and after; PostgreSQL restored
stopped. No device, native probe or gateway run in batch 1.

Speed path (batch 2, prepared, not captured): `speed_k1a/speed_oracle_k1a.py`
extends the accepted 7C-9 mapper oracle with `mapper.SetSpeed` (source
`_ModUnitAttr_Speed`). 44 held-out cases × 60 frames, exact (GX) criterion.
Tooling review precedes freeze and capture.

Remaining 7K-1A blockers that need the owner or 7K-1B contracts are listed in
C/ACCEPTANCE_CHECKLIST.md. No self-approval, staging, commit or push.

## Previous continuation3 state, 2026-10-23

7K-1A ACTIVE, INCOMPLETE. Incoming implementer2-health-v1 independently reproduced:
1733 run/1732 successful/N1 only. Source damage/R2 and six-row DOT/debuff/R3/R4
groups separately independently APPROVED by /root/review_c3 within their recorded
bounds. Reviews: C/REVIEW_C3_PIPELINE.md and REVIEW_DOT_C3.md. Final full
continuation3-dot-review-v1 PASS1818/1817/N1,729 C/35 E,42 production hashes;
no failures/errors/skips/unexpected successes. Production unchanged since full.
Two speed-dependent DOT rows remain unloaded/native-gated. No milestone acceptance.

Fresh nonflat15Hz ARM64 probe:24 distinct cases, two identical repetitions,48
successful native runs,0 probe errors. Full216 positions/360 own TRANS records
per repetition pass unchanged bounds: maxxz/TRANS0.000030517578125, maxy
0.000001430511474609375. Original v14 evidence retained. Native tooling separately
reviewed before capture; post-capture review SOUND WITHIN MEASURED BOUNDS (REVIEW_CAPTURE_C3.md). Evidence: native_c3/REPORT.md
under analysis/phase7k0b-native-contracts. This is a GB extension candidate only,
not owner-approved OD-A1a or live Captain dash. Crash path and original gates persist.

Retained DB fingerprints match; PostgreSQL restored STOPPED/port closed without
reset. Device113 Documents/config/packages restored byte-identically, guest unchanged;
MuMu and session-started ADB daemon restored STOPPED, generated overlay removed.
Records: database-/service-continuation3-dot-review-v1.json; native_c3/live/
device_integrity-continuation3-nonflat-v1.json and service-restored-c3.json.
866 original analysis files preservation/secret audit PASS(native-final-v1);
284 incoming snapshot/current publication audit PASS(native-current-v2),1084 files
scanned, zero secret/binary/historical drift hits. All42 production hashes still
match the1818 full at final handoff; index remains empty. Empty index, no staging,
commit/push/Opus/self-approval. Original acceptance/checklists remain binding.

Quota primary96% used. Independent native verdict saved; finish final audit/handoff before quota exhaustion. Resume original C acceptance:
owner OD-A1a/registered-root decisions, spl2 crash evidence, actual content consumers
and remaining source service gaps. Do not advance1B/2 before C acceptance/review,
unless genuinely blocked and dependency-ready work is recorded. No approval is inferred.

## Historical checkpoints

# Assignment 1 progress

## Active control/cast lifecycle continuation

Owner requested sustained continuation until genuine blockers, usage exhaustion
or completion. No batch/test/document checkpoint is a stopping condition.
Neutral source PRE_CAST/main/cancel/refund, guide/timeouts, input5/input3 release,
parallel owners/exchange/promotion and cached charge mechanics are implemented
with actual silence/control immunity dependencies.18 control+16 charge+12
parallel/cache cases pass. C/CAST_LIFECYCLE_IMPL2.md owns scope and limits.
No charge/parallel real kit or live allowlist is enabled. Authored work remains
pending a different reviewer. Root membership and all native gates persist.

Full implementer2-lifecycle-v1 PASS1660/1659/N1 with571 C/35 E and41 production hashes.
Retained database fingerprints match at entry; PostgreSQL running for the full.
Production/test selection frozen. Next source-ready work is control_reduce
initial duration/attribute retiming and owned-silence organic/tower integration;
continue directly after verification. No1B/2 switch while actionable C remains.

## Implementer 2 current continuation, 2026-10-23

**7K-1A ACTIVE, INCOMPLETE.** Incoming Sol1 sealed3521 files and independently
reviewed; full implementer2-incoming-review-v2 reproduces1601/1600/N1,512 C/35 E.
C/REVIEW_IMPLEMENTER2_SOL1.md records damage/payload/wire/registry review and
ARM64 registered-root scrutiny. Three independent probes reproduce required R1
observer-order/self-damage defects. Authored correction passes those probes.

Bound source module dispatch, actual recall TIME coroutine, source SpellCheck
and callback/error policies are implemented. A follow-up cross-match module
probe reproduced an ownership gap; guard added and ten dispatch cases pass.
C/CAST_DISPATCH_IMPL2.md records scope, source pins, failures and compatibility.
No partial QWER ability or new live allowlist is enabled.

Final full **implementer2-dispatch-order-v2 PASSES1614 run/1613 successful/N1
sole expected failure**,525 C/35 E, zero other regressions. All38 production
hashes match. Earlier v1 PASSES1613/1612/N1 is retained. Current-hash Captain
world witness passes; independent1/91 and owner-accepted0/91 unchanged.
Audit verifies866 incoming analysis Python files unchanged except the declared
runner addition. Retained rows match; PostgreSQL restored STOPPED/port closed,
ADB port closed. No reset, device/native probe/gateway, staging/commit/push,
delegation or Opus. Final database/service label implementer2-final-v1.

Authored correction/dispatch/ownership changes need a different reviewer; no
self-approval. Root chain is independently sound as a GX metadata candidate,
but bound production membership/consumer approval still blocks common_lv_up.
Next coherent C group: PRE_CAST/charge/main/cancel/refunds, parallel ownership
and actual source buff-effect/immunity integration. Original acceptance and
native/live gates remain binding. Do not move to1B/2 while actionable C remains.

## Previous Sol1 sequential execution, 2026-10-23

**7K-1A ACTIVE, INCOMPLETE.** The owner's latest policy replaces free switching.
Finish C's original acceptance requirements and required independent review/approvals,
then continue7K-1B and7K-2 automatically. Exact original requirements and remaining
gaps: ../phase7k1a-shared-core/ACCEPTANCE_CHECKLIST.md. WORKFLOW_ADDENDUM.md records
the policy without changing scope. No D/E production work was added in this batch.

Implemented two original C services in coherent batches, pending another reviewer:
generic wire packing and the named source hook registry. SOURCE_SERVICES_SOL1.md in C
owns details. Six wire,17 registry and one Captain custom-name cases are additive.
The two required shield string events now regenerate from their pinned helper.
Source tools regenerate both production JSON records. Actual recall uses source callback records and
refuses a missing/replaced damage-interruption handler before damage mutation.

Focused C512/512 passes, including the reproduced duplicate-priority adapter fix
and required Captain string-event subscription/unsubscription. Full v1 and v2 both
passed1600/1599/N1; final sol1-sequential-core-v3 PASSES1601/1600/N1,512 C/35 E,
zero other regressions. All37 scoped production hashes match.
Previous1577/1576/N1 and failed focused probes remain preserved. TEST_STATUS.md
owns final counts and hashes. A fresh current-hash Captain world witness passes;
independent/owner dispositions remain1/91 and0/91 respectively.

Independent review blocker: no different reviewer has reviewed Sol1's authored
corrections/payload/services or the registered-root candidate. No independent reviewer
is active in this session; no delegation was requested or performed. Do not treat
an author-run regression as review. This blocks acceptance, not other source-ready C
implementation. No native candidate was consumed or self-approved.

Next actionable C group remains coherent cast lifecycle: PRE_CAST/charge input,
pre/main/cancel/refund, parallel ownership, immunity and real module dispatch.
CAST_LIFECYCLE_CLOSURE_SOL1.md records the bytecode correction and newly traced
immunity dependency. Animation slots already separate NONE/SWITCH from NORMAL;
cast ownership is still missing. Default template1 has no membership timeout;
SpellEnd must delete it. Do not enable a partial QWER ability or relax PORTED_CODES.
Continued source tracing after the service full pinned24 immunity/effect/lifecycle
functions and checked AST threshold grouping with inspect_cast_immunity_sol1.py.
Level1 prevents the control-effect interruption branch, not every control effect;
explicit break_spell still wins. Actual control-buff/effect integration is required
alongside cast ownership; packet/membership-only implementation would be incomplete.
Other source gaps and exact native/live/review blockers remain in the checklist.

Incoming tests/tools/source pins and historical goldens are preserved. Registration
uses new register_c_v3.py; v2 remains unchanged. No device/gateway, reset, staging,
commit, push, delegation or Opus use. Retained database rows match at suite entry.
PostgreSQL restored STOPPED/port closed; retained rows still match. ADB stopped.
Service/database label: sol1-sequential-core-v3. Final documentation/source-inventory
audit/manifest label: sol1-sequential-docs-v1. No production changed after full v3.

## Earlier checkpoints, superseded by the current state above

Updated2026-10-23 by Sol1. **ACTIVE, INCOMPLETE.** One modifying implementer.
HEAD4109ce4, empty index; no staging/commit/push, delegation or Opus use.

## Current closure-first checkpoint

The owner's closure-first policy is recorded in WORKFLOW_ADDENDUM.md. Acceptance
assessment and scoreboard: CLOSURE_GAPS_SOL1.md. Original A/B/C/D/E scope is unchanged.

CONFIRMED incoming snapshot sealed before edits: sol1-closure-entry-v1.json,1005 files.
All33 production hashes in DeepSeek's latest record match. Independent full
sol1-closure-incoming-v1 reproduced1565 run/1564 successful/N1 only,476 C/35 E,
zero other failures/errors/skips/unexpected successes. Retained database row hashes
match database-sol1-handoff.json. PostgreSQL was stopped on entry and is restored STOPPED
after verification; retained row fingerprints match. No reset, device access or gateway launch.

Independent incoming review: ../phase7k1a-shared-core/REVIEW_SOL1_DEEPSEEK_SNAPSHOT.md,
SOUND WITH REQUIRED FIXES R1-R3. Three reproduced defects in post-damage publication:
lethal hero hits omitted; nonhero hits omitted attacker observers; event_real_damage
incorrectly reported HP lost after the immune floor. Sol1 corrected the branch/value
mapping. Six additive cases pass; inherited476 C and35 E pass. Full
sol1-review-corrections-v1 passed1571/1570/N1. Corrections await another reviewer
and are not self-approved.

Captain1001 K0 was revalidated before production edits with the unchanged actor/world
scenario and current production hashes. See ../phase7k2-roster-shell/K0_CAPTAIN_CURRENT_SOL1.md.
Independently verified integrations remain1/91; finally owner-accepted0/91 recorded.
Other90 complete K0 scenarios remain open, not represented by partial all91 fixtures.

Prioritization: review/fix existing dispatch and current K0 review came first. The next
candidate is common_lv_up activation, whose source is small but whose registered-root
native contract is still absent. The ARM64 AddUnit/root-constructor/getter chain is now
a GX candidate in ../phase7k0b-native-contracts/ROOT_METADATA_CANDIDATE_SOL1.md,
pending scrutiny before consumption. Cast lifecycle is the source-only alternative and
needs substantial implementation. No unrelated buff
or callback mechanism is selected without a named acceptance dependency.

All native gates remain: OD-A1 narrowly approved; OD-A1a, spl2 crash, C-SIGHT/C-TELEPORT,
bullets/displacement and other-hero geometry not approved. Parent-tile eight fixtures
remain candidates, not a broad contract. No skill/hero allowlist expansion or K1/K2.


## Source-payload checkpoint and next selection

CONFIRMED latest full sol1-source-payload-v1 PASSES1577/1576/N1,488 C/35 E,
zero other regressions. Supported actual spell and organic kit paths now publish
all13 source names, preserve source sub_type=None and carry the real cast identity.
Pre-shield, resolved and requested HP-reduction values remain distinct. Numeric
legacy producers still lack source context; source callback priority/expiry/error
semantics and pre-calculation hooks remain open. This coherent actual-spell payload
gap is implemented, awaiting review, not C completion. No allowlist changed.

A fresh current-tree Captain witness passes after the authored changes, pending
review; independent integration count stays1/91 on the reviewed incoming snapshot.
A registered-root metadata candidate now closes the missing static initialization
chain, but common_lv_up remains review-gated and no consumer is approved.

Next dependency-ready outcome selected: C's source cast lifecycle/eligibility group,
The source dependency inventory for PRE_CAST, charged/parallel ownership and immunity
is now complete in C/CAST_LIFECYCLE_CLOSURE_SOL1.md. Its bytecode check resolves a
malformed parallel ternary and failure restoration. Implementation is substantial
open work, not a completed group. Do not begin
another unrelated buff increment. First obtain a different review of this authored
payload group and root candidate where available; do not self-approve them.

Final restoration: PostgreSQL stopped/data retained; accounts/players/migrations match
entry. ADB stopped, no device/gateway used. Final audit/manifest label sol1-closure-final-v1;
all233 incoming analysis tests/tools checked unchanged except the declared runner.

## Historical Sol2 entry state, superseded by the checkpoint above

Resumed implementation at owner direction. C supported single-amount combined
attribute/shield buffs and actual source1007413-1007416 defense/shield rows. Ten new
cases passed; focused C461/461. Stacked combined buffs remained open/refused.
COMBINED_SHIELD_CONTRACT_SOL2.md owns bounds.

E new isolated kit-enabled damage/death/reward/scheduled-rebirth integration passed all91
source heroes. One new case with91 subcases. DAMAGE_LIFECYCLE_SOL2.md excludes normal
attacks, passives, native geometry, actor startup and full K0 acceptance.

Latest completed full sol2-combined-roster-v2 passed1539/1538/N1,461 C/24 E. Earlier
combined v1 retained1537/1535/N1 plus one unchanged synthetic-combination refusal, fixed
in production. The constant-power caster-level bonus increment passed9 new cases/focused
C470/470, including decoded organic Captain attack124 damage with actual source4001808
attack/penetration buff. Source10846104 defense and4001808 rows added; creation-level
snapshot retained. BUFF_LEVEL_BONUS_CONTRACT_SOL2.md owns bounds.

Independent incoming Sol1 review remained SOUND WITH REQUIRED FIX R1, sealed669 files,
full1494/1493/N1. Captain1001 K0 integration independently verified1/91 on the unchanged
incoming snapshot; final owner acceptance pending.

## Historical Sol1 entry state

Latest completed full sol1-organic-attributes-v1: 1494 run/1493 successful/N1 sole
expected failure,420 C and22 E. Implemented internally: all91 source pre-passive birth
packets, world-backed Captain actor/selection245/246 creation, source active learning
chains, auto-slot switches, charge recovery and cooldown-modifier integration. Organic
Captain100101 hits reuse the existing source kit damage pipeline. Default QWER switching
and neutral timed return implemented. All Sol1 work awaited independent review.

## Previous verified checkpoints (retained)

sol1-dead-buff-v1 1456/1455/N1 (394 C/10 E); sol1-callback-k0-v1 1451/1450/N1 (389 C/10 E);
sol2-native-periodic-seal-v3 1528/1527/N1 (451 C/23 E); sol2-combined-roster-v2
1539/1538/N1 (461 C/24 E); sol2-level-bonus-v1 1548/1547/N1 (470 C/24 E);
sol2-roster-actor-world-v1 1552/1551/N1 (470 C/28 E). All records and their private logs
are preserved unchanged.

## Control duration and producer continuation (implementer2)

CONFIRMED source: hostile control-duration scaling, explicit ignore, friendly initial exemption,
attribute retiming and original maximum restoration are implemented on neutral clocks.
13 duration cases and four organic attack/ownership cases pass. Four reproduced lifecycle
boundary defects are fixed and pass; failed SpellCheck now retains its source allocated GUID.
The original unaccepted dispatcher assertion is preserved with a hash-guarded successor.
Current full `implementer2-duration-v1` is RUNNING: selected592 C/35 E and41 production hashes.
The preceding full `implementer2-lifecycle-v1` passed1660/1659/N1, but predates these changes.
No native/device evidence tier was rerun. All authored changes remain pending independent review.
PostgreSQL remains running for regression work; retained data is not reset.
Continue immediately into source pre/during-damage events after this verification.

## Verified duration checkpoint and late-damage continuation

Full implementer2-duration-v1 PASSED1681 run/1680 successful/N1 only,592 C/35 E,
41 production hashes. Zero other failures/errors/skips/unexpected successes.
Retained rows match; secret audit passes965 scanned files, no secret hits,866
incoming analysis Python files unchanged except declared runner selection.
PostgreSQL stays running for continuing regression work; no device/native rerun.
Two extra decoded tower attack/ownership cases pass outside that full selection.
Three pinned source late-damage stages now pass ten focused cases: post-resistance
observer, final attacker ratio list and reductions before shields. ADDITION behavior,
first-target flag, shield spending, payload/order and exception policy are covered.
The initial probes reproduced unsupported stages. All authored code remains pending
another reviewer. Current full predates late-damage code. Continue source-ready C.

Current full implementer2-late-damage-v1 RUNNING:608 C/35 E,41 production hashes.
C/DAMAGE_STAGES_IMPL2.md owns three implemented late stages and decoded100101
integration,14 source/mechanism cases plus two tower cases. Production/selection
held fixed. The last completed full remains1681/1680/N1 (duration-v1).
Next source-ready gap: ON_BEFORE_DEAL_DAMAGE veto before immunity/critical/shields.
Authored work is pending a different reviewer; no self-approval or milestone closure.

## Pre-defense verification and immediate health-stage continuation

Latest completed full implementer2-late-damage-v1 PASSED1697/1696/N1 only,
608 C/35 E. Early veto, post-absorption and pre-defense callbacks now add23
passing source cases; focused current631/631 passes. First focused pass had
one generated fixture NameError, fixed; stage-skipping assertions now record
visits outside the source exception boundary. Four guarded unaccepted-test
successors preserve all incoming files and retain other refusal assertions.
Full implementer2-predefense-v1 RUNNING with631 C/35 E,41 production hashes.
Current production/selection held fixed. Health/fatal source callbacks are next:
nine new unselected probes reproduce seven unsupported-stage errors; two pass.
No native/device evidence tier rerun. No approval, no source scope reduction.

## Source health/fatal callbacks implemented, pending review

Full implementer2-predefense-v1 PASSED1720 run/1719 successful/N1 sole expected
failure,631 C/35 E. Audit passed994 scanned files, no secret hits or incoming
analysis drift; retained database rows match. Health-calculation ratios and fatal
proxy vetoes now pass11 source cases plus two decoded organic integration cases.
They suppress post-observers, timestamps, stats, vision and death queue; earlier
source vampire cure remains intact. Amplified reductions recheck existing fatal
state safeguards. Raw/opaque proxy flags and numeric missing-context guards remain.
Focused current644/644 passes. Full implementer2-health-v1 is selected next,
644 C/35 E,41 production hashes. Next acceptance gap is complete source DOT/debuff/
notification/vision/options context; no new module/native/live allowlist is enabled.
Authored code remains pending a different reviewer. No milestone self-approval.

## Usage-limit checkpoint, final continuation state

Owner reports1% usage remaining. All implementation remains unapproved by its author.
Latest completed full predefense-v1:1720 run/1719 successful/N1 only,631 C/35 E.
Health/fatal callbacks implemented in kit_damage.py/combat_damage.py;11 health cases
plus two additional decoded organic cases pass. Focused current644/644 passes.
Full implementer2-health-v1 is RUNNING,644 C/35 E,41 production hashes; do not
mistake prior1720 result for verification of health-stage production. Source/test
selection has stayed fixed since launch. Check tests-implementer2-health-v1.json
and private/full-/tools-/suite-implementer2-health-v1 logs for completion.

NEXT, NOT IMPLEMENTED: complete damage context/options. damage_context_source_impl2.py
and dot_rows_impl2.py generated pinned source records. test_damage_context_impl2.py
contains11 prepared cases, NOT selected in the running runner. The initial fixture
had a NameError; corrected. Meaningful before-v2 run:9 cases, one failure/six errors.
It reproduces actual passive100151 incorrectly emitting NotifyVisionBlown, unsupported
DOT and absent show_text/expose_vision/make_death/is_debuff/extra_info API options.
Two later added cases cover an actual literal DOT row and cure text delegation and
have not been rerun. Literal DOT extraction finds8 source rows and extracts1010041101;
it does not activate that buff, its module, or any hero. No production flag/options
implementation has been started. Remove is_dot refusal only with full flag propagation;
carry context through pre-defense/late/all-over/post observers, wire hit_flash/show_text,
vision exclusions and nonlethal preflight. Existing deal_cure already accepts show_text.

Current source stages implemented: early veto; before-make/before-take; before-mod-health;
final ratios; before-shield reductions; all-calc-over reductions; before-cal-health and
fatal proxy veto. Numeric missing-source context still refuses. Health veto skips later
stats/vision/death, but earlier vampire cure remains source-correct. Amplified health
ratios recheck existing fatal-state guards without reapplying the health floor.

Five guarded unaccepted-test successors are declared: dispatcher v2 plus damage v3,
core-corrections v3, damage-review sol1 v4, organic damage sol1 v2. Incoming866 analysis
Python files remain unchanged except declared runner edits. Generator fixture missing
match import was fixed; focused631 then644 passed. Callback skip probes record visits
outside source exception-catching, avoiding swallowed AssertionError false positives.

No native/device/gateway/ADB run, staging/commit/push, delegation or Opus. Root consumer,
native approvals, original-client proofs and independent review remain open.7K-1A is
ACTIVE, INCOMPLETE. No1B/2 switch. PostgreSQL was stopped at entry and remains running
for this regression pending final restoration; never reset. Update result/restoration
below when complete. Detailed evidence: CAST_LIFECYCLE_IMPL2.md, DAMAGE_STAGES_IMPL2.md.
