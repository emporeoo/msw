## Current Opus rotation state (update 2), 2026-10-24

7K-1A ACTIVE, INCOMPLETE. No milestone acceptance; no staging/commit/push.

1. Batch 1 (inborn FastCastSpell/CastPassiveSpellInborn, real common_lv_up, Captain
   passive/shield_util, cast statistics, tile-read-free `cannot_forbid`): independent
   review SOUND WITH REQUIRED FIXES (A1-A5); corrections applied; reviewer recheck: all
   resolved, batch **independently approved within its source domain**
   (C/REVIEW_OPUS_INBORN.md). Full `opus-inborn-review-v1` PASS 1841/1840/N1, 752 C.
2. Speed-path native oracle (../phase7k0b-native-contracts/speed_k1a/): tooling reviewed
   before freeze; 44 held-out cases, 88 native runs, 0 errors, **all 4840 positions exact**,
   SetSpeed 81/81 and SetParentTile 4/4 True per repetition. Post-capture review SOUND
   WITHIN MEASURED BOUNDS. GX candidate on measured fixtures only. Device: 113 Documents/
   config/packages restored byte-identically, guest unchanged; MuMu was already running
   at entry and left running; session ADB daemon stopped.
3. Batch 2 speed consumer (C/SPEED_CONTRACT_K1A.md): SpeedSpecialModify, Python 2
   round/1e-05 floor, lane mover update, kit-owned fountain damping; guarded successor
   `test_kit_attributes_v2.py`. Full `opus-speed-v1` was RUNNING at handoff and the
   independent review of this batch was IN PROGRESS. Next agent: read
   `tests-opus-speed-v1.json` (if present) and confirm 1849 run/N1 only; record the
   review verdict; restore PostgreSQL STOPPED (it was started for this full; record
   `sol2_database.py opus-speed-v1` first).

Remaining 7K-1A blockers (C/ACCEPTANCE_CHECKLIST.md): owner OD-A1a and spl2 crash path;
7K-1B contracts consumed by 1A content (C-TRIGGER for home_speed_refresh, C-TELEPORT
for Flash, C-SIGHT for Heal, spl1 bullets for Captain passive events); atk1 switching;
general is_damping buffs; original-client live proofs. Next source-ready work: load the
two speed-dependent DOT rows now that speed has a consumer; is_damping buff support.

## Previous Opus rotation state (batch 1), 2026-10-24

7K-1A ACTIVE, INCOMPLETE. The owner authorized Opus for implementation in this
rotation. Entry check: no file changed after the continuation3 handoff; all 42
production hashes matched the 1818 full; handoff document hashes matched; empty
index. There was no unreviewed incoming code to review.

Batch 1, implemented and pending independent review (C/INBORN_CONTRACT_K1A.md):
source FastCastSpell/CastPassiveSpellInborn, the real common_lv_up module, the
Captain passive and shield_util modules, cast statistics in StartCastSpell, and a
source-exact `cannot_forbid` check that needs no parent-tile read when the result
cannot depend on it (the registered-root candidate stays unconsumed). Inborn
activation is not enabled anywhere: Captain's inborn set is 100151/10013/10018 and
10018 home_speed_refresh needs C-TRIGGER (7K-1B) and the native speed path.
CONFIRMED finding: this map's home refresh row is 10018 (buff 100024), not 10014.

Full `opus-inborn-v1` PASSES: 1838 run / 1837 successful / N1 sole expected
failure, 749 C / 35 E, 44 production hashes, no other failures/errors/skips/
unexpected successes. Retained DB rows match before and after; PostgreSQL restored
stopped. No device, native probe or gateway run in batch 1.

Speed path (batch 2, prepared, not captured): `speed_k1a/speed_oracle_k1a.py`
extends the accepted 7C-9 mapper oracle with `mapper.SetSpeed` (source
`_ModUnitAttr_Speed`). 44 held-out cases × 60 frames, exact (GX) criterion.
Tooling review precedes freeze and capture.

Remaining 7K-1A blockers that need the owner or 7K-1B contracts are listed in
C/ACCEPTANCE_CHECKLIST.md. No self-approval, staging, commit or push.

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

## Earlier reports and review requests

# Implementer 2 current integrated review request

C/REVIEW_IMPLEMENTER2_SOL1.md records incoming independent review with R1.
C/CAST_DISPATCH_IMPL2.md records authored correction and bound recall dispatch,
actual source coroutine, SpellCheck and callback policy. Review these changes
with their13 additive tests and pinned source record/tool. Production and current
full/restoration/audit records: TEST_STATUS.md. No author approves this work,
no milestone is complete and no native consumer is newly approved.

## Prior review requests

# Current integrated review package, Sol1 sequential continuation

Current original C requirement matrix: C/ACCEPTANCE_CHECKLIST.md. Review the new
generic wire/source-hook batch in C/SOURCE_SERVICES_SOL1.md alongside earlier
damage fixes/payload and root proposal below. kit_notify.py/data and kit_hooks.py/data
are new production files; KitCore and KitDamage integrate them. register_c_v3.py
extends the preserved registration. The latest runner adds24 new cases, including the required Captain string events.

Pay particular attention to duplicate priorities across the source/legacy adapter
boundary, strict expiry, mutation ordering, error/refusal policy and retained-kit
cleanup. Failure evidence is preserved. Latest full/hashes/restoration/audit are in
TEST_STATUS.md. No self-approval or new native consumer. The earlier summary below
describes the previous checkpoint, not the complete current changed-file list.

Assignment1 ACTIVE, incomplete. Current report: REPORT.md. Acceptance scoreboard:
CLOSURE_GAPS_SOL1.md. Incoming review and new work are separate:

- Incoming DeepSeek review: C/REVIEW_SOL1_DEEPSEEK_SNAPSHOT.md; sealed1005 files,
  independent1565/1564/N1, required post-damage corrections recorded before edits.
- Authored production: only combat_damage.py, kit_damage.py and kit_core.py changed
  this rotation. Review C/POST_DAMAGE_PAYLOAD_SOL1.md and the six review/six payload
  cases. Inspect _deal_one's pre-shield value, real Spell identity, HP floor/overkill,
  lethal/nonhero dispatch, source None subtype and the preserved v3 test chain.
- A/ROOT_METADATA_CANDIDATE_SOL1.md: new hash-gated ARM64 initialization chain and
  proposed registered-root domain, pending independent scrutiny; no consumer approved.
- E/K0_CAPTAIN_CURRENT_SOL1.md: incoming K0 revalidation1/91. Authored current witness
  passes but does not self-approve these later changes. Owner-accepted0/91 recorded.
- C/CAST_LIFECYCLE_CLOSURE_SOL1.md and cast_lifecycle_inventory_sol1.json: next group,
  source/bytecode inventory complete, implementation open. No partial cast enabled.

Latest full sol1-source-payload-v1 PASSES1577/1576/N1,488 C/35 E, zero other regressions.
All233 incoming analysis tests/tools unchanged except the declared runner. Source pins,
accepted tests/evidence/goldens untouched. PostgreSQL restored stopped/data retained;
ADB stopped, no device/gateway touched. Final service/database/audit/manifest label:
sol1-closure-final-v1. No milestone, authored production or geometry is self-approved.

## Historical review packages, superseded for current status

# Current Sol2 continuation,2026-10-23

Independent incoming Sol1 review SOUND WITH REQUIRED FIX R1, sealed669 files; full
independent1494/1493/N1. Review: ../phase7k1a-shared-core/REVIEW_SOL2_SOL1_SNAPSHOT_V2.md.
Captain1001 K0 integration independently verified1/91 on unchanged incoming snapshot,
with separate ../phase7k2-roster-shell/K0_CAPTAIN_INDEPENDENT_SOL2.md. Later Sol2 code
is not independently accepted. Other90 K0, complete C/D/E and K1/K2/client requirements remain.

Sol2 coroutine lifecycle correction7 cases/full1501/1500/N1; source pre-add12 cases/full
1513/1512/N1; exact source100130 periodic12 cases, prior full1524/1523/N1,450 C/22 E. No invented
healing: normal1000ms expiry precedes5000ms first callback, cure remains zero. Contracts:
COROUTINE_REFUSAL_LIFECYCLE_SOL2.md, BUFF_PREADD_CONTRACT_SOL2.md and
BUFF_PERIODIC_CONTRACT_SOL2.md in C. Original tests/tools/pins/goldens preserved. Unaccepted
v3 delete-lifecycle successor only replaces the now-obsolete pre-add refusal assertion.
All Sol2 production/tooling still needs another qualified reviewer.

A parent-tile native session16:8 frozen fresh-map cases, identical repeats, zero errors,
all IDs/boolean returns exact.113 device document/config/package hashes restored, guest
unchanged, client stopped/overlay removed. GX candidate for named fixtures only, pending
scrutiny, no consumer approval. ../phase7k0b-native-contracts/PARENT_TILE_ORACLE_SOL2.md.
E attack_dependencies_sol2.json inventories39 close/13 ranged/38 custom/1 absent atk1;
no new caster or K0 promotion. Current world witness captain-world-sol2-periodic-v1 passes.

Final integrated full sol2-native-periodic-seal-v3 PASSES1528/1527/N1,451 C/23 E,
zero other regressions. Includes source callback/argument truthiness corrections and2 native/
1 E integrity cases. Current all-production witness captain-world-sol2-final-v3 passes,
explicitly pending review of Sol2 changes. Retained DB matches and is STOPPED; device113
checks restored, ADB daemon STOPPED, no gateways. Final publication label sol2-final-v4.
Assignment1 PROGRESS/TEST_STATUS and SOL2_REVIEW_HANDOFF.md own current handoff details.
common_lv_up passive registration/inborn FastCastSpell and
source damage subscription remain open; parent-tile evidence needs independent scrutiny.
Stacked duration extras, other periodic callbacks and all original native gates remain.
No live allowlist or genuine damaging-client ability; no new GB/GM or self-approval.

## Historical records, superseded only within the bounds above

# Assignment 1 incremental review package

2026-10-23, Sol1. **ACTIVE, INCOMPLETE**, A restricted OD-A1 optionA; B complete/reviewed;
C partial; D source/plumbing; E all91 source states and one Captain America K0 candidate.
No staging/commit/push or Opus use. HEAD4109ce4; index empty.

Incoming Sol2 independently reviewed SOUND WITH REQUIRED FIX R1:
../phase7k1a-shared-core/REVIEW_SOL1_SOL2_SNAPSHOT.md. Sealed before production edits.
Independent baseline384 C and1445/1444/N1. Sol1 corrected swallowed coverage refusals
and added five cases. Those changes need another reviewer, not self-approval.

Review current C/E REVIEW_PACKAGE.md. Captain America's complete offline scenario has
47 hits, death47800ms and respawn87600ms, with source stats/learning/EQ1 buy/sell/regen.
Status is candidate pending independent review; initial creation replication is not
re-proven. Zero accepted K0, no K1/K2 or live expansion. All91 requirements remain.

Latest full sol1-callback-k0-v1:1451/1450/N1,389 C and10 E, no other failures/errors/skips/
unexpected successes. Historical bytes/source pins/goldens unchanged. Five pre-correction
failures and failed new-auditor record are retained. Fresh audit sol1-stable-v3 passes588
files and115 incoming tests/tools. Final publication/service state: PROGRESS/TEST_STATUS.

verify_throw_distance_sol1.py pins the shield-throw polling loop and destroy cancellation
as source/bytecode interpretation. No new native/device run or damaging original-client
ability. Original run5 learning/recall/rocker proof and113-file restoration remain retained.
OD-A1a, spl2 crash, C-SIGHT/C-TELEPORT, bullet consumers and complete kits remain open.
Retained database fingerprints matched entry; restoration and final audit are recorded
in PROGRESS.md. No source/dedicated-server parity or acceptance waiver is claimed.

Latest full sol1-dead-buff-v1 passes1456/1455/N1,394 C and10 E. Also review the new
BUFF_DEAD_ELIGIBILITY_SOL1.md source guard and five cases. Latest Captain witness is
captain-k0-sol1-v2.json; prior witness preserved. Database restored stopped with retained
row fingerprints matching; final audit/manifest label sol1-dead-buff-final-v1.
