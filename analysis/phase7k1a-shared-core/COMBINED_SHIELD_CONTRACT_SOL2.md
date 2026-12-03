# Single-amount combined attribute and shield buffs

Sol2 implementation candidate, 2026-10-23. PENDING independent review.
Assignment 1 remains incomplete.

CONFIRMED recovered source: AddBuffFromProto applies attributes before shield creation.
Refresh retains the existing attributes and spent shield. CalcVictimShield computes
damage before DelBuffShields publishes ON_SHIELD_BREAK and deletes the owning buff.
DelBuffFromUnit removes the remaining attributes and timers. Original dedicated-server
parity is UNKNOWN. combined_shield_source_sol2.py reproduces function fingerprints and
actual source1007413-1007416 literals without executing recovered code.

This increment permits a single-amount buff containing both represented attributes and
a shield, with both modules declared. Existing attribute preflights, neutral-clock,
ownership, conditional-shield and lifecycle-hook restrictions still apply. New literal
rows are armor/magic-resistance buffs with a caster-max-health shield. Loading these rows
does not port the corresponding hero spell or expose a new live cast.

Stacked combined buffs remain refused before mutation. Source partial shield-stack loss
changes buff.amount directly without removing attribute stacks. Supporting it requires
separate lifecycle accounting, rather than treating remaining effect count as a normal
ModifyBuffAmount call. This is open work, not an accepted coverage reduction.

Ten tests cover exact source rows, all four ranks, physical absorption with the
increased armor, spent-shield refresh, expiry, break callback ordering and full cleanup,
cross-caster replacement, death, stacked refusal and replication. The first source-row
run failed because the four rows were absent. After implementation those cases pass.
The first wider run found an existing synthetic combined-shield refusal; preserve that
test and require explicit shield-module declaration for a combined configuration. This
extra declaration check is a bounded replacement-server refusal policy, not a claim
that the recovered AddBuffFromProto itself checks that list.

Native/device experiments are not part of this increment. Parent-tile evidence remains
pending independent scrutiny, existing native approvals unchanged. Current regression
results belong in TEST_STATUS.md and PROGRESS.md.
