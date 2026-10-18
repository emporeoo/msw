# Phase 7H-1 review package

Read [REPORT.md](REPORT.md) first; this file is the change map, the claim register and the
reproduction recipe for an independent implementation and architecture review.

## 1. Change map

### Production (2 modified, 3 added)

| Path | Lines changed | What to inspect |
|---|---|---|
| `server/combat_gateway/combat_damage.py` | +~230 | `HeroState` new fields; `apply_hero_damage`; `schedule_hero_damage`; `_hero_death_state`; `_kill_hero_event`; `_settle_hero_death`; `_register_reborn`; `reborn_phase`; `_reborn_unit`; the `_drain_deaths` dispatch; the `_apply_health` hero branch (HP floor, assist window, no `exclusive_owner`); `_flush_damage` per-victim health map; `snapshot`/`close` |
| `server/combat_gateway/match_runtime.py` | +12/−5 | `_phases`: `phase_500_1` now calls `combat.reborn_phase(delta)` then `_copy_combat()`; `phase_500_2` still reserved |
| `server/combat_gateway/hero_lifecycle.py` | new, 140 | pure arithmetic: `reborn_time_ms`, `kill_exp`, `bounty_row`, `hero_kill_gold`, `cost_shangjin`, `share_ratios`, `kill_weight`, `level_diff_exp_ratio`, `well_position` |
| `server/combat_gateway/hero_death_data.json` | new | derived tables; identical to the phase copy |
| `server/combat_gateway/tests/test_phase7h1_hero_death.py` | new, 36 tests | no accepted test was edited |

### Phase evidence

`SCOPING.md`, `scoping_frozen.json`, `extract_hero_death_data.py`, `hero_death_data.json`,
`source_hashes.json`, `hero_death_oracle.py`, `golden_hero_death.py`,
`golden_candidate.json`, `run_tests.py`, `pin_implementation.py`, `current_hashes.json`,
`pin_supersession.json`, `run_live.py`, `publication_audit.py`, `publication_audit.json`,
`probe_tables.py`, `probe_tables2.py` (read-only table-discovery probes),
`tests-full-3.json`, `tests-full-4.json`, `tests-full-5.json`.

`private/` holds the run logs, the repeat golden and the bind probe; it is ignored.

## 2. Claim register

| Claim | Tier | Where to verify |
|---|---|---|
| The death pipeline order is `_GetDeathRecord` → rewards → `unitDie` → `KillHero` → 248 → 251 → (next frame) 249 | **CONFIRMED (source)** | `unit_system.py` `KillUnit`; `hero_death_data.json` |
| The server retains the hero; only the client deletes and re-creates its local unit | **CONFIRMED (source + test)** | `CombatUnitMgr.DelUnit` (hero not released), `NotifyRegisterUnitReborn.PostNotify`; `test_hero_entity_is_retained_not_deleted` (review F7 corrected the original `PreNotify` citation) |
| Level 1 countdown is 8000 ms, level 2 10000 ms, level 3 12000 ms on this map | **CONFIRMED (source + oracle)** | `ExpConfigProto`; `test_reborn_time_matches_the_source_curve` |
| The countdown consumes whole 500 ms phase deltas and can fire up to one phase early | **CONFIRMED (source + test)** | `UpdateTimer`; `test_reborn_fires_on_the_first_phase_at_or_after_the_countdown` |
| A solo hero kill pays 200 bounty + 60 first blood and `int(kill_exp × level_ratio)` | **CONFIRMED (source + oracle + test)** | `_CalcGoldAndExp_Hero`; `IndependentOracleTests` |
| The 461 payload key set matches `NotifyUIKillHeroEvent.PackParms`/`RunNotify` | **CONFIRMED (source + wire decode)** | `ui_notify.py`; `golden_candidate.json` |
| The 15 sealed 7G-2B scenarios are byte-identical | **CONFIRMED (golden digest)** | `golden_candidate.json.sealed_7g2b` |
| Full suite: 610 run / 609 pass / N1 only | **CONFIRMED (test, 36 excluded)** | `tests-full-5.json` |
| The original client receives the sequence | **NOT EXECUTED** | §9 of the report |
| Heroes are not in the mapper; `unitReleaseForMapper`/`unitInitForMapper` are no-ops | **INFERRED (project architecture)** | `static_world.py`, `match_runtime._hero_rows` |
| `visible_dict` `[True, True]` reflects real faction sight | **UNKNOWN — reconstruction** | no sight model exists |
| Original dedicated-server parity | **UNKNOWN, never claimed** | — |

## 3. What an independent reviewer should challenge first

1. **Arithmetic.** Recompute 260/36 and the twelve level pairs from
   `hero_death_data.json` without reading `hero_lifecycle.py`; then check
   `int()` truncation and the `max(victim.total_exp - attacker.total_exp, 0) * 0.0` term.
2. **Packet order and shapes.** Compare the decoded 461/248/251/249/247 payloads against
   `gcore/notifys/ui_notify.py`, `gcore/notifys/unit_notify.py` and
   `gvisual/visuals/unit_visual.py DisplayExpAndGold`.
3. **Recipient delivery.** All seven rows are `ALL`-scoped; confirm no `RECIPIENT` leak and
   that two sessions with different cursors see each row once.
4. **Entity lifetime.** Confirm the server object is never removed from `heroes`, that
   `pending_delete` only affects `units`, and that a second death cannot resurrect a stale
   queue entry.
5. **Locks and clocks.** `reborn_phase` runs inside `_phases` under `CombatDamage.lock`;
   check the lag lump path, the OVER freeze and `close()` ordering.
6. **Fail-closed completeness.** Look for a path that mutates HP or pays gold before
   `_hero_death_state` rejects. `apply_hero_damage` pre-checks only when the hit is lethal;
   a non-lethal hit is intentionally allowed.
7. **Accepted-test provenance.** Confirm no accepted test, seal or 7G-2B record was edited;
   `pin_supersession.json` should list exactly the two production files plus new files.
8. **The 36 exclusions.** Decide whether the environment restriction is acceptable or
   whether the suite must be re-run before closure.
9. **The live tier.** Judge whether "prepared, not executed" is acceptable for 7H-1 or
   whether owner attendance is required before closure.

## 4. Reproduction

```
.venv\Scripts\python.exe -m server.persistence.dev_db start
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/run_tests.py review-1
.venv\Scripts\python.exe -m server.persistence.dev_db stop

.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/extract_hero_death_data.py
.venv\Scripts\python.exe analysis/phase7h1-hero-death-respawn/golden_hero_death.py ^
    --out analysis/phase7h1-hero-death-respawn/private/golden-review.json ^
    --compare analysis/phase7h1-hero-death-respawn/golden_candidate.json
```

`run_tests.py` refuses an existing label, pins every production/derivation/golden byte and
rejects an unexpected production supersession set.

## 5. Not done here

No stage, commit or push. No accepted-test supersession. No device change, no overlay, no
capture, no database row change. The owner commits only after the independent review.
