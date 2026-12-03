# Constant-power caster-level attribute bonuses

Sol2 implementation candidate, 2026-10-23. PENDING independent review.

CONFIRMED recovered source: Buff.__init__ starts param_on_calc_mod as an empty dictionary.
ModifyBuffAttr passes it as both assign_param and used_param to CalcTotalBonus.
CalcAttackerDamage caches caster LV at key110; subsequent modifications reuse it.
Flat attr values and extra_value use AttrProto.py_arg, then the bonus is added separately.
Original dedicated-server parity is UNKNOWN. level_bonus_source_sol2.py pins the actual
Buff constructor by class and the arithmetic/lifecycle functions, and extracts actual
source10846104 and4001808 rows as data without executing recovered Python.

The port permits only self_bonus rows with literal source110 and finite constant powers.
Powers can be numeric literals or lambdas with literal numeric bodies. Source10846104
adds40+4*creation_level armor and magic resistance. Source4001808 adds30+3*creation_level
attack damage,40+3*creation_level physical penetration and a120+35*creation_level shield.
Existing stored attribute deltas retain the level snapshot through growth, manual
amount changes, refresh, deletion and cross-caster replacement. Current-level growth
still changes the hero's base attributes separately. No recovered source runs on host.

General source bonuses, target bonuses, varying power lambdas and bonus-dependent
attribute callbacks remain refused. This bounded representation does not claim a general
CalcTotalBonus snapshot implementation. In particular, _CalSubtypeDamage has different
cache-key behavior for other bonus sources; do not extrapolate LV behavior to those.
Existing speed/range/control, scaled-clock, callback and combined-stack gates remain.

Nine tests cover source/runtime equality, level1 and18 application, refresh/expiry after
level-up, explicit stack deltas, cross-caster replacement, reserved death/manual cleanup,
unsupported configurations and a decoded Captain489 organic attack. The explicit stack
fixture changes only the test's attribute-only prototype max_amount. Actual10846104
remains single-amount. The reserved shield buff remains refused if configured to stack.

The organic fixture applies an actual source buff via the shared service; it is not an
item activation or a complete new hero skill. At level1 its+33 attack and+43 penetration
produce a124-damage animation hit against the historical79-armor target. No new native
selection, trajectory, original-client skill, item activation or live route is implied.

Development corrected a new-test misidentification of AttrProto1020: it is physical
penetration, not magic resistance. The source-derived production row was unchanged;
the corrected organic expectation includes penetration. An earlier source candidate
containing atk_distance was excluded because that consumer remains gated. Initial
missing-data failures and the erroneous new expectations remain in private logs.
