# Owner decision: required 7I-2 behavior versus historical byte seals

The supplied prompt requires new protection notices and fountain healing, but also
byte-identical historical golden replays and zero new historical supersession. The
owner has authorized only the additional 7I-1 map-spell defence assertion replacement.
That authorization does not cover the conflict below. No historical file is edited.

## Concrete implementation and verification

Baseline: 759 run / 758 successful / N1 only, real PostgreSQL,
`tests-baseline-1.json`. Accepted 7I-1 implementation pins v5 and all 1,700 historical
paths verified. Its four tower goldens still reproduce in the map-spell impact probe.

`tests-development-1.json`: 781 run, 20 failure entries (including subtests), N1
expected, no errors/skips/unexpected successes. One failure was a genuine bounded
API regression: kill_tower had accepted a base. It is repaired with a separate
kill_base lifecycle entry point; the old rejection test now passes unchanged.
All 22 new 7I-2 tests plus that historical rejection test pass (23/23).
The remaining historical conflicts are eight methods, 19 failure entries:

| Historical method | Why the old assumption changes |
|---|---|
| test_frame_loop.FrameLoopTests.test_gameplay_snapshot_cadence_and_frames_independent_of_capture_history | intro has 32 rather than 6 frames: 16 source immunity notices plus 10 map-well statuses |
| test_phase7g2a_runtime.JournalTests.test_single_session_frames_match_the_sealed_prechange_bytes | source-required 669/408 traffic, changed GUID allocations for protection buffs, and fountain health/resource effects in the existing full-world scenarios |
| test_phase7g2a_runtime.JournalTests.test_paired_frames_match_the_sealed_prechange_bytes | same new map behavior in paired worlds and both recipients; 13 scenario/recipient failure entries across the two methods |
| test_phase7g2a_runtime.OwnershipTests.test_recipient_scope_is_not_shared_between_two_humans | old assertion permits only sync/position packets; source map-well 408 is ALL-scoped and immunity is global |
| test_phase7g2b_economy.RegenTests.test_partial_health_uses_delta_over_5000 | damaged hero is standing in its own well, now gains the required 10% heal as well as passive regeneration |
| test_phase7g2b_economy.RegenTests.test_death_energy_caps_regen | same fixture coupling; old passive-only expected health excludes well healing |
| test_phase7g2b_economy.RegenTests.test_mana_and_energy_regenerate | own-well mana regeneration now includes the explicit map-trigger .1 max-mana cure |
| test_phase7g2b_economy.RegenTests.test_regen_emits_no_notifications | passive regeneration remains silent, but the newly required well path sends 255/259/256 |

All method names above have prefix `server.combat_gateway.tests.`. Exact failure
IDs and original output remain in the labelled JSON/private log. The separate sealed
golden replay also refuses: `single_intro` has 54 versus 28 frames. This is an actual
byte-replay failure, not a proposed reinterpretation of a passing acceptance record.

## Bounded proposal, not applied

Authorize eight further versioned method replacements and versioned successor
records for the affected 7G-2B 15-scenario stream seal. Preserve every historical
test, golden, oracle and pin byte-identically. Keep the five 7H-2 replacements and
the one already authorized defence replacement unchanged.

The replacement tests should isolate passive-regen checks outside the well and
retain their exact old arithmetic, while separate well tests check source timing,
amounts and wire form. New stream assertions must independently account for every
source-required 669/670/408/255/259/256 addition and protection-buff GUID allocation.
They must retain movement, clock, lifecycle, damage, salary and recipient checks.
No blanket opcode filtering, tolerance relaxation, dropped scenarios or rewriting
accepted results. A source-derived candidate seal needs independent review before
owner acceptance. This changes the supplied prompt's historical-golden success gate;
only the owner can authorize it.

Alternative: stop at the current scoped, unaccepted implementation candidate and
keep the original constraints. Removing required protection/healing from production,
starting them only after arbitrary test-dependent timing, detecting historical test
IDs, or suppressing their packets to reproduce old seals would hide the new behavior
and is not a valid fix.

No original-client run has started. The full historical acceptance gate must be
resolved before treating the candidate as ready for live acceptance or Opus review.
