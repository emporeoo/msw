# 7H-2 accepted-contract decision

The requested features contradict these accepted tests. Approval is required by the
owner's request, section 4, before changing or superseding their contracts.

Historical files, records, candidates and freezes will remain byte-identical.
The proposed 7H-2 runner will execute versioned replacement assertions for exactly
the conflicting cases, and report their original IDs and both source hashes.
Every other historical test will execute unchanged. No test will be silently omitted.

| Accepted test in `server/combat_gateway/tests/` | Proposed assertion |
|---|---|
| `test_phase7f2_attack.TargetTests.test_secondary_enemy_rejected_before_any_cast_effect` | A registered valid enemy inside the secondary fan receives physical damage with independent HP and attribution; outside, allied, dead and building units are excluded. |
| `test_phase7h1_hero_death.HeroDeathTests.test_repeat_hero_kill_is_refused_before_settlement` | After respawn, kill 2 pays the victim's subsequent bounty, no first-blood bonus, and another death/respawn cycle. |
| `test_phase7h1_hero_death.HeroDeathTests.test_scheduled_repeat_hero_kill_is_recorded_as_rejected` | A unique scheduled second event settles once, and duplicate event identity remains inert. This is mechanism-tier coverage only. |
| `test_phase7h1_hero_death.HeroDeathTests.test_assist_in_window_is_refused_before_settlement` | Recent damage grants assist statistics and source rewards, including a distant damager. |
| `test_phase7h1_hero_death.HeroDeathTests.test_nearby_ally_is_refused_before_settlement` | Proximity grants gold/EXP without a damaging-assist KDA credit; outside 103 does not. |

Soldier start/hit ranges and unsupported-caster mutations retain their accepted
assertions. Hero chase is added to the new hero path. Further collisions must be
reported explicitly and are outside this proposed five-case approval.

Production pin replacement is separately authorized by the owner's request, section 5.
The new manifest will record exact before/after hashes and reasons, while keeping the
7H-1 and older pin files intact. Existing solo-first-kill and soldier goldens must
still reproduce exactly. New scenarios get a distinct 7H-2 candidate.
