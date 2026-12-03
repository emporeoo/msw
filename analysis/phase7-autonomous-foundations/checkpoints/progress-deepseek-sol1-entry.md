# Assignment 1 progress

Updated2026-10-22 by DeepSeek continuation. **ACTIVE, INCOMPLETE.**
Owner explicitly resumed continuous implementation after the prior checkpoint.

ENTRY VERIFICATION (DeepSeek, this rotation): HEAD still4109ce4, index empty, all prior
unstaged work preserved. The previously "in-flight" full run **did complete**: record
`tests-sol-shared-systems-v1.json`, **1156run/1155successful/N1 sole expected failure**,
zero other failures/errors/skips/unexpected successes (timestamp2026-10-22T10:19:17Z).
No conflicting python process remained; every recorded production hash matches the working
tree; retained PostgreSQL is stopped with entry fingerprints unchanged. The earlier
"running, exec28938" note in this file was stale, not a failed run.

ACTIVE task: complete geometry-independent C cooldown/charges, then attributes/buffs/damage.
New source-guided cooldown current-ID/shared-key/reduce/reset and amount recovery services
are implemented;8 focused lifecycle tests plus prior15 core/5 correction tests pass.
Latest completed full snapshot:1203run/1202successful/N1 only,
tests-sol-immune-floor-v1.json. Earlier this rotation: sol-addition-damage-v1
1199/1198/N1, sol-reduce-resource-v1 1195/1194/N1, sol-crit-notify-v1 1187/1186/N1,
sol-bonus-branches-v1 1186/1185/N1, sol-cast-buff-stack-v1 1180/1179/N1,
sol-damage-immunity-v1 1170/1169/N1 and the pre-existing sol-shared-systems-v1
1156/1155/N1.
Cooldown/charge review SOUND (REVIEW_COOLDOWN_AMOUNTS_v1.md),28 focused tests.
Attribute work ACTIVE: added KitAttrMod arithmetic, bounded attribute triggers, source data
pins and pure attribute buff100161/100162 consumers. Fourteen attribute tests pass.
Independent reviews drove death cleanup, late-hook/removal preflight, cooldown eligibility
and zero-speed domain corrections. Expiry timers cancel on removal.
Seven attack integration tests pass: basic/soldier/tower/building consumers, source building
defense bypass, normal-attack block, armor penetration, unsupported hook refusal. The
numeric `physical_attack` helper still refuses a vamp attribute because it has no source
`Spell` (source `CalcAttackerVamp` returns immediately when `spell` is None); the spell
path implements non-AoE vampirism.
Effective shield mismatch corrected: mutation refuses, raw/effective guards across damage
and health paths. REVIEW_SHIELD_RNG_v1.md sound for bounded ordinary inputs. Repeated seed
type and overflow pre-draw checks corrected. Match-owned RNG retains seed/draw count;
seed policy explicitly reconstructed. Modifier branch proof rederives without execution.
Damage limits and capped health cure with single action-wide critical roll/space gate
implemented, REVIEW_LIMITS_CURE_v1.md SOUND.64 combined focused tests pass.
Full sol-limits-cure-v1 passed1121/1120/N1; malformed cure rows are not RNG-atomic.
Mana/resource cure and single-amount buff refresh implemented. GOHOME refresh now omits
inactive effect-duration notify; mana-zero callbacks refuse before action draws/direct
mutation. Corrections independently verified in REVIEW_CASTING_v1.md.
Shared forbid/cost casting services implemented,8 new tests,82 combined focused passes.
Full sol-casting-corrections-v1 passed1144/1143/N1. Review C1 ghost state corrected by
revalidation after cooldown callback and restoration of failed-start status/current/CDs.
GUIDs remain monotonic. Charged callbacks explicitly gate before consumption, including
late CD-hook registration; service callbacks remain, charged-callback integration OPEN.
REVIEW_CASTING_CHARGE_GATE_v1.md SOUND bounded fix,36 focused tests;13castingtests pass.
RNG Choice/Sample/Shuffle/RandInt now implemented,7 tests, independent
REVIEW_RANDOM_SELECTION_v1.md SOUND for sequence/integer domain. Promoted lib/random.py
hash2d2f46bf85b4155a11189cbe6f67dcaf4cc3d79a3bbdf70b026d4932b7fa452b pinned;
integer seed/MT state and unordered container original parity remain UNKNOWN.
Damage boundary increment:5 tests pass, registered hero identity/cached attributes guard,
cross-space HP/vision/death suppression (computed action totals intentionally retained),
source building bypass of ordinary physical immunity corrected. Dedicated tower immunity
remains unported/refused. The new unaccepted attack-test assertion was corrected against
_CheckCanImmune; historical tests unchanged. Independent REVIEW_DAMAGE_BOUNDARIES_v1.md
SOUND, no blocking defect.
Damage immunity/crit/vampirism increment (DeepSeek, this rotation): source
`_CheckCanImmune` MAGIC/TRUE branches now refuse before health (PHYSIC unchanged); source
`CalcSpellCrit`/`spell.is_normal_crit` tri-state critical hits with `crit_bonus` and
`extra_crit_bonus`; `CalcAttackerVamp`+`DealVampireCure` for non-AoE rows including
`all_vamp`/`vamp_type` and the building/ADDITION exemptions; `CalcVictimInherentShield`
(`EUnitResType.INHERENT_SHIELD`) spending resource before health. AoE lifesteal attenuation
stays fail-closed because `game_data/UserdefinedProto.py` is not a pinned source here.
New unaccepted successor `test_kit_damage_v2.py` supersedes the obsolete "can_crit must
refuse" assertion; original `test_kit_damage.py` preserved unchanged on disk.
13 new/updated focused tests; full C focused suite118/118 passes.
Buff/cast increment (DeepSeek, same rotation): source `buff_system.ModifyBuffAmount`
stacking (same-id buff with `max_amount > 1`, delta-only attribute application, clamp and
zero-delete, `REFRESH_TIMER` shape only) and the `StartCastSpell` `forbid_icon` lifecycle
(set before `SpellStart`, cancelled in `SpellEnd`, rolled back with cooldowns/cast state on
a failed start) plus `spellGetSlotsByIndexes` mapping for indexes0-4/7 with 5/6/8/9
refusing. `break_event`/`break_cd` cooldown re-entry refuses before the cast status is
cleared. Data gained `EBuffAmountTimerType` and `NotifyModifyBuffAmount` from the pinned
consts/notify schema; regeneration is byte-identical.
Full C focused suite now128/128; full assignment suite1180/1179/N1.
Review request (NOT an independent review): ../phase7k1a-shared-core/
REVIEW_REQUEST_C_DAMAGE_BUFF_CAST.md.
Bonus-branch increment (DeepSeek, same rotation): `CalcTotalBonus` now implements the
`src_source`/`src_power` term with the source's asymmetric guard (`src_source > 0 or
victim is not None` only on the self-bonus path), and `CalcAttackerDamage` implements the
building-victim exemption (`victim.is_building and attacker.is_hero and unit is victim and
type_ in (CH, LH, MH) -> 0`). Six focused tests. Full C focused suite now134/134; full
assignment suite1186/1185/N1 (tests-sol-bonus-branches-v1.json).
Crit-notify increment (DeepSeek, same rotation): `_apply_health` gained an `is_crit`
keyword and `KitDamage._modify_health` threads the `DealDamage` critical result into the
252/253 replication row, so a critical spell hit now reaches the wire flag instead of
being reported as non-critical. One focused test. Full C focused suite now135/135; full
assignment suite1187/1186/N1 (tests-sol-crit-notify-v1.json).
Reduce-resource increment (DeepSeek, same rotation): `Action_ReduceResource`
(`EDamageType.REDUCE_MANA`) with the source bonus/max/extra/pct order, zero-clamp and
`NotifyUnitMana`; `CARD_RAGE` stays fail-closed (no modelled match rage resource).
Eight focused tests; `test_kit_damage_v2.py` updated because type 4 is now implemented.
Full C focused suite now143/143; full assignment suite1195/1194/N1
(tests-sol-reduce-resource-v1.json).
Addition-damage increment (DeepSeek, same rotation): `common_town_portal` subscribes BOTH
`ON_TAKE_DAMAGE` and `ON_TAKE_ADDITION_DAMAGE` in source; the port only wired the first,
so an ADDITION-sub-type hit could not break a recall channel. `KitCore.take_damage` now
takes an `addition` flag, `_apply_health` publishes the ADDITION event for
`EDamageSubType.ADDITION` (5) rows, and end/unsubscribe clears both keys. Four focused
tests. Full C focused suite now147/147; full assignment suite1199/1198/N1
(tests-sol-addition-damage-v1.json).
Immune-floor increment (DeepSeek, same rotation): `KitDamage._modify_health` refused
`immune_health_pct` even though the accepted `_apply_health` already implements the exact
source `min_health` clamp. The refusal is removed; four focused tests pin that health stops
at the floor while the action still reports the unclamped computed total (source
`Action_DealDamage` accumulates `real_damage`, not `health_reduce`). Full C focused suite
now151/151; full assignment suite1203/1202/N1 (tests-sol-immune-floor-v1.json).
Direct raw old G2B economy run46/42 had four well-regeneration mismatches; it bypasses the
approved I2 isolated_regen successor mapping. All four actual v2 successor tests pass;
latest full runner owns regression verdict.
No new live ability exposed; legacy damage consumers must be reconciled before attribute
buff abilities enter live allowlists. Native movement/sight gates unchanged.
Governing scope: PLAN.md, WORKFLOW_ADDENDUM.md, master SCOPING_v2.md.
HEAD4109ce4871a79ea416a215f3eb068b509876b126 and empty index retained.
Prior work preserved. No staging/commit/push/history rewrite.

## Confirmed current checkpoint

A (7K-0B): first-consumer domains approved under OD-A1 optionA, within
OWNER_ACCEPTANCE_v11.md only. v7 finite fixtures remain approved separately.
B (7J-3): implemented, independently reviewed and preserved, default-off tower scaling.
C (7K-1A): partial, default-off --kits. D/E (7K-1B/7K-2): not started.

Latest completed full suite **1144run /1143successful /N1 sole expected failure**, zero other
failures/errors/skips/unexpected successes: tests-sol-casting-corrections-v1.json.
All983 inherited behavioral tests and current byte/golden guards ran. Independent
correction review32 focused tests passes; clock mapping review four checks passes.
Retained database fingerprints match assignment entry: database-sol-final.json.
Two accounts/two players preserved; PostgreSQL temporarily running for regression;
gateways stopped. Re-fingerprint and restore stopped DB state after this rotation.

## Implemented and verified this rotation

- Entry verification: actual HEAD/index/tree checked, all previous unstaged work preserved.
  Fresh entry1075/1074/N1 includes Opus's later damage/selection/native tests.
- Independent entry scrutiny of v11-v14, kit production and successor/golden tooling:
  ../phase7k1a-shared-core/REVIEW_SOL_ENTRY.md,38 focused tests.
- Corrected recall FX immediate destruction (False), added source default effect666/667
  notifications before buff661/662. Missing667 caused the stuck Channeling label in run3.
- Added source-guided cooldown service for current QWER/recall IDs: reduction before
  integer conversion, ON_SPELL_ENTER_CD mutable reductions, start/deadline storage,
  opcode88 private routing and ultimate faction+private routing. Notified summoner/equip
  sharing refuses pending C-SIGHT; no live88 consumer or F1 closure claim.
- Selection port now binds the hash-checked root map and complete original building
  registry, rejects off-clear centres/unknown or duplicate buildings before registration.
  Native live adapter assumptions about priority/exclusion/ground units remain open.
- Missing source damage/cure callback subscribers now refuse before health mutation.
- v14 complete-field successor validator checks16cases/144frames/240own-faction TRANS
  records, exact counts/fields/frames and native returns; max xz/TRANS0.000030517578125,
  y0. All heights are zero. Original frozen predictions/comparisons are untouched.
- Current assignment runner fixes existing approved successor clock cleanup by effective
  test identity plus callable identity. Historical test assertions/allowlists unchanged.
  Independent diagnosis reproduced concurrent patch leakage while golden bytes passed.
- C publication audit successor includes C public evidence and ignores private material.

## Actual original-client evidence

CONFIRMED run5 on reviewed current production: learning through real opcode124, learned
Blink icon, recall start/channel/completion, teleport to well, channel bar and overhead
label clear; second recall interrupted by genuine rocker input. Original receivers
92/85/183/90/661/662/466/2/84/320/57/666/667 complete, zero runtime tracebacks.
Record: ../phase7k1a-shared-core/live/learning_recall_run5.json.
No88/full-kit/spl2-cast/summoner proof. Damage/death interrupts remain offline-only.
Client-state observer did not reattach after combat reload; no state-trace claim.

Runs3/4/5 each restored113 documents/config/packages byte-identically; retained guest
unchanged. Integrity records are in ../phase7k1a-shared-core/live/.
Run3 is preserved as PARTIAL: genuine learning/channel/teleport but stale overhead label.
Run4 proves no gameplay: operator missed unchanged180s capture window before input.
Run2's matching epoch, zero bytes/WAIT_CONNECT and opening-movie screenshots confirm a
UI-readiness failure, not failed guest-verification logic. PlayCCvideo Ready is not
interactive guest readiness. Use screenshot-guided native chooser/guest/terms entry,
then the existing selection helper. Do not replay wait_login.py blindly.

## Review and preservation

REVIEW_SOL_ENTRY.md and REVIEW_SOL_CORRECTIONS_v1.md distinguish prior work from Sol
changes. Four required corrections resolved for the narrow subset; no full C completion
verdict. REVIEW_CLOCK_MAPPING.md reviews fixture diagnosis/runner correction and audit C.
Original C test_kit_core.py unchanged; unaccepted test successor test_kit_core_v2.py adds
source effect notifications, explicitly recorded by current runner. Accepted historical
tests/seals/pins/native predictions unchanged. Corrected production hashes are registered
by register_c.py; original golden expected output bytes unchanged.

Failed records retained: entry-v1 sandbox socket denial (no full result), corrections-v1
1082/1080/N1 plus clock-cleanup error. Corrections-v2 fixes the actual runner alias bug.
No acceptance relaxation. No historical native probe rerun or new native device probe.

## OPEN blockers and owner decisions

- OD-A1a remains UNAPPROVED. Independent full-field validation supports only the16flat
  v14 fixtures directly. Capture held-out non-flat15Hz cases before asking for a whole
  OD-A1 spatial-domain extension; preserve numeric bounds and event-frame identity.
- spl2 crash path remains uncaptured/unapproved; keep it off live allowlists even if
  cadence is approved. No GM approval granted. 1001 is not K1/K2.
- Flash arbitrary IsObstacle/GetNearestPoint2 contract and Heal enemy cooldown sharing
  require C-TELEPORT/C-SIGHT work. Existing radius sight inference does not authorize them.
- Remaining C: full lifecycle/validation and charged callback cast integration,
  full damage/attributes/buffs/hooks/passive effects, RNG consumer closure, source packer
  closure, scoped1001 abilities and common_lv_up/home_speed_refresh.
- Registered non-hero spell damage/reward paths remain OPEN and are the largest remaining C
  gap: `KitDamage._hero` still refuses any non-hero victim, so a spell cannot damage a
  soldier, tower or monster. That needs the wave/tower reward preflight and the source
  `statisticTakeDamage` branch, not just an arithmetic port.
- `common_lv_up` (spell10013) and `home_speed_refresh` (spell10014) are NOT implementable
  yet: their buff protos (100130 callback/damage tick, 100014/100002 attr buffs) are absent
  from `kit_core_data.json`, and both need trigger/switch-combat-status infrastructure that
  is not ported. `home_speed_refresh` also needs `Action_AddTriggerUnit` (geometry).
  Evidence: `extract_core_data.py` only merges `COMMON_SPELLS`/`EXTRA_BUFFS`; checklists
  ../phase7k0-kit-contract/checklists/common_lv_up.json and home_speed_refresh.json.
- AoE lifesteal attenuation (`lifesteal_aoe_attenuation` =0.5) is read from
  `game_data/UserdefinedProto.py`, which is not in the promoted source lock. Porting it
  requires pinning that table first; the branch stays fail-closed until then.
- D/E and final integrated Assignment1 acceptance remain open, not deferred completion.

## Exact next action

Continue geometry-independent C work: registered non-hero spell damage/reward paths
(the largest remaining C gap), richer buff hooks/timers (callback/shield/per-amount
timers), `common_lv_up` and `home_speed_refresh` (both blocked on unpinned buff protos
100130/100014/100002 — see OPEN), shared cast validation/interruption (`CheckSpellCaster`'s
`spellCheckBuff` needs `BuffEffect` flag tables that are not pinned), and RNG consumer
closure. Then re-register C hashes (`register_c.py`), run the latest runner with a fresh
label, and get an INDEPENDENT review of REVIEW_REQUEST_C_DAMAGE_BUFF_CAST.md before
calling these increments accepted. Keep charged callback integration and all
geometry-dependent live consumers gated. Preserve seed-policy and
CONFIRMED/INFERRED/UNKNOWN labels. Re-fingerprint retained DB and confirm it stays
stopped. Then finish C and proceed to D/E sequentially under the existing authorization.
Do not request a new scope. Do not restart accepted geometry research or completed tower
scaling.

## Files changed/added this rotation

DeepSeek production: kit_core.py (buff stacking, forbid_icon, ADDITION event),
kit_core_data.json (regenerated: EBuffAmountTimerType, NotifyModifyBuffAmount),
kit_damage.py (immunity, crit, vamp, inherent shield, src_source, reduce_resource,
immune floor), combat_damage.py (immunity fields, is_crit, damage_sub_type).
DeepSeek C tests: test_kit_damage_v2.py (successor), test_damage_immunity_vamp.py,
test_cast_forbid_icon.py, test_damage_bonus_branches.py, test_reduce_resource.py,
test_addition_damage_break.py, test_immune_health_floor.py, test_buff_refresh.py (updated).
DeepSeek tooling/records: extract_core_data.py, run_tests.py (C suite list + second
successor), register_c.py regenerated manifest, REVIEW_REQUEST_C_DAMAGE_BUFF_CAST.md,
private/fingerprint_db.py, private/read_source.py, seven tests-sol-*.json records,
PROGRESS/TEST_STATUS/REPORT/REVIEW_PACKAGE/HANDOFF/ROADMAP updates.
Earlier Sol production: kit_core.py, kit_core_data.json, kit_damage.py, kit_selection.py.
C tooling/evidence: extract_core_data.py, test_kit_core_v2.py, test_core_corrections.py,
three live summaries, session3/4/5 observer/restoration records, two independent reviews.
Native tools: validate_force_rate_v14_v2.py, test_force_rate_validation_v2.py,
force_rate_validation_v14_v2.json. Native originals remain unchanged.
Assignment: run_tests.py, behavioral_runner.py, C successor/golden companions, audit_c.py,
review/DB/test records, PROGRESS/TEST_STATUS/REVIEW_PACKAGE/DECISIONS/PLAN.
Canonical state: HANDOFF.md and ROADMAP.md. No unrelated documentation edits.
