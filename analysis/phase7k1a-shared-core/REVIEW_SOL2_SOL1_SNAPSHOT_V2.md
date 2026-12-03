# Independent incoming Sol1 review

2026-10-23, Sol2. **SOUND WITH REQUIRED FIX R1** within the described implemented
domain. This reviews incoming Sol1 work, not subsequent Sol2 corrections or Phase7P.

## Stable snapshot

`sol2-sol1-review-entry-v2.json` seals669 incoming public/production files before
production edits. HEAD4109ce4871a79ea416a215f3eb068b509876b126; index empty.
Assignment audit `sol2-incoming-stable-v1` passes661 files and115 incoming tests/tools,
with no historical drift, secret hits or binaries. Existing retained PostgreSQL was
stopped; starting it required sandbox escalation. Retained rows match the prior handoff
in `database-sol2-incoming-entry-v2.json`. No gateways or devices were started.

Fresh full regression `sol2-incoming-review-v3` passes1494 run/1493 successful/N1 sole
expected failure,420 C and22 E, with zero other failures/errors/skips/unexpected successes.
The earlier v2 attempt could
not reach loopback PostgreSQL in the sandbox, produced no completed suite record and
is preserved in the private log. It is not a gameplay regression or a passing run.

## Source and implementation assessment

- CONFIRMED: birth extraction reads hash-gated literals and packing functions, preserves
  protected initial resources and unscaled max_res, and reproduces legacy packets. The
  internal isolated-world flag joins actual actor/selection245/246 construction to the
  same roster-backed combat state; it does not expand a live selection allowlist.
- CONFIRMED: active learning follows source next-learn/switch registries, retimes known
  charge cooldowns and retains learning-only cast refusal. Full module learning callbacks
  and passive activation are explicitly absent. Source distances use the represented
  modifier arithmetic and private109 notification without enabling new geometry.
- CONFIRMED: default one-step QWER switching follows source record, cooldown-copy,
  switch_gcd, timed-return and upgraded-ID rules. Neutral return during death is consistent
  with source death retaining the yield component. Custom depth/override and passive or
  attack switching remain outside this API. Event error policy is explicitly bounded.
- CONFIRMED: organic100101 hits retain prior target selection and route the cast context
  through the existing source damage arithmetic, shields, critical wire flag, primary
  lifesteal and secondary NORMAL_RANGE suppression. Kits-off paths and soldier/tower
  numeric restrictions remain. No new native domain or dedicated-server parity follows.
- CONFIRMED: the dead-hero guard checks positive proto duration and reserve-on-death
  before buff creation/refresh. Zero-proto-duration and reserved branches remain distinct.
- CONFIRMED: animation/body coverage refusals now propagate, but the coroutine correction
  is incomplete as R1 shows. Ordinary exception behavior is a separate source contract.

Source review used the existing pinned read-only source view, including spellUpgrade,
_spellUpgradeSwitchSpell, spellSwitchSlot, _spellSwitchBack, SwitchSpell,
_WaitForCancelSwitch, CalcSpellCrit, CalcAttackerVamp and AddBuffFromProto. Recovered
Python was read as text/data, never executed. Source regeneration and historical
integration checks are included in the full runner.

## R1: refused coroutine lifecycle remains resumable

CONFIRMED: five independent additive cases in
`test_coroutine_refusal_lifecycle_sol2.py` fail against the sealed incoming production.
Raw result: `private/coroutine-refusal-incoming-sol2-v1.txt`,5 run/5 failures.

1. Scaled yields and invalid numeric delays raise outside the body exception guard,
   retaining the task in the active registry and its suspended generator.
2. A delayed child body refusal removes the child task but retains the parent binding.
   Calling immediate on that failed child reaches StopIteration and resumes the parent.
3. stop catches UnsupportedCombat from generator cleanup as an ordinary exception and
   can run the waiting parent's continuation.

Required correction: terminate and detach a refused task and affected waiting chain,
cancel owned waits, prevent later handle resumption and propagate cancellation refusals.
Never mark these tasks successfully completed. Preserve ordinary source exception
behavior. This is the existing INFERRED replacement-server coverage policy, not recovered
dedicated-server exception parity. Any Sol2 correction needs another reviewer.

## K0 assessment and limits

The incoming CaptainWorld scenario covers the master K0 integration checklist: actual
world birth, max-level growth, source learning, EQ1 buy/sell, decoded ordinary attack,
health regeneration, genuine tower-caused death and scheduled respawn. Position/EXP
fixtures are disclosed. Type0 correctly does not regenerate mana. It checks rejected
attack results and teardown. Full regression and the fresh unchanged-snapshot witness
`../phase7k2-roster-shell/captain-world-sol2-independent-incoming-v2.json` pass, with
2 attack hits, death19466ms and reborn59266ms. **Captain1001 K0 integration is independently
verified on this sealed snapshot,1/91.** The witness tool's pending label is preserved;
this review supplies its separate independent disposition. R1 is not exercised by this
scenario and remains mandatory open work. This is an integration tier, never K1/K2 or
original-client combat proof or final owner acceptance. Other90 K0 scenarios remain open.

UNKNOWN: original dedicated-server parity, complete callbacks/passives, unported kits,
native bullet/displacement/sight/teleport domains and genuine damaging-client ability.
OD-A1a and all existing native owner gates remain unchanged. No native or device probe
was rerun. Assignment1 remains incomplete.
