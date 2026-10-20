# EQ-1 independent final review (Opus)

2026-10-20. Reviewer: Opus, independent of the candidate author. Evidence base: hash-gated
installed active client data, P4-corrected recovered source, retained private live
captures, and a fresh full-suite run. This is not owner acceptance, and there was no Git
write.

## 1. Verdict

**SOUND WITH EXPLICIT DEFERRALS.** EQ-1 is ready for owner acceptance **as a bounded
seven-item milestone**. No production, test, pin or golden change was needed or made.
Pins stay at **v3**, and the equipment seal stays at `a2a36871…b96b`. The deferrals below
are disclosed limits or latent notes. None of them invalidates an acceptance gate in
`SCOPING.md`.

Whether EQ-1 becomes mandatory master gate M10 remains a separate owner decision. M1–M9
are unchanged.

## 2. Findings, ranked by impact

There are no defects of severity Medium or higher.

| # | Finding | Tier | Impact | Decision |
|---|---|---|---|---|
| R1 | Untouched heroes report `equipments=[]` in results. Source `statistic_system` (7d99c710:1043,1189) copies `hero.equipments`, which is six slots for every hero (954f93ef `EquipComponent`). Transacting heroes report six slots, matching source. | CONFIRMED deviation | Cosmetic: the original client rendered `[]` in accepted 7I-2 results. Six slots everywhere would change owner-protected historical goldens and assertions. | **Defer.** Keep it as a disclosed compatibility policy. Making it source-exact needs an owner-approved supersession of the historical result goldens. That is a future option, not needed now. |
| R2 | Equipment HP scaling computes `s = h/old*new` directly. Source `attr_trigger._ModUnitAttr_MaxHealth` then `ModifyUnitHealth` computes `h + (s - h)`. A 400k-sample probe found 0 mismatches when new/old is in [0.5, 2] and 1,528 outside that band (Sterbenz). Every supported hero has level-1 max HP ≥ 2056 > 760, the largest flat HP item, so every EQ-1 step stays in band. | CONFIRMED equivalent for EQ-1; latent divergence otherwise | None at present. | **Defer as an EQ-2 note.** Larger HP items or low-HP units should adopt the literal source expression. |
| R3 | `gameplay_start.receive` dereferences `combat.equipment` without the `combat is not None` guard used by the next branch. | INFERRED unreachable | None observed. Movement implies `init_combat`. Combat is nulled only after every gateway or session is released. The historical branch already dereferences `combat.attacks` unguarded for action 1. | **No change.** A guard would cost a new pin version for no reachable benefit. Recorded for future hardening. |
| R4 | Deliberate restrictions beyond source: (a) ownership of the bound movement/actor/unit ref (source `NotifyBuy/SellEquipment` checks no ownership); (b) a sell slot outside 0–5 is refused, where Python source would index `equipments[-1]`; (c) unsupported IDs, a non-empty `forbid_effect` and inconsistent model/gold state are refused atomically. | CONFIRMED policy | These are safety-only. The original client never sends these inputs from its UI. | **Accept.** They are already labelled as development policy in `unresolved.md`. |
| R5 | Identical 496 messages carry no transaction ID. A replay cannot be told apart from a legitimate repeat buy. | CONFIRMED (wire) | Disclosed. | **Accept.** Duplicates stay allowed, as in source. No dedup token is invented. |
| R6 | `slots()`/`result_slots()` raise `KeyError` after `Equipment.close()`. | CONFIRMED code, unreachable | `build_result` runs under the match lock before teardown. `match_end.closed` blocks later builds. | **No change.** |

### Independently confirmed (no finding)

- **Catalogue.** My own AST reader (not Sol's helper) resolves the seven active
  `EquipProto` rows, including inheritance, from the installed updater blob `06e46222…`.
  That blob's SHA matches the runtime-alignment index. Costs, `sub_item`, types 1/3, attrs,
  `sell_gold` 0.6 and the 60% refunds 141/519/480/108/180/456/288 match exactly. None of
  the seven has a passive, active, mutex, `match_class` or `summoner_spell`. `AttrProto`
  1001/1003/1009 are `atk_damage`/`max_health`/`phy_armor`, `val`, `py_arg` 1.0. The
  updater overrides neither `AttrProto` nor `equip_system` nor `equip_comp`.
- **P4 eligibility.** The overlay SHAs equal `overlay_manifest.json`. The corrected
  `SHOW_EQUIP_TYPE_LIST = [1..6]` includes types 1 and 3. The stale `recovered-client`
  literal `[2..7]` would wrongly exclude type 1.
- **Guard order** (099b639a:51-115): forbid-buy → curse → eligibility → bans → proto →
  match class → compose/gold → capacity. The implementation keeps that order. Active
  consts give `CURSE_EQUIP=1159` and `CURSE_DEBRIS=2000`, with the buy-forbid list [2000]
  and the sell-forbid list [1159, 2000]. Source has no alive or range check.
- **Compose/sell.** The slot-order single-consumption matcher and its recursion match
  `_GetComposeEquipments`. The new item takes the first free slot after removals. My probe
  composed 1011 from slots [1,3] into slot 1. Sell credits `int(gold*sell_gold)` to `gold`
  only, not `total_gold`, and notifies the uncast gold. Buy notifies `int(gold)`.
- **Stats.** `ModComplexType.UpdateResult` is `(org+val_pos+val_neg)*(1+pct…)*ratio`, and
  positive equipment values add to or subtract from `val_positive`. The new `AttrMod.val`
  is the same expression for this subset. `PackNotifyData` matches. The 261 codes
  1/6/8 equal `DUAL_NOTIFY_ATTR`. Every cached-stat write goes through `_sync_derived` under
  the match lock, so the `matches()` guard cannot refuse legitimate natural-play buys.
  Live, a level-8 buy succeeded. Rebirth uses the item-inclusive `max_health`.
- **Wire, decoded from raw live frames.** I used my own script, not `analyze_live.py`:
  - `capture-1/buy-496.bin` is method 7 `[ExtType(43,b'11'), 1001, 496]`.
  - Implementation-2 shows 265 `[ref, [], 951, 1001, 0, [], 265]` then 261
    `[106480, 126480]`.
  - It shows compose `[ref, [0], 582, 1004, 0, [], 265]` then 261 `[113275, 193275]`.
  - It shows sell `[ref, [0], 2104.0, 0, -1, [], 265]` then 261 `135550`.
  - It shows buy 1029: 255 `[ref, 3906.85, True, 255]`, then 265, then 261 `[3606850, 3906850]`.
  - The next level-up (262, level 9) gives max HP 3851.96 + 300 = 4151.96. Level growth
    and the flat item bonus therefore coexist on the original client. Historical regen
    255s still omit the default. The equipment 255 alone carries `True`.
  - The receiver `NotifyModifyEquipment` (01913d0a:1096) takes six arguments. It clears
    iterable compose slots, stores gold, does not recompute stats, and leaves stats to 261.
- **Combat.** Two organic hits record `requested=reduction=193` on 4039 (1226 → 1033 → 840)
  at attack 193.275 with 1004 equipped. Staging was position, gold 1000 and a stationary
  4039 target only. No HP, damage or input was injected (`proof-provenance.json`).

## 3. Paths changed, pins and goldens

I changed no production code, test, pin, golden, frozen scope or historical file. The
review added these files:

- `analysis/phase-eq1-equipment-core/FINAL_REVIEW.md` (this file);
- `tests-opus-independent-review-1.json` and `private/tests-opus-independent-review-1.txt`;
- `environment-opus-review-start.json`, `environment-opus-review-end.json` and
  `environment-service-opus-review.json`;
- `publication-audit-opus-review-1.json`.

HANDOFF.md and the ROADMAP.md EQ-1 status row were updated to the reviewed status.

- Pins: the active `implementation_pins_v3.json` has 44 files, and all 44 match before and
  after the run.
- Goldens: the EQ-1 seal `a2a36871f1855c4eaeee92a5f8542f60ab3651a0728027ec925a02dc29b5a96b`
  is unchanged. The 7I-2 v2 seal is `52bb4f63…` (15 scenarios). The 7H-2 and 7I-1
  component seals are unchanged.
- Historical integrity: `preflight.verify()` passes on all 1,825 protected paths before
  and after the run. All 14 inherited owner-approved successors are unchanged. There are
  0 new supersessions and 0 exclusions. The index stayed empty.

## 4. Checks run and proof tiers

| Check | Result |
|---|---|
| `extract_equipment.py --check` | PASS: seven active items reproduce |
| `golden_equipment.py` | 5 scenarios, seal above, `filtered_frames` 0 |
| `analyze_live.py` | PASS: live seal reproduces against retained private captures |
| My own AST and raw-frame decoders (scratch, outside the repo) | Match source and seal, as listed in §2 |
| Full runner, label `opus-independent-review-1` | **814 run / 813 successful / N1 sole expected failure**. 0 failures, errors, skips or unexpected successes. Discovered = run = 814. Real PostgreSQL. `golden_error` null. |
| Retained DB | 2 accounts, 2 players, 1 migration, byte-identical to `database-before.json` before and after |
| Device records | capture-1 and implementation-1/2: 113 documents identical; APK/OBB/native (ARM64 `63a1f6e4…4e9f`)/NPK identical; guest unchanged; app stopped; overlays removed |

**Proof tiers.**

- *CONFIRMED source/bytecode:* the catalogue and rules above.
- *CONFIRMED original-client staged live:* 1001 → 1004 → sell → 1029, the receivers, two
  193 hits and the results icon. These are staged and are not natural-match parity.
- *Integration only:* 1011/1027/1030/1031, partial-HP scaling, capacity, dead purchases,
  concurrency and paired-gateway or opposing-faction delivery.
- *UNKNOWN:* original dedicated-server behaviour and frame placement.

I did no device run and no native probe. No finding required either. The device state is
taken from the sealed records and was not re-inspected live.

## 5. Remaining known limitations

- Only seven items are supported. Every other ID fails closed. EQ-2, passives and actives
  and the other excluded mechanics are out of scope.
- Partial-HP scaling, the four non-live items, and paired or two-client live delivery are
  integration-tier only.
- Replay intent cannot be separated from a legitimate repeated buy (R5).
- R1, R2 and R3 are as above.
- Carried from earlier phases and unchanged: 7I-2 F3 default immunities, the historical
  economy 255 trailing-default erratum (bytes preserved), and 7G-1 score 2.2 and its P4
  erratum. N1, F2, F4, UDP/KCP, D1–D3 and the inferred native edges also remain as
  recorded.
- There is no dedicated-server parity claim.

## 6. Final state and owner disposition

- PostgreSQL was stopped at entry. I started it without a reset and stopped it again,
  with data retained.
- Git: HEAD `85d3942f81d40b368d89e82aa9fdc680f12de4dd`, index empty. The working tree
  holds the candidate changes plus the review files above. Nothing was staged, committed
  or pushed.
- **Owner disposition requested:**
  1. Accept or reject EQ-1 as a bounded milestone.
  2. Decide separately whether it becomes M10.
  3. Optionally record R1 (six-slot results everywhere) and R2 (literal HP expression)
     for EQ-2 scoping.
