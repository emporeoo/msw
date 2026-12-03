# 7K-1A original acceptance requirements and remaining work

2026-10-23, sequential execution policy. **ACTIVE, INCOMPLETE.** This maps the
existing accepted requirements; it neither narrows scope nor adds acceptance gates.
Sources: master SCOPING_v2 sections3.2,5.1,7,10,11; adopted roadmap row7K-1A;
original hash-locked checklists in ../phase7k0-kit-contract/checklists/.

CONFIRMED: generated checklist coverage1.0 measures extraction, not implementation.
Those originals are unchanged. Source-mechanism tests do not confer K1/K2 or live proof.
CONTENT_CHECKLIST_DISPOSITION_SOL1.md enumerates eight primary C content checklists
(44 functions/80 Action calls), two shared helpers (5/6) and outstanding activation paths.

| Requirement | Current evidence | Remaining before completion |
|---|---|---|
| Spell lifecycle/input | Bound recall plus neutral charge/input/pre/main/cancel/refund/guide, parallel/cache/control-immunity mechanisms;46 new cases pending review | Real charge/parallel module activation, broader source branches/control handlers, native speed/geometry, source/frame/live proof and independent review remain |
| Learning/cooldown/charges, F1 | Source-ranked learning and wire/UI cases, original-client recall/learning | Close source callback/recharge branches and prove cooldown receivers with actual combat content |
| Generic notification packer | Implemented source generic wire service:629 schema entries,625 generic opcodes, trailingNone/nested extensions and journal routing; six new cases | Incoming wire implementation independently reviewed within bounds; actual consumer/receiver proofs remain with their content requirements; four custom owners retained |
| Full damage/cure pipeline | Source context/DOT/debuff options, critical/attack/health/cure callbacks, direct/noncritical/repeated/addition branches, hero/soldier/building integrations, source damage/cure/buff statistics bookkeeping and the combined hit-FX producer implemented: make/take totals and detail, recent-damage window, cure totals, `EImproveType` counters, support recency, buff/shield records, take-buff recency and opcode-58 hit FX (DAMAGE_CURE_STATISTICS_K1A.md, HIT_FX_K1A.md); bounded damage and six-row periodic DOT groups independently approved (REVIEW_C3_PIPELINE.md, REVIEW_DOT_C3.md) | Hit accounting independently sound (REVIEW_HIT_STATISTICS_K1A.md); hit-FX/statistics/assist batches independently reviewed 2026-10-25 with corrections F1/S1-S3/A1/K1 (REVIEW_DEEPSEEK_K1A.md; corrections' own review pending); complete producer FX/selection and remaining statistics bookkeeping (the sight-dependent `NotifySetModelPosition` FX branch, the `e_cure` achievement tier, `NotifyHitedByHero` and the CHENGJIE branch stay unported; the source assist resolver is integrated but `KillerSortCompare` attacker re-election remains an accepted-behaviour divergence (ASSIST_RESOLVER_K1A.md)), generic nonhero reduction callbacks, actual hero modules, remaining source branches and original content/client proofs; no full-pipeline acceptance |
| Full attributes | Supported arithmetic/notifications and source consumers | Attribute amount hooks, variable-speed/native integration and remaining supported source trigger paths, including AI speed |
| Buff service | Timers/groups, owned shields, single-amount combined buffs, periodic100130 and eight source periodic DOT rows (speed-DOT group separately reviewed/full1869) | Stacked combined accounting; conditional shields; remaining effect/damage/callback and add/amount hooks; full lifecycle interactions |
| Named hook registry | Implemented source records, expiry/priority/mutation/error semantics and registered-hero bound cleanup;17 registry cases plus one Captain string-event case, actual recall integration | Incoming registry independently reviewed within bounds; arbitrary CombatUnit lifecycle and other unregistered custom consumers remain open; pre-calculation stages remain refused |
| Coroutines | Neutral TIME/FUNC/handle/BIND_UNIT branches | Required scaled clocks and live wait rebasing; remaining required yield/action consumers |
| Seeded RNG | Match-owned source-shaped critical/cure helpers; independently reviewed with two required fixes (REVIEW_RNG_ACCEPTANCE_K1A.md): non-JSON-serializable combat snapshot under mutex-masked attributes, and `extra_crit` over-forwarded into cure-through-damage contrary to pinned `Action_DealDamage`. Both corrected; fresh full rng-review-corrections-v2 PASS1900/1899/N1,811 C/35 E | Remaining C consumers, seed reporting and RANDOM selection remain unported; original RNG parity remainsUNKNOWN |
| C-SHAPE | OD-A1 scoped ordered-selection implementation | Actual C content integration within approved preconditions; sight filtering remains gated |
| Self LEAP and speed path | Crash-free spl2 research/approved30Hz domain; native SetSpeed oracle exact on 44 fixtures (speed_k1a, reviewed); human-lane speed consumer repaired and independently reviewed within bounds; final full1862/1861/N1 passed (SPEED_CONTRACT_K1A.md) | OD-A1a option A authorized (native_c3/OWNER_ACCEPTANCE_OD_A1A.md); spl2 crash and held-out stop/snap diagnostics each56 runs independently sound; crash acceptance/query residual/broader snap domain remain open; source content consumers, AI speed path and original-client speed/dash proof |
| Captain1001 spl2 and passive | Source/plumbing and damage/shield mechanisms; Opus batch ports the passive and shield_util modules (subscriptions, level-ranged shield back, powered spl2 switch), independently reviewed within source bounds (INBORN_CONTRACT_K1A.md) | Ordinary `atk1` switching is now ported (ATK_SWITCH_K1A.md), so the shield-go switch step no longer refuses; independent review found and corrected the missing 100102 4000 ms auto-return, combo reset and switch-back semantics (W1-W3, REVIEW_DEEPSEEK_K1A.md; corrections' own review pending); passive shield-go still needs actual approved producers (its events come only from spl1 bullets, 7K-1B), inborn activation remains blocked by 10018, and spl2 module/crash acceptance/live proof stay open; no partial allowlist |
| common_lv_up | Exact100130 data/periodic mechanics, level/damage events; Opus batch ports the real module, source FastCastSpell/CastPassiveSpellInborn and a tile-read-free `cannot_forbid` check, independently reviewed within source bounds | Actual inborn activation is blocked because Captain's inborn set includes 10018 home_speed_refresh; root candidate no longer needed for the inborn check but stays unconsumed; do not invent healing |
| home_speed_refresh | Source checklist retained; CONFIRMED this map learns row 10018 (buff 100024), not 10014 | Needs `Action_AddTriggerUnit` (C-TRIGGER, scheduled for 7K-1B) and the native speed consumer; C-TRIGGER static chain bound and an unwired model/oracle prepared 2026-10-25 (../phase7k0b-native-contracts/trigger_k1a/EXPERIMENT_K1B.md), not frozen or captured; native speed oracle and human consumer separately reviewed within bounds (../phase7k0b-native-contracts/speed_k1a); real trigger/inborn activation remains open; no fixture substitution |
| Recall/common_town_portal/return_end | Narrow original-client recall path | Remaining return_end source/summon lifecycle and full checklist closure; retain existing live proof bounds |
| Flash/Heal | Source/checklists retained | C-TELEPORT/C-SIGHT (both scheduled for 7K-1B in SCOPING_v2 §5.2) need native contracts and approval, then source implementation and original-client proofs |
| Source/integration/live tiers | Pinned data and focused suites; original run5 limited | Complete required L1/max/checklist mapping, victim scenarios, receiver ledger and live dash/passive/recall/Flash/Heal; zero receiver exceptions |
| Regression/preservation/review | Independent incoming1733/1732/N1; continuation3 1818/1817/N1; Opus batch full opus-inborn-v1 1838/1837/N1, 749 C/35 E, 44 production hashes; retained rows match and PostgreSQL restored stopped | Inborn batch independently approved (REVIEW_OPUS_INBORN.md); speed repair independently reviewed within bounds; final full1862/1861/N1 passed; owner decisions where required; repeat full at future changed checkpoints |

## Cross-milestone blockers (CONFIRMED, 2026-10-24)

Several original 7K-1A content requirements consume contracts that SCOPING_v2 §5.2
schedules for 7K-1B, so 7K-1A cannot be closed before parts of 7K-1B exist:
home_speed_refresh needs C-TRIGGER; Flash needs C-TELEPORT; Heal needs C-SIGHT; the
Captain passive's shield events are published only by spl1's bullets. OD-A1a option A is now authorized within its recorded schedule/domain; the
spl2 crash path still requires capture and acceptance. These blockers are recorded, not
waived; the requirements stay in this checklist.

## Current execution batch

Incoming wire packing/registry reviewed within bounds in REVIEW_IMPLEMENTER2_SOL1.md.
Incoming observer-order corrections and recall module dispatch received bounded
incoming scrutiny; CAST_DISPATCH_IMPL2.md records their bounds. SOURCE_SERVICES_SOL1.md owns their evidence and compatibility boundaries.
Neutral cast/control ownership and duration mechanisms are implemented within
recorded bounds. Continue remaining source damage/buff/attribute acceptance work. Native/review blockers above do not
authorize skipping other actionable C requirements or declaring7K-1A complete.
No new7K-1B/7K-2 production work is selected while C has actionable work.
