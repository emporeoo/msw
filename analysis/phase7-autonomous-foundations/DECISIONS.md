# Current: review corrections, Ghidra correction and C-TRIGGER model, 2026-10-25

CONFIRMED correction of a recorded blocker: the read-only/noanalysis ARM64 oracle runs on
this host. The 2026-10-24 entry below ("no Ghidra install") was wrong. It is kept as
history and superseded by `../phase7k0b-native-contracts/trigger_k1a/GHIDRA_ACCESS_K1B.md`.

Independent-review dispositions (C/REVIEW_DEEPSEEK_K1A.md). Each was fixed to source and
is pinned by a test that fails on the pre-review snapshot:

- F1: the hit-FX flush returns when the dict is empty (`sfx_system.py:52`).
- S1: a soldier victim gets only `last_take_damage_tick`; `SoldierState` take fields were
  removed.
- S2: the first `speed` row decides speed-down.
- S3: the take-buff statistic is gated on the spell, not on `caster_guid`.
- A1: `assist_start_tick_time` bounds the damage history too.
- W1: the `atk1` `_WaitForCancelSwitch` auto-return is ported (100102 pins 4000 ms and is
  on the shield-go path).
- W2: the `atk1` switch zeroes the basic-attack combo state.
- W3: `_spellSwitchBack` no-reset semantics; `is_reset_cd_on_switch_done` on `atk1`
  refuses.
- K1: the reachability guard reads list-valued `buff_id`.

Replacement-server implementation choices (INFERRED, not source facts):

- `spellResetNormalAttack`'s max-cooldown and `normal_attack_count` writes stay
  unmodelled, because the basic-attack driver accepts only 100101.
- The Python 2 hash order of hit-FX dict values stays insertion order. Its wire effect
  is UNKNOWN.

C-TRIGGER implementation choice: `kit_triggers.TriggerMapper` reproduces only the
statically bound unit-trigger semantics. It refuses non-zero intervals (the clock source
is UNKNOWN), unknown `sub_type` bits, more than 128 gathered candidates, and a candidate
wider than the 64 padding outside the scanned span. No consumer is wired. No GX/GB/GM
classification is claimed before the frozen native matrix is captured and reviewed.

All of these corrections are reviewer-authored and need their own independent review.
There is no module, allowlist, geometry, native or milestone approval.

# Previous: 7K-1A source exhaustion and 7K-1B entry, 2026-10-24

CONFIRMED by measurement, not assumption: every remaining 7K-1A acceptance row is
blocked. The evidence for each is recorded in C/unresolved.md and reproducible through
`census_fx_statistics.py` and the per-topic probes.

Decision: proceed to 7K-1B under the owner's sequential policy. 7K-1B is itself blocked
on the native measurement tier: the documented read-only/noanalysis ARM64 oracle needs
Ghidra, and this host has no Ghidra install (`analyzeHeadless` absent from PATH,
`GHIDRA_HOME` unset, no Ghidra directory in any common root) even though the
`arm64-final.gpr` project and its `.rep` are present. No native contract can be measured
or proposed from this host without that toolchain.

No requirement was reduced, waived or marked complete. No native approval, original-client
proof, independent acceptance or milestone completion is inferred.

# Current: take-buff statistics and assist-resolver scope, 2026-10-24

CONFIRMED source: `statistic_comp.statisticTakeBuff` (`:293`) writes the target's
faction-selected `take_recent_friend_buff`/`take_recent_enemy_buff` map and, for a
speed-down buff, the **target's** `be_controlled_time_detail['speed_down']`.
`buff_system.py:172-174` runs it before the caster's `statisticMakeBuff`.
`statistic_system.ExtractAssistsInfo` (`:169-200`) reads the attacker's
`take_recent_friend_buff`, the attacker's `be_supported_dict` and the victim's
`take_recent_enemy_buff` to extend the assist list.

Implementation choice: port the statistic and its recency maps. Deliberately do NOT
re-point `CombatDamage._hero_reward_recipients` at those maps in this batch. That
resolver currently derives assists from `be_attacked` alone; folding in the three source
maps would change accepted hero kill/assist gold and EXP distributions, so it needs its
own bounded group, fixtures and review. The maps are recorded now so the gap is explicit
and the later change has its inputs; no assist-reward parity is claimed.

Fresh full take-buff-stats-k1a-v1:1934/1933/N1,845 C/35 E,47 production hashes, zero
other regressions. Author work; another reviewer is required. No module, allowlist,
geometry, native or milestone approval.

# Previous: source damage/cure statistics scope, 2026-10-24

CONFIRMED source: `statistic_comp.statisticMakeDamage` (`:305`) and
`statisticTakeDamage` (`:331`) record make/take totals, per-record detail, the burst
maximum and the pruned recent-damage window, each returning early on self damage.
`cure_system.DealHealthCure` (`:38`) counts a hero caster's spell hit before the health
math, then `statisticMakeCure`/`statisticTakeCure` after the wire notification;
`DealManaCure` (`:64`) counts a spell hit only. `PackCureData` (`:114`) is a no-op.
`EImproveType` is `OTHER=0, HERO_CURE=1, CURE=2, ADD_BUFF=3`.

Implementation choice: port the damage and cure totals, per-record detail, the three
`improve_detail` counters (pinned integer keys), `be_supported_dict` and the recent-damage
window, in source order. Add the take-damage fields to `SoldierState` because source has
one statistic component for both unit kinds. Project `take_damage_recent` to a list in
`Combat.snapshot()` so the evidence writers' `json.dumps` keeps working.

Deliberately do NOT port the `e_cure` achievement branch: it needs
`HeroAchievementParametersProto` plus `statisticECureAdd/Update/Count` and
`Action_AchievementECure`, none of which exists here. Also not ported: the `ADD_BUFF`
counter (buff path), `NotifyHitedByHero`, and the CHENGJIE achievement branch. Recording
the support-recency input keeps the gap explicit rather than silently absent. This is a
fail-closed scope boundary, not a behavioural claim about achievements.

11 additive cases; fresh full damage-cure-statistics-v2:1911/1910/N1,822 C/35 E,47
production hashes, zero other regressions. Author work; another reviewer is required. No
module, allowlist, geometry, native or milestone approval.

# Current RNG review corrections, 2026-10-24

CONFIRMED production defect R1: `Combat.snapshot()` published `KitAttrMod.mutex`, whose
keys are `(mutex, field)` tuples. Any hero with a mutex-masked speed or heal-factor
attribute therefore made the snapshot non-JSON-serializable, and the dev gateway writes
it with `json.dumps`. Replacement-server implementation choice: project `mutex` to an
ordered list of `{key, values}` in the snapshot only, leaving the live model and all
arithmetic untouched. This is an evidence-serialization fix, not a source contract.

CONFIRMED source-fidelity defect R2: pinned `Action_DealDamage` dispatches to
`Action_DealCure` without forwarding `extra_info` (`0e910edd.py:10`), and only
`Action_DealCure` reads `extra_crit` (`0e910edd.py:128,136`). The single recovered
producer calls `Action_DealCure` directly (`e28b19dd.py:35`). The incoming claim that
the bonus survives cure-through-damage was a superset; the dispatch no longer forwards
it, and the unaccepted fixture was re-based onto source behaviour. Direct-cure
`extra_crit` is retained. No seed policy change.

Both fixes verified by fresh full rng-review-corrections-v2:1900/1899/N1,811 C/35 E,
47 production hashes, zero other regressions. Independently reviewed in
REVIEW_RNG_ACCEPTANCE_K1A.md. No module, allowlist, geometry or milestone approval.

## Current speed repair decisions, 2026-10-24

CONFIRMED source: modifier lock_list still receives SpeedSpecialModify; calculation
freeze is separate. Human lane speed uses final Python2-rounded values. The historical
fountain stays byte-identical and is isolated by a runtime compatibility adapter.
This preserves the pre-existing approximate fountain trigger, not actual 10018 closure.

INFERRED replacement-server refusal policy: unsupported speed ownership/clock must
refuse before retained buff metadata, attribute, timer, GUID or mover mutation in
the reviewed paths. Source pre-add callback side effects and ignored-rank behavior
remain. Separate review found two violations; both corrected and independently
rechecked (46 focused/10 adversarial probes). Final full speed-repair-final-v3 passed1862/1861/N1; no self-approval.

Owner reply2026-10-24: "do what you recommend" to the presented OD-A1a A/B/C
choices. Implementer recommended A; the owner authorized following that scoped
recommendation. Recorded in native_c3/OWNER_ACCEPTANCE_OD_A1A.md. Only the specified
15Hz schedule extends the prior OD-A1 domain under unchanged bounds/preconditions.
Independent tooling/capture scrutiny preceded the decision. Spatial generalization
remains INFERRED. No crash-path, live, other native domain or milestone approval.

## Crash diagnostic disposition,2026-10-24

Independent review accepts only captured diagnostic integrity, not a native contract.
No bound was proposed or accepted from the query-input residual. StopMove already
snapping blocked positions must be modeled prospectively with separate per-call
event pools before a production consumer. Preserve failed v1 freeze/build evidence,
corrected v2 and all original acceptance gates. NEXT_EXPERIMENT.md owns next design.

## Earlier decisions

# Assignment 1 decisions

## Owner-authorized

- 2026-10-22: execute 7K-0B, 7J-3, 7K-1A, 7K-1B and 7K-2 continuously,
  strictly sequentially, under the supplied Assignment 1 prompt.
- The prompt explicitly authorizes 7K-0B reversible probes and independent
  targeted scrutiny; implementation and review agents must work sequentially.
- Do not stage, commit, push or rewrite history. Preserve all acceptance gates.

## Confirmed baseline and technical choices

- CONFIRMED: clean tracked tree and empty index at entry; HEAD 4109ce4 contains
  the corrected Opus 7K-0 review. Historical prose saying uncommitted is stale.
- Keep original 7K-0 evidence and tooling unchanged. New assignment runner
  adapts only the inherited obsolete HEAD lock to the verified owner commit;
  all original content and successor guards remain active.
- Existing .gitignore protects analysis/**/private/, generated overlays,
  credentials, databases and caches. Use those directories; no weakening or
  new ignore rule is presently needed.

## Owner decisions still required

- No 7K-0 GB bound or GM primitive is approved by the assignment prompt.
  O2-O10 of the historical review remain evidence proposals or investigation
  tasks until a specific owner decision. Continuation authorization does not
  adopt those bounds or exclude off-grid coverage by implication.
- Targeted independent scrutiny must precede any request to adopt new geometry
  acceptance criteria. Preserve the original proposals for comparison.
- Tier T remains diagnostic NO-GO; no training staging is authorized.

## Native continuation decision, 2026-10-22

The owner explicitly approved the finite-fixture GB criteria requested after
REVIEW_v7.md and full suite1015/1014/N1. See
../phase7k0b-native-contracts/OWNER_ACCEPTANCE_v7.md for exact scope:
v7 xz/TRANS positions0.000031, y0.000002, other TRANS fields/frames exact;
12 corrected edge fixtures xz0.000031. No arbitrary live geometry or GM model
approved. Historical JSONs remain unchanged. Earlier statement that no GB is
approved is superseded only for these named slices. Checkpoint A broad consumer
policy is still open; B proceeds sequentially and independently.

2026-10-22: B golden provenance correction reviewed SOUND in REVIEW_CLOSURE_v2.md. Companions retain actual current input hashes and original expected seals, no acceptance relaxation. Full1034/1033/N1 passed; retained DB identical and stopped. Owner requested quota handoff; resume A operational domain gates, then C/D/E.

## OD-A1, 2026-10-22 (owner answered option A)

Live selection GX and crash-free spl2 landing GX / extended v7 GB criteria inside the
asserted domain of ../phase7k0b-native-contracts/DOMAIN_PROPOSAL_v11.md. Record:
../phase7k0b-native-contracts/OWNER_ACCEPTANCE_v11.md. Crash path, GM and coverage
reduction not approved. Proposed by Opus (third implementer) after REVIEW_v9.md.

## OD-A1a disposition after independent Sol scrutiny

2026-10-22: NOT APPROVED. The complete-field retrospective validator confirms the
16preserved flat15Hz fixtures under unchanged xz/TRANS0.000031,y0.000002 and exact
remaining fields/event frames. Reviewer confirms all heights zero. No broad live
15Hz spatial-domain claim is justified by these captures alone. Exact candidate
preconditions/limits are in ../phase7k1a-shared-core/REVIEW_SOL_ENTRY.md; retain
all OD-A1 preconditions and crash exclusions. Recommended next evidence is a
held-out non-flat15Hz matrix before presenting a whole-domain owner decision.
No new owner acceptance, GM primitive or coverage reduction was granted.

## Sol1 source consumer choices, 2026-10-22

CONFIRMED: non-hero spell damage reuses existing soldier rewards and structure ownership;
monsters remain refused without a lifecycle. New data uses C's explicit extra-source
hash gates; historical K0 locks and tools are unchanged. AoE attenuation, effect flags,
cast-immunity membership and timer-manager source are pinned locally for these consumers.
Pinned bytecode proves per-amount timers bypass ordinary expiry; timer quirks are retained.
The new EffectNameProto decoder handles string parents/empty rows that the historical
integer-parent reader cannot represent. No historical test/expected-byte edit follows.
These implementation choices do not grant native geometry approval or independent review
of Sol1-authored changes. Existing owner decisions remain binding.

2026-10-22: Source resource and level-up callbacks are now routed through the existing
match-owned hook service. Resource callback reentry preserves captured return deltas
and current notification values. Supported post-delete callbacks/events precede release;
throwing post-delete callbacks retain removed state and skip later event/release, as the
recovered source does. No generic exception transaction/recovery claim is made.

## Sol2 continuation, 2026-10-22

- Owner authorizes dependency-ready D/E work while C is incomplete, with one modifying
  implementer. Full coverage and all geometry approval gates remain binding. Opus remains
  reserved for Phase7P; no delegation or Opus quota was used.
- CONFIRMED: incoming Sol1 subset independently reviewed as sound within its documented
  domain. Sol2's later shields/ownership/replacement code remains pending independent review.
- CONFIRMED source: explicit caster ownership determines buff replacement, shield bonus
  source and callback publication. Non-reset single stacks replace; multi-stacks use the
  amount path before the reset flag. Pinned bytecode verifies these branches. No accepted
  historical test changed; unaccepted buff-refresh v3 preserves original/v2 and their hashes.
- INFERRED replacement-server error policy: refuse creation/replacement that would orphan
  effects after a callback changes its owner; retain preceding callback side effects.
  This is not generic transaction/recovery or original dedicated-server parity.
- CONFIRMED: shield-throw decompiler branch repaired at the interpretation level from
  pinned bytecode. No recovered file was changed/executed. No new live allowlist, geometry
  bound, GM model or real-client combat-skill proof follows.

2026-10-23 owner continuation: keep implementing after routine checkpoints; all Sol2
changes still require another agent's review. Source shield amount callbacks and animation/
break clocks are now offline increments. E started with all91 source templates and an
internal default-off pre-passive construction path. No live allowlist, K0 completion,
coverage reduction or geometry decision follows. Source birth resources use PROTECT_LIST;
hero passive initialization remains separate open work.

## Sol1 continuation, 2026-10-23

- CONFIRMED: latest incoming Sol2 full was1445/1444/N1 with384 C; prior pending383
  prose was stale. Independent rerun reproduces it.
- INFERRED replacement-server coverage policy: animation/coroutine dispatch propagates
  UnsupportedCombat rather than logging it as ordinary callback failure. Ordinary source
  exception behavior is retained; arbitrary recovery/rollback is not claimed. R1 fixes
  await independent review.
- CONFIRMED: Captain America's res_type0 skips mana regeneration despite mana_regen
  metadata. K0 candidate explicitly checks this, not invented mana recovery. Candidate
  is not accepted K0; its creation replication boundary remains for review.
- CONFIRMED pinned bytecode: shield DistanceCheckAndBack does not break after outbound
  destroy. It relies on destroy-callback handle cancellation. Native timing remains
  UNKNOWN and OD-A1 does not approve the required bullet consumers.
- New publication auditor v1 failure is retained; stale Sol1 documents/successors were
  incorrectly compared to Sol2 modifications. Historical immutable tests remain guarded,
  and the actual sealed Sol2 tool snapshot is the preservation baseline. v3 passes115
  incoming tests/tools. No preservation criterion or accepted historical guard changed.

Sol1 followup: CheckCanAddBuff's dead-hero timed/nonreserved refusal was absent.
The new guard preserves force_reserve_on_died and proto-duration0 behavior, including
positive caller-duration values. Two pre-correction failures and five post-correction
passes are retained. This authored lifecycle correction awaits independent review; it
is not an independent finding against Sol1's own old implementation.

Sol1 roster birth/learning continuation: pinned promoted consts3 hash differs from
base, so extraction explicitly gates active hashb01e414af1ed20d99a04dd579b39e26eae18c5cd2cbb04055a7eb321448749eb.
Internal source packet templates retain legacy byte order and float32 wire representation.
All91 learning metadata is explicitly learning-only, refused before command/_start
mutation; no hero live allowlist, passive activation or acceptance change. Source
spellLearnBySpellId establishes switch registries even before player upgrades. Internal
roster initialization now mirrors that registry only; module callbacks remain unported.
cd_reduce reads each current spell's source row rather than the legacy1001 table.
New authored code and Captain world candidate require another independent reviewer.

Sol1 later consumer checkpoints: source spell-distance arithmetic/notification and default
QWER switching/neutral auto-return are implemented, pending independent review. Internal
switch callback objects allocate match GUIDs lazily; no original allocation-order claim.
Custom/attack/passive/scaled switching remains open. Captain passive speed calls native
SetSpeed; this continuation has not established the applicable variable-speed contract.
Enhanced atk2 also calls ForceMove and KnockMove, so those consumers remain refused.
Organic Captain100101 hits instead reuse existing source KitDamage critical/vampire
consumers within their unchanged accepted target domain; no numeric helper bypass.

## Sol2 incoming review and continuation,2026-10-23

- CONFIRMED: sealed incoming Sol1 full1494/1493/N1 independently reproduced. Captain1001
  K0 checklist independently verified at integration tier1/91 on that unchanged snapshot;
  separate review/disposition retained. No K1/K2/client or final owner acceptance follows.
- INFERRED coverage policy correction: refused coroutine tasks and waiting ancestors
  terminate without successful completion or future handle continuation. Stop cleanup
  UnsupportedCombat propagates. No callback transaction or dedicated-server parity claim.
- CONFIRMED source pre-add order/duration arithmetic is ported for supported neutral,
  non-debuff hero buffs, with single-amount duration extras. Negative/nonfinite adjusted
  durations and stacked extras remain refused. Original andv2 lifecycle tests preserved;
  unacceptedv3 replaces only the newly obsolete blanket pre-add refusal assertion.
- No new GM/GB approval, native domain, live allowlist, owner scope decision or Opus use.
  All newly authored Sol2 changes need another qualified reviewer.

## Sol2 native and roster reassessment,2026-10-23

- CONFIRMED: source100130 exact periodic lifecycle is implemented, normal expiry1000ms
  before first callback5000ms and zero cure retained. Automatic passive activation remains
  open, not inferred from the supported buff mechanism. Full1524/1523/N1,450 C/22 E.
- CONFIRMED: eight frozen parent-tile fixtures matched ARM64 RUN_ENV_SERVER, exact integer
  IDs/boolean returns, identical repetitions and no exceptions. GX candidate for named
  fixtures only. Independent native scrutiny remains required; no new consumer approval.
- CONFIRMED: same-tile/removed-unit assignments returnedFalse as forecast; zero getter
  conflates registered root with missing unit.113 device document/config/package hashes
  restored identically, retained guest unchanged. No original-client combat proof follows.
- CONFIRMED source inventory:39 common-close,13 common-ranged,38 coded custom and1 absent
  ordinary attack slot. Only Captain's incoming K0 integration is independently verified.
  No swap-ID implementation, roster coverage reduction or native assumption was adopted.

## DeepSeek independent review and R1/R2 correction, 2026-10-23

- CONFIRMED: the incoming Sol2 snapshot is sound within its documented bounds. Sealed as
  deepseek-incoming-entry-v1.json (866 files) before any edit; focused C470/470, focused
  E28/28 and a fresh full deepseek-incoming-review-v1 1552/1551/N1 reproduced. All C
  source/bytecode regeneration tools and both parent-tile verifiers reproduce read-only.
  Recorded in ../phase7k1a-shared-core/REVIEW_DEEPSEEK_SOL2_SNAPSHOT.md.
- CONFIRMED source: RunGenerator dispatches a list yield to EYieldType.BIND_UNIT, and
  unit.YieldTime(interval) returns [interval*time_scaling, onAddYieldTimer,
  onRemoveYieldTimer]. _Yield_BuffCbEvent_TICK selects that branch when the proto's
  regionslow_effect is not NO_SLOW; source100130 has no such row, so its waits are
  unit-bound. The incoming port yielded a neutral int and refused BIND_UNIT, which was
  equal only at time_scaling==1 and omitted both registration side effects. This was a
  fidelity defect in a previously claimed "neutral" contract, not a numeric difference in
  the supported domain. R1 corrected it; malformed/non-finite/non-callable and
  non-neutral-scaling variants still refuse.
- CONFIRMED: three incoming assertions required a well-formed BIND_UNIT yield to refuse.
  They are obsolete under the corrected source contract and are superseded by guarded v2
  successors with originals preserved byte-identically; the runner records original,
  intermediate and successor hashes with reasons. No other assertion in those files
  changed and no accepted historical test, golden, source pin or tolerance was edited.
- CONFIRMED: HANDOFF.md carried an invalid UTF-8 byte (0xA7 for the section sign) and CRLF
  drift, so the canonical state file was unreadable as UTF-8; several documents also
  claimed a completed regression was still RUNNING. R2 repaired both without touching any
  historical result.
- INFERRED replacement-server policy unchanged: refused coroutine work aborts the failing
  task and every waiting ancestor without successful completion. Scaled multi-rate unit
  behaviour, conditional shields, attribute amount hooks, general add hooks,
  PRE_CAST/charged/parallel/immune casting, default module dispatch and passive activation
  remain open. No new GM/GB approval, native domain, live allowlist, coverage reduction or
  Opus use. All DeepSeek-authored changes need another qualified reviewer.

## Implementer 2 review and continuation, 2026-10-23

CONFIRMED incoming1601/1600/N1 independently reproduced. Damage payload, wire
and named-hook contracts are sound within recorded bounds, with required R1
observer-order/self-damage corrections. Authored fixes/dispatch are pending
a different reviewer. Root ARM64 initialization chain is sound as a narrow GX
metadata candidate; no production membership/consumer approval is granted.
No GB/GM decision, native gate change, live expansion or milestone acceptance.

Final authored full implementer2-dispatch-order-v2 PASSES1614/1613/N1,
525 C/35 E. No approval follows. Retained rows match; PostgreSQL stopped,
ports closed. Next original C lifecycle group remains open; no1B/2 switch.

## Source-only implementation choices, implementer2 continuation

CONFIRMED source seven damage-stage contracts, neutral cast/control ownership and
control-duration retiming are implemented within existing gates, pending another
reviewer. Original unaccepted test assertions are preserved with declared hash-guarded
successors. These choices confer no native/client/gameplay approval and do not narrow
the original acceptance checklist. Health/fatal source callback work is next; an
independent reviewer must assess all authored changes. Registered-root membership,
common_lv_up consumer approval and all existing native owner decisions stay open.

## Continuation3 incoming review and execution

CONFIRMED health-v1 completed1733/1732/N1 and all41 production hashes match.
Independent incoming review reproduced passive vision exposure defect R1; three
additional health boundary cases pass. Continue source damage context/options
under unchanged native/live gates. New fixes remain pending another reviewer.
No milestone, native contract or coverage reduction is approved here.

## Continuation3 source damage/cure choices

CONFIRMED source context, critical/attack/health/cure callbacks and direct/repeated/
noncritical/addition/AP branches are implemented in source order, pending another
reviewer. Numeric missing-context and native/ownership gates remain. Five guarded
unaccepted refusal successors preserve original bytes and all other assertions;
positive callback contracts are additive. No native or milestone approval follows.

## Explicit sequential review and R2

Owner authorized a separate sequential review agent. /root/review_c3 independently
found R2 premature fatal preflight; continuation3 corrected it. Reviewer separately
approved the bounded fix after709 C cases and four adversarial probes. No native,
original-client or milestone acceptance. Future authored changes need fresh review.

## Continuation3 source reviews and prospective native evidence, 2026-10-23

Owner explicitly authorized one sequential independent review agent in this chat.
/root/review_c3 separately approved the bounded damage/R2 and six-row DOT/R3/R4
source/integration groups; this is no whole7K-1A/native/live acceptance. Full1818/
1817/N1 passes, retained DB rows match, original stopped state restored.
Fresh nonflat15Hz fixtures are proposed for the OD-A1a evidence gap; tools and
frozen forecasts live under ../phase7k0b-native-contracts/native_c3/. They preserve
the existing0.000031 xz/TRANS and0.000002 y bounds; no owner approval, gameplay
activation, crash-path acceptance or reduction of coverage is inferred. Detailed
native evidence stays in the required native-contracts folder.

Native evidence finalized:24 nonflat fixtures/48 runs/0 errors, independently
SOUND WITHIN MEASURED BOUNDS. Native_c3/OD_A1A_PROPOSAL_C3.md is concrete but
OWNER-UNAPPROVED. No new GB acceptance or production consumer is self-approved.
Device113 entries/config/packages restored; MuMu/ADB/PostgreSQL stopped.
User warned of5% remaining; actual primary96% used. Save final handoff and do not
start another unfinished feature before quota reset. No reset credit used.

## Opus implementer rotation, 2026-10-24

- Owner authorized Opus for implementation in this rotation. One modifying implementer.
  A sequential read-only review agent is used under the Assignment 1 authority for
  independent targeted scrutiny (line 8 above); its verdicts are recorded unedited and
  the author approves nothing.
- CONFIRMED source: `spellIsForbid`'s `cannot_forbid` exemption reads
  `GetParentTileId`, a pure getter. Implementation choice: return False without a tile
  read when the non-root path also returns False; refuse when the result depends on the
  tile. The registered-root GX candidate is not consumed and stays unapproved as a
  consumer. One unaccepted blanket-refusal assertion is superseded by guarded
  `test_kit_casting_v3.py`; v2 bytes are unchanged.
- Implementation choice: inborn activation refuses up front when any inborn passive is
  unported (source logs per-spell failures and continues). This is fail-closed, not a
  behavioural claim. Inborn is not wired into any match.
- CONFIRMED data finding: map `pvp_5v5_match_pre_com` learns home refresh row 10018
  (buff 100024); the existing core data's 10014 row is not learned on this map. Not
  changed in `kit_core_data.json` (no consumer); new data lives in `kit_inborn_data.json`.
- Speed path: a native `SetSpeed` oracle extending the accepted 7C-9 mapper oracle is
  prepared under ../phase7k0b-native-contracts/speed_k1a/. Exact equality would make it
  a GX candidate; any residual is only evidence for an owner proposal.

## Opus rotation, speed path, 2026-10-24

- Independent reviewer approved the inborn batch within its source domain after A1-A5
  corrections (REVIEW_OPUS_INBORN.md). Not milestone acceptance.
- Native SetSpeed oracle exact on 44 fixtures; reviewer SOUND WITHIN MEASURED BOUNDS.
  Treated as a GX candidate for the human StaticMapper consumer with the final rounded
  speed; no GB bound or owner approval was needed or claimed; untested domains INFERRED.
- Implementation choice: with kits, the fountain's damping ratio is routed into the kit
  attribute model so one owner sets mover speed; the non-kit fountain path is unchanged.
- MuMu was found running at entry and left running; only the session-started ADB daemon
  was stopped. Device files restored byte-identically.

## Held-out stop diagnostic and source hit accounting, 2026-10-24

CONFIRMED held-out capture and independent review are diagnostic only; they do
not approve new GB bounds, a crash consumer or7K-1A. OD-A1a remains bounded as
recorded. Query residual, positive-x nearest outcomes, fixed-orientation teleport
and Update0/16 meanings remain explicit limitations. Device/service restoration
passed before comparison. No coverage reduction or native self-approval.

CONFIRMED source hit-accounting gap: incoming casts/damage totals lacked hit
correlation and per-hero spell detail. Source-ordered stages independently SOUND793 focused+8 probes, full1882/1881/N1
passed before the later cure correction. No module, wire or geometry activation.
Original full damage pipeline and original-client requirements remain open.

## RNG service audit and source cure correction, 2026-10-24

CONFIRMED source Action_DealCure includes extra_info.extra_crit in its one shared
roll. The port now preserves it, including cure-through-damage. Independent
review SOUND within documented source/integration bounds,804 focused+8 boundary
probes; fresh full random-acceptance-v1 running. No seed policy changes.

Six RNG draw/collection APIs are audited separately from initialization, Release
and reseed. The existing fixed replacement-server seed and core-owned teardown
remain explicit, with standalone invalidation and original seed parity unclaimed.
No native/milestone/client acceptance follows. Original C content is blocked on
specific dependencies, but C still has service and native-prerequisite work.
Radius0 and7200000ms delay in actual10018 do not waive its late trigger path.
