## Current: corrections review fixes and trigger model verified, 2026-10-25

**PASS `opus-review-k1a-v3`: 1978 run / 1977 successful / N1 sole expected failure.**
983 inherited, 875 C, 25 native-tool cases (including 14 `test_kit_triggers_k1b`), 35 E,
48 scoped production hashes, 31 supersessions. Zero other failures, errors, skips or
unexpected successes. Record: `tests-opus-review-k1a-v3.json`.

This run covers three changes:

- The corrections reviewer's N1 fix: `atk1` `switch_gcd` refuses before mutation (+1 C).
- The static-review model corrections in `kit_triggers.py`: signed faction clamp, and
  BOTH acting as FRIENDLY.
- The runner now loads the trigger model tests.

This is the fresh full on the current runner that REVIEW_OPUS_CORRECTIONS_K1A.md required.
Retained rows matched before and after (`database-opus-review-k1a-entry-v3.json` /
`-v3.json`), and PostgreSQL was restored stopped. Not rerun: native probes,
original-client/device runs, gateway.

## Previous: independent-review corrections verified, 2026-10-25

**PASS `opus-review-k1a-v2`: 1963 run / 1962 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 874 C, 35 E, 47 scoped production hashes, 31 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-opus-review-k1a-v2.json`;
logs under `private/`.

This run verifies the reviewer corrections in
`../phase7k1a-shared-core/REVIEW_DEEPSEEK_K1A.md` (F1, S1-S3, A1, W1-W3, K1).
`test_hit_fx_k1a_v2.py` hash-pins and supersedes `test_hit_fx_k1a.py`, replacing only the
coexistence-only flush assertion (F1). `test_review_deepseek_k1a.py` adds 14 cases. C
went 859 -> 874: +1 net from the hit-FX successor and +14 new cases.

The 31 new cases were also run against a byte snapshot of the pre-review production
(`../phase7k1a-shared-core/private/opus-review-k1a-entry/`): 8 failures and 1 error, so
each finding is detected. The fixed files were restored byte-identically.

**Preceding run `opus-review-k1a-v1` FAILED (1963/1961).** The only failure was
`test_random_acceptance_k1a.test_source_consumer_inventory_reproduces`. Its derived RNG
inventory pins production hashes and RNG call line numbers, and the corrections shifted
lines only (`kit_core` 1505->1512, `kit_damage` 956->961; calls identical). It was
regenerated as earlier batches did (entry copy in the private snapshot folder), then v2
was run fresh. The v1 record is preserved.

Environment: PostgreSQL was stopped at entry; it was started for these regressions,
retained rows matched before and after (`database-opus-review-k1a-entry-v1.json`,
`database-opus-review-k1a-v2.json`), and it was restored stopped with port 55432 closed.
Not rerun: native probes, original-client/device runs, gateway.

Unwired 7K-1B model `server/combat_gateway/kit_triggers.py` was added **after** v2 and is
registered in the C manifest (48 rows). Its 13 unit cases
(`../phase7k0b-native-contracts/trigger_k1a/test_kit_triggers_k1b.py`) pass. They are
not yet in the runner, and no full run includes the module yet.

## Previous: atk1 switching verified, 2026-10-24

**PASS `atk-switch-k1a-v1`: 1948 run / 1947 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 859 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-atk-switch-k1a-v1.json`;
logs under `private/`.

This batch ports ordinary-attack switching (ATK_SWITCH_K1A.md): `KitSwitching.switch_atk`
implements the pinned `Action_SwitchSpell` depth walk, `switch_index` reports it, and
`SwitchAtkByIndex` converts an absolute index into that depth, so Captain shield-go no
longer refuses at the switch step.

The unaccepted `test_inborn_k1a.py` shield-go refusal assertion is superseded by the
hash-guarded successor `test_inborn_k1a_v2.py`; the runner records both hashes and the
reason. C went 863 -> 859 because that successor replaces an inherited file rather than
adding to it, plus 11 new cases and 5 net-superseded ones.

Focused before the full: C 859/859. Environment: PostgreSQL started for this regression
and restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun:
native probes, original-client/device runs, gateway.

## Previous: assist resolver verified, 2026-10-24

**PASS `assist-enhance-k1a-v1`: 1952 run / 1951 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 863 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-assist-enhance-k1a-v1.json`;
logs under `private/`.

This batch integrates the source `ExtractAssistsInfo` enhance maps
(ASSIST_RESOLVER_K1A.md): `_hero_reward_recipients` now folds the attacker's
`take_recent_friend_buff`, the attacker's `be_supported_dict` and the victim's
`take_recent_enemy_buff` into the assist list after the damage history, and honours the
`assist_start_tick_time` override.

Additivity was measured, not assumed: a probe over the accepted 7H-2 suite saw 474 kills
with zero non-empty enhance maps and zero kit-enabled matches, so accepted rewards are
unchanged and the 48-test accepted suite passes untouched.

C went 852 -> 863 for the 11 additive cases in `test_assist_enhance_k1a.py`, now selected
in the runner. Focused before the full: C 863/863. Environment: PostgreSQL started for
this regression and restored stopped; retained accounts 2 / players 2, port 55432 closed.
Not rerun: native probes, original-client/device runs, gateway.

## Previous: attribute-amount-hook reachability verified, 2026-10-24

**PASS `attr-hook-census-v1`: 1941 run / 1940 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 852 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-attr-hook-census-v1.json`;
logs under `private/`.

This batch extends `census_fx_statistics.py` with `attr_amount_hook_rows()` and a guard
case: no loaded buff carries both `attr` and `max_amount > 1`, so
`modify_buff_amount`'s "attribute buff amount callbacks are not ported" refusal cannot
fire from accepted C content today. The refusal stays in place.

C went 851 -> 852 for the single additive case (5 in `test_census_k1a.py`). Focused
before the full: C 852/852. Environment: PostgreSQL started for this regression and
restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun: native
probes, original-client/device runs, gateway.

## Previous: hit-FX refusal leak fixed, 2026-10-24

**PASS `fx-leak-fix-v1`: 1940 run / 1939 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 851 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-fx-leak-fix-v1.json`;
logs under `private/`.

Self-review of the hit-FX batch found a real defect in that authored code: `deal_damage`
buffered the FX row before the port's `_victim` gate, so a refusal left state that the
next flush would publish. Fixed by validating the victim first; two regression cases pin
it. Cure and reduce-resource were checked and were already correct.

C went 849 -> 851 for the 2 additive cases (16 in `test_hit_fx_k1a.py`). Focused before
the full: C 851/851. Environment: PostgreSQL started for this regression and restored
stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun: native probes,
original-client/device runs, gateway.

## Previous: refused-row reachability verified, 2026-10-24

**PASS `reachability-k1a-v1`: 1938 run / 1937 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 849 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-reachability-k1a-v1.json`;
logs under `private/`.

This batch adds an exact-match reachability guard to `test_census_k1a.py`: no loaded
spell or buff applies the two rows that still trip an `add_buff` refusal (100111
`immune_effect`, 100114 `is_damping`), so neither blocks an acceptance requirement today.
Both remain refused because each needs a contract this milestone lacks (immune template
11; the ramped scaled-clock damping coroutine).

C went 848 -> 849 for the single additive case. Focused before the full: C 849/849.
Environment: PostgreSQL started for this regression and restored stopped; retained
accounts 2 / players 2, port 55432 closed. Not rerun: native probes,
original-client/device runs, gateway.

## Previous: census guard verified, 2026-10-24

**PASS `census-k1a-v1`: 1937 run / 1936 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 848 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-census-k1a-v1.json`;
logs under `private/`.

This batch adds `census_fx_statistics.py` plus `test_census_k1a.py`, which together
assert that all four source hit-FX sites and all 73 source statistic functions have an
explicit disposition (21 ported/inline, 52 unported in three named groups), and that
exactly two loaded buff rows still refuse (100111 `immune_effect`, 100114 `is_damping`).
A first version of the tool used name matching and over-reported; it was replaced with an
explicit table before being registered.

C went 845 -> 848 for the 3 additive cases. Focused before the full: C 848/848.
Environment: PostgreSQL started for this regression and restored stopped; retained
accounts 2 / players 2, port 55432 closed. Not rerun: native probes,
original-client/device runs, gateway.

## Previous: take-buff statistics verified, 2026-10-24

**PASS `take-buff-stats-k1a-v1`: 1934 run / 1933 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 845 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-take-buff-stats-k1a-v1.json`;
logs under `private/`.

This batch ports `statistic_comp.statisticTakeBuff` (DAMAGE_CURE_STATISTICS_K1A.md):
`HeroState` gains `take_recent_friend_buff`/`take_recent_enemy_buff`, and
`kit_core._statistic_take_buff` records the faction-selected recency plus the
victim-side speed-down control time, running before `_statistic_make_buff` per
`buff_system.py:172-174`.

C went 841 -> 845 for the 4 additive cases (20 total in `test_cure_statistics_k1a.py`).
The assist resolver still reads `be_attacked` only; wiring in the newly recorded maps
would change accepted kill/assist rewards and is deliberately left to its own bounded
group.

Focused before the full: C 845/845. Environment: PostgreSQL started for this regression
and restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun:
native probes, original-client/device runs, gateway.

Publication audit `take-buff-stats-k1a-v1` PASSES: 1271 files scanned, zero secret or
binary hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged.

## Previous: extended hit-FX coverage verified, 2026-10-24

**PASS `hit-fx-k1a-v2`: 1930 run / 1929 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 841 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-hit-fx-k1a-v2.json`;
logs under `private/`.

This batch extends HIT_FX_K1A.md to the cure and reduce-resource source FX sites.
`deal_cure` and `reduce_resource` now take and validate `fx_proto_index` and emit after
their zero-amount skip; `deal_damage`'s cure/reduce dispatch forwards the index, which
pinned `Action_DealDamage` passes positionally. `Action_AddCardRage`'s site stays
unreachable because card-rage damage is refused.

C went 837 -> 841 for the 4 additive cases (14 total in `test_hit_fx_k1a.py`). Focused
before the full: C 841/841. Environment: PostgreSQL started for this regression and
restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun: native
probes, original-client/device runs, gateway.

Publication audit `hit-fx-k1a-v3` PASSES: 1262 files scanned, zero secret or binary
hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged.

## Previous: hit-FX producer verified (damage path), 2026-10-24

**PASS `hit-fx-k1a-v1`: 1926 run / 1925 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 837 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-hit-fx-k1a-v1.json`;
logs under `private/`. Command:
`.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>`

This batch adds the source combined hit-FX producer (HIT_FX_K1A.md), closing the
"complete producer FX/selection bookkeeping" gap for kit spell damage.
`KitDamage.deal_damage` takes `fx_proto_index`, promotes it through `crit_hit_sfx_index`
for a pre-rolled critical, and buffers one combined row per victim at the pinned source
position; `CombatDamage.flush_hit_fx` publishes the per-target dict frame then the
coexistence list frame once per frame, after the accepted `attacks.flush_fx()`.

C went 827 -> 837 for the 10 additive cases in `test_hit_fx_k1a.py`, now selected in the
runner. One intermediate focused run found a real defect in the new test (the notify
envelope is method index 8 and the opcode lives in the payload); production was correct.
The sight-dependent `NotifySetModelPosition` branch stays an explicit C-SIGHT dependency.

Focused before the full: C 837/837. Environment: PostgreSQL started for this regression
and restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun:
native probes, original-client/device runs, gateway.

Publication audit `hit-fx-k1a-v2` PASSES: 1255 files scanned, zero secret or binary
hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged. Tool: `audit_k1a.py` (hash-guarded successor of the
frozen `audit_c3.py`; only the `runner_change` prose differs).

## Previous: damage/cure/buff statistics verified, 2026-10-24

**PASS `buff-statistics-k1a-v1`: 1916 run / 1915 successful / N1 sole expected
failure** (`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`).
983 inherited, 827 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-buff-statistics-k1a-v1.json`;
logs under `private/`.

This batch extended DAMAGE_CURE_STATISTICS_K1A.md with the source buff/shield
statistics: `kit_core._statistic_make_buff`/`_statistic_shield_add` run just before the
`ON_ADDED_BUFF` publication (`buff_system.py:174`), recording the caster's `ADD_BUFF`
counter, `control_time_detail['speed_down']` (resolved through `AttrProto`, matching
`Buff.IsSpeedBuff`), and `HeroKit.shield_record`, which the shield-absorb path already
read but nothing ever populated. Self shields are exempt, per source.

C went 822 -> 827 for the 5 additive buff cases in `test_cure_statistics_k1a.py` (16
total). One intermediate focused run found a real defect in the new code, fixed: the
record lives on `HeroKit`, not `HeroState`, so the first version raised `AttributeError`
on every shield add.

## Previous: damage/cure statistics verified, 2026-10-24
## Previous: damage/cure statistics verified, 2026-10-24

**PASS `damage-cure-statistics-v2`: 1911 run / 1910 successful / N1 sole expected
failure** (`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`).
983 inherited, 822 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-damage-cure-statistics-v2.json`;
logs under `private/`. Command:
`.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>`

This batch adds source damage/cure statistics bookkeeping (DAMAGE_CURE_STATISTICS_K1A.md):
`HeroState` gains the source `make_total_damage`/`make_hero_total_damage`/
`take_total_damage`/`take_hero_total_damage`/`take_damage_detail`/`take_damage_recent`
fields plus the four cure totals and `be_supported_dict`; `SoldierState` gains the
take-damage fields. `kit_damage._statistics` runs the make-damage then take-damage
blocks in source order, `_health_cure` calls `statistic_hit`/`_make_cure`/`_take_cure`,
and `_mana_cure` calls `statistic_hit` only. `Combat.snapshot()` projects
`take_damage_recent` to a list. The `e_cure` achievement branch stays unported and is
documented, not silently zeroed.

C went 811 -> 822 for the 11 additive cases in `test_cure_statistics_k1a.py`, now
selected in the runner. Two intermediate focused runs found real problems in the new
code, both fixed: `SoldierState` lacked the take-damage fields (21 errors), and the
`deque` made the snapshot non-serializable (6 errors, the same class as review R1).
`random_acceptance_source_k1a.json` was regenerated with its own `--check` tool (only
`kit_damage.py` RNG call line numbers moved). Registration and golden companions were
re-derived with `register_hit_statistics_k1a.py`.

Focused before the full: C 822/822. Environment: PostgreSQL started for this regression
and restored stopped; retained accounts 2 / players 2, port 55432 closed. Not rerun:
native probes, original-client/device runs, gateway.

Publication audit `damage-cure-statistics-v2` PASSES: 1243 files scanned, zero secret or
binary hits, no historical drift, ignore protections verified, index empty, 284 incoming
analysis Python files unchanged. Tool: `audit_k1a.py`, a hash-guarded successor of the
frozen `audit_c3.py` whose only change is the 
`runner_change` prose; the predecessor's
bytes and SHA-256 are recorded in the result.

## Previous: RNG review corrections verified, 2026-10-24

**PASS `rng-review-corrections-v2`: 1900 run / 1899 successful / N1 sole expected
failure** (`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`).
983 inherited, 811 C, 35 E, 47 scoped production hashes, 30 supersessions. Zero other
failures, errors, skips or unexpected successes. Record: `tests-rng-review-corrections-v2.json`;
logs under `private/`. Command:
`.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>`

Two corrections were made in this batch (REVIEW_RNG_ACCEPTANCE_K1A.md):

- `combat_damage.py` - `Combat.snapshot()` projects `KitAttrMod.mutex` to an ordered
  `{key, values}` list. Previously tuple keys made the snapshot non-JSON-serializable,
  which broke both the dev-gateway evidence writer and a real slow/heal-factor buff.
- `kit_damage.py` - `deal_damage` no longer forwards `extra_info` into `deal_cure`,
  matching pinned `Action_DealDamage` (`0e910edd.py:10`). Direct-cure `extra_crit` is
  retained from the one recovered producer (`e28b19dd.py:35`).

C went 810 -> 811 because the incoming `random-recording-v1` record (16:01:49) predates
its own test file (16:02:49) and never ran `test_real_slow_buff_mutex_*`; the added case
is that previously-uncovered test, not a new assertion. The renamed cure fixture
replaces, and does not add to, the incoming case.

Focused before the full: C 811/811 (`focused.py`), both RNG suites 18/18. The
`random_acceptance_source_k1a.json` pin was regenerated with its own `--check` tool
after the production edit; the pre-edit copy is retained at
`private/random_acceptance_source_k1a.pre-r2.json`. Registration and golden companions
were re-derived with `register_hit_statistics_k1a.py`; a first `register_c.py` attempt
failed closed on unscoped production and wrote nothing.

Environment: PostgreSQL started for this regression (was stopped at entry) and restored
stopped afterwards; retained rows unchanged, accounts 2 / players 2. Not rerun: native
probes, original-client/device runs, gateway. Unit/source tests do not replace those tiers.

## Previous: stop/snap and source continuation, 2026-10-24

7K-1A ACTIVE, INCOMPLETE. Incoming handoff independently verified within bounds:
47 production hashes matched speed-dot-review-v1 (1869 run/1868 successful/N1),
13 crash checker tests and saved28-case diagnostic reproduced. No incoming full
regression was rerun solely for unchanged production.

Prepared held-out experiment COMPLETED as diagnostic evidence only:
../phase7k0b-native-contracts/stop_k1a/REPORT.md. Independent tooling18 tests+10
adversarial probes;51 dependencies;56 native runs/0 exceptions/two identical reps.
All28 ordered identities/frames/raw lists and all prefix/stop/snap hypotheses
match proposed unapproved bounds. Independent post-capture review SOUND AS
CAPTURED DIAGNOSTIC EVIDENCE ONLY. No accepted crash contract or consumer.
Query residual0.00048828125, positive-x nearest outcomes and full teleport-action
fidelity remain open; Update integer0/16 meanings UNKNOWN.

113 device Documents/config/package hashes restored byte-identically; guest
unchanged; primary MuMu left running as found; task ADB stopped; project DB stayed
stopped during native work. Frozen diagnostic evidence and accepted tests intact.

Source hit-accounting group VERIFIED WITHIN REVIEWED SOURCE DOMAIN:
REVIEW_HIT_STATISTICS_K1A.md in C,793 focused cases+8 adversarial probes. Fresh full
hit-statistics-v1 PASS1882 run/1881 successful/N1 sole expected failure,793 C/35 E,
zero other failures/errors/skips/unexpected successes. All47 production hashes
matched at that checkpoint; the later cure correction below now changes kit_damage. Retained rows match entry/exit; PostgreSQL restored stopped,55432 closed.
Secret/preservation audit passed1209 publication files and284 incoming Python
files with no secret/binary/historical drift hits; index empty. No reset.
No original-client/gateway tier rerun for source-only hit accounting; native
stop/snap is a separate diagnostic tier, not a replacement for live proof.

RNG service/consumer audit exposed a concrete Action_DealCure extra_crit defect.
Corrected metadata forwarding and the shared roll now pass11 new cases; existing
793 focused cases also pass. Source/lifecycle inventory and interleaved seed trace
are in C/RNG_ACCEPTANCE_K1A.md. Independent review pending. Fresh full
random-acceptance-v1 RUNNING804 C/35 E,47 production hashes. Prior1882 record does
not verify the changed cure path. Retained rows match entry; PostgreSQL running
for this regression, restore stopped afterwards. No seed policy change.
Read-only/noanalysis ARM64 trigger-binding/implementation exports are new native
prerequisite research only; no trigger contract or new device run.

Original C content/native dependencies remain binding. No new module/allowlist,
milestone approval, staging/commit/push or self-approval. OD-A1a authorization stays
within its documented bounds. Choose the next original acceptance gap after an independent closure/dependency
assessment; do not infer milestone completion from the verified source batch. Cross-milestone trigger,
teleport, sight and bullet dependencies are blockers, not completed functionality.

## Previous Opus rotation verification (batch 1), 2026-10-24

**PASS `opus-inborn-v1`: 1838 run / 1837 successful / N1 sole expected failure**
(`test_peer_disconnect_before_intro_deadlines_still_reparents_peer_unit`). 983
inherited, 749 C (729 + 20 new), 35 E. Zero other failures, errors, skips or
unexpected successes. 44 scoped production hashes (42 + `kit_inborn.py`,
`kit_inborn_data.json`). Record: `tests-opus-inborn-v1.json`; logs under `private/`.

Command: `.venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>`

Selection changes, both declared in the runner record:

- added `test_inborn_k1a` (20 cases);
- `test_kit_casting_v2` → guarded successor `test_kit_casting_v3`, which supersedes
  only the unaccepted blanket `cannot_forbid` refusal (`new_supersessions` 26).

Registration: `register_inborn_k1a.py` (earlier registration tools unchanged).
`inborn_source_k1a.py --check` reproduces both records.

Environment: PostgreSQL was stopped at entry, started for the full, and restored
stopped; retained rows match before (`database-opus-inborn-entry-v1.json`) and after
(`database-opus-inborn-v1.json`). Not rerun: native probes, original-client/device
runs, gateway. Unit/source tests do not replace those tiers.

## Previous continuation3 state, 2026-10-23

7K-1A ACTIVE, INCOMPLETE. Incoming implementer2-health-v1 independently reproduced:
1733 run/1732 successful/N1 only. Source damage/R2 and six-row DOT/debuff/R3/R4
groups separately independently APPROVED by /root/review_c3 within their recorded
bounds. Reviews: C/REVIEW_C3_PIPELINE.md and REVIEW_DOT_C3.md. Final full
continuation3-dot-review-v1 PASS1818/1817/N1,729 C/35 E,42 production hashes;
no failures/errors/skips/unexpected successes. Production unchanged since full.
Two speed-dependent DOT rows remain unloaded/native-gated. No milestone acceptance.

Fresh nonflat15Hz ARM64 probe:24 distinct cases, two identical repetitions,48
successful native runs,0 probe errors. Full216 positions/360 own TRANS records
per repetition pass unchanged bounds: maxxz/TRANS0.000030517578125, maxy
0.000001430511474609375. Original v14 evidence retained. Native tooling separately
reviewed before capture; post-capture review SOUND WITHIN MEASURED BOUNDS (REVIEW_CAPTURE_C3.md). Evidence: native_c3/REPORT.md
under analysis/phase7k0b-native-contracts. This is a GB extension candidate only,
not owner-approved OD-A1a or live Captain dash. Crash path and original gates persist.

Retained DB fingerprints match; PostgreSQL restored STOPPED/port closed without
reset. Device113 Documents/config/packages restored byte-identically, guest unchanged;
MuMu and session-started ADB daemon restored STOPPED, generated overlay removed.
Records: database-/service-continuation3-dot-review-v1.json; native_c3/live/
device_integrity-continuation3-nonflat-v1.json and service-restored-c3.json.
866 original analysis files preservation/secret audit PASS(native-final-v1);
284 incoming snapshot/current publication audit PASS(native-current-v2),1084 files
scanned, zero secret/binary/historical drift hits. All42 production hashes still
match the1818 full at final handoff; index remains empty. Empty index, no staging,
commit/push/Opus/self-approval. Original acceptance/checklists remain binding.

Quota primary96% used. Independent native verdict saved; finish final audit/handoff before quota exhaustion. Resume original C acceptance:
owner OD-A1a/registered-root decisions, spl2 crash evidence, actual content consumers
and remaining source service gaps. Do not advance1B/2 before C acceptance/review,
unless genuinely blocked and dependency-ready work is recorded. No approval is inferred.

## Historical checkpoints

# Assignment 1 current verification status

## Active continuation

Full implementer2-lifecycle-v1 PASS1660/1659/N1 with571 C/35 E and41 production
hashes.18 control,16 charge and12 parallel/cache cases pass. First charge
fixture hit the preserved C-SIGHT guard; failed log retained and fixture corrected.
Retained rows match at entry; PostgreSQL running for this full. No new device,
native probe or gateway. Authored work is pending another reviewer.

## Previous implementer 2 final verification, 2026-10-23

**PASS implementer2-dispatch-order-v2:1614 run/1613 successful/N1 sole expected
failure**,525 C/35 E. Zero other failures/errors/skips/unexpected successes.
All38 scoped production hashes match; no production changed after that full.
Record: tests-implementer2-dispatch-order-v2.json.

Independent incoming implementer2-incoming-review-v2 reproduced1601/1600/N1,
512 C/35 E before edits. The first sandboxed attempt lacked local TCP and made
no final record; its private log remains. Authored v1 PASSES1613/1612/N1 before
a follow-up foreign-module probe; final v2 includes the corrected ownership guard.
Three independent observer probes fail before the source-order/self-damage fix
and pass afterwards. Ten new dispatch cases pass, including the source record.
All incoming cases remain selected, with13 additive cases. Failed fixture/setup,
optional-cleanup, empty-dictionary and ownership probes remain in private logs.

Current-hash Captain actor/world witness passes:
../phase7k2-roster-shell/captain-world-implementer2-dispatch-order-v2.json.
Its historical SOL2 status string is unchanged; current authored work awaits
a different reviewer. Independent K0 remains1/91; owner-accepted0/91 recorded.

Pinned notify/hook/payload/cast/immune/root/source-dispatch checks reproduce.
No new native probe or original-client/device run was performed; unit/source
results do not replace those evidence tiers.

Retained database fingerprints match before and after regression. PostgreSQL
restored STOPPED/port closed; ADB port closed. Records: database-implementer2-
review-entry-v2.json, database-implementer2-final-v1.json and service-implementer2-
final-v1.json. No reset/device/gateway/staging/commit/push/delegation/Opus use.
Publication audit verifies866 incoming analysis Python files unchanged except
the declared runner; no historical drift/secret hits. Final audit/manifest
label implementer2-final-v1. Documentation reconciliation needs no new suite.

## Previous Sol1 sequential C checkpoint, 2026-10-23

Full sol1-sequential-core-v1 and v2 PASS1600 run/1599 successful/N1 sole expected
failure,511 C/35 E, zero other regressions.37 production hashes are recorded. A
follow-up probe reproduced duplicate priority metadata surviving a legacy-adapter
replacement. Production cleanup is fixed;17 hook tests and focused C511/511 v3
pass. Captain's two custom source string events were then added from the pinned
helper after reproducing rejection; one additional case and focused C512/512 pass.
Final full sol1-sequential-core-v3 PASSES1601 run/1600 successful/N1 sole expected
failure,512 C/35 E, zero other failures/errors/skips/unexpected successes. All37
scoped production hashes match. Record: tests-sol1-sequential-core-v3.json.

New generic wire6 cases and named registry17 cases do not supersede accepted tests.
The one Captain string-event case is also additive. The unchanged current-tree
actor/world witness passes, recorded in E/captain-world-sol1-sequential-core-v3.json;
the preserved tool's SOL2 status name is historical, all current hashes are recorded
and all Sol1-authored changes still await a different reviewer.
Notify/hook source extractors and cast bytecode inventory --check reproduce.
Initial guessed-opcode and empty-dictionary failures plus the duplicate-priority
failure are retained privately. SOURCE_SERVICES_SOL1.md in C owns bounds.

Retained database rows match after the full; PostgreSQL restored STOPPED/port closed,
ADB stopped. service-/database-sol1-sequential-core-v3.json record restoration.
No device/gateway/native probe was run. No staging/commit/push,
delegation or Opus use. Another reviewer is still required; no milestone acceptance.
The earlier full/result/restoration records below remain historical evidence.
Final publication audit/manifest label: sol1-sequential-docs-v1; all233 incoming
analysis tests/tools unchanged except the declared runner. New source/wire evidence
does not replace native/live proof. Documentation reconciliation needs no rerun.
Post-full source inventory inspect_cast_immunity_sol1.py --check verifies24 source
functions, default literals and AST threshold grouping. No production or selected
test changed after v3, so its1601/1600/N1 remains the current full result.

## Earlier checkpoint

Updated2026-10-23, Sol1. Assignment1 ACTIVE, incomplete. New Sol1 code is awaiting
another independent reviewer; no authored change is self-approved.

## Latest full result

CONFIRMED **sol1-source-payload-v1 PASSES1577 run /1576 successful /N1 sole expected
failure**,488 C/35 E. Zero other failures, errors, skips or unexpected successes.
Record: tests-sol1-source-payload-v1.json. All33 scoped production hashes match.

Independent pre-edit reproduction: sol1-closure-incoming-v1,1565/1564/N1,476 C/35 E.
Intermediate review corrections: sol1-review-corrections-v1,1571/1570/N1,482 C/35 E.
All earlier records, including failures, are preserved.

## Meaningful validation

- Three independent review probes failed on incoming production: lethal publication,
  nonhero attacker events and resolved-damage/HP-floor distinction. Six final review
  cases pass, additionally covering building hits, critical origin and lethal ADDITION.
- Five initial payload cases yielded1 pass/2 failures/2 errors, preserved privately.
  Six current payload cases pass in the full suite, including all13 source arguments,
  shields+floor/overkill, actual decoded cast identity and invalid-context refusal.
- The v3 successor preserves all incoming cases except the obsolete0 subtype assertion;
  actual source actions preserveNone. Original and DeepSeek v2 bytes remain unchanged.
- Captain's unchanged actor/world K0 scenario passed on the sealed incoming snapshot;
  the authored current-tree witness also passes but remains pending independent review.
  Independently verified K0 integrations1/91; finally owner-accepted0/91 recorded.
- Source argument fingerprints regenerate. ARM64 parent-root initialization evidence
  and existing8-case oracle/restoration guards reproduce. This is a GX candidate only,
  awaiting scrutiny, not approval of a consumer.

## Restoration and preservation

Retained accounts, players and migrations match database-sol1-handoff.json exactly.
PostgreSQL restored STOPPED, port55432 closed; ADB daemon stopped. No gateway or device
run occurred. Retained device113-file restoration evidence is unchanged. No reset,
staging, commit, push, delegation or Opus use. service-sol1-closure-final-v1.json and
database-sol1-closure-final-v1.json record the checks.

The publication audit checks all233 incoming analysis test/tool files; only the
explicitly declared runner is excluded from byte equality. Original accepted tests,
source pins, native captures and historical goldens remain unchanged. Final audit
label: sol1-closure-final-v1.

## What was not rerun

No new native probe or original-client session. New native work was hash-gated
read-only/noanalysis headless ARM64 export and verification against preserved captures.
Unit/source tests do not replace live/native evidence. No damaging-client skill is
claimed. Documentation-only reconciliation after this full run requires no test rerun.

## Commands

- Full: .venv\Scripts\python.exe -X utf8 analysis/phase7-autonomous-foundations/run_tests.py <fresh-label>
- Focused C: .venv\Scripts\python.exe -X utf8 analysis/phase7k1a-shared-core/focused.py
- Root metadata: .venv\Scripts\python.exe -X utf8 analysis/phase7k0b-native-contracts/verify_root_metadata_sol1.py --check
- Source payload: .venv\Scripts\python.exe -X utf8 analysis/phase7k1a-shared-core/post_damage_source_sol1.py --check

C/D/E and the original Assignment1 acceptance requirements remain open. See
CLOSURE_GAPS_SOL1.md for the acceptance scoreboard and exact dependencies.

## Control duration and producer continuation (implementer2)

CONFIRMED source: hostile control-duration scaling, explicit ignore, friendly initial exemption,
attribute retiming and original maximum restoration are implemented on neutral clocks.
13 duration cases and four organic attack/ownership cases pass. Four reproduced lifecycle
boundary defects are fixed and pass; failed SpellCheck now retains its source allocated GUID.
The original unaccepted dispatcher assertion is preserved with a hash-guarded successor.
Current full `implementer2-duration-v1` is RUNNING: selected592 C/35 E and41 production hashes.
The preceding full `implementer2-lifecycle-v1` passed1660/1659/N1, but predates these changes.
No native/device evidence tier was rerun. All authored changes remain pending independent review.
PostgreSQL remains running for regression work; retained data is not reset.
Continue immediately into source pre/during-damage events after this verification.

## Verified duration checkpoint and late-damage continuation

Full implementer2-duration-v1 PASSED1681 run/1680 successful/N1 only,592 C/35 E,
41 production hashes. Zero other failures/errors/skips/unexpected successes.
Retained rows match; secret audit passes965 scanned files, no secret hits,866
incoming analysis Python files unchanged except declared runner selection.
PostgreSQL stays running for continuing regression work; no device/native rerun.
Two extra decoded tower attack/ownership cases pass outside that full selection.
Three pinned source late-damage stages now pass ten focused cases: post-resistance
observer, final attacker ratio list and reductions before shields. ADDITION behavior,
first-target flag, shield spending, payload/order and exception policy are covered.
The initial probes reproduced unsupported stages. All authored code remains pending
another reviewer. Current full predates late-damage code. Continue source-ready C.

Current full implementer2-late-damage-v1 RUNNING:608 C/35 E,41 production hashes.
C/DAMAGE_STAGES_IMPL2.md owns three implemented late stages and decoded100101
integration,14 source/mechanism cases plus two tower cases. Production/selection
held fixed. The last completed full remains1681/1680/N1 (duration-v1).
Next source-ready gap: ON_BEFORE_DEAL_DAMAGE veto before immunity/critical/shields.
Authored work is pending a different reviewer; no self-approval or milestone closure.

## Pre-defense verification and immediate health-stage continuation

Latest completed full implementer2-late-damage-v1 PASSED1697/1696/N1 only,
608 C/35 E. Early veto, post-absorption and pre-defense callbacks now add23
passing source cases; focused current631/631 passes. First focused pass had
one generated fixture NameError, fixed; stage-skipping assertions now record
visits outside the source exception boundary. Four guarded unaccepted-test
successors preserve all incoming files and retain other refusal assertions.
Full implementer2-predefense-v1 RUNNING with631 C/35 E,41 production hashes.
Current production/selection held fixed. Health/fatal source callbacks are next:
nine new unselected probes reproduce seven unsupported-stage errors; two pass.
No native/device evidence tier rerun. No approval, no source scope reduction.

## Source health/fatal callbacks implemented, pending review

Full implementer2-predefense-v1 PASSED1720 run/1719 successful/N1 sole expected
failure,631 C/35 E. Audit passed994 scanned files, no secret hits or incoming
analysis drift; retained database rows match. Health-calculation ratios and fatal
proxy vetoes now pass11 source cases plus two decoded organic integration cases.
They suppress post-observers, timestamps, stats, vision and death queue; earlier
source vampire cure remains intact. Amplified reductions recheck existing fatal
state safeguards. Raw/opaque proxy flags and numeric missing-context guards remain.
Focused current644/644 passes. Full implementer2-health-v1 is selected next,
644 C/35 E,41 production hashes. Next acceptance gap is complete source DOT/debuff/
notification/vision/options context; no new module/native/live allowlist is enabled.
Authored code remains pending a different reviewer. No milestone self-approval.

## Usage-limit checkpoint, final continuation state

Owner reports1% usage remaining. All implementation remains unapproved by its author.
Latest completed full predefense-v1:1720 run/1719 successful/N1 only,631 C/35 E.
Health/fatal callbacks implemented in kit_damage.py/combat_damage.py;11 health cases
plus two additional decoded organic cases pass. Focused current644/644 passes.
Full implementer2-health-v1 is RUNNING,644 C/35 E,41 production hashes; do not
mistake prior1720 result for verification of health-stage production. Source/test
selection has stayed fixed since launch. Check tests-implementer2-health-v1.json
and private/full-/tools-/suite-implementer2-health-v1 logs for completion.

NEXT, NOT IMPLEMENTED: complete damage context/options. damage_context_source_impl2.py
and dot_rows_impl2.py generated pinned source records. test_damage_context_impl2.py
contains11 prepared cases, NOT selected in the running runner. The initial fixture
had a NameError; corrected. Meaningful before-v2 run:9 cases, one failure/six errors.
It reproduces actual passive100151 incorrectly emitting NotifyVisionBlown, unsupported
DOT and absent show_text/expose_vision/make_death/is_debuff/extra_info API options.
Two later added cases cover an actual literal DOT row and cure text delegation and
have not been rerun. Literal DOT extraction finds8 source rows and extracts1010041101;
it does not activate that buff, its module, or any hero. No production flag/options
implementation has been started. Remove is_dot refusal only with full flag propagation;
carry context through pre-defense/late/all-over/post observers, wire hit_flash/show_text,
vision exclusions and nonlethal preflight. Existing deal_cure already accepts show_text.

Current source stages implemented: early veto; before-make/before-take; before-mod-health;
final ratios; before-shield reductions; all-calc-over reductions; before-cal-health and
fatal proxy veto. Numeric missing-source context still refuses. Health veto skips later
stats/vision/death, but earlier vampire cure remains source-correct. Amplified health
ratios recheck existing fatal-state guards without reapplying the health floor.

Five guarded unaccepted-test successors are declared: dispatcher v2 plus damage v3,
core-corrections v3, damage-review sol1 v4, organic damage sol1 v2. Incoming866 analysis
Python files remain unchanged except declared runner edits. Generator fixture missing
match import was fixed; focused631 then644 passed. Callback skip probes record visits
outside source exception-catching, avoiding swallowed AssertionError false positives.

No native/device/gateway/ADB run, staging/commit/push, delegation or Opus. Root consumer,
native approvals, original-client proofs and independent review remain open.7K-1A is
ACTIVE, INCOMPLETE. No1B/2 switch. PostgreSQL was stopped at entry and remains running
for this regression pending final restoration; never reset. Update result/restoration
below when complete. Detailed evidence: CAST_LIFECYCLE_IMPL2.md, DAMAGE_STAGES_IMPL2.md.
