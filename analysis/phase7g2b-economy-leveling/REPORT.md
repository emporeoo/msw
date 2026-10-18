# Phase 7G-2B current continuation status

The owner approved all three RESCOPE decisions and explicitly asked **Codex** to
implement the continuation. Current implementation attribution, evidence, exact
605/604/N1 test results, full golden validation, fixture diagnosis and the guest
watcher fix are in [CONTINUATION.md](CONTINUATION.md). Separate guest L0 and one
original-client 180 s economy proof passed with exact receiver correlation and
byte-identical restore. Historical attempts remain preserved.

**Opus independent review complete: SOUND WITH REQUIRED FIXES.** See
[FINAL_REVIEW.md](FINAL_REVIEW.md). The 15-scenario / 1,427-frame candidate is accepted
as the 7G-2B regression seal. The documentation/evidence fixes are applied.

**BOUNDED-COMPLETE (closure pass, FINAL_REVIEW Part C).** The owner accepted F1 as a
documented limitation, deferred to 7K, and approved the F8 redaction. The redacted
proposal is published; the original stays private, with hashes in
`closure/redaction_record.json`. The active runner is `run_tests_closure.py`, which
passed 610/609/N1 twice with all 15 goldens candidate-identical.

Review corrections to the historical report below (its bytes are unchanged):

- **Attack-speed rescale (F1, F3).** The deadline rescale matches
  `_ModUnitAttr_AtkSpeed` on the integer tick grid, not bitwise. The operation order
  differs in the last ULP, and no reachable cooldown changes its integer outcome. The
  source's owner-only `NotifyUISpellCooldown` (sent through
  `StartSpellCooldown(is_notify=True)`) is **not emitted** (CONFIRMED omission). The
  owner accepted this as a limitation and deferred it to 7K; no UI-cooldown parity is
  claimed.
- **Kill EXP wire type (F4).** The ratio-1.0 skip affects the **kill** grant. Source
  `add_exp *= 1.0` would send the float `52.0`. The integer 52 is a project
  byte-compatibility deviation that keeps the 7F seal, not source-exact behaviour.
- **Regen scope (F5).** Source health regen iterates every unit; this implementation
  covers heroes only. There is no supported-path effect, because target 4039 has no
  `health_regen` (CONFIRMED).
- **Oracle boundary (F6).** The oracle's independence is in its formulas and code. Its
  rows are the same extracted data as production (the extractor is tested separately),
  and it shares `notify_frame`.
- **L0 record (F2).** `client_creation_schema_valid: false` in attempts 2–3 is a
  summarizer artifact caused by counting the PlayerAvatar row. See
  [opus_l0_schema_recheck.json](continuation/opus_l0_schema_recheck.json).

The original DeepSeek report below is historical. Its rejected-scope status,
four-assertion failures and earlier live attempt describe that original pass,
not the approved continuation. Its original bytes are preserved privately and
hashed by `continuation/entry_hashes.json`.

---

# Original DeepSeek report: passive economy, hero level-up, regeneration and spell points

2026-10-18. Workspace `D:\projects\superwar`. Scope:
[SCOPING](../phase7g2-scheduler-economy/SCOPING.md) §§5–7, 9–17, 20–23, on top of the
reviewed and pushed Phase 7G-2A authoritative match scheduler.

**Verdict: NOT BOUNDED-COMPLETE — the owner rejected the milestone as scoped.**

1. **The owner declined the accepted-test supersession** (2026-10-18): salary must not be
   accepted as activating inside scenarios the sealed traces cover. 7G-2B needs
   re-scoping before further work. The four accepted assertions therefore still fail, by
   decision. **No accepted test, manifest, sealed trace or closure seal was edited**, and
   nothing was reverted.
2. **The original-client live proof was attempted with the owner present and is blocked
   at the client account/SDK boundary** — the client never sends a gate login frame, so no
   match was entered. Gold/EXP/level-up remain CONFIRMED at source and test tier only.

Both are recorded in [supersession_proposal.md](supersession_proposal.md) (§0 decision,
§4 attempt) and [live_attempt.json](live_attempt.json). The device was restored
byte-identically.

Everything else scoped is implemented, pinned and evidenced: 577 tests run with the four
declared conflicts as the only failures, the 15-scenario golden replay is byte-identical
in all eleven scenarios that never reach the salary threshold, and the four that do cross
it differ only after it.

Evidence labels: **CONFIRMED** = read in accepted project code/tests or in recovered
client source/data; **INFERRED** = reconstruction policy; **UNKNOWN** = unresolved. No
label implies original dedicated-server parity.

---

## 1. Preflight

| Check | Result |
|---|---|
| Branch / HEAD | `main` at `3b92fbd1712c646fa88d32ab46ebeaf9e6d4040d` ("Phase 7G-2A") |
| `origin/main` | equal to HEAD (`3b92fbd…`) |
| 7G-2A pushed, not merely reported | **CONFIRMED**: `git log origin/main -1` = `3b92fbd` |
| Working tree before this pass | clean (the owner's `.gitignore` edit and the five `.codex-remote-attachments/**` deletions are already committed in `3b92fbd`; nothing to preserve) |
| 7G-2A repairs F1/F2/F6 present | **CONFIRMED** by reading `gameplay_start.py` (atomic cursor mirror + drain under `runtime.lock`), `match_runtime.py` (`fanned_layers`, per-lane layer) and `run_tests.py` (`SUPERSESSION_SHA256` + exact eight-path set) |
| 7G-2A test record | `tests.json` = 531 run / 530 pass / N1, `preserved_hashes` 152, `implementation_hashes` 17 — re-verified by the 7G-2B runner on every run |
| Historical F5 exception | accepted and untouched: the 7G-1 `final_manifest.json` still pins the original hashes of two rewritten 7G-1 manifests and is **not** claimed to verify. No seal or manifest was rewritten |
| PostgreSQL | project cluster `127.0.0.1:55432`, `msw_development`, retained **2 accounts / 2 players**, migration `001_guest.sql`; started for the suite, `db_integrity.json` records it unchanged and never reset |
| Device | MuMu running, client installed; launched once read-only to check the entry flow and force-stopped. No overlay staged, no gameplay, no package/config change, `/sdcard/Documents` still empty |
| Source hashes | the 29 pins in `../phase7g2-scheduler-economy/source_hashes.json` all verify; this phase adds 28 more in [source_hashes.json](source_hashes.json) |

### Baseline and test-collision forecast (prepared before the economy change)

| Accepted premise | Where | Forecast | Observed |
|---|---|---|---|
| Frames before salary are byte-identical | 7G-2A `JournalTests` (2 tests, 12 scenario names) | 8 names unaffected; 3 single + 1 paired cross 39 000 ms | **3 failing assertions**, see C1/C2 |
| `combat_cursor == 1` after one queued event | 7G-1 `test_queued_journals_drain_after_over` | breaks as soon as salary emits events | **1 failing assertion**, see C3 |
| `gold == 300`, `exp == 0`, `level == 1` | 7F-1/7F-2 tests | all run below 39 s or build the engine directly without a runtime | **no failures** |
| level-1 caster attributes are pinned | 7F-2 `test_unsupported_caster_state…` | must still reject `level=2`, `attack_damage=101`, `attack_speed=1.2` | **passes** — the attribute-model check rejects exactly these inconsistent states |
| level transition rejected | 7F-1 `test_nonempty_exp_pool_and_hero_level_transition_rejected` | must still reject on the controlled direct-damage fixture | **passes** — see §4 |
| match-end result gold | 7G-1 `test_result_schema_actual_gold_damage_and_no_progression` | sets gold manually, no advance | **passes** |

---

## 2. What was implemented

| File | Change |
|---|---|
| `server/combat_gateway/hero_attributes.py` | **new**: `AttrMod` (`org`/`pct` only), `HeroAttributes` with the accepted single growth shape, `effective()`, `matches()`, `grow()` |
| `server/combat_gateway/match_economy.py` | **new**: `MatchEconomy` — salary gold, salary EXP, `AddUnitExp`, `UnitLvlUp`, `AddSpellPoint`, combined 261 queue, regeneration, average levels, level-difference EXP ratio, EXP-pool bonus |
| `server/combat_gateway/economy_data.json` | **new**: project-owned derived data (identical bytes to the phase record) |
| `server/combat_gateway/match_runtime.py` | 500_3 regeneration phase and 1000 salary phase implemented; `_scope()` maps a recipient audience to a `RECIPIENT` journal scope; `_copy_combat()` re-copied inside the frame so economy frames keep their frame index |
| `server/combat_gateway/combat_damage.py` | `HeroState` gains the authoritative attribute model, max HP/mana/resource, death energy, res type, fake level, lock-EXP and spell state; `_reward_state` validates the attribute model instead of the level-1 guard; the death drain routes through the shared `AddUnitExp` with `GetLevelDiffExpRatio` and `_GetExpPoolBonus`; `events_since` can return a recipient scope |
| `server/combat_gateway/basic_attack.py` | per-cast `timing()` from the caster's current attack speed (cooldown, animation rate), `Cast.rate`/`Cast.cooldown`, `left_cooldown()`/`rescale_cooldown()` for the attack-speed trigger, model-based caster validation |
| `server/combat_gateway/tests/test_phase7g2b_economy.py` | **new**: 46 focused tests |

No accepted test, accepted evidence file, historical manifest, sealed golden trace or
7G-1 closure seal was modified. `git status` shows only the three modified production
files, the three new production files and the new phase folder.

### Level-1 equivalence

* `HeroAttributes.from_row(1001, 1)` reproduces the pinned template exactly:
  `atk_damage 100.0`, `atk_speed 1.0010000000000001` (identical float to
  `basic_attack_data.json`), `max_health 2140.0`, `max_mana 330.0`, `max_res 0.0`.
* `timing(1.001)` returns `(999, 0.9099172802472503)`, i.e. the accepted `COOLDOWN`,
  `RATE` and wire rate 90.
* The module-level `INTERVAL`/`COOLDOWN`/`RATE` constants are retained unchanged, so the
  accepted 7F-2 source test keeps asserting `(COOLDOWN, int(RATE * 100)) == (999, 90)`.
* All seven 7F-2 combat test classes and all 7F-1 tests pass unmodified.
* The golden gate shows every scenario below 39 s byte-identical, including the full
  organic 4039 kill sequence (`single_attack_kill`, 133 frames).

---

## 3. Source-derived values

Extractor: [extract_economy_data.py](extract_economy_data.py) →
[match_economy_data.json](match_economy_data.json) (identical to
`server/combat_gateway/economy_data.json`). 28 recovered sources are hash-pinned in
[source_hashes.json](source_hashes.json); no recovered module is imported or executed.

### Salary rows (CONFIRMED: `MapSalaryProto` 1 and 2, `MapInfoProto` `combat_vx=1`,
`combat_vx_time=8000`, rule `sync_5v5_basic_com` inherits gold 1 / EXP 2 / `init_lv` 1)

| Row | `init_val` | `time_point` | `val_per_sec` | Change points (ms) |
|---|---|---|---|---|
| 1 gold | **300** | 30, 480 | 3, 4 | **38 000**, **480 000** |
| 2 EXP | 0 | 30, 60, 240, 360, 600 | 3, 4, 5, 6, 7 | **38 000**, 60 000, 240 000, 360 000, 600 000 |

Rule: `time_point * 1000`, the first point `+= combat_vx_time` because
`combat_vx == COMBAT_5V5_VX`, and a switch happens only when `total_tick > point`
(strict `>`). One change point is consumed per 1000 ms phase call, exactly as
`_CalcAddExpAndGoldPerSec` does.

### Observed timeline on the 15 Hz grid (CONFIRMED by test)

| Match time | Event |
|---|---|
| 38 000 | no payout; gold still 300, no 366 |
| **39 000** | first gold **+3** (303), first EXP **+3**, first 366, first 235 with 30300 |
| 60 000 | EXP rate still 3/s |
| **61 000** | EXP switches to 4/s |
| **89 000** | **level 2**, EXP remainder **2** |
| **161 000** | **level 3**, EXP remainder **0** |
| **241 000** | EXP switches to 5/s |
| **361 000** | EXP switches to 6/s |
| **480 000** | gold rate still 3/s |
| **481 000** | gold switches to 4/s |
| 601 000 | EXP switches to 7/s |
| 180 000 | gold **726.0**, EXP 76.0, level 3 |

### Level growth (CONFIRMED: `HeroUnitProto.lv`, restricted to
`c * (0.7025 + 0.0175 * (2 * level - 3))`)

| Level | factor | 1001 `atk_damage` | `atk_speed` | `max_health` | `max_mana` | attack cooldown |
|---|---|---|---|---|---|---|
| 1 | — | 100.0 | 1.0010000000000001 | 2140.0 | 330.0 | 999 |
| 2 | 0.72 | **106.48** | **1.0056800000000001** | **2322.88** | **362.4** | **994** |
| 3 | 0.755 | **113.275** | **1.0105875** | **2514.65** | **396.375** | **989** |

Growth is applied per level-up for the new level only, so level 3 accumulates
`c*(0.72 + 0.755)`. All five configured heroes are covered: 1001, 1002, 1004, 1013, 1018.

### Regeneration (CONFIRMED: `UpdateFrame_UnitHealthRegen`, `UpdateFrame_HeroResourceRegen`)

* Coefficient `delta_ms / 5000`; first 500_3 fire at **800 ms** with accumulated delta
  **534 ms**; the steady period alternates **533/534**.
* Health `health_regen * coefficient`, clamped to `max_health - death_energy - health`;
  skipped when regen is 0, the hero is dead, or health is already at the cap.
* Mana users use `mana_regen` toward `max_mana`; energy/resource users use `res_regen`
  toward `max_res`; `res_type 0` (Captain America 1001) has no resource bar and no
  resource regen.
* `is_notify=False`: **no** 255/256/257 is emitted for regeneration.

### Spell points (CONFIRMED: `spellLearnFromProto`, `spellRefreshCanUpgrade`, `AddSpellPoint`)

* `spell_point = level` at creation (1), `+1` per level-up.
* Captain America: `spl1` and `spl2` need level 1, `spl4` needs level 4; `atk1` and
  `splp` have no `need_lv`. So `spell_lv_dict = {spl1: 0, spl2: 0, spl4: 0}` and
  `spell_need_upgrade = ['spl1', 'spl2']` at levels 1–3.
* **92 content therefore does not change between level 1 and level 3** — it first changes
  at level 4, when `spl4` becomes eligible. This is a source fact, not a defect, and it
  limits what a live observer can see in the 180 s window.

---

## 4. Behaviour, exceptions and limitations

### Salary

* Gold is a float in authoritative state and is never rounded per grant; 235 carries
  `int(gold * 100)`, `int(total_gold * 100)` and the two bounty counters.
* Every hero is paid — computer heroes, dead heroes and heroes whose session is gone.
  There is no per-connection or per-session clock.
* The 1000 ms phase resets to 0 **without carrying the remainder**, exactly as the source
  accumulator does. After a bounded lag lump the paid time is therefore the accumulated
  delta at the firing frame, not the full wall delta (for example 59 733 ms of a 60 000 ms
  stall). This is source-faithful and is asserted in the stall test.
* Salary stops at OVER because the frame loop freezes.

### EXP and level-up

* `AddUnitExp` is shared by the salary path and the soldier kill path, so a kill that
  levels up emits the level-up chain instead of a bare 258.
* Salary EXP sends **one 366 per payout** and **no 258**; the kill path keeps its 258
  when no level-up occurs.
* `AddUnitExp` reproduces the source max-level quirk: reaching level 18 sets
  `total_exp -= exp` and `exp = need_exp(18) = 2050`.
* Per-level thresholds are **not** cumulative (`exp_per_lv` 180, 290, 400, …, 2050).
* The salary EXP grant keeps the integer wire type when the newbie ratio is 1.0, so the
  accepted level-1 kill reward stays byte-identical; the value is unchanged either way.

### Notifications

| Opcode | Shape emitted | Notes |
|---|---|---|
| 235 `NotifyTickTimeSync` | `[total_tick, gold_rows, False, 1, 235]` | after salary, source position preserved from 7G-2A |
| 366 `NotifyAllUnitSalaryExp` | `[[ExtType(43, guid)…], [exp…], [total_exp…], 366]` | one per payout, all ten heroes |
| 262 `NotifyUnitLevel` | `[guid_int, level, fake_level, exp, health, max_health, mana, 262]` | **plain integer guid**, from source `PackParms` |
| 255 `NotifyUnitHealth` | `[ExtType(43, guid), health, 255]` | `play_anim` default trimmed by `NewPackParams` |
| 256 `NotifyUnitMana` | `[ExtType(43, guid), mana, 256]` | |
| 261 `NotifyCombineUnitMod` | `[[guid, [[code, data]…]]…], 261]` | one per frame, ascending guid |
| 92 `NotifySpellLvState` | `[ExtType(43, guid), spell_lv_dict, need_upgrade, 92]` | `RECIPIENT` scope, owner only |

`fake_level` is 0: the recovered client initialises it to 0 and nothing on this path
assigns it (**CONFIRMED** default; whether an external host ever sets it is **UNKNOWN**).

### Documented deviations

* **235 position.** Source emits 235 inside the 1000 ms phase and then 58/261/death drain.
  7G-2A moved 235 after the combat block and the sealed traces pin that order, so 7G-2B
  keeps it. The level-up 261 is flushed after 235 in the same frame, which matches the
  source relative order of 235 → 261.
* **Growth order.** Source iterates the Python 2 `lv` dict, whose order is **UNKNOWN**.
  This project orders growth by attribute notify code (then name), so frames are
  reproducible.
* **261 unit order.** Source iterates a Python 2 dict; this project uses ascending guid.
* **float32 on the wire.** `notify_frame` packs with `use_single_float=True`, so
  `max_health 2322.88` reaches the client as `2322.8798828125`. This is the project's
  existing frame encoding, not a new choice; the authoritative server value is exact.
* **EXP-pool bonus.** `_GetExpPoolBonus` is implemented and called, but the pool is
  provably empty on the supported path: the reward precondition still refuses a non-empty
  `exp_soldier_pool`, and nothing fills it. The bonus is therefore 0.
* **7F-1 direct-damage fixture.** `apply_direct_damage` keeps its accepted level-1
  contract (`level_transition=False`): the controlled fixture never grants enough EXP to
  level up. Live paths (organic attack and death drain) pass `level_transition=True` and
  are validated against the attribute model instead. This is the only place where a
  level-1 bound remains, and it is not reachable from live gameplay.
* **Average levels.** `CalcAverageLevel` uses Python 3 `round`; with ten heroes the
  average is a tenth, so no half-way tie exists and Python 2's rounding mode cannot differ.

### Carried

* Hero death/respawn (7H-1), tower/monster timers (7I-1/7L), spells/casting and incoming
  124 (7K), computer-hero learning (7M), item shop, multiplayer expansion, ranked,
  reconnect, UDP/KCP, WAN backpressure and Phase 7N/8 work are **not implemented**.
* Incoming 124 `NotifyUpgradeSpell` is recorded as unsupported/unapplied and does not
  mutate or spend spell points.
* The production combat gateway still closes at **180 s**; not widened.
* N1, F2 remainder, F4, F5, F10, UDP/KCP, reconnect, D1–D3, fog/AOI and journal
  compaction remain carried exactly as 7G-2A left them.

---

## 5. Evidence

| Tier | What | Where |
|---|---|---|
| Source | 28 hash-pinned recovered tables/modules, constrained AST literal reads only | `source_hashes.json`, `match_economy_data.json` |
| Test | 46 new focused tests + 531 accepted tests | `tests-predecision.json` |
| Golden | 15 scenarios, split at 39 000 ms | `golden_comparison.json` |
| Live | **attempted, blocked before any match** | [live_attempt.json](live_attempt.json), `private/live1..4/` |
| DB | 2 accounts / 2 players unchanged | `db_integrity.json` |
| Secrets | 21 publishable files clean | `secret_audit.json` |

### Exact suite result

`run_tests.py predecision` — **577 run, 572 successful, 4 failures, 1 expected failure
(N1), 0 errors, 0 skips, 0 unexpected successes**; 106 dev gateway, 19 real PostgreSQL,
452 combat gateway (406 accepted + 46 new). Pins: baseline 152, implementation 11. The
four failures are exactly C1/C2/C3.

A second record, `tests-postdecision.json`, was taken after the owner decision to prove no
drift: the same **577 run, 4 failures, 1 expected failure**, and the same four names. It
also hit the intermittent socket fixture error described next, which is why the canonical
record is `tests-predecision.json`.

One environment note, not a project change: runs in this sandbox intermittently produce 10
`ConnectionAbortedError` errors in the `PregameSocketTests` / `AcceptanceSocketTests` /
`StartupSocketTests` socket fixtures (observed on the pristine 7G-2A baseline before any
7G-2B edit, and again in `tests-postdecision.json`). The same tests pass standalone and
pass in the combined discovery when run directly. The PostgreSQL postmaster is also killed
when the shell that started it exits, so it is held in a long-lived task for the suite.
Neither affects the 7G-2B result, which is reported from the run that completed cleanly.

---

## 6. Next action

**7G-2B must be re-scoped before further work**, per the owner's decision. The concrete
options are in [supersession_proposal.md](supersession_proposal.md) §0; the least invasive
is a 7G-2B-owned golden seal alongside the untouched 7G-2A seal, so no accepted test's
premise has to change.

The live tier additionally needs a way past the client's account boundary (§4 of the same
file) before any original-client economy observation is possible.

Nothing was staged, committed or pushed.
