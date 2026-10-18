# Phase 7H-1 — unresolved items and carried gates

> **Review update ([FINAL_REVIEW.md](FINAL_REVIEW.md)).** §1's environment blocks did not
> apply in the review environment: the full suite ran with no exclusions (649/648/N1), and
> the disclosed `probe_*`/`phase6b_test_*` schemas **do not exist** — nothing needed
> cleanup and the retained rows equal the 7G-2B closure snapshot. In §2, the reason given
> for refusing a second kill is wrong for kill #2 (it needs combo state only;
> `enter_combat_status` matters from kill #3), and organic hero attack is blocked by the
> 7F-2 fixture pin and secondary-swing isolation, not by 7M/7I-1 (review F3/F4). The
> original-client run has since **passed** (FINAL_REVIEW Part F). Still unresolved: the
> victim model's death/reborn animation was off-screen (visual proof partial; → 7H-2).

Nothing below is claimed as working. Each line says what is unknown, unsupported or
blocked, and what would close it.

## 1. Blocked in this session (environment, not code)

| Item | State | What closes it |
|---|---|---|
| 19 real-PostgreSQL integration tests (`server.persistence.tests.test_guests.PostgreSQLTests`) | **NOT RUN.** The host terminates any process that connects to the retained cluster — `SIGTERM` at `psycopg.connect`, reproducible with a bare `SELECT 1` and with the sandbox bypass. | Run `run_tests.py` with no `--exclude` in an unrestricted environment |
| 17 7G-2B tooling/redaction guard tests | **NOT RUN.** The sandbox denies the recursive cleanup of their `TemporaryDirectory` fixtures under `analysis/phase7g2b-economy-leveling/private`; the request was explicitly denied twice. | Same |
| Original-client verification | **NOT EXECUTED.** The L0 retained-guest entry needs the project PostgreSQL, which the same restriction blocks. The driver binds and is ready; only a bind probe exists. | Owner-attended `run_live.py` once the cluster is reachable |
| Visual death/reborn observation | **NOT ACHIEVABLE in this milestone.** The enemy computer hero stands ≈1400 world units away, outside the camera. | Organic reachable hero combat (7M movement, 7I-1 towers) |

**Database side effect to disclose.** A `CREATE SCHEMA probe_<hex>` committed in
`msw_development` while diagnosing the guard; the matching `DROP SCHEMA` and every later
inspection query were killed, so **the schema could not be removed and the cluster could
not be inspected afterwards**. Killed test runs may also have left `phase6b_test_*`
schemas. No row, profile, migration or retained guest record was written by 7H-1 itself,
and the cluster was stopped again after the runs, but this deviation must be verified and
cleaned up by the owner:

```sql
SELECT nspname FROM pg_namespace WHERE nspname LIKE 'probe_%' OR nspname LIKE 'phase6b_test_%';
-- then DROP SCHEMA <name> CASCADE for each
```

## 2. Unsupported source branches (fail closed, never paid)

- **A second hero kill in the same match.** Reachable in principle but needs
  `enter_combat_status` / combo state, which the source only clears in the reserved
  `phase_500_2` slot. 7H-1 refuses it before settlement. Closes with 7M/7I.
- **Hero assists and multi-recipient shares.** Any second hero in the victim's 10 s
  `be_attacked` window, or any other attacker-faction hero within 103 units, refuses the
  kill. The `assist_hero_num >= 1` payout loop is not implemented.
- **Kill streaks / combos / `END` / shutdown bounties.** `cur_kill_count > 2`,
  `last_kill_count >= 3` and `FACTION_WIPE_OUT` payout branches are unreachable under the
  fail-closed precondition; only `FIRST_BLOOD` (and the unreachable wipe-out flag) is
  produced.
- **Bounty rows above 0.** The branch is written generically from the table but only row 0
  is exercised, because only the first kill is allowed.
- **`statisticGold4Shangjin` for hero sources.** Hero-kill gold correctly does not feed
  shangjin; no test covers a match that mixes soldier farming and a hero kill.
- **Shields, damage interception (`fatal_proxy`, `before_kill_proxy`), `fake_dead`,
  `HERO_FAKE`/`HERO_GELUTE`, immunity thresholds.** Refused.
- **Buffs, spells, commands, AI removal.** Those subsystems do not exist here;
  `ClearAllBuff`, `ClearPassiveSpell`, `ClearUnitCacheCommand` and
  `OnUnitRemoveFromLogic` have no counterpart and are recorded as explicit no-ops.
- **Death replay data, MVP, like-system, achievements, watch/spectator notifications.**
  Not emitted.
- **Organic hero-on-hero basic attack.** Does not exist. `basic_attack.validate` is pinned
  to the 4039 fixture and its `_isolation` guard refuses nearby enemy units.
- **Human hero death.** 7I-1.
- **`IsInSightOfByFaction`.** No sight model; 247 uses the accepted `[True, True]`
  convention.
- **Mapper registration for heroes.** Heroes are not mapper units, so release/re-add are
  no-ops. This is an architectural INFERENCE, not a source equivalence.

## 3. Carried gates (unchanged)

- **N1** — peer leaves before the 1 s/7 s intro transitions; sole expected failure.
- **7G-2B F1** — the owner-only `NotifyUISpellCooldown` on an attack-speed rescale is
  omitted; **deferred to 7K**, deliberately not fixed here.
- **F2** — WAN send backpressure/queue policy.
- **F4** — simultaneous duplicate hero selection.
- **UDP/KCP** — lost-stop/redundancy/loss/reorder.
- **Reconnect** — dead-building footprint rebuild, state reconstruction UNKNOWN.
- **SendGameLoaded** — the original external callback remains unrecovered.
- **D1/D2/D3** — trace reset, push-out timing, target-bound movement.
- **Production capture boundary** — the stock gateway closes combat at 180 s. 7H-1 fits
  inside it (8–10 s countdown) and does not extend it.

## 4. Known reconstruction deviations

1. The route into `KillUnit` is a controlled type-7 event, not a skill, bullet or AI
   attack. Everything after the lethal hit is source-shaped.
2. `be_attacked` is recorded by the damage path rather than by a statistic component.
3. `exclusive_owner` is deliberately not set on a hero victim.
4. `visible_dict` is a constant `[True, True]`.
5. The 7H-1 runner re-implements the 7G-2B `phase_targets` guard with an
   encoding-tolerant byte-pinned read, because the historical one fails under
   `PYTHONUTF8=1`.
6. `500.01` reaches the wire as a float32 (`500.010009765625`) because `notify_frame`
   packs with `use_single_float=True`.

## 5. For the reviewer

The two decisions most likely to be wrong are (a) refusing every hero kill after the
first, and (b) accepting a prepared-but-unexecuted live tier. Both are deliberate and
bounded; both are recorded rather than hidden. If either is unacceptable for closure, the
milestone needs a re-scope rather than a patch.
