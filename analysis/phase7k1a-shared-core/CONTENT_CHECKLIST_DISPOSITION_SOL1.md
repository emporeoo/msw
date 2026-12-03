# Original C content checklist disposition

2026-10-23, Sol1. **INCOMPLETE, NOT AN ACCEPTANCE WAIVER.** The eight original
primary content checklists below contain44 functions and80 Action call sites in total.
These are extraction counts, not implemented-function counts. Original JSON,
source hashes, subscriptions and yield inventories remain unchanged under
../phase7k0-kit-contract/checklists/.

| Original checklist | Functions / Action calls | Remaining required disposition |
|---|---|---|
| meiguoduizhang_spl2 | 6 /13 | Actual SpellStart, fm_go/fm_end, force-move/crash, SpellHit and SpellEnd integration. Existing animation/switch/damage services do not substitute for this module. Crash evidence/approval and OD-A1a remain open. |
| meiguoduizhang_passive | 7 /10 | Activate/clear the real passive, shield-go/back subscriptions, all indexed buff effects and spl2 switch/return lifecycle. Source custom string events are required in addition to ECbEvent; no activation is currently enabled. |
| common_lv_up | 4 /2 | Normal inborn FastCastSpell registration under reviewed parent/root metadata; ON_UNIT_LV_UP and buff-owned ON_TAKE_DAMAGE cleanup. Source100130 periodic mechanism exists, but the actual activation remains blocked. Zero data must not become invented healing. |
| home_speed_refresh | 4 /4 | Inborn startup yields, proximity callback, buff ownership, combat-status switch and SpellEnd cleanup, with the actual source speed consumer under an approved native contract. |
| common_town_portal | 9 /24 | Preserve narrow original-client recall proof; close all applicable SpellCheck, summon/animation/skin, channel/break and message branches. Updated damage subscriptions are implemented, not a full-module acceptance. |
| return_end | 11 /17 | Actual SpellCheck/start/yield/rotation/end and summon animation lifecycle, damage interruption, channel end/break and cleanup. Do not substitute the narrow recall module for this separate source code. |
| summoner_shanxian | 2 /3 | Actual auto-selection and start, source teleport semantics under C-TELEPORT approval, integration/receiver/live proof. |
| summoner_zhiliao | 1 /7 | Actual start with source target selection, cure/buff/effect actions and notifications under required C-SIGHT approval, plus integration/receiver/live proof. |

Two shared helper checklists add5 functions/6 Action calls. Their use is limited
to the original C content; this does not bring the other90 hero attacks into C.

| Helper checklist | Functions / Action calls | Remaining required disposition |
|---|---|---|
| common_close_atk | 2 /4 | Preserve existing organic Captain100101 source damage integration, then map actual SpellStart/SpellHit Action consumers and required C victim/receiver cases. Existing attack integration is not automatic acceptance of every helper branch. |
| meiguoduizhang_shield_util | 3 /2 | HasShield, SetHasShield weapon visibility and actual attack switching must be integrated with the passive. Extracted shield event constants alone do not port these functions. |

Every applicable source function, Action, subscription, custom field and yield in
these checklists still needs an explicit implemented/tested disposition before
content closure. Services shared with a module establish prerequisites only.
L1/max-level and required victim-type scenarios, cooldown F1 receivers and original
client dash/passive/recall/Flash/Heal tiers remain mandatory. Source tests do not
replace live proof or native approval. See ACCEPTANCE_CHECKLIST.md for the remaining
engine-wide requirements and SOURCE_SERVICES_SOL1.md for this batch's exact bounds.
