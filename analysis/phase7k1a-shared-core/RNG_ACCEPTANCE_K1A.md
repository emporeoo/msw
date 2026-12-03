# Seeded RNG service and required C consumer audit

2026-10-24. Independently reviewed; two defects found and corrected. See
REVIEW_RNG_ACCEPTANCE_K1A.md. No new RNG policy, geometry primitive, module or live
allowlist.

CONFIRMED AST/data inventory: nine recovered RandomSystem functions comprise six
draw/collection APIs and initialization, Release and seed. MatchRandom implements
RollChance/Choice/Sample/Shuffle/RandInt/Uniform using the pinned Python2 collection
algorithms and its replacement-server integer-seed stream. Initialization fixes
one unsigned seed; reseeding is deliberately unexposed and changing an attached
seed refuses. Core teardown cancels owned consumers. Standalone RNG invalidation
is not implemented or claimed. Original seed and dedicated-server parity UNKNOWN.

The ten original primary/helper C checklists contain no direct random calls.
Six system modules and damage_action are separately inventoried. Draw owners:
CalcSpellCrit, DealDamage, Action_DealCure and SelectOneTarget RANDOM. The source
_CheckCanDodge helper stays unported/refused; DamageIsDodge uses module random
only in autocard, outside this Phase7 map. RANDOM selection remains unported and
does not occur in the ten original C scripts. This audit does not complete those
unported consumers or reduce their acceptance obligations.

The action inventory exposed a concrete supported-option defect: Action_DealCure
adds extra_info.extra_crit to caster.crit before its shared action-wide roll.
Incoming direct cure rejected the metadata argument. The port now carries the
metadata into direct cure and adds the source bonus without clamping or reseeding.
An empty target list still returns before metadata access/draw. No accepted test or
frozen evidence changed.

CONFIRMED source boundary (review R2): Action_DealDamage dispatches to Action_DealCure
without forwarding extra_info (0e910edd.py:10), and only Action_DealCure reads it
(0e910edd.py:128,136). The one recovered producer, e28b19dd.py:35, calls
Action_DealCure directly. The incoming claim that the bonus survives
cure-through-damage was therefore a superset, not source parity; the dispatch no
longer forwards the metadata and the unaccepted fixture was re-based onto source.

Eleven new cases cover the source census, six API/lifecycle dispositions, one
seeded stream spanning collection operations, actual100101 damage, actual100121
cure and an explicitly synthetic critical-cure flag, shared critical packets,
immunity/prerolled/forced draw boundaries, collection collision accounting,
teardown, positive/negative extra_crit and empty-target ordering. The independent
seed0 float trace predicts all collection choices and the next draw after combat.
The critical-cure override is branch coverage, not a claim about actual100121.

Before the cure correction:11 tests, one failure/two errors, preserved privately.
After correction:11/11 pass. The earlier accepted13 hit-accounting cases and all
existing C tests remain selected unchanged. New source record pins the original
ten checklists, source functions/call sites, Python2 library and runtime consumers.
No recovered code is executed as host code. Remaining module/native/client tiers
are independent requirements; passing this audit cannot close7K-1A.

Final verification: fresh full `rng-review-corrections-v2` PASSES 1900 run / 1899
successful / N1 sole expected failure, 811 C / 35 E, 47 production hashes, zero other
failures, errors, skips or unexpected successes.

