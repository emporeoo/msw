# Neutral source cast lifecycle and control dependency

2026-10-23. **IMPLEMENTED MECHANISMS, PENDING INDEPENDENT REVIEW.**
7K-1A remains incomplete. No new complete ability, K0/K1/K2 or original-client
proof follows from these mechanism fixtures. Earlier implementer2 work remains
unreviewed by a different agent.

## Evidence and implementation

CONFIRMED pinned source: cast_lifecycle_inventory_sol1.json resolves the malformed
parallel ternary; cast_immunity_inventory_sol1.json distinguishes levels1/2/3.
extract_effects_impl2.py adds hash-gated StatePriorityProto, source silence rows
1011064/905350011, GUIDE126, templates1/21/56 and the relevant source functions.
The GUIDE row has no server add/delete handler; it uses the existing notify-only
buff path. Recovered source is read as AST/literals, never executed.

- PRE_CAST input5 supports source four-field and legacy two-field forms. Input3
  releases an existing charge; slot/ID validation, null resend and command ownership
  remain at the controller boundary. PORTED_CODES is unchanged.
- Start owns pre/main status, resource cost, amount consumption and conditional
  initial cooldown. Source offset, guide buff, channel bar and timeout at
  charge_time+300 are wired to the match clock. Tick-zero final-duration behavior
  is retained rather than corrected into invented behavior.
- Release removes guide/bar, switches immunity, invokes SpellMainCast directly
  and starts cooldown. Cancel uses distinct cancel/rebuild cooldown ratios and
  the recorded real-cost refund. Native speed keys and release target geometry
  remain refused; summoner/equipment charge cooldown sharing retains C-SIGHT.
- NORMAL/SWITCH/FAST owner mechanics, separate animation controls, exchange failure
  restoration, promotion with retained clock/events, death and close cleanup are
  implemented. The source inborn FastCastSpell route is still separate open work;
  direct FAST StartCastSpell fixtures do not prove that route.
- Cached PRE/release/cancel commands preserve their source first-cache-time field,
  start after the blocking foreground cast ends, and clear on interruption/death.
  Full AI/chase/cache producer coverage and original frame-phase parity remain open.
- Actual source silence buffs own Effect records, casting eligibility, interruption,
  callbacks and expiry. Template1 protects interruption without rejecting the buff;
  template56 suppresses effect action at level2; template21 rejects/dispels eligible
  debuffs at level3. Non-debuff reserved silence remains visible at level3. Owner
  keys merge by maximum and are removed independently. No membership expiry is
  invented from the duration parameter. Explicit break_spell overrides level1.

Source silence priority is zero. Its add action can still set active_effect_name;
the source priority refresh later clears that name because it skips zero-priority
entries. The effect itself remains present. Level3 transition may emit both removal
and parallel-effect cleanup notifications; no blanket deduplication is introduced.

Only owned silence is admitted through the source spell-damage path; opaque or
foreign effect state still refuses. Source control-duration counters and combat
entry bookkeeping are represented. Global effect events, complete achievement/
buff statistics and broader control handlers remain open, not completed behavior.
No arbitrary native knockup, displacement, selection, speed or other template is
enabled. Owned-silence organic attack integration now passes four cases, including detached-owner
and opaque-state refusal. Tower producer integration still needs an actual attack case.

## Verification and limitations

18 control,16 charge and12 parallel/cache cases pass. These include actual recall
interruption and real silence/guide rows, but charge/parallel module fixtures are
explicitly synthetic. They cannot establish a new hero or live skill. The initial
charge fixture inherited the recall SUMMONER type and hit the retained C-SIGHT
guard (12 errors). The fixture was corrected to an explicit QWER mechanism domain;
production also rejects such unsupported charge types before starting PRE_CAST.
No incoming test, accepted golden, source lock or tolerance changed.

The selected full regression is implementer2-lifecycle-v1 (571 C/35 E,41 production
hashes). Assignment1 TEST_STATUS.md owns its result and retained environment state.
Equal-deadline timer order and ordinary Python dictionary ordering retain their
previous INFERRED classification. Source reconstruction is not dedicated-server
parity. The source timing/refund mechanisms above are not a completed live ability.

## Immediate continuation

Finish the current full, then continue directly into control_reduce duration and
attribute-trigger behavior plus owned-silence organic/tower producer integration.
The source rescaling trigger resets the displayed maximum through max_duration_origin;
do not assume display maximum scales with remaining time. Keep live/native gates,
independent review and the original acceptance checklist intact.

## Duration and boundary follow-up

CONFIRMED source control duration is recorded by control_reduce_source_impl2_v2.json.
The first unaccepted record selected an ambiguous __init__; v2 explicitly selects Buff.__init__.
Both records remain on disk. No recovered source was executed.
Thirteen duration cases pass: hostile/friendly/no-spell, minimum/zero/fractional clocks,
explicit ignore, remaining-time retiming, old-zero bypass, deletion, callback and wire payload.
ResetBuffDuration restores max_duration_origin; this source behavior is retained.
Four boundary probes first failed and then passed: native preflight before movement/GUID or
old-cast interruption, main immunity preflight, and real failed-check cast GUID allocation.
The original dispatcher suite is unchanged; its guarded v2 changes only the obsolete
no-GUID-on-failed-check assertion on pinned _InitSpellById evidence.
Current full implementer2-duration-v1 is running with592 C/35 E and41 production hashes.
