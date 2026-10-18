# Phase 7H-1 — scoping addendum (owner re-scope after independent review)

[SCOPING.md](SCOPING.md) stays frozen. This addendum records the owner's decision of
2026-10-18 on [FINAL_REVIEW.md](FINAL_REVIEW.md) F2–F4. It also corrects the frozen
justifications without rewriting them.

## Decision

**Re-scope + follow-up (owner-approved).** 7H-1 closes as the hero death, hero-kill reward
and respawn **core**:

- a controlled, source-backed type-7 trigger through the production damage path;
- one solo first-blood kill per match;
- no hero assists.

The following move to a named follow-up milestone, proposed as **7H-2**:

- organic hero-target attack (the 7F-2 caster/target generalisation, including the
  secondary-swing multi-victim damage and chase);
- hero assists and multi-recipient shares;
- repeat kills (kill #2 needs combo state only; kill #3 and later also need
  `phase_500_2` combat status);
- the master-scope visual reborn proof through organic play.

7H-1 still needs the original-client run (F9) before closure.

## Corrected justifications (replace the frozen reasons)

| Frozen claim | Correction |
|---|---|
| Organic hero melee "would require AI movement (7M) and tower/building combat (7I-1)" (§3.1) | Neither is a dependency. The bots are idle and towers are inert in this baseline. The real blockers are project-internal: `basic_attack.validate` pins the 4039 fixture, `_isolation` refuses the clustered enemy heroes inside the secondary-swing radius, and chase is unsupported. |
| A second kill "needs the streak/combat-status state machine (`cur_kill_count > 2` reads `enter_combat_status`)" (§3.3) | Kill #2 does not read `enter_combat_status`. It needs combo state (`combo_kill_count`, `last_kill_tick`, `DOUBLE_KILL_INTERVAL`), `NORMAL_KILL`/`DOUBLE_KILL`, no first-blood bonus, and bounty row 1 for a re-killed victim. Only kill #3 and later need combat status. |
| "Human hero death (7I-1)" (§3.3) | The master scope proves human death in 7I-1 *by a tower*; that is a sequencing choice. The source prerequisites are an enemy attacker context, dead-state movement/command gating, the main-unit death-replay path and camera reset on 247. |
| Scenario 9: "salary output precedes the death output" (§9) | The approved 7G-2B policy is the opposite: the death drain runs before regen/salary/235, and kill EXP uses pre-salary levels. The implementation follows the approved policy, and `CoincidentSalaryTests` now pins it. |
| `NotifyUnitReborn.PreNotify` deletes the unit again (§2.1) | That method does not exist. Retention follows from server `DelUnit` never releasing a `HERO`, and from 251's `PostNotify` registering the client reborn entry before 249. |
| "Visual observability is not achievable" (§6) | It is achievable without tricks. The human can walk to the enemy base (≈40 s) before the controlled event fires, and the victim's well is adjacent. `run_live.py` now waits for proximity, with a receipt-only fallback. |
