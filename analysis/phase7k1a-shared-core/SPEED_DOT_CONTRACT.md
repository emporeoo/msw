# Two speed-dependent periodic DOT rows

2026-10-24. VERIFIED WITHIN THE DOCUMENTED BOUNDS. Separate review SOUND
(REVIEW_SPEED_DOT.md),94 focused +12 adversarial probes. Full speed-dot-review-v1
PASS1869/1868/N1,780 C/35 E,47 production hashes. This is one
remaining 7K-1A damage/buff service group, not milestone or hero-content acceptance.

CONFIRMED source: `speed_dot_source.py` extracts the two rows previously listed as
blocked by `dot_callback_source_c3.json`, 1010041101/1010041201. They have -0.35
speed pct, 1500 ms lifetime, immediate-first 300 ms periodic physical DOT, and
0.2/0.3 times current attacker attack damage. The original six-row data, extractor,
tests and prior results stay byte-identical. A separate production data file adds
the two rows; a guarded successor inherits every original DOT case and overrides
only its obsolete unloaded-speed assertion. No hero module or live cast is added.

CONFIRMED source bookkeeping: `ModifyBuffAttr` calls
`buffUpdateReduceSpeedCount(is_add, diff_amount)` when the calculated attribute
name is speed and its delta is negative, before `ModUnitAttr`. The counter starts
at zero and counts amounts even when the speed-reduction mutex masks their effect.
Creation, amount delta/zero deletion, replacement, expiry and death use that same
ordering. No slow count is inferred from net movement speed.

Speed uses the separately reviewed human lane consumer and unchanged native speed
evidence. Source arithmetic and bookkeeping are separate from measured GX movement.
Other native domains, AI movers, non-neutral clocks, original-client gameplay,
general damping buffs and owner approvals remain unchanged.

The initial focused failure was a fixture missing `movement.direction`, needed by
the accepted death path. Its log is retained; the completed fixture passes.
23 focused cases cover original DOT behavior and source row regeneration, both
new rows through expiry without a final hit, replacement phase, refresh, debuff
veto, consumer refusal, death cleanup, amount changes and masked slow counts.
