# Independent incoming review, implementer 2

2026-10-23. **SOUND WITH REQUIRED CORRECTIONS R1.** This reviews Sol1's
incoming work only. The reviewer's subsequent fixes and implementation are
pending a different reviewer. No milestone or owner acceptance follows.

## Snapshot and reproduction

CONFIRMED: `../phase7-autonomous-foundations/implementer2-entry-v1.json`
seals 3521 files at HEAD4109ce4 before production edits. Index empty.
Full `implementer2-incoming-review-v2` reproduces1601 run/1600 successful,
N1 sole expected failure,512 C/35 E, no other failures/errors/skips/unexpected
successes. The first sandboxed attempt could not access local TCP and produced
no accepted result; its private log is retained. The fresh second run used
local network access. Retained database fingerprints match at entry.

## Findings

- CONFIRMED: lethal/nonhero publication, exclusive ADDITION events, resolved
  damage versus HP-floor/overkill amounts,13 actual-spell arguments, source
  None subtype and organic cast identity match the pinned source within the
  documented domain. Numeric producers and pre-calculation stages remain open.
- CONFIRMED: generic wire derivation reproduces.625 opcode resolutions prove
  lookup, not receiver execution; four custom packers retain their owners.
  Packing precedes routing/journal mutation. No new gameplay support follows.
- CONFIRMED: named registry matches the pinned source's strict lazy expiry,
  reverse priority traversal, ordinary key snapshots, shared static kwargs,
  swallowing and duplicate-key quirks. Source error logging and the explicit
  UnsupportedCombat propagation policy are distinguished. Registered-hero
  bound cleanup and direct adapter compatibility are covered; arbitrary-unit
  cleanup/custom consumers remain open.17 incoming registry tests reproduce.
- **R1, CONFIRMED:** actual-spell observers see damage statistics, timestamps,
  combat status and NotifyHitedByHero already changed. Source DoModifyHealth
  calls _OnDamage before these updates. Self hits also incorrectly populate
  enemy-combat statistics, which both source statistic methods exclude.
  Three new probes fail on the incoming production tree and pass after the
  authored correction. The first probe fixture used an unregistered AI hook
  owner; that setup error and corrected three-failure reproduction are both
  preserved in private logs. No incoming test was changed.

Source references: post_damage_source_sol1.py/json plus hash-locked
gcore/components/statistic_comp.py, statisticMakeDamage/statisticTakeDamage.
The correction keeps legacy numeric ordering and defers source bookkeeping
until after both observer publications; self damage omits enemy bookkeeping.
This correction is **not independently approved** by its author.

## Native scrutiny

CONFIRMED: `verify_root_metadata_sol1.py --check` reproduces against the exact
ARM64 image. Read the exported wrapper, registry insertion, unit/base/root
constructors, mapper configuration and getter instructions, not ARMv7.
The tile0 constructor selects mapper+0x50; root ID+0xa8 is zero; registry-node
value+0x28 and unit parent+0x18 connect insertion to the getter. Duplicate
AddUnit rejection and missing/removed-unit zero remain distinct from membership.
Eight retained oracle cases/113 restoration checks are corroboration only.

The initialization chain is independently sound as a **GX metadata candidate**
under its stated successful-root-registration/no-mutation preconditions.
**No production consumer is approved:** the current server still lacks the
bound membership check specified by the proposal. Its heroes dictionary or
a zero getter alone must not be silently substituted for that check. No GB/GM,
positions, parenting mutations, movement, teleport or live-domain expansion.

## Remaining execution

7K-1A remains incomplete. Continue source lifecycle and module dispatch without
expanding PORTED_CODES to a partial ability. Root-dependent common_lv_up and
native-dependent charge/speed/geometry retain their gates. Full regression is
required again for authored production changes; author-run results are not review.
