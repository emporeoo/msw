## Current continuation, 2026-10-24

RNG/healing batch independently reviewed with two required fixes and closed as
verified: REVIEW_RNG_ACCEPTANCE_K1A.md. R1 corrected a CONFIRMED production defect -
`Combat.snapshot()` published tuple-keyed `KitAttrMod.mutex`, so any hero with a
mutex-masked speed/heal attribute made the snapshot non-JSON-serializable and the dev
gateway could not write an evidence record. R2 corrected a CONFIRMED source-fidelity
defect - `deal_damage` forwarded `extra_info` into `deal_cure`, but pinned
`Action_DealDamage` does not (`0e910edd.py:10`); only a direct `Action_DealCure` caller
supplies `extra_crit` (`e28b19dd.py:35`). Full rng-review-corrections-v2 PASS1900/1899/N1,
811 C/35 E.

Source damage/cure statistics bookkeeping implemented and verified: DAMAGE_CURE_STATISTICS_K1A.md.
`statisticMakeCure`/`statisticTakeCure` totals, per-spell cure detail, the pinned
`EImproveType` counters and support recency now run in `DealHealthCure`/`DealManaCure`
source order. The `e_cure` achievement tier stays unported and documented. 7 additive
cases; full cure-statistics-k1a-v1 PASS1907/1906/N1,818 C/35 E,47 production hashes.
Author work; independent review pending. Current regression/service state belongs to
../phase7-autonomous-foundations/TEST_STATUS.md. Original acceptance remains binding.

## Previous: stop/snap and source continuation, 2026-10-24

Held-out stop/snap experiment completed and independently sound as diagnostic only:
../phase7k0b-native-contracts/stop_k1a/REPORT.md.56 native runs/0 errors;51 bound
dependencies;18 checker tests; full frozen target/frame/prefix/stop predictions
match proposed unapproved bounds. Device113 hashes restored and services restored.
Per-call attribution is measured within those fixtures; query-input residual,
positive-x snaps and full teleport fidelity remain open. No accepted crash contract.

Source hit accounting is independently SOUND WITHIN REVIEWED SOURCE DOMAIN:
REVIEW_HIT_STATISTICS_K1A.md,793 focused cases+8 adversarial probes. Fresh full
hit-statistics-v1 PASS1882/1881/N1, zero other regressions; retained rows match,
PostgreSQL restored stopped.47 production hashes match the record. No module/allowlist
or whole damage-pipeline acceptance. Current regression/service state belongs to
../phase7-autonomous-foundations/TEST_STATUS.md. Original acceptance remains binding.

## Earlier bounded speed checkpoints

7K-1A ACTIVE, INCOMPLETE. Opus Batch 2 speed repair is VERIFIED WITHIN ITS BOUNDS:
separate review SOUND (46 focused +10 adversarial probes), final full
speed-repair-final-v3 PASS1862/1861/N1,773 C/35 E,46 production hashes, zero other
failures/errors/skips/unexpected successes. fountain.py remains byte-identical.
Earlier failed opus-speed-v1 and intermediate full records are preserved.
C/REVIEW_BATCH2_INCOMING.md, REVIEW_SPEED_REPAIR.md and SPEED_CONTRACT_K1A.md own details.

Retained rows match before/after; PostgreSQL restored STOPPED without reset.
Saved native speed comparison revalidated exactly. New crash diagnostic is a
separate native evidence tier, not original-client spell proof. Earlier speed-repair
publication audit passed1141 files and308 inherited analysis Python files.

Continuing C's original acceptance: the two
speed-dependent periodic DOT rows and source slow-count bookkeeping are implemented,
separate review SOUND (94 focused +12 adversarial probes), full speed-dot-review-v1
PASS1869/1868/N1,780 C/35 E,47 production hashes; zero other regressions. No hero module,
live allowlist, native domain, owner acceptance or milestone closure follows.
OD-A1a option A authorized by the owner via recommendation delegation; spl2 crash,
C-TRIGGER/C-TELEPORT/C-SIGHT/bullets and
original-client content proofs remain open. No early1B/2 switch while actionable C
work remains. No staging, commit, push or self-approval.


Next held-out model is now prepared in analysis/phase7k0b-native-contracts/stop_k1a/:
independent model review COHERENT UNACCEPTED MODEL PREPARATION,28 cases/20 collisions/
four blocked stops/45 dependencies. No new probe/checker/freeze/capture yet. Next
implement source-ordered per-call pool observation and complete checker, independently
review tooling, then freeze/capture/restore/review. Position bounds remain unapproved.
Fresh publication audit: secret_audit-stop-model-v1.json in the assignment folder.

## Earlier reports

## Current continuation3 state, 2026-10-23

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

## Earlier reports and review requests

# Implementer 2 active source lifecycle and damage continuation

7K-1A ACTIVE, INCOMPLETE. Incoming Sol1 review remains separate in
REVIEW_IMPLEMENTER2_SOL1.md. No authored implementation has self-approval.
Review CAST_DISPATCH_IMPL2.md, CAST_LIFECYCLE_IMPL2.md and DAMAGE_STAGES_IMPL2.md,
with their pinned extractors/records, production modules and additive tests.
The guarded dispatcher v2 replaces only the unaccepted no-GUID-on-failed-check
assertion on _InitSpellById evidence; the original bytes remain unchanged.

Authored scope now includes neutral cast/control ownership and duration retiming,
actual owned-silence organic/tower integration, three late-damage stages and the
real100101 producer context/first-target scopes. No new hero/module allowlist,
native consumer approval, native/device run or milestone completion is claimed.
Registered-root membership/consumer approval and original acceptance gaps remain.
Current full implementer2-late-damage-v1 is running with608 C/35 E,41 production
hashes. Latest completed duration-v1 passed1681 run/1680 successful/N1 only.
Assignment1 TEST_STATUS.md owns current verification and environment state.

Continue directly into pinned early-veto and post-absorption source stages after
verification. New failing probes are unselected in the running full; production
and selected tests remain fixed until it finishes. Review source spelling,
mutation-list order, real versus unshielded/vamp amounts, callback error policy,
cleanup ownership, source frame limits and preservation of every native gate.

## Prior checkpoint records

# Implementer 2 current continuation, 2026-10-23

7K-1A ACTIVE, INCOMPLETE. REVIEW_IMPLEMENTER2_SOL1.md reviews the sealed incoming
Sol1 tree, full1601/1600/N1, with required R1 observer-order/self-damage correction.
CAST_DISPATCH_IMPL2.md records authored correction and bound recall module/TIME
coroutine, source checks and callback policy, all pending another reviewer.
Full v1 PASSES1613/1612/N1; final ownership-guard full
implementer2-dispatch-order-v2 PASSES1614/1613/N1,525 C/35 E. Counts and restoration
are owned by Assignment1 TEST_STATUS.md. No native/live/milestone acceptance.

## Prior records

# Current sequential continuation, 2026-10-23

7K-1A remains ACTIVE, INCOMPLETE under the owner's new one-milestone policy.
ACCEPTANCE_CHECKLIST.md maps original requirements to remaining work; extraction
coverage1.0 is not implementation coverage. SOURCE_SERVICES_SOL1.md records the
implemented generic wire packer and named hook registry, pending independent review.
Six wire plus18 hook/name cases are new; focused C512/512 passed. Latest full
sol1-sequential-core-v3 PASSES1601/1600/N1,512 C/35 E, zero other regressions.
All37 production hashes match. Full regression and
environment state are owned by Assignment1 TEST_STATUS.md. No new live ability,
native approval or C completion is claimed. Continue cohesive cast lifecycle work.

## Earlier continuation checkpoints

Assignment1 ACTIVE, incomplete. Sol1 independently reviewed DeepSeek's sealed incoming
snapshot as SOUND WITH REQUIRED FIXES R1-R3 (REVIEW_SOL1_DEEPSEEK_SNAPSHOT.md).
Independent full sol1-closure-incoming-v1 reproduced1565/1564/N1. Three post-damage
boundary defects were corrected; sol1-review-corrections-v1 passed1571/1570/N1,
482 C/35 E, zero other regressions. Those authored corrections await another reviewer.

A subsequent source-payload increment forwards all13 source arguments on actual spell
and organic kit attacks and preserves source sub_type=None. See POST_DAMAGE_PAYLOAD_SOL1.md.
Six focused payload cases pass; the latest full sol1-source-payload-v1 passes1577/1576/N1,488 C/35 E. Numeric legacy producers still lack the source Spell/pre-shield
record; general event semantics and pre-calculation hooks remain open. No passive,
C/D/E completion, new native consumer or live allowlist is claimed.

Assignment1 PROGRESS.md/TEST_STATUS.md own current verification/environment state.
The sections below are historical checkpoints and do not assert current RUNNING states.

## Historical phase records

# Current Sol2 implementation continuation,2026-10-23

Assignment1 ACTIVE, incomplete. New single-amount combined defense/shield buffs include
actual source1007413-1007416. COMBINED_SHIELD_CONTRACT_SOL2.md in C owns bounds;10 new
cases and focused C461/461 pass. E DAMAGE_LIFECYCLE_SOL2.md and its test cover all91
registered victims through real kit damage, shield/attribute cleanup, death rewards and
runtime-scheduled well rebirth. This is partial lifecycle integration, not new K0 acceptance.

Full sol2-combined-roster-v2 is RUNNING (C461/E24). First full1537/1535/N1 plus one
historical synthetic-combination refusal failure is preserved; production declaration
guard fixes it, historical tests unchanged. Prior passing full1528/1527/N1 retained.
Current production and test selection frozen during regression. All new Sol2 code,
source tooling and evidence PENDING independent review; author has not self-approved.

Incoming Sol1 review SOUND WITH REQUIRED FIX R1 and Captain1/91 independent incoming
K0 disposition remain separate. Parent-tile fixtures pending scrutiny, no consumer
approval. D bullets/displacement and other-hero attack/native gates unchanged. No
original-client damaging ability or live expansion. Assignment PROGRESS.md and
TEST_STATUS.md own current environment/full-result status. Retained DB running for
regression; no reset, device untouched, no staging/commit/push or Opus use.

## Historical records, superseded only within the bounds above

# Current organic critical/lifesteal increment

2026-10-23, Sol1. PENDING INDEPENDENT REVIEW. See ORGANIC_ATTACK_CONTRACT_SOL1.md,
organic_attack_source_sol1.py/json and test_organic_attack_damage_sol1.py. Review
CombatDamage._apply_kit_physical_damage and its existing KitDamage pipeline integration;
primary/secondary selection and kits-off behavior retain their historical paths. Numeric
soldier/tower helpers still refuse unsupported crit/vamp inputs. Five new cases pass;
C419/E22 focused passed before source-record addition. Full organic-attributes-v1 is
RUNNING with production frozen; prior QWER full1489/1488/N1 passed. No new original-client
proof, hero/skill allowlist, geometry contract or acceptance change. Earlier review debt
below remains. Current full/environment state belongs in Assignment1 records.

# Current default QWER switch increment

2026-10-23, Sol1. PENDING INDEPENDENT REVIEW. See QWER_SWITCH_CONTRACT_SOL1.md,
switch_source_sol1.py/v3 JSON, kit_switching.py/data and test_kit_switching_sol1.py.
Fourteen source-mechanism cases include real scheduler return, upgrade during switch,
cooldown variants, death flag, event policy and cleanup. C415/E22 focused pass; full
sol1-qwer-switch-v1 running. Prior full distance-v1 passed1475/1474/N1. All original
accepted assertions and incoming115 tests/tools remain preserved. The existing source
buff-add dispatcher was renamed _publish_source_event for reuse; its behavior is retained.
No native/device evidence, live skill, completed passive or acceptance change follows.

# Current source roster and distance consumer continuation

2026-10-23, Sol1. PENDING INDEPENDENT REVIEW. C remains incomplete.

Review SPELL_DISTANCE_CONTRACT_SOL1.md, spell_distance_source_sol1.py/json,
test_spell_distance_sol1.py and KitCore/KitAttributes current source-distance consumer.
Review internal roster switch initialization and cd_reduce lookup correction with E's
LEARNING_CONTRACT_SOL1.md and test_roster_learning_services.py. Casts remain gated;
atk_distance, unsupported actor registries and C-TELEPORT remain fail-closed. No native
contract or live allowlist expansion. Current focused C401/E22 pass; full services-v1
1468/1467/N1 precedes distance changes. See Assignment1 TEST_STATUS.md for latest runs.
Earlier authored corrections below retain independent-review debt.

# Latest source lifecycle correction, 2026-10-23

Sol1 corrected dead-hero timed nonreserved buff eligibility. This was an implementer
followup finding, not an independent verdict on Sol1's own new code. Contract:
BUFF_DEAD_ELIGIBILITY_SOL1.md. Two of five source-branch tests failed before correction;
all five now pass, and C focused394/394 passes. Full sol1-dead-buff-v1 passed1456/1455/N1 with394 C and10 E. New correction requires another reviewer.
Captain America K0 candidate rerun captain-k0-sol1-v2.json passes with current hashes.
No acceptance, live exposure, native probe or geometry approval changed.

## Previous stable continuation

# Sol1 continuation, 2026-10-23

Assignment1 and C remain **ACTIVE, INCOMPLETE**. Incoming Sol2 production independently
reviewed SOUND WITH REQUIRED FIX R1 in REVIEW_SOL1_SOL2_SNAPSHOT.md. Sealed snapshot
sol1-sol2-review-entry.json reproduces384 focused and1445/1444/N1 full. Later authored
corrections need another reviewer; no self-approval or Phase7P/Opus audit.

CONFIRMED: five regression cases showed coverage refusals swallowed by animation and
coroutine exception handlers. Corrected handlers now propagate UnsupportedCombat; failed
generator bodies release timers/active registration without completed-state or parent
continuation. Ordinary source runtime-error semantics remain unchanged. Contract:
CALLBACK_REFUSAL_CONTRACT_SOL1.md. Original five failures are preserved, not rewritten.

Full sol1-callback-k0-v1: **1451 run /1450 successful /N1 sole expected failure**,389 C
and10 E, zero other failures/errors/skips/unexpected successes. Focused389/389 C and10/10 E
also pass. Captain America has one complete offline source-roster K0 integration candidate,
not accepted K0 or live proof; see ../phase7k2-roster-shell/K0_CAPTAIN_CANDIDATE_SOL1.md.
No production change enabled a hero/skill or added a geometry model.

CONFIRMED bytecode: DistanceCheckAndBack polls100ms, compares3D length using strict <,
creates a return bullet and destroys outbound on equality/excess, then loops again.
There is no explicit break. Destroy-callback cancellation through ClearDistanceCheck is
therefore an implementation dependency; native callback timing remains UNKNOWN.
verify_throw_distance_sol1.py and throw_distance_sol1_v2.json hash-gate that conclusion.
OD-A1 approves neither crash-unit nor smart-guided/accelerated shield-return consumers.
No native/device run, new original-client ability, geometry approval or parity claim.

Fresh publication audit sol1-stable-v3 passes588 files and115 incoming tests/tools without
secrets/binaries/historical drift. A failed new-auditor v1 record is retained: it compared
Sol2-authored successors/docs against the obsolete Sol1 baseline. The corrected auditor
uses immutable incoming tests and the actual sealed Sol2 tool snapshot. Final audit and
service-state evidence are recorded in Assignment1 PROGRESS.md/TEST_STATUS.md.

## Earlier snapshot and retained findings

# 7K-1A shared core (Assignment 1 checkpoint C): in progress

2026-10-22, implementers Opus and Sol. **Not complete.** Implemented subset independently
reviewed in REVIEW_SOL_ENTRY.md and REVIEW_SOL_CORRECTIONS_v1.md. Default-off
behind `--kits` (combat gateway, movement stage). Source-guided hand port; original
dedicated-server parity is unknown. Geometry use is limited to owner decision OD-A1
(../phase7k0b-native-contracts/OWNER_ACCEPTANCE_v11.md).

## Sol2 continuation, current

CONFIRMED: independently reviewed the incoming Sol1 snapshot sealed in
sol2-review-entry.json. Verdict SOUND WITHIN THE DOCUMENTED IMPLEMENTED DOMAIN:
REVIEW_SOL2_SOL1_SNAPSHOT.md and FINAL_REVIEW.md. Incoming focused271/271 and full
sol2-review-entry-v1,1323/1322/N1, reproduced. No final Phase7P audit or Opus quota used.

Sol2 authored owned shield lifecycle/creation-ratio callbacks and explicit buff caster
ownership/replacement. SHIELD_CONTRACT_SOL2.md and CROSS_CASTER_CONTRACT_SOL2.md own
exact bounds. Continuation adds13 shield/notify-only amount-callback cases and23 source
animation/break-clock cases, in SHIELD_AMOUNT_CALLBACK_CONTRACT_SOL2.md and
ANIMATION_CLOCK_CONTRACT_SOL2.md. Neutral coroutine/action bridge and teardown add19 cases,
in COROUTINE_CONTRACT_SOL2.md; current focused368/368. Latest full sol2-roster-offline-v2
passed1410/1409/N1, including349 C and9 E cases. Current coroutine full is running.
Earlier animation1401/1400/N1, amount1378/1377/N1 and ownership1365/1364/N1 are preserved.

Source shield-throw branch corruption was resolved against hash-pinned Python2 bytecode
without executing recovered code: throw_branch_sol2.json and LIVE_COMBAT_ROUTE_SOL2.md.
This is source-porting progress only. Projectile/native/default skill-dispatch closure and genuine
client-driven combat-skill proof remain absent. No new live spell or geometry approval.
All Sol2-authored code awaits independent review. Prior snapshot findings below remain
historical; unresolved.md records current open work. Retained DB fingerprints match
Sol1 entry in database-sol2-final.json; PostgreSQL currently RUNNING for continued suites,
initially stopped. E has begun offline all91 construction/model/regen/respawn verification,
without K0 completion or live exposure. See ../phase7k2-roster-shell/REPORT.md.
No device or ARM64 probe was run during Sol2 work.

Publication/preservation: Assignment1 secret_audit-sol2-handoff-final.json and
package_manifest-sol2-handoff-final.json; database-sol2-final.json retains exact row
fingerprints; service-sol2-handoff.json records the prior stopped handoff only. All100 incoming
test files are unchanged, alongside the full runner's historical guards. Sol2 source
branch/implementation findings still require another implementer's independent review.

## Historical increment 1 (current extensions above and in contracts)

## Current geometry-independent increment (2026-10-22)

### Sol1 continuation (current)

CONFIRMED: reviewed DeepSeek's pre-edit snapshot against pinned source, reproduced151
focused passes and validated prior1203/1202/N1 record/production hashes. Required fixes
are recorded in REVIEW_SOL1_DAMAGE_BUFF_CAST.md; authored corrections/extensions await
independent review. No Opus quota, live ability expansion or new geometry approval.

Registered first/continuous wave soldiers and attackable tower/base buildings now use
spell category limits/ratios, building scaling/defence/guard and existing once-only
death/rewards/structure victory. Statistics record actual removed HP and building assist
timestamps; monsters still have no authoritative lifecycle/reward owner and refuse.
Source/scenarios: NONHERO_DAMAGE_PLAN.md and nonhero_source_preflight.json.

Source-pinned AoE/limited-count lifesteal, extra critical bonus, spell penetration of
extra armour, fully absorbed recall interruption, correct passive metadata, bounded
REFRESH_TIMER decrement/zero-delete and once-only buff extra_value are implemented.
Buff contract: BUFF_AMOUNT_CONTRACT_SOL1.md. Neutral per-amount timer branches are
implemented; buff_timer_branches.json proves they bypass ordinary expiry, and
buff_timer_runtime.json pins integer/reset/retained-metadata semantics. Source inherited
effect eligibility and amount/cost callbacks are also implemented offline.

Latest clean full tests-sol1-buff-groups-v1.json passed1323/1322/N1, including271
focused C checks. Earlier socket-bind failed record and unchanged2/2 followup remain
preserved. Resources publish source mana-zero/change/max events; economy publishes
level-up after level notification and before spell points. Buff pre/post-delete hooks,
owned forbid tokens, grouped replacement/inherited expiry and source sfx-only dispatch
are implemented offline. SpellEnd/BreakChannel use source event_spell arguments.
RESOURCE_CALLBACK_CONTRACT_SOL1.md, BUFF_DELETE_CONTRACT_SOL1.md,
BUFF_FORBID_CONTRACT_SOL1.md, SPELL_END_CALLBACK_CONTRACT_SOL1.md and
BUFF_GROUP_CONTRACT_SOL1.md own bounds/source references. Shield lifecycle research is
in SHIELD_LIFECYCLE_PLAN_SOL1.md and is NOT implementation. common_lv_up's odd zero-cure
and callback/expiry mapping are pinned, but passive/tick activation remains unported.
Retained database fingerprints match entry; PostgreSQL restored stopped. Sol1-authored
changes remain pending independent review. No additional live/native proof.
Prior claims below describe their historical snapshots. No new native/device run.

### DeepSeek continuation increment (historical snapshot)

CONFIRMED offline, default-off behind `--kits`, no new live consumer:

- Damage immunity: source `_CheckCanImmune` MAGIC (`MAG_DAMAGE`) and REAL (`TRUE_DAMAGE`)
  branches now refuse before health, matching the existing PHYSIC branch. The building
  attacker branch still consults only TOWER_DAMAGE and refuses the unported tower
  immunity lifecycle. New fields: `HeroState.immune_magic/immune_true_damage/immune_tower`,
  `SoldierState.immune_magic`.
- Critical hits: `damage_system.CalcSpellCrit` and the `DealDamage` tri-state
  `spell.is_normal_crit` expression, including `crit_bonus` and `extra_crit_bonus`, with
  the source reset to `None` after the victim loop step so one action rolls at most once.
- Vampirism: `CalcAttackerVamp` + `DealVampireCure` for non-AoE rows, covering
  `vamp_type`, normal-attack `atk_vamp`, PHYSIC `phy_vamp`, MAGIC `spell_vamp` and the
  additive `all_vamp`, with the source building-victim and ADDITION exemptions. The rate
  is preflighted before health mutation; the cure runs after it.
- `CalcVictimInherentShield`: `EUnitResType.INHERENT_SHIELD` spends the victim's resource
  pool by the full damage value before health, and leaves a dead victim's pool untouched.
- Buff stacking: source `ModifyBuffAmount` for a same-id buff with `max_amount > 1`,
  applying only the amount delta through `ModifyBuffAttr`, clamping at `max_amount`,
  deleting at zero and re-using `REFRESH_TIMER` semantics. `del_buff` removes the full
  stacked amount.
- Cast lifecycle: the `StartCastSpell` `forbid_icon` branch (set before `SpellStart`,
  cancelled in `SpellEnd`, rolled back with cooldowns and cast state on a failed start)
  and the `spellGetSlotsByIndexes` mapping for indexes 0-4 and 7.

Still fail-closed: AoE lifesteal attenuation (`game_data/UserdefinedProto.py` is not a
pinned source), stacked shields, dodge, damage-event subscribers, non-hero victims,
building ratios, `immune_tower` lifecycle, `CARD_RAGE`/`DEATH_ENERGY` damage rows,
per-amount buff timers
(`REMAIN_TIMER`/`MULTI_LOOP_TIMER`/`AMOUNT_LOOP_DECREMENT_REFRESH`), buff replacement with
`is_reset_timer` False, buff lifecycle hooks and `break_event`/`break_cd` cooldown
re-entry (needs the animation clock).

Later increments in the same rotation: `CalcTotalBonus` `src_source` bonuses with the
source asymmetric guard and the hero-spell building-victim CH/LH/MH exemption; the
`DealDamage` critical result now reaches the 252/253 `is_crit` wire flag via a new
`_apply_health(is_crit=...)` keyword; `Action_ReduceResource` (`REDUCE_MANA`) with the
source max/extra/pct order; the source `ON_TAKE_ADDITION_DAMAGE` recall subscription
(`_apply_health(damage_sub_type=5)` publishes the ADDITION event, which breaks the channel
exactly like ordinary damage); and the redundant `immune_health_pct` refusal removed, since
the accepted `_apply_health` already implements the source `min_health` clamp.

Verification: full C focused suite **151/151**, full assignment suite
`tests-sol-immune-floor-v1.json` **1203 run / 1202 successful / N1 sole expected
failure**, zero other failures/errors/skips/unexpected successes. Review request (not a
review): [REVIEW_REQUEST_C_DAMAGE_BUFF_CAST.md](REVIEW_REQUEST_C_DAMAGE_BUFF_CAST.md).

### Sol increment (retained)

CONFIRMED offline: cooldown current-ID/shared-key/reduce/reset and per-hero charge recovery
services,8 focused tests, REVIEW_COOLDOWN_AMOUNTS_v1.md SOUND. Modifier arithmetic,
bounded attribute triggers and actual100161/100162 pctr buffs have14 focused tests.
Independent attribute reviews drove ordinary death cleanup, reserved retention, timer
cancellation, symmetric removal preflight, late-hook refusal, spell cooldown eligibility
and zero-speed refusal. No broad callback/transaction completeness claim.

Seven new tests exercise kits-only attribute consumption by actual basic/soldier damage
entry points and tower/building numeric producers. NORMAL uses atk_block/atk_damage_reduce;
building attackers retain the source defensive-multiplier bypass. Extra armor penetration
and post-armor enhancement are covered. Effective/raw shield guards and shield mutation
refusal correct REVIEW_ATTACK_ATTRIBUTES_v1.md's finding; reviewed in
REVIEW_SHIELD_RNG_v1.md. Live allowlists remain unchanged.

Full tests-sol-casting-v1.json:1139run/1138successful/N1 sole expected failure,
zero other failures/errors/skips/unexpected successes. Failed-start corrections postdate
that record; sol-casting-corrections-v1 is running. No new live ability exposed.
No new original-client or native run. No dedicated-server parity claim.

MatchRandom retains an integer seed and draw count; source RollChance truncation,
inclusive comparison and always-draw semantics are implemented. Replacement-server seed
policy is explicitly labelled; original seed/sequence parity unknown. Health cure now
uses one shared critical roll per action, caps before extra/pct, crit before heal ratios,
and a source different-space gate. Hero spell damage limits apply in max/min/max_hero/
min_hero order before ratios/extra. REVIEW_LIMITS_CURE_v1.md SOUND for those bounded paths.
Malformed critical cure rows may consume a draw before refusing; no atomicity claim.

Mana/resource cure now follows source factors, caps, signed resource changes and resource
ignore_die=True. Unported mana-zero/resource callbacks refuse before action draws and direct
mutation. Simple max-amount1 buff refresh retains GUID/attributes/original display maximum,
replaces expiry and notifies buff duration; GOHOME has no priority active effect and sends
no effect-duration refresh. Stack/callback/replacement/damping paths remain open.

Shared KitCasting implements forbid token sets, private notifications, per-token neutral
clock expiry, global-None precedence and source cost affordability/percentage/subtraction.
Parent-tile cannot_forbid exemption stays gated. Failed cooldown/start refusal restores
status/current spell/cooldown records, retaining monotonic GUIDs; arbitrary callback effects
are not transactional. Charged callback integration explicitly refuses before consumption
and remains open. REVIEW_CASTING_CHARGE_GATE_v1.md confirms the bounded correction.
The direct charge services still support their source callbacks.13 casting tests pass.

verify_modifier_branches.py hash-gates normalized mod_data bytecode and reads xdis only,
without executing recovered code. modifier_branches.json records successful-return jump
targets593 (UpdateAttr) and858 (_UpdateMutexAttr), correcting misleading decompiler
fallthrough. This proves those control-flow edges, not every modifier branch.

| Part | Source | State |
|---|---|---|
| Generated data `kit_core_data.json` | `extract_core_data.py` from the 7K-0 kit data and pinned literals (no recovered code executed); `--check` regenerates byte-identically | CONFIRMED derivation |
| Learning, opcode 124 | `OnNotifyUpgradeSpell`, `spellUpgrade`, `_spellUpgradeSwitchSpell`, `IsUltraSpell` | 92 `NotifySpellLvState` to ALL with `[(slot, spell_id, distance)]`; 125 for first spl4/summoner level; next-spell and switch-chain advance; points/need list via the existing economy |
| Cast entry, 489 action 3 | `_ConvertSpell`, `_ProcSpellCommand`, `CheckSpellCaster`, `_CheckSpellBreakSpell`, `StartCastSpell` (`forbid_icon`), `SpellEnd` | Slot casts decoded from the authentic receipt shape; `forbid_icon` tokens set/cancelled around the cast and rolled back with cooldowns/cast state on a failed start; `break_event`/`break_cd` re-entry refuses before mutation; atk1 stays with the accepted decoder; unported spells raise UnsupportedCombat |
| Lifecycle | `StartCastSpell`, `Action_PlayMainAnimation`, `SpellEnd`, `EnterSpellChannel`, `SpellChannelEnd`, `BreakChannel` | 85/183/84/90 in source order, recipient-only 90 |
| Hooks and timers | `eventPublish`/`eventSubscribe`, timer wheel | Per-hero hook registry; match-clock timers, FIFO at equal due tick |
| Recall 10000 | `common_town_portal` | Start: 85, 183, 78 bind fx, 90 (6000, 1008), 320 `InReturn`, GOHOME 661, 466. Completion at 6000 ms: teleport (2) to the faction well, fx 78/57, 320, 84. Breaks: damage (ABNORMAL 3), ADDITION damage (ABNORMAL 3), rocker move (MOVE 1), a different spell or attack command (NEXT_SPELL 6), death (4) |
| Damage/cure pipeline (`kit_damage.py`) | `Action_DealDamage`, `DealDamage`, `CalcTotalBonus`, `CalcAttackerDamage`, `_CalcVictimResist`, `CalcSpellCrit`, `CalcAttackerVamp`, `CalcVictimInherentShield`, `_CheckCanImmune`, `DoModifyHealth`, `Action_DealCure`, `DealHealthCure`, `DealVampireCure`, `CalcCureBeforeModifyHealth`, `visionBlown` | Hero spell victims, PHYSIC/MAGIC/REAL limits and per-type immunity, critical hits, non-AoE vampirism, inherent shield, health/mana/resource cure and action-wide health-cure crit; arithmetic-only lambdas; existing health/death/notify path. Stacked shields, dodge, DOT, non-hero spell victims, AoE lifesteal and unported subscribers remain open/refused. Existing physical producers consume represented modifiers |
| Buffs | `AddBuff`, `AddBuffFromProto`, `ModifyBuffAmount`, `ModifyBuffAttr`, `DelBuffFromUnit`, `SendBuffNotify`, `ResetBuffDuration` | Simple timed attribute and notify-only buffs, source-ordered666/667 before661/662, single-amount refresh, `REFRESH_TIMER` stacking with delta attribute application, ordinary death cleanup/reserved retention. Other timer shapes, callbacks, groups, non-ALL notify and unported effects refuse |
| Cooldowns (current subset) | `StartSpellCooldown`, `spellGetMaxCooldownReal`, `NotifyUISpellCooldownWrapper` | Current-ID/shared keys, reduction/reset, start/deadline storage and per-hero charge recovery.88 private, ultimate faction then private; notified summoner/equip sharing refuses pending C-SIGHT. Charged callback cast integration and live88 proof remain open |
| Basic-attack interplay | `_CheckSpellBreakSpell` | Attack command breaks a channel; while a non-channel kit spell runs it is dropped |

## Measured fixture used by recall

v12 session13 (../phase7k0b-native-contracts/wells_v12.py, wells_comparison_v12.json):
native IsObstacle is False at both well centres, so recall's Action_Teleport does not snap;
GetHeight 12 (faction 1) and 11 (faction 2). The frozen forecast for the faction-2 well
(obstacle -> snap to 446,446) **failed** and is preserved: native IsObstacle(x, z) without a
unit does not apply that building raster. Restored byte-identically.

## INFERRED / UNKNOWN (labelled in code)

- INFERRED: `well.position.y` equals native GetHeight at the well centre.
- INFERRED: equal-tick timer order is creation order (source time wheel slots are Python 2
  dicts keyed by increasing timer GUIDs), so GOHOME 662 precedes the recall end sequence.
- INFERRED: auto-attack does not recast while a kit spell runs (the source auto-attack
  system's interaction with a channel was not traced).
- INFERRED: spell priorities are the equal default, so a main-cast attack is not broken.
- INFERRED: `gohome` has no server effect handler (it appears only in display data).
- UNKNOWN: the move command's first frame during a channel (`_ProcMoveCommand` returns
  `can_move` False after the break; the project applies rocker input immediately).
- Passive inborn cast, passive upgrade, live cooldown-88 consumer, Flash, Heal, spl1/spl2/
  spl4 casts, force move, C-SHAPE consumers: **not implemented**. The damage pipeline has no live consumer yet.

## Blocked consumers (open work, not completed functionality)

- **Heal 10009**: geometry-free target pick (`GetDistanceUnitToUnit` is Python over synced
  positions), but `StartSpellCooldown` for a summoner spell shares the cooldown with enemy
  factions that see the caster (`OPEN_FACTION_CD = True`, `mapper.IsInSightOfByFaction`).
  The server's hero sight is an INFERRED radius model, so this waits for C-SIGHT (7K-1B).
- **Flash 10005**: `Action_Teleport` snaps an obstacle target with `IsObstacle` and
  `GetNearestPoint2` at arbitrary points. OD-A1 does not approve live use of those APIs, and
  v12 showed the circle-raster model mispredicts unit-less `IsObstacle`. Needs a measured
  contract and owner approval (C-TELEPORT).
- **spl2**: stays off live allowlists until its crash path is captured (OD-A1).

## Verification at Sol continuation checkpoint

CONFIRMED: full `tests-sol-core-corrections-v2.json` is **1082 run / 1081 successful /
N1 sole expected failure**, zero other failures/errors/skips/unexpected successes.
Includes original983 behavioral tests, core-v2 15, damage5, selection5, corrections5,
and two complete-field v14 validator tests. Original C tests remain unchanged;
runner records the unaccepted test successor needed for corrected effect notifications.

The preceding corrections-v1 full run had one unexpected clock-cleanup error,
retained unchanged. Independent diagnosis/reproduction found that a pinned I2
successor ran under its old node ID, bypassing existing Mock-only clock cleanup.
The current assignment runner resolves the already-approved effective test identity
and checks installed callable identity; no accepted test, allowlist or byte assertion
changed. Independent review: ../phase7-autonomous-foundations/REVIEW_CLOCK_MAPPING.md.

CONFIRMED original client on reviewed current production: live/learning_recall_run5.json.
Authentic124 learning, learned Blink icon; recall start, channel and well teleport;
channel bar and overhead label clear; second recall interrupted by real rocker input.
92/85/183/90/661/662/466/2/84/320/57/666/667 original receiver completion verified,
zero runtime tracebacks. Damage/death interrupts remain offline-only. No88 or full-kit
live claim. All113 documents/config/packages restored byte-identically in runs3/4/5;
retained guest unchanged. Run3 remains partial (stuck label), run4 missed the unchanged
180s capture window and proves no gameplay. Original run1/2 failures are preserved.

run2 diagnosis CONFIRMED: its matching epoch and WAIT_CONNECT/zero bytes reject a
server-side guest-verification failure. Saved entry screenshots still showed the opening
movie while login controls were tapped. The PlayCCvideo Ready marker does not establish
interactive guest readiness. Runs3/5 used actual screenshots for movie skip, native
account chooser dismissal, guest confirmation and policy screens; the original proof
predicates were unchanged. Legacy wait_login.py must not be treated as proof of readiness.

Independent corrections (REVIEW_SOL_ENTRY.md / REVIEW_SOL_CORRECTIONS_v1.md): FX False,
source default effect add/delete notifications, complete source damage callback refusal,
and selection root-map/building registry boundaries. New live consumers still must assert
unit priority/exclusion/ground configuration. Full damage, attributes, buffs/hooks/passives,
RNG, charges and remaining C functionality remain open work. C is not complete.
