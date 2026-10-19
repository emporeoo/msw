# Phase 7I-1 final closure: owner-authorized addendum A2

Authorization: the owner's attached "MSW Phase 7I-1 Final Closure Implementation"
prompt, executed on 2026-10-19. This continues 7I-1. It does not amend the frozen
master scope, SCOPING.md, A1, FINAL_REVIEW.md or any historical contract.

Decision A accepts the lack of one uninterrupted original-client full-health tower
destruction run. No prolonged run or low-HP live fixture is required or authorized.
Decision B adds tower-destruction rewards and the corresponding banner to 7I-1,
only where supported by recovered source. Owner acceptance of the phase is pending.

Included: the existing human melee tower-death path, source reward pools and recipients,
the 462 payload and faction building counters, building destroy/assist bookkeeping,
exactly-once settlement, 248 reward information, and regression/integrity evidence.

Excluded: 7I-2 protection-chain changes, well attacks/healing, base victory, soldiers,
general skills, watcher/MVP/achievement services, persistent settlement and new native
flight/sight behavior. A future non-hero tower destroyer is outside the supported attack
path; no new such caller is introduced.

## Source contract and confidence

All paths below are under `recovered-client/original/py/`. They are read as text or AST
literals only. Exact hashes are in `server/combat_gateway/tower_reward_data.json`.
The original dedicated server remains unavailable and parity UNKNOWN.

| Behavior | Source | Confidence and implementation |
|---|---|---|
| Dead/game-over guard; rewards before statistics, building death and 248 | `6832c884.py:724`, `:791`, `:808`, `:828` (`KillUnit`, `_GetDeathRecord`, `_DeathRecord`, `_DeathLogic`) | CONFIRMED source. Existing production lethal hit plus building lifecycle retained; new settlement runs once under the combat lock. |
| Nearby gold pool divided among faction heroes at distance <=80 | `6832c884.py:1114` `_CalcGoldAndExp_Building`; `7d81771c.py:77` | CONFIRMED source. Centre distance, no radius subtraction, no attacker bonus or damaging-assist requirement. |
| Team gold divided among all faction heroes, including dead/respawning heroes | `6832c884.py:1130`; `6ebe9923.py:251` | CONFIRMED source. Registered real heroes, including computer and dead heroes. |
| Each pool truncates separately, then sums in gold infos | `6832c884.py:913` `__HeroAddGold` | CONFIRMED source. Tier 1: 250 nearby +150 team; tier 2: 300+150; tier 3: 350+150. Five teammates, one nearby: 280 /30 /30 /30 /30. Three nearby: 113 each, two distant: 30 each (399 total). |
| EXP follows the tower template's exp_formula, otherwise zero | `6832c884.py:1132`; inherited `8f9ea8a0.py` tower rows | CONFIRMED source: all 18 tower templates lack the formula. Zero EXP granted, no EXP/level-up notification invented. 248 still includes recipients' current EXP. |
| 462 to everyone; attacker GUID, victim GUID, faction building counts plus gold_obtain_info | `7d99c710.py:353` `KillTower`; `2268c82d.py:370`; `eeeec4e9.py:95` | CONFIRMED source. The receiver calls NotifyShowKillEvent with NORMAL_KILL. No separate invented event list is sent. Both factions receive the same immutable serialized packet. |
| Hero destroy count; recent damaging and nearby building assists | `7d99c710.py:189` `ExtractBuildingAssistsInfo`, `:353` | CONFIRMED source selection rules; recent damage window is inclusive at 10000 ms. Nearby living enemy heroes use an INFERRED centre-distance proxy for native Aggregate's circle edge at the tower spell radius. This does not affect gold recipients, whose centre distance is CONFIRMED Python. Exact native assist edge is UNKNOWN. |
| Cure has no rewards; tower 248 contains the settlement infos | `6832c884.py:772`; existing 7E-1 lifecycle | CONFIRMED source/integration. Ordering in journal: lethal 253, 462, cure 248, 362, tower 248, deferred cure/tower 249. |

The 462 and lifecycle share the existing building event queue, drained on the following
runtime frame. This preserves the reviewed journal architecture and lifecycle order.
It is a reconstructed delivery schedule, not original dedicated-server timing proof.
The standalone 7E-1 analysis `kill_tower` trigger remains lifecycle-only and does not
become an alternate reward entry point.

## Verification boundary

New behavior is CONFIRMED at source and integration tiers, not original-client live.
No device run, overlay, watcher, guest login or native probe was performed in this pass.
The prior review-1/3 live evidence and 7E-1 lifecycle proof remain historical, unchanged.
Decision A accepts that boundary; it does not promote integration evidence to live proof.

The in-game spectator watch-first-building event and achievement/MVP calls require
unimplemented services and are not substituted with fabricated notifications. This
addendum implements the ordinary combat client banner and transient combat bookkeeping.

## Independent closure review notes (Opus, 2026-10-19)

Appended by [CLOSURE_REVIEW_v1.md](CLOSURE_REVIEW_v1.md); the text above is unchanged.
- The 462 row's "attacker GUID, victim GUID" means **unit references**. `NotifyUIKillTowerEvent`
  keeps the base pass-through `PackParms`, so the source sends unit objects that
  `bson_msgpack` packs as ExtType 43. The implementation now does the same (repair R1).
- The cure row's `6832c884.py:772` reference is imprecise. The cure dies through
  `ClearTowerCure` → `KillUnit(tower, cure)` (`1a331826.py:1221`). It is a MONSTER-type unit
  with no gold/EXP proto row, so zero reward is CONFIRMED. Its exact 248 info shape is UNKNOWN.
- The nearby-assist radius is `atk_spell.distance`, which equals `shape[1]` for all 18
  towers (CONFIRMED). Only the native circle edge remains INFERRED.
