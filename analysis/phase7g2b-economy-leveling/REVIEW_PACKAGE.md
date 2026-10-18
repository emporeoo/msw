# Current review entry: approved Codex continuation

Read [CONTINUATION.md](CONTINUATION.md) for attribution, exact current validation,
rerun commands and the implementation **and architecture** review checklist.
Latest full run is 605/604/N1 with zero other failures/errors after two earlier
603/602/N1 runs. All 15 golden scenarios pass the exact delta contract. Two fresh
guest attempts and restores are preserved; the second exposed a Codex watcher
defect. Its tested fix and an explicitly authorized extra rehearsal established
L0, then a separate 180 s economy run verified 38/39/89/161 s state, original
receiver completion and UI. All four device restores and retained DB integrity pass.
**NOT BOUNDED-COMPLETE; no Opus review yet.**

Preserve original findings before any repair. Do not use the historical commands
below against the superseded current tests or overwrite old evidence. The
original package bytes are retained in the private entry snapshot.

---

# Original DeepSeek review package (historical)

Independent review entry point. Read [REPORT.md](REPORT.md) first, then
[supersession_proposal.md](supersession_proposal.md) (the open owner decisions), then
[unresolved.md](unresolved.md).

**Status: NOT BOUNDED-COMPLETE.** Four accepted assertions fail by design and await an
owner decision; the original-client live proof was not performed. No accepted test,
manifest, sealed trace or closure seal was edited.

---

## 1. Reproduction

```powershell
# PostgreSQL must be running and its data retained (never reset).
.\.venv\Scripts\python.exe -m server.persistence.dev_db start

# Full suite. With no label it writes the accepted tests.json; use a label for reruns.
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/run_tests.py review

# Re-derive the economy data from the recovered tables (writes both copies).
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/extract_economy_data.py

# Split golden gate against the sealed 7G-2A traces (seal is never modified).
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/golden_compare.py `
    --out analysis/phase7g2b-economy-leveling/golden_comparison.json

# Nonsecret database integrity (never writes rows, never resets).
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/db_snapshot.py before
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/db_snapshot.py after

# Secret audit over the publishable set.
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/secret_audit.py

# Re-seal implementation pins after an intentional change.
.\.venv\Scripts\python.exe analysis/phase7g2b-economy-leveling/seal_implementation.py
```

Do not run `analysis/phase7g2a-match-runtime/run_tests.py`: it pins the 7G-2A
implementation hashes that 7G-2B intentionally changed.

## 2. Code map

| Concern | Location |
|---|---|
| Attribute mods and level growth | `server/combat_gateway/hero_attributes.py` |
| Salary, EXP, level-up, regen, spell points, 261 queue, level-diff ratio | `server/combat_gateway/match_economy.py` |
| Phase wiring (500_3 regen, 1000 salary, 235, 261 flush) | `server/combat_gateway/match_runtime.py` `_phases()` |
| Recipient journal scope | `match_runtime.py` `_scope()`; `combat_damage.py` `events_since()`/`event_recipients` |
| Reward preconditions | `combat_damage.py` `_reward_state()` |
| Soldier kill EXP path | `combat_damage.py` `_drain_deaths()` |
| Per-cast attack timing | `basic_attack.py` `timing()`, `Cast.rate`, `left_cooldown()`, `rescale_cooldown()` |
| Data | `server/combat_gateway/economy_data.json` (identical to `match_economy_data.json`) |
| Extractor | `analysis/phase7g2b-economy-leveling/extract_economy_data.py` |
| Tests | `server/combat_gateway/tests/test_phase7g2b_economy.py` |

## 3. Data extraction and hashes

* `extract_economy_data.py` uses the project's constrained literal reader
  (`analysis/phase7c7-pre228-startup/extract_pregame_data.py`). It never imports or
  executes recovered modules and never uses `eval`/`exec`.
* Level growth is matched **structurally** against
  `c * (0.7025 + 0.0175 * (2 * level - 3))` and then cross-checked numerically against the
  reader on levels 1–18. Any other lambda shape aborts the extraction.
* `source_hashes.json`: 28 recovered sources, each with its virtual filename and why it is
  cited. `ExtractionTests.test_source_pins_verify` re-verifies them.
* `match_economy_data.json` and `server/combat_gateway/economy_data.json` must be
  byte-identical; the test asserts it.
* `implementation_hashes.json`: 11 pins (5 production files, 1 data file, 1 test file,
  4 phase tooling files). The runner refuses to start if any drift.
* The reviewed 7G-2A baseline is pinned by re-verifying its own
  `preserved_hashes.json` (152 pins) and its owner-approved supersession record.

## 4. Independent review questions

1. **Attribute model vs accepted guards.** `BasicAttack.validate` no longer pins
   `level == 1`; it requires `hero.attributes.matches(hero)`. Does every accepted
   "unsupported caster state" case still reject, and can any *reachable* state pass that
   should not? (Test: `test_unsupported_caster_state_never_starts_or_spends_cooldown`.)
2. **`_reward_state` split.** `apply_direct_damage` keeps `level_transition=False`
   (the controlled 7F-1 fixture) while live paths pass `True`. Is that the right
   boundary, or does it hide a live path?
3. **Salary remainder.** The 1000 ms phase drops the sub-1000 ms remainder after a lag
   lump. Is the resulting under-payment (59 733 of 60 000 ms in the stall fixture) the
   correct source semantic?
4. **235 position.** Source order is 235 → 58 → 261 → death drain; 7G-2A pins
   58/death-drain → 235. 7G-2B keeps 7G-2A's order and flushes 261 after 235. Is that
   acceptable given the sealed traces, or should the combat block be split?
5. **Recipient scope.** `events_since` can now return `('RECIPIENT', guid)`; `frames_since`
   drops recipient events. Is any accepted caller of `frames_since` affected?
6. **Kill EXP after level-up.** The drain computes `int(exp * ratio)` and then calls
   `AddUnitExp`. Does the level-difference ratio use the enemy *team* average exactly as
   `GetLevelDiffExpRatio` does (integer division, `lv_max` fallback)?
7. **float32.** 255/256/262 carry `use_single_float` float32. Is a 0.0001 discrepancy
   between authoritative and client-visible max HP acceptable, or should these use a
   dedicated float64 packer?
8. **Two drivers.** Salary and regen are match-level phases. Can two driving sessions
   double-pay? (Tests: `test_two_drivers_do_not_double_pay`,
   `test_second_driver_at_the_same_timestamp_runs_no_second_frame`.)
9. **The four failing assertions.** Are the proposed supersessions really the smallest
   possible, and is removing two scenario names from the accepted golden test better than
   splitting the comparison inside it?
10. **Live tier.** Is the absence of a live proof acceptable for this milestone, or must it
    be re-run before closure?

## 5. Tests

| File | Tests | Covers |
|---|---|---|
| `test_phase7g2b_economy.py` | 46 | extraction, level-1 equivalence, gold and EXP boundaries, level timeline, notifications, combat after level-up, regen, lifecycle |

| Class | Tests | Focus |
|---|---|---|
| `ExtractionTests` | 4 | extractor reproducibility, 28 source pins, accepted rows, growth-shape rejection |
| `ModelTests` | 5 | level-1 constants, every hero vs template, growth values, attr parsing, inconsistent state rejected |
| `SalaryTests` | 7 | 38/39 s boundary, 3/s and 4/s, every hero paid, stall, OVER freeze |
| `ExpTests` | 4 | all EXP rate points, one 366 per payout, no salary 258, unit refs, kill EXP independent |
| `LevelTests` | 6 | level 2 at 89 s, level 3 at 161 s, multi-level, max 18, lock-EXP, averages |
| `NotifyTests` | 6 | 262/255/256/261/92 payloads, one 261 per frame, owner-only 92, no leak |
| `CombatAfterLevelTests` | 3 | organic kill at levels 2 and 3, cooldown rescale, old limits |
| `RegenTests` | 8 | 800 ms/534 ms, partial, full, dead, near-cap, death energy, mana/energy, no notify, OVER |
| `LifecycleTests` | 3 | fresh economy on requeue, no double pay, single end frames |

## 6. Live proof locator

None. The client was launched read-only once to confirm the entry flow is reachable and
was force-stopped; `/sdcard/Documents` is still empty. The blocker and the exact
milestones a future run must observe are in
[supersession_proposal.md](supersession_proposal.md) §4.
