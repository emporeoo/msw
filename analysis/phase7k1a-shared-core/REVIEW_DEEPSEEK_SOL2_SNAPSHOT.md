# Independent review of the incoming Sol2 snapshot (DeepSeek rotation)

2026-10-23, DeepSeek. **SOUND WITH REQUIRED FIXES R1-R2** for the bounded
implemented domain. Assignment 1 and checkpoints C/D/E remain incomplete. This is
not the Phase 7P audit and consumed no Opus quota.

## Snapshot and reproduction

`analysis/phase7-autonomous-foundations/deepseek-incoming-entry-v1.json` seals866
files (all production, all four phase evidence folders, all assignment tooling) before
any DeepSeek edit. It pins the incoming full record `tests-sol2-roster-actor-world-v1.json`
(1552 run / 1551 successful / N1 sole expected failure, 470 C, 28 E).

Independent reproduction on that unchanged snapshot:

- focused C: `focused.py` 470/470, no failures/errors/skips.
- focused E: `unittest discover analysis/phase7k2-roster-shell -p test_roster*.py`
  28/28.
- fresh full `deepseek-incoming-review-v1`: **1552 run / 1551 successful / N1 sole
  expected failure**, 470 C / 28 E, zero other failures, errors, skips or unexpected
  successes.

The reported "still running" `sol2-level-bonus-v1` had in fact completed
(1548/1547/N1) and a later `sol2-roster-actor-world-v1` (1552/1551/N1) superseded it.
All33 pinned production hashes and both runner hashes match the current tree, so no
production drift occurred after the recorded run. The stale PROGRESS/TEST_STATUS
"RUNNING" wording is corrected in this rotation, not treated as a passing claim.

Source/bytecode regeneration re-verified read-only (no recovered Python executed):
`preadd_source_sol2.py --check`, `periodic_source_sol2.py --check`,
`combined_shield_source_sol2.py --check`, `level_bonus_source_sol2.py --check`,
`shield_source_sol2.py --check`, `shield_amount_source_sol2.py`, `buff_add_source_sol2.py`,
`coroutine_source_sol2.py`, `yield_branches_sol2.py`, `animation_source_sol2.py`,
`verify_cross_caster_sol2.py`, and the two parent-tile verifiers with `--check`.

## Findings

- CONFIRMED: refused coroutine tasks and every waiting ancestor are aborted without
  successful completion or later handle continuation; waits are cancelled, generators
  closed, callback bindings detached. Ordinary runtime exceptions keep the source
  log/remove behaviour and do not resume the waiting parent. `stop()` cleanup refusals
  propagate through the same abort path. This satisfies the incoming R1 correction and
  does not claim source exception parity.
- CONFIRMED: `AddBuffFromProto` ordering is reproduced — `ON_BEFORE_BUFF`, eligibility,
  `ON_BEFORE_ADDED_BUFF` with a mutable `extra_duration_list`, then existing-buff lookup.
  Lifetime uses the adjusted value while the new `Buff` display maximum is
  `max(adjusted, proto/caller)`, matching `Buff.__init__`. Refresh keeps the original
  display maximum, zero adjusted creation installs no timer and zero refresh retains the
  old timer. `CheckCanAddBuff` dead-hero timed/nonreserved refusal is honoured.
- CONFIRMED: source100130 periodic lifecycle — no first frame, 5000 ms waits,
  normal1000 ms expiry before the first tick, buff-target zero health cure through
  `KitDamage`, local `on_tick_callback` with source truthiness for both the callback and
  its arguments, refresh does not start a second coroutine, and delete/death are
  observed at the next wake. Recovered source `_Yield_BuffCbEvent_TICK` matches the
  ported control flow including the always-again wait after a deleting callback.
- CONFIRMED: shield ownership/absorption matches `_CalcVictimShield` — typed order
  (PHY/MGC, then ALL, then SHUIJING), newest-first within a type, strict
  `attr_value > damage` split so equality fully consumes and releases, `NO_AGAINST`
  never consumed, preview then once-only commit. `DelBuffShields` ordering
  (`ON_SHIELD_BREAK` before `DelBuffFromUnit`) is reproduced and verified by probe.
- CONFIRMED: combined attribute+shield buffs apply attributes before shield creation,
  refresh retains spent shield and existing attributes, and deletion removes the
  remaining defence. Stacked combined buffs are refused before mutation, which is the
  documented open-work boundary rather than a coverage waiver.
- CONFIRMED: constant-power caster-level bonuses. `Buff.__init__` starts
  `param_on_calc_mod` empty, `ModifyBuffAttr` adds
  `diff_amount * value + extra_value) * py_arg * ratio` plus the `CalcTotalBonus`
  append value, and `CalcAttackerDamage` caches LV at key110. The port's
  `level * power` snapshot is the same arithmetic for source110 with a literal power.
- CONFIRMED: E roster work is bounded as documented — internal/default-off all91
  templates, actor/world construction for an explicitly selected member, source
  learning/equipment scenario, and the all91 kit-enabled damage/death/reward/scheduled
  rebirth fixture. None of this is K0 acceptance.
- CONFIRMED: parent-tile evidence is a finite-fixture GX **candidate** only. Both
  verifiers reproduce, the8 frozen cases match, repetitions are identical, every False
  return has the forecast explanation, and the static export records the
  root0/missing0 conflation. No consumer contract is approved and none was applied.

### R1: source `_Yield_BuffCbEvent_TICK` uses a unit-bound wait for buff 100130

CONFIRMED on the sealed production: `_Yield_BuffCbEvent_TICK` computes
`need_slow = buff.proto.get('regionslow_effect', 0) != SlowRegionEffectType.NO_SLOW`
and yields `unit.YieldTime(event_cd)` when that is true, otherwise the bare integer.
Source100130 has no `regionslow_effect` row, so `need_slow` is **true** and the
recovered source path is the `BIND_UNIT` list yield, not the neutral numeric wait.
`unit.YieldTime` returns `[interval * self.time_scaling, onAddYieldTimer, onRemoveYieldTimer]`,
i.e. a scaled wait that also registers/unregisters itself in `bind_yields_dict`.

The ported `kit_buff_callbacks.apply` yields the neutral integer `5000`
unconditionally, and `COROUTINE_CONTRACT_SOL2.md` explicitly refuses
`BIND_UNIT`/scaled waits. The behaviour is therefore numerically equal only while
`time_scaling == 1`, and the two side effects (`onAddYieldTimer`/`onRemoveYieldTimer`
registration) are absent. The contract text calls the yielded `event_cd` neutral and
states the next wait is scheduled "as the source's yielded event_cd does", which
overstates the fidelity of this branch.

Required correction: do not present the periodic wait as a neutral int while the source
selects the unit-bound branch. Either implement the bounded `BIND_UNIT` wait for a
`time_scaling == 1` unit (preserving the registration side effects and refusing any
non-neutral `time_rate`/`time_scaling`/`buff_update_scale`), or explicitly document the
substitution as an INFERRED approximation with the exact conditions under which it is
equivalent, plus a refusal when the unit clock is not neutral. `_buff_clock` already
refuses non-neutral clocks, so the remaining defect is the unsupported-branch claim and
the missing registration side effects, not a numerically wrong delay in the supported
domain.

### R2: stale handoff records assert a regression is still running

CONFIRMED: `PROGRESS.md`, `TEST_STATUS.md`, `REVIEW_PACKAGE.md`, `PLAN.md` and
`SOL2_REVIEW_HANDOFF.md` all state that `sol2-combined-roster-v2` /
`sol2-level-bonus-v1` were RUNNING with production frozen. Both completed, and a later
`sol2-roster-actor-world-v1` (1552/1551/N1) also completed. `HANDOFF.md` additionally
contains an invalid UTF-8 byte (0xA7 for `§`) at the end of its final paragraph, so the
project's canonical state file cannot be read as UTF-8 text.

Required correction: rewrite the current-state sections to the verified counts, keep the
historical records intact, and repair the `HANDOFF.md` encoding. No historical result,
test, golden or tolerance may change.

## Limits and review debt

UNKNOWN: original dedicated-server parity, arbitrary callback recovery, source Python2
equal-priority ordering, and complete gameplay outside the documented domain. Scaled
unit-bound coroutine waits, conditional shields, attribute amount hooks, general add
hooks, PRE_CAST/charged/parallel/immune casting, default module dispatch, passive
activation, projectiles/guided/accelerated bullets, displacement, C-SIGHT, C-TELEPORT,
the spl2 crash path and all90 remaining complete K0 scenarios stay open.

The all91 damage fixture is service-level integration in an isolated two-hero match; it
is not an original-client run, not world actor startup for those90 heroes, and not K0
acceptance. Captain America's incoming independent K0 disposition remains1/91 on its
sealed snapshot; final owner acceptance is still pending.

Nothing in this review approves a new native contract, geometry bound, GM primitive,
live allowlist entry or coverage reduction. OD-A1 optionA remains the only live
approval; OD-A1a stays unapproved. No staging, commit, push, delegation or Opus use.

## Verdict

The incoming Sol2 implementation is **sound within its documented bounds** for coroutine
refusal lifecycle, pre-add publication/duration arithmetic, the source100130 periodic
lifecycle, owned and combined shields, cross-caster replacement, constant-power
caster-level bonuses and the bounded E roster fixtures. Two fixes are required before
this rotation's own changes can build on it: R1 (unit-bound periodic wait fidelity) and
R2 (stale/invalid handoff records). Everything DeepSeek authors after this seal is
**PENDING** another agent's independent review.
