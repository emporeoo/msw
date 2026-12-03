# MSW Revival Roadmap

A short milestone index. Current technical state is in [HANDOFF.md](HANDOFF.md); detailed
history, acceptance criteria and evidence for every phase are in `analysis/<phase>/`
(`REPORT.md`, `REVIEW_PACKAGE.md`); agent rules are in [CLAUDE.md](CLAUDE.md). Earlier,
longer versions of this file are in git history (up to commit `e416173`).

Development ended during Assignment 1. The remaining milestones below describe the original plan and may guide a fork.

## Status at project close

| Milestone | Status |
|---|---|
| Phase 7 master scope v2 | **ACCEPTED by the owner and published (2026-10-21); owner-committed at `d13025f`.** Target: PvE Clash Easy with exactly five humans against five skill-using Easy bots; all 91 kits and 100 items; five genuine original clients; 27 milestones in the accepted plan. Current: autonomous Assignment 1 (7K-0B, 7J-3, 7K-1A/1B, 7K-2), one modifying implementer; geometry approvals remain mandatory. [Scope v2](analysis/phase7-master-scope/SCOPING_v2.md), [acceptance](analysis/phase7-master-scope-revision-v1/OWNER_ACCEPTANCE.md) |
| Assignment 1: Gameplay Foundations | **Discontinued in progress.** Tower scaling, the shared kit core, partial roster integration, and native research are preserved. 7K-1A and 7K-1B remain incomplete. The C-TRIGGER oracle is prepared and awaits capture. [Technical handoff](HANDOFF.md), [assignment report](analysis/phase7-autonomous-foundations/REPORT.md), [acceptance checklist](analysis/phase7k1a-shared-core/ACCEPTANCE_CHECKLIST.md) |
| 7K-0 kit contract and oracle spike | **Owner-committed at `4109ce4`; corrected Opus review READY FOR OWNER CONTRACT DECISIONS.** Research only. 149 repeated ARM64 native cases, 38 GX / 50 GB / 61 GM-candidate projections on a narrow domain; 997/996/N1. No GB/GM criteria approved. C-SHAPE rotation/ties/sight and 1001 spl2 non-penetrate movement investigated in Assignment 1 checkpoint A. [Final review](analysis/phase7k0-kit-contract/FINAL_REVIEW.md), [report](analysis/phase7k0-kit-contract/REPORT.md), [contract](analysis/phase7k0-kit-contract/CONTRACT.md) |
| 7J-2 continuous minion waves | **Independently reviewed (FIXED); owner-committed at `94ae3ce`.** Explicit opt-in source schedule, scaling/rewards, siege/super minions, passives and bounded retention. Review fixed late-binding paired-lane journal loss under continuous compaction and tightened live-evaluator caster matching (verdicts unchanged). 983/982/N1; first-wave v4 and continuous v2 goldens byte-identical to predecessors; original-client LW1-LW8 (attempt 3) valid for final code; 30-minute benchmark within budget (base HP staging disclosed). Restorations/DB pass. [Final review](analysis/phase7j2-continuous-waves/FINAL_REVIEW.md), [report](analysis/phase7j2-continuous-waves/REPORT.md) |
| 7J-1 source first wave | **Independently reviewed, owner committed at `2133472`.** All 24 soldiers, both mid lanes; default-off first-wave cap. Review fixed death-path 128s/lost retick and three AI node deviations (golden v2). 926/925/N1; historical protections preserved. Original-client L1-L6 (attempt 7) and L2-L6 on final production (attempt 8); restorations/DB pass. Ten ARM64 oracle cases; explicit movement/sight/trigger/bullet residuals. [Final review](analysis/phase7j1-first-wave/FINAL_REVIEW.md), [report](analysis/phase7j1-first-wave/REPORT.md) |
| 7J-0 scripted native movement fixture | **Independently reviewed: ACCEPTED (no fixes needed); committed by owner at `7810efd`.** [Final review](analysis/phase7j0-native-movement/FINAL_REVIEW.md). Owner addendum v2: all 11 trajectories/34 own WALK/STOP records exact; source-supported explicit entitlement and scoped opcode 6. Original client: three segments, 32 intermediate positions over 3.401 s, run/idle, stop within 0.6603 units, zero receiver exceptions. 826/825/N1; all five device restorations and retained DB hashes pass. Full sight/AOI and C8 observer parity remain deferred; the subsequent first wave is scoped separately in 7J-1. [Completion report](analysis/phase7j0-native-movement/COMPLETION_REPORT_2026-10-20.md), [review package](analysis/phase7j0-native-movement/COMPLETION_REVIEW_PACKAGE.md) |
| EQ-1 seven-item equipment core | **Independently reviewed: SOUND WITH EXPLICIT DEFERRALS (no fixes needed); committed by owner at `e4279e4`.** [Final review](analysis/phase-eq1-equipment-core/FINAL_REVIEW.md). 814/813/N1, real PostgreSQL, zero exclusions; 1,825 historical paths unchanged. Authentic 496/497, real buy/compose/sell, two 193-damage hits, HP receivers and result equipment icon; all three device restorations pass. Separate owner-authorized milestone after committed 7I-2 and before 7K, independent of 7J. Master acceptance gate unchanged. [Report](analysis/phase-eq1-equipment-core/REPORT.md), [review package](analysis/phase-eq1-equipment-core/REVIEW_PACKAGE.md) |
| 7I-2 structure protection, well and base victory | **Independently reviewed: SOUND. Owner-authorized F1/F2 correction applied; committed by owner at `b5602c1`.** 795/794/N1, real PostgreSQL; 1,700 historical paths unchanged. Nine owner-approved successor slots (v2 bodies) and the v2 current-world seal; originals and v1 preserved. Original-client staged lane/base kill, WIN/results/hall/requeue, well receivers, protected selection refusal and correction 669/661/670/662 receivers pass. F3 default immunities carried. [Final review](analysis/phase7i2-structure-victory/FINAL_REVIEW.md), [report](analysis/phase7i2-structure-victory/REPORT.md) |
| 7I-1 tower combat | **OWNER-ACCEPTED in this chat; committed at `3b47b2a`.** Independent closure review SOUND WITH REQUIRED FIXES, applied (462 unit refs); 759/758/N1, pins v5. [Closure review](analysis/phase7i1-tower-combat/CLOSURE_REVIEW_v1.md), [report](analysis/phase7i1-tower-combat/REPORT.md) |
| 7H-2 organic hero attack, assists and repeat kills | **CLOSED (owner-accepted; independent review SOUND WITH REQUIRED FIXES, R1 joystick-breaks-chase and R2-R4 repairs applied). 697/696/N1, real PostgreSQL, zero exclusions; two-enemy fixture approved as a bounded mechanism proof; live chase-cancel verification and the 200 ms cooldown nuance carried to future movement integration. Awaiting owner commit; exactly five owner-approved versioned contract replacements, originals preserved. Final original-client proof confirms hero attack/chase/secondary damage, two kills, proximity shares and well returns; damaging assists and third+ kills source/integration tier. [Review](analysis/phase7h2-organic-hero-combat/FINAL_REVIEW.md), [report](analysis/phase7h2-organic-hero-combat/REPORT.md)** |
| 7H-1 hero death, hero-kill rewards and respawn | **BOUNDED-COMPLETE (owner re-scope to the controlled-trigger, first-kill, no-assist core; independent review SOUND after bounded repairs): 649/648/N1 with no exclusions; 15 sealed 7G-2B scenarios byte-identical; original-client receiver proof passed (visual partial). [Review](analysis/phase7h1-hero-death-respawn/FINAL_REVIEW.md), [addendum](analysis/phase7h1-hero-death-respawn/SCOPING_ADDENDUM.md)** |
| 7G-2B passive economy, hero level-up, regeneration and spell points | **BOUNDED-COMPLETE (Opus review plus closure pass): 610/609/N1 twice; 15-scenario / 1,427-frame seal accepted; separate retained-guest L0 and one-client 180 s economy proof. F1 cooldown-UI notify is an owner-accepted limitation (to 7K); F8 identifying prose redacted. [Review](analysis/phase7g2b-economy-leveling/FINAL_REVIEW.md), [evidence](analysis/phase7g2b-economy-leveling/CONTINUATION.md)** |
| 7G-2A authoritative match runtime and send isolation | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES; F1/F2 production and F6 runner fixes applied; F5 accepted historical-seal exception); committed and pushed at `3b92fbd`** |
| 7G-1 match-end skeleton | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES; R1 paired teardown production fix and R2-R5 label corrections applied)** |
| 7F-2 one organic melee basic-attack path | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES, documentation-only, applied)** |
| 7F-1 authoritative direct damage and one non-hero death | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES, documentation-only, applied)** |
| 7D-2 building removal lifecycle | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES, documentation-only, applied)** |
| 7E-1 combat-entity lifecycle without collision mutation | **Complete, independently reviewed (SOUND WITH REQUIRED FIXES, documentation-only, applied)** |

7D-2 outcome (Success A): tower/base/static footprints persist through death/release and are
removed only at match teardown; building release is sight-only at the mapper (`SetDisableQuery`
is called by Python but is a native no-op on buildings); the only authentic runtime add/remove,
tower cure 4999 (`MAP_CURE` 73, r0), is collision-neutral. See
[REPORT](analysis/phase7d2-removal-lifecycle/REPORT.md) and
[FINAL_REVIEW](analysis/phase7d2-removal-lifecycle/FINAL_REVIEW.md).

7E-1 adds all 36 delay-show placements, six ordinary cure-4999 spawns, spell-conditional
cure clearing and sight-only static release. Two one-client mechanism attempts are
recorded; the second verifies client mapper effects without collision change. It does
not add damage or healing. See [REPORT](analysis/phase7e1-combat-entity-lifecycle/REPORT.md)
and [REVIEW_PACKAGE](analysis/phase7e1-combat-entity-lifecycle/REVIEW_PACKAGE.md).

7F-1 adds one controlled stationary 4039 fixture, authoritative direct damage,
ordinary soldier death and one-recipient gold/EXP retained by later syncs. The original
client confirms the HP/bar and reward sequence. That milestone deferred organic attacks,
configured skills, waves/AI, towers and hero death. See the
[REPORT](analysis/phase7f1-direct-damage/REPORT.md) and
[REVIEW_PACKAGE](analysis/phase7f1-direct-damage/REVIEW_PACKAGE.md) and
[FINAL_REVIEW](analysis/phase7f1-direct-damage/FINAL_REVIEW.md). Production code needed
no change. Its scoped successor is 7F-2 below.

7G-2A replaces per-session clocks with one `MatchRuntime` per match: a single 15 Hz
clock, ordered phases, one lane per bound human unit and an ordered `ALL`/`FACTION`/
`RECIPIENT` journal that each session drains through its own cursor. It also repairs the
scoped send/lock violations (S1-S6). It adds no economy; frame output is preserved (paired computer-hero layer *state* now
follows the intro layer, as in single sessions; see FINAL_REVIEW F3).
Golden replay over 15 scenarios is byte-identical against the sealed pre-change baseline.
One accepted paired test encoded the old per-session layer premise; it was corrected under
an explicit owner-approved supersession with the original bytes and hash preserved, and no
production change. 7G-2B continuation is current below. See
[REPORT](analysis/phase7g2a-match-runtime/REPORT.md) and
[REVIEW_PACKAGE](analysis/phase7g2a-match-runtime/REVIEW_PACKAGE.md) and
[FINAL_REVIEW](analysis/phase7g2a-match-runtime/FINAL_REVIEW.md).

7F-2 adds original attack-control 489, source-timed 100101 melee physical attacks,
repeat/297/movement recovery, the low-health execution and retained death-drain work.
One original client confirms selection, timed hits, stop/resume, one kill/reward and
later reward retention. The capture writer failed after the minimum observations;
that limitation is explicit. See [REPORT](analysis/phase7f2-organic-basic-attack/REPORT.md)
and [REVIEW_PACKAGE](analysis/phase7f2-organic-basic-attack/REVIEW_PACKAGE.md) and
[FINAL_REVIEW](analysis/phase7f2-organic-basic-attack/FINAL_REVIEW.md). Production code needed
no change. Its authorized successor is 7G-1 below.

## Completed milestones

| Milestone | Status | Result | Evidence |
|---|---|---|---|
| 1-3 | Complete | Preservation, script-archive recovery, revival-vs-original diff | `analysis/revival-diff/`, `tools/MSW_SCRIPT_DECODER.md` |
| 4-5 | Complete enough | Transport/protocol observation, first server response, account creation/promotion, login success to lobby | `analysis/phase5*`, `protocol-login/`, `login-completion/` |
| 6A | Complete | Stable minimal hall | `analysis/phase6a-hall-bootstrap/` |
| 6B | Complete | Persistent project guest/account/player (PostgreSQL) | `analysis/phase6b-persistence/` |
| 6C | Complete | Original Hero Training setup | `analysis/phase6c-practice/` |
| 7A | Complete | Online vs-computer match allocation and combat handoff | `analysis/phase7a-match-handoff/` |
| 7B | Complete | Combat gate handshake and session login | `analysis/phase7b-combat-login/` |
| 7C-1 to 7C-7 | Complete | Battle bootstrap, roster/selection/confirmation, loading, map init, startup to the pre-228 boundary | `analysis/phase7c1-*` to `phase7c7-*` |
| 7C-8 | Complete | Gameplay start, clock/sync, healthy online movement | `analysis/phase7c8-sync/` |
| 7C-9 | Complete | Native-exact static collision; two real clients in one match | `analysis/phase7c9-collision-replication/` |
| 7D-1 | Closed (`e416173`) | Development-only dynamic obstacle mechanism (building 27 remove/restore) | `analysis/phase7d1-dynamic-collision/` |
| 7D-2 | Complete/reviewed | Real removal lifecycle: static persistence, collision-neutral cure | `analysis/phase7d2-removal-lifecycle/` |
| 7E-1 | Complete/reviewed | Delay-show, six cures, conditional clear, collision-neutral release | `analysis/phase7e1-combat-entity-lifecycle/` |
| 7F-1 | Complete/reviewed | Controlled direct damage, soldier HP/death, once-only rewards retained by sync | `analysis/phase7f1-direct-damage/` |

## 7E-1 scope (complete, reviewed)

[FINAL_REVIEW](analysis/phase7e1-combat-entity-lifecycle/FINAL_REVIEW.md). Implemented scope,
with no collision mutation or broad damage engine:

- [x] Delay-show for all 36 placements with `delay_show_time` (skipped in autocard mode): 350 to all,
      351 per faction (an early enemy-hero trigger informs only that faction).
- [x] Six cure-4999 spawns (245), only for the six tier-1 631 towers. Collision-neutral.
- [x] Sight-only building release under `building_lifecycle` (footprints kept; targetability from
      Python/unit state), wired only with an explicitly scoped, source-backed death trigger.
- [x] Cure clear only via the source path (`OnBuildingDie` with a tower spell, then `ClearTowerCure`).
- [x] Handle tower orientation 0 explicitly and fail closed.
- [x] Carry the N1, F2, F4 and UDP/KCP gates.

Early-trigger/opposite-faction delivery remains source/test-only; exact native trigger
boundary and external scheduler tie order are UNKNOWN. Its scoped successor is the
bounded 7F-1 direct-damage milestone above. Its successor 7F-2 is complete within the scope above and independently reviewed.

Before any authentic collision-changing runtime object (hero-skill summon door 68, OBB): align D1/D2/D3,
add OBB native differentials, bind a fresh registry per match.

## Unfinished Phase 7 plan (master scope v2, accepted)

Authoritative detail, gates and dependencies are in
[SCOPING_v2.md](analysis/phase7-master-scope/SCOPING_v2.md) Â§3 and Â§11
([dependency_map_v2.json](analysis/phase7-master-scope/dependency_map_v2.json)). Sol scopes and
executes from it (Â§18). For Assignment 1 only, the owner-authorized
[workflow addendum](analysis/phase7-autonomous-foundations/WORKFLOW_ADDENDUM.md) consolidates
five checkpoints into one final review package; native approval gates remain unchanged.

| Order | Milestones |
|---|---|
| 1 | **7K-0 committed**; Assignment 1 begins with 7K-0B continuation, then 7J-3 sequentially |
| 2 | 7K-1A cast/damage/attribute/buff core (**INCOMPLETE AT CLOSE**, default-off `--kits`: learning, recall, cooldowns/charges, casting, attributes, buffs incl. stacking, damage immunity/crit/vamp/shield/inherent shield, cure, RNG, `forbid_icon`); 7K-1B projectile/displacement/trigger/sight core (1001 kit, recall, summoner spells) |
| 3 | 7K-2 roster shell (91 heroes); 7N-1 five-human combat container |
| 4 | EQ-2A stat items; 7K-3, 7K-4 PvE-pool batches; EQ-2B effect items |
| 5 | 7M-1 Easy AI with skills; 7K-5A/5B PvE-pool gated heroes; 7L jungle; 7M-2; EQ-2C; 7N-2 party/queue/matchmaking |
| 6 | 7N-3 five-human acceptance (**P7-PLAYABLE**) |
| 7 | 7K-6..8, 7K-G2, 7K-9/10, 7K-11A/B remaining human-pickable kits |
| 8 | 7P final integration audit and correction (**P7-COMPLETE**) |

The v1 direction below is historical. Its D-1 bot subset is superseded by v2's source-guided
skill-using Easy AI.

## Accepted Phase 7 direction (v1, historical)

The owner accepted [the Phase 7 master scope](analysis/phase7-master-scope/SCOPING.md)
and D-1's bounded computer-hero subset: lane follow, nearest valid target/basic
attack, retreat to well at low HP, and respawn. That bot work is future scope.

**7G-1** is complete: authentic surrender, game over, transient results, hall return
and a fresh second match without gateway restart pass in one client. The independent
review ([FINAL_REVIEW](analysis/phase7g1-match-end/FINAL_REVIEW.md)) found SOUND WITH
REQUIRED FIXES; the paired lost-hall teardown fix and evidence-label corrections are
applied. Paired voting/teardown remain source/test tier; no progression or settlement
was added. The production 180 s combat capture boundary is carried. See its
[report](analysis/phase7g1-match-end/REPORT.md) and
[source-path correction](analysis/phase7g1-match-end/notification_order.md).
7G-1 is committed and pushed at `4e78ff3`.

**7G-2 is split and 7G-2A is implemented**
([scoping](analysis/phase7g2-scheduler-economy/SCOPING.md)):

- **7G-2A:** a match-owned scheduler that changes no behaviour, plus send isolation.
  Complete, independently reviewed and committed at 3b92fbd.
- **7G-2B:** owner approved RESCOPE decisions 1-3 and Codex implemented the
  continuation. DeepSeek production/data and original 46 tests remain unchanged;
  Codex added narrow C1-C3 assertions, exact independent oracle and 28 cases.
  Current full suite passes 605/604/N1. Historical rejected records and seals are
  preserved. After a tested Codex watcher fix and explicit one-attempt extension,
  separate guest L0 and one-client 180 s economy proof passed. Gold/EXP/levels and
  exact original receiver completion are correlated at 38/39/89/161 s; all device
  and retained DB integrity checks pass. The Opus review is SOUND WITH REQUIRED FIXES
  and accepts the seal candidate. The owner accepted F1 as a limitation (to 7K) and approved the F8 redaction; BOUNDED-COMPLETE. See
  [FINAL_REVIEW](analysis/phase7g2b-economy-leveling/FINAL_REVIEW.md),
  [CONTINUATION](analysis/phase7g2b-economy-leveling/CONTINUATION.md),
  [RESCOPE](analysis/phase7g2b-economy-leveling/RESCOPE.md) and
  [LOGIN_UNBLOCK_PLAN](analysis/phase7g2b-economy-leveling/LOGIN_UNBLOCK_PLAN.md).

The unit-level timer moves to 7I-1/7L. The hook registry moves to its first consumer.

7H-1 is the accepted controlled-trigger, first-kill/no-assist hero lifecycle core.
Its original-client death/reward/respawn receivers passed; its visual tier was partial.
The original refusal contracts remain historical evidence. See the
[report](analysis/phase7h1-hero-death-respawn/REPORT.md) and accepted addendum.

7H-2 extends the shared authoritative engine with genuine hero-target Captain America
melee, secondary swings, minimum chase, subsequent bounty/combo/streak settlement,
500_2 combat status, damage assists/proximity shares and human intent reset on death/reborn.
One original client verifies the pre-review (v4) production path using disclosed initial-position
fixtures for two real enemies. Original minimap camera shows returned models at the actual
enemy well, with Captain America partly occluded; complete spawn animation and natural
cross-map traversal are not claimed. Damaging assists, repeated-victim cycles and third+
kills have source/integration coverage. The owner approved exactly five versioned test
replacements while preserving all historical files. The independent Opus review found
that the joystick could not break a chase (R1, repaired) and three smaller issues (R2-R4,
repaired). Live proof remains on pre-repair bytes whose exercised path is unaffected.
See the [7H-2 report](analysis/phase7h2-organic-hero-combat/REPORT.md).

**7I-1 is independently reviewed** (master scope Â§12): SOUND WITH REQUIRED FIXES, with the
fixes applied, owner-accepted and committed at `3b47b2a`. Towers start their real `tower_atk` spell and
the 7E-1 hook. They follow the source frame order, target priority, hate, warm-up and
cooldown. They fire EBulletData smart-guided bullets with the source damage, the 2 %
max-HP addition and the capped stack. They take hero melee through the production attack
path, with the source defence, armour and guard share. Tower kills send the source 461
record.

The original client confirms both directions of tower combat. The owner accepts the
full-health live destruction limitation and authorizes tower rewards/banner under separate
[addendum A2](analysis/phase7i1-tower-combat/CLOSURE_SCOPE_ADDENDUM.md). Closure implements
the source gold pools and once-only 462/248 reward payload, tested at integration tier,
with no new live destruction claim. The independent closure review repaired the 462 unit
encoding; the owner subsequently accepted that closure in this chat.
Nothing from 7I-2 was absorbed. See the [prior review](analysis/phase7i1-tower-combat/FINAL_REVIEW.md)
and [limits](analysis/phase7i1-tower-combat/unresolved.md).

The master scope sequences later runtime/economy, hero lifecycle, shared attacks
and towers, base victory, waves/native movement, hero kit, jungle, bounded bots
and integration hardening. **7I-2 is implemented, independently reviewed and corrected**
(owner-authorized F1/F2), with the bounded historical-contract exceptions and staged live
proofs described in its report, and committed at `b5602c1`. The owner separately
authorized the bounded EQ-1 equipment core. EQ-1 does not amend the frozen master
acceptance gate. EQ-1 is independently reviewed and committed at `e4279e4`. The owner subsequently authorized bounded 7J-0 completion, independently reviewed ACCEPTED under addendum v2 and committed at `7810efd`. The owner then authorized full 24-soldier 7J-1 end to end; it is implemented, independently reviewed (FIXED) and ready for owner final acceptance. 7J-2 was subsequently implemented, reviewed and owner-committed at `94ae3ce`, and master scope v2 was accepted. 7K-0 research is committed; Assignment 1 is active. No EQ-2 work has begun.
Phase 8 settlement, progression, history and live-service systems remain separate.

The original dedicated server is unavailable, so server behaviour remains reconstructed from the
client and its native library, and is labelled as such.

## References

- [HANDOFF.md](HANDOFF.md): current technical state and gates.
- `analysis/<phase>/`: phase reports and review packages.
- [CLAUDE.md](CLAUDE.md): agent operating rules.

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
