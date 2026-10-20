# EQ-1 equipment core implementation candidate

2026-10-20. Source reconstruction, not original dedicated-server parity. Independent
Opus review remains required; **READY FOR OPUS REVIEW**, not owner acceptance. Nothing staged, committed
or pushed. EQ-2, 7J and 7K were not started. The frozen Phase 7 master gate is unchanged.

## Entry and authority

The owner requested execution of the supplied EQ-1 scope/implementation prompt. Live
Git proved the prerequisites committed: 7I-2 b5602c1, then P4 repair 85d3942. Entry HEAD
is `85d3942f81d40b368d89e82aa9fdc680f12de4dd`, branch main, clean before EQ-1 files.
The contrary HANDOFF/ROADMAP prose was stale. `entry.json` hashes the baseline and
protects 1,825 historical analysis/test/tool paths. No historical file was superseded.

Source work preceded production changes. `SCOPING.md`, `source_hashes.json`,
`equipment-derived.json` and `scope_freeze.json` freeze the seven-item boundary.
P4-corrected overlays are SHA-verified; active EquipProto was regenerated with the
repaired decoder from installed updater blob 06e46222... . Device backup confirms
script.npk SHA-256 a06eb4d5b28681ef440060422f6b0a43444fbabbb0283d305f7f659bab127b7e.
Raw tables/bytecode/logs/screenshots remain ignored/private. Recovered gameplay modules
were never imported or executed on the host. Only safe literal AST interpretation ran.

## Implemented boundary

Exactly 1001,1004,1011,1027,1029,1030,1031 support buy, composition, sell, six slots,
gold, attack/armor/max-HP changes and final result equipment. Costs, prerequisite
order, stat values and refunds are listed in the frozen scope and derived projection.
Everything else is rejected without gameplay mutation or notices. No failure packet.

`equipment.py` owns inventory and bounded refusal diagnostics on CombatDamage's
existing RLock. It reuses the authoritative attribute/HP/gold state, clock, modifier
queue and ALL journal. A transaction prepares the cloned attribute model and all
packets before committing. Owner identity requires the exact bound movement owner,
actor, unit reference, match identity and live runtime lane. Closure/teardown refuses
new mutations; teardown clears inventories. There is no new scheduler or HP store.

`hero_attributes.AttrMod` adds only the required `val` term: `(org+val)*(1+pct)`.
Level growth continues changing org/pct, while purchased flat stats remain present.
Existing attacks read the resulting attack and armor through their original pipeline;
`matches()` continues rejecting inconsistent cached state. Unsupported modifier fields
and equipment effects are not implemented.

Source has no alive/range/well restriction on buy or sell. Dead heroes may transact;
the existing dead guard suppresses HP changes until reborn. Composition matches owned
slots once in source order, recursing unmatched prerequisites. The seven-item graph
has depth one. Full inventories may compose if a component frees a slot. Selling
credits only int(cost*sell_ratio), without increasing total earned gold.

Untouched units retain the accepted empty [] result representation. Once a unit has
transacted, its result contains a copied six-slot array, including None after selling
the final item. This disclosed compatibility choice preserves all historical snapshots
without hiding the new fields or traffic.

## Protocol and evidence

CONFIRMED recovered source/bytecode facts, independently observed online where stated:

- 496(unit,id) and 497(unit,slot) travel as method 7, with ExtType 43 decimal unit refs.
  `capture-before-production.json` seals authentic 496 while the old gateway still
  recorded it as unhandled. Bound actor 1/unit 11 is checked against the captured
  gameplay owner, not inferred merely from its payload. Authentic 497 followed a real
  equipped state in the implementation run.
- 265 has six arguments: unit, iterable compose/sell slots, gold, item id, destination
  slot, [] effect list. Buy gold is int; sell gold preserves the authoritative type
  (float in the live sale). It is global, including opposing factions.
- Original 265 changes inventory/gold without recomputing stats. Live receiver samples
  still show the old stats at 265 completion, then the correct new values at 261.
  The once-per-frame match-owned modifier flush sends org/calc x1000 via 261, using
  integer GUIDs inside rows, not ExtType unit parameters.
- Equipment max-HP changes scale current HP at every component removal/addition and
  emit immediate explicit-True 255 before 265, followed by the normal 261 flush.
  The historical economy 255 omission is unchanged and remains an open erratum.

`wire_oracle.py` reads SHA-gated original receiver signatures independently of the
production equipment module. Numeric expectations, actual melee, global delivery,
real paired gateways and source data regeneration supplement the self-generated seal.
Dedicated-server frame/input placement remains UNKNOWN.

## Original-client staged proof

`live-proof.json`, reproduced by `analyze_live.py`, seals one original ARM64 client,
one gateway and authentic shop/attack/surrender controls. Two earlier attempts are
preserved: the pre-production capture succeeded; the first implementation attempt
expired at match acceptance before combat. No matchmaking fix was attempted.

The successful run stages only main-hero initial position (-350,-450), initial gold
and total gold 1000, and one collision-neutral stationary 4039 target at full HP 1226.
No HP, attack, item, hit, death, surrender or results outcome was injected. Salary,
EXP and levels advanced normally. Source damage amounts were unmodified.

CONFIRMED live:

1. Real Buy 1001, compose 1004 (displayed incremental price 630), Sell 1004
   (displayed refund 519), and Buy 1029. All four authentic requests have unit refs
   and ownership checked. Inventory icons, consumption, slot reuse and gold updates
   rendered. The installed English labels are Army Blade, Ebony Blade and Bloodstone.
2. At level 2, 261 changes attack 106.48 to 126.48. At level 3, composition changes
   133.275 to 193.275. At level 6, sale changes 215.55 to 135.55. These are naturally
   levelled live values; exact level-1 120/180 is integration evidence.
3. Two actual client melee hits each deal 193, taking the target 1226 -> 1033 -> 840.
   The original UI shows 193. Server cast and health evidence correlates with real
   input. A brief joystick movement stops repeats. No fixture HP reduction was used.
4. Buy 1029 at level 8 raises max HP 3606.85 to 3906.85 through 255/265/261. Live was
   full-health; partial-health proportional scaling and composition remain integration
   evidence. Health wire values have the existing float32 representation.
5. Original ENTER/DONE counts match: 265 x4, 261 x12, 255 x81, 252 x2, 245 x62,
   230 x1. Zero Python tracebacks and zero observer errors. The many historical 255s
   are natural level-ups; only the equipment notice adds explicit True.
6. A real UI surrender reaches 230 and results with six slots [1029,None,None,None,
   None,None]. The Bloodstone icon renders in the results table. Score remains 2.2.
   LeaveCombatGame releases the allocation and returns to the hall team UI. Result
   statistics remain the previously disclosed skeleton; no progression/SQL settlement.

All three attempts restore 113 documents, config, APK/OBB/native/NPK hashes and the
retained guest byte-identically. Generated/device overlays are removed; app stopped.
Raw material and screenshots are private. There was no two-client live equipment run,
training oracle, native probe or claim of natural full-health match balance.

## Verification and diagnostics

Entry full suite: **795 run / 794 successful / N1 sole expected failure**
(`tests-baseline-2.json`). Its initial runner attempt failed five imports because the
new preflight module shadowed the inherited helper name `module`; adding its compatible
alias fixed the harness. `tests-baseline-1.json` and raw diagnostics are preserved.

Development-1: **806/805/N1**. Development-2, pins v1: **812/811/N1**, with all inherited
and new goldens passing. Two further EQ-1 tests add actual paired gateway delivery and
malformed shape rejection. Current focused suite: **19 passed**. The first level-up
fixture incorrectly called the internal level-up hook without incrementing level;
it now grants source EXP through the real entry point. No production repair was needed.

Final full suite, pins v3: **814 run / 813 successful / N1 sole expected failure**
(`tests-final-2.json`). Zero failures, errors, skips, exclusions or unexpected successes;
all inherited and new golden checks pass. All 1,825 protected paths and the empty index
are reverified before and after. The final two tests prove actual paired gateway delivery
and malformed shape rejection. Current active pins: `implementation_pins_v3.json`.
No historical exclusions or new replacements are authorized. The existing five 7H-2
and nine 7I-2 owner-approved slots run unchanged successor bodies. Native probes were
not rerun. SQL integration uses real retained PostgreSQL.

The earlier final-1 run passed the same 814/813/N1 under pins v2. A subsequent live-seal
recheck exposed a verification-only JSON key mismatch: Counter integer keys become
strings on JSON decoding. Canonical round-trip comparison fixes it; the original seal
and raw captures remain byte-identical. The old analyzer is preserved at
`checkpoints/analyze_live-v1.py`, matching pins v2. The corrected analyzer reproduces
the seal twice. Pins v3 and final-2 cover the final tooling; production and test bytes
did not change from final-1.

`golden_equipment_v1.json` covers five new runtime scenarios with every journal frame
retained, including structure and sync traffic. Both faction drains are recorded.
The 15-scenario 7I-2 v2 stream and all inherited component seals reproduce unchanged.
There is no opcode filtering to disguise changed baseline traffic. The EQ-1 seal is
`a2a36871f1855c4eaeee92a5f8542f60ab3651a0728027ec925a02dc29b5a96b`.

## Remaining limits

Final environment comparison (`environment-closure-2.json`) confirms both retained account
and player rows and migrations byte-identical to entry. PostgreSQL was stopped at entry,
started without reset, and is stopped again with data retained. All three device restore
records pass. Gateway stopped. Publication audit covers candidate output and verifies
that raw evidence is ignored; the index remains empty. No native/live rerun was needed
for the subsequent documentation-only closure.

Closure records: `environment-service-closure-2.json` (database stopped, data retained),
`publication-audit-final-3.json` (final public file hashes and secret/ignore checks).

See `unresolved.md` and `REVIEW_PACKAGE.md`. Exact intentional-repeat versus application
replay deduplication is impossible from identical 496 messages without a transaction
identifier. Valid repeated buys are allowed; null/stale owners and empty repeated sells
are inert. This does not claim a new transport replay defense.

Four items remain integration-tier live-wise; paired live, partial-health live scaling,
broader item effects and dedicated-server parity are unproved. All prior gates and
owner-protected contracts remain. An independent reviewer must assess the compatibility
choice for untouched empty results and the bounded unsupported-state refusals.
