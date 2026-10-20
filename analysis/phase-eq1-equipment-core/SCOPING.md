# EQ-1: seven-item equipment core

Owner-authorized separate milestone after committed 7I-2, before 7K, independent of
7J. Entry HEAD `85d3942f81d40b368d89e82aa9fdc680f12de4dd`, clean index/tree before
EQ-1 files. 7I-2 is committed at b5602c1; P4 repair at 85d3942. HANDOFF/ROADMAP entry
prose is stale. `entry.json` protects 1,825 historical analysis/test/tool paths.
The Phase 7 master gate M1-M9 is unchanged. Adding M10 requires a separate owner decision.

## Confirmed active data

Derived safely from installed updater EquipProto (blob 06e46222...) and base-active
AttrProto, through hash-gated AST interpretation only. `equipment-derived.json` is
the reproducible bounded projection. No proprietary module is executed on the host.

| Item | Full cost | Prerequisites | Flat stats | Sell refund |
|---|---:|---|---|---:|
| 1001 Military Saber | 235 | none | attack 20 | 141 |
| 1004 Ebony Sword | 865 | 1001 | attack 80 | 519 |
| 1011 | 800 | 1001,1029 | attack 35, max HP 400 | 480 |
| 1027 | 180 | none | physical armor 45 | 108 |
| 1029 | 300 | none | max HP 300 | 180 |
| 1030 | 760 | 1029 | max HP 760 | 456 |
| 1031 | 480 | 1027 | physical armor 120 | 288 |

All seven lack passives, actives, mutex, summoner switch, Iron Man extras and match-class
restrictions. AttrProto 1001/1003/1009 map to atk_damage/max_health/phy_armor `val`,
multiplier 1. Source items of type 1 or 3 pass corrected SHOW_EQUIP_TYPE_LIST [1..6].

## Source-to-rule map

Paths and full hashes are in `source_hashes.json`; stems identify recovered sources.
P4 manifest-verified overlays replace affected published sources, including 94ae9f2d
and 51b65e1b. The active equipment table was regenerated with the repaired decoder.

| Source | Rule and implementation contract |
|---|---|
| 099b639a EquipSystem:51-115 | Notification guards, forbid-buy, curse guard, eligibility, bans, proto, hunting, match class, composition/gold, capacity. Deduct, remove components, add item, 265. No alive/range check. |
| 099b639a:138-250 | Sell removes stats before credit; int(cost*ratio); recursive component matcher traverses inventory slots first, recurses unmatched prerequisites, never credits one slot twice. This subset has depth 1. |
| 954f93ef EquipComponent | Six None slots, forbid effects list [], teardown and match-local ownership. |
| corrected 94ae9f2d | Types [1..6], curse exclusions, match-class intersection; unsupported catalogue remains refused. |
| corrected 51b65e1b, 0fed64ac, 84b05cb8 | Add equipment `val` before pct; queue modified attr, once per frame 261 with org/calc x1000. |
| 4bf6b2f4:34-49, 51b65e1b:62-84 | Max-HP changes scale current HP at each removal/addition, then shared clamps/dead guard; immediate 255 when diff nonzero. |
| active 85d433af:373-435, 2268c82d | Buy 496(unit,id), sell 497(unit,slot); no alive guard; forbidden buy 2000 and sell 1159/2000. |
| active 01913d0a:823,958,1096 | 255 health PostNotify; 261 updates attributes; 265 sync receiver clears iterable slots, stores gold, adds item without recalculating stats. |
| 7bee0c97 | Unit parameters use ExtType 43 decimal GUID bytes. 261 rows instead use integer GUIDs. |
| 5c357121 plus accepted 7I-2 review | NewPackParams never trims trailing defaults. New equipment-only 255 carries explicit True. Historical economy 255 remains byte-identical; its erratum stays open. |
| 7d99c710:1043,1189 | Result equipment field is final slots, copied at game over. Units participating in EQ-1 return six slots, including None. Untouched units retain the accepted empty [] result representation for historical compatibility. |
| 4d36bf52,83fee8bf | Real shop buy, client debounce and sell controls; training locality is not an online wire oracle. |

## Implementation boundary

One equipment component on CombatDamage, same RLock, HP/model/gold store, clock and
combat event journal. Inputs are processed under that lock before the existing next-frame
modifier flush. 255 precedes its 265; 265 precedes the once-per-frame 261. Global events
are delivered through independent recipient cursors, including opposing factions.
No second scheduler or damage engine. Real damage reads the modified authoritative model.

Ownership requires the bound human movement object, actor and exact unit reference.
Malformed/null/stale/foreign inputs, unsupported IDs, bans, capacity, insufficient gold,
closed/OVER state and unsupported effects fail closed before mutation. Bounded diagnostic
refusal logging contains no credentials or raw arbitrary input. No failure wire packet.
Dead heroes may buy/sell; shared ModifyUnitHealth still refuses HP updates while dead.
Do not deduplicate identical valid purchases: source allows duplicates and 496 has no
transaction identifier. Transport-level replay semantics must be established from captures;
do not invent a replay identifier or silently reject ordinary repeated buys.

Results expose actual final slots for units participating in EQ-1. Lazy activation
preserves the historical [] result for untouched units; after selling the final item,
the activated inventory still reports its six None slots. If this necessarily conflicts
with historical byte assertions, stop with an exact conflict proposal before authorizing
any replacement. All historical evidence, assertions and goldens stay byte-identical.
No scope change or new historical test replacement is authorized.

## Acceptance gates

1. Seven-row extractor reproduces bytes; active input/P4 hashes pass.
2. Buy 1001, compose 1004, sell: 235/630/519, attack 100/120/180/100; exact
   unit-ref 265 with [], integer buy gold and uncast sell gold; original receiver oracle.
3. All HP/armor/composite paths, proportional per-step HP and immediate explicit-True
   255, caps, duplicates, six-slot capacity, legitimate dead purchases and atomic refusals.
4. Modified attack and armor affect existing damage; no-equipment outcomes unchanged.
5. Both-faction journals, concurrency under match lock, batching, lifecycle cleanup,
   no cross-match state and final result equipment values.
6. Authentic online 496 before production where practicable, 497 after real equipment,
   original 265/261/255 receiver completion and live UI; disclose every unproved step.
7. New current-world golden includes equipment traffic, independently checked wire
   shapes. Complete latest regression suite: sole expected N1, no exclusions/skips,
   all protected historical bytes unchanged. No accepted criterion weakened.
8. Original packages/config, 113 documents, retained guest and DB fingerprints restored;
   restore stopped DB service state; secret/publication audit; index empty.

## Evidence tiers, unknowns and exclusions

CONFIRMED above means recovered-source or bytecode evidence. Integration and live proof
are recorded separately. 496/497 exact online frame shapes remain INFERRED until captured.
Original dedicated-server behavior and its external frame/input placement are UNKNOWN.
Client native RUN_ENV_SERVER is a stand-in, never dedicated-server parity.

Only the seven items are supported. Everything else, EQ-2, 7J/7K, passives/actives,
attack-speed/regen/mana/crit/penetration/vamp/cooldowns, summoner switching, Iron Man
extras, bot purchases, hall loadouts, SQL persistence and reconnect rebuild are excluded.
Carry 7I-2 F3, old 255 trailing-default and all prior gates. Keep score 2.2 unchanged.
No native probe is needed absent a demonstrated blocker. No Git writes.
