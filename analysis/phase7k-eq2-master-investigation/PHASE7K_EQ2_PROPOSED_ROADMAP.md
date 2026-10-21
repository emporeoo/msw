# Phase 7K and EQ-2 proposed roadmap

2026-10-21. This is a **proposal for owner decision, not an authorization.** It does not amend the
frozen Phase 7 master scope ([SCOPING.md](../phase7-master-scope/SCOPING.md)), whose M4 still names
one kit (1001) plus recall. Evidence is in the three audits:

- [HERO_TRAINING_REUSE_AUDIT.md](HERO_TRAINING_REUSE_AUDIT.md)
- [HERO_KITS_SOURCE_AUDIT.md](HERO_KITS_SOURCE_AUDIT.md)
- [EQUIPMENT_SOURCE_AUDIT.md](EQUIPMENT_SOURCE_AUDIT.md)

The reproducible tables are in [`data/`](data/). Labels are as in those audits.

## 1. Recommendation in one page

1. **Build one shared kit engine, then port content in batches.** All 91 kits and all 100 buyable
   items run on one source engine. Mechanics are mostly data; the glue is about 62k lines of kit
   scripts plus 3.9k lines of item scripts.
   - Avoid per-hero engines, a Python-2 interpreter and transplanting Hero Training.
   - Mechanical transpilation needs an owner policy ruling (§8, decision D-B).
2. **Full roster coverage is achievable inside Phase 7, but it is the largest Phase 7 workstream.**
   - It is about twenty bounded milestones: three foundation milestones, a roster shell, three gate
     milestones, nine to ten hero batches (the tail may split in two) and three to four equipment
     milestones.
   - It is realistic only if per-hero validation is source/integration-tier and live proofs are per
     **family** and per **notification class**, not per spell (§5).
   - An all-at-once 7K is rejected. It would merge about 424 primitives, 629 notification classes'
     worth of wire risk and 62k lines into one unreviewable change. 7J-0/7J-1 showed that a single
     native contract can take a full milestone.
3. **Order:**
   - native and wire contract (7K-0);
   - cast, damage and buff core with Captain America's dash and passive, recall and Flash/Heal
     (7K-1A);
   - projectile and displacement core, completing Captain America (7K-1B);
   - **roster shell for all 91 heroes**, with a kit-complete selection allowlist (7K-2);
   - EQ-2A stat completion;
   - hero batches, PvE Clash computer pool first;
   - EQ-2B effects and EQ-2C economy items interleaved;
   - gate milestones just before the batches that need them;
   - unique-mechanics tail last.
4. **Equipment in full is practical within Phase 7.** EQ-2A and EQ-2B follow kit foundations. The
   jungle line of EQ-2C waits for 7L. Bot purchasing belongs to 7M.
5. **Explicit deferrals** (§6):
   - talents (hall data, Phase 8);
   - human ownership of four pay heroes (Phase 8; their kits are still built, because Phoenix is a
     PvE computer hero);
   - reconnect rebuild;
   - bot skill use (7M decision, D-E).

   Gated heroes stay outside selection pools until their gate passes. That is disclosed, never
   silent.

## 2. Preconditions and hazards

- **Wait for 7J-2 to be committed.** Sol's uncommitted 7J-2 changes `combat_damage.py` (+111 lines),
  `match_runtime.py` (+66), `basic_attack.py`, `soldier_combat.py`, `tower_combat.py`,
  `wave_rewards.py` and `wave_spawn.py`. The 7K foundation must generalise exactly these files.
  Starting earlier guarantees merge conflicts and golden churn.
- **Golden neutrality is the acceptance spine.** Every foundation milestone must replay all sealed
  historical goldens byte-identically, with kits default-off behind a match flag (the `--waves`
  pattern) and a hero allowlist. New behaviour gets new goldens; no historical record is edited.
- **Duplication hazard (CONFIRMED at HEAD).** There are three projectile implementations (tower
  `Bullet`, soldier `Missile`, hero basic attack) and fixture-shaped damage (`apply_direct_damage`
  type 7 only, `apply_physical_damage`, hero damage, tower damage). The kit engine must supply the
  single damage pipeline and bullet service. Existing users migrate **only** where the migration is
  golden-neutral and is itself scoped.
- **Carried gates that kits hit.**
  - D1-D3/door-68/OBB/fresh registry, for the 7 obstacle heroes.
  - Layer 0 only, for the 16 layer heroes.
  - INFERRED sight/trigger/bullet edges.
  - 7G-2B F1 cooldown UI, which this work should close.
  - N1/F2/F4/UDP are unaffected.

## 3. Kit engine architecture (proposed)

The engine stays inside the accepted match runtime: one `MatchRuntime` clock, the `CombatDamage` lock,
GUID allocator and ALL/FACTION/RECIPIENT journal. Proposed modules (names illustrative):

| Component | Source counterpart | Notes |
|---|---|---|
| `kit_data/` generated JSON (hash-locked extractor) | Active `HeroUnitProto`, merged `SpellProto`/`BuffProto`, `AnimSkDataProto`, `AttrProto`, `EquipProto` | Restricted literal reader; fail-closed on unknown lambda shapes; per-hero files |
| `notify_pack` generic packer | `Notify.PackParms`/`NewPackParams`, 629 `RunNotify` signatures | Table from [notify_schema.json](data/notify_schema.json); hand encoders only for the 4 custom classes, plus value encoders |
| `spells` lifecycle | `spell_system`, `spell_comp`, `entities/spell`, `spell_context` (~6.7k lines incl. commands/anim) | Learning (`NotifyUpgradeSpell`), cast checks, cost, cooldown and charges, switch, parallel/channel, anim-event crossings (7F-2 rule), break; **closes 7G-2B F1** |
| `actions` facade | `gcore/action/*` (311 primitives used) | Same names as `Action_*`, so ports read line-by-line. Presentation actions are thin notifies |
| `damage` pipeline | `damage_system` + `damage_action` (~1.1k lines) | Types 1/2/3/5/6/7/8/9, `self_bonus`/`target_bonus` sources, crit, penetration, vamp, shields, building/soldier ratios, `ON_*` damage events, death drain reuse |
| `attributes` | `mod_system`, `mod_data`, `mod_comp`, `attr_trigger` | `val`/`pct±`/`pctr`/`negative_reduce`/min/max/`mutex`; equipment and buffs share it; 261 flush reuse |
| `buffs` | `buff_system`, `buff_comp`, `entities/buff`, `buff_cb_system`, `buff_codes` (~2.9k lines) | Codes `attr`/`sfx`/`shield`/`effect`/`damage`/`callback`/`anim(_hack)`/`model`/`buff_spell`; effect vocabulary; immunity |
| `hooks` registry | `event_comp`, `ECbEvent` | Named source events only, as master scope §6 required; deterministic order |
| `coroutines` | `both.yield_mgr` | Match-clock generators (221 scripts) |
| `select` | `select_system` → `Aggregate*` | Shapes per the 7K-0 native contract |
| `bullets` | `bullet_system`, `bullet_mapper_comp` | All missile types per the 7K-0 contract; tower/soldier migration only when golden-neutral |
| `force_move` / `knock` / `teleport` | `move_system`, `force_move`, `move_action` | Per the 7K-0 contract, on the 7C-9 native-exact collision and 7J-0 movement |
| `triggers`, `summons` | `trigger_system`, `summon_system`, `unit_action` | 245 creation reuse; summon AI hooks for 7M |
| `kits/<pinyin>.py` | `gcore/spells/<code>.py` | Hand ports against generated **port checklists** (§9 of the kits audit) |
| Selection allowlist | `MapHeroSelectProto` pools | Humans see only kit-complete heroes; the AI pool is filtered the same way and disclosed |

**AI and other modes.** One caster-agnostic `cast(unit, slot, target)` serves human input, 7M bots
(using `AIHeroParamProto`/`AISplParamProto` data) and summons. Classic 5v5 and Ranked reuse the same
engine; only map and rule data differ. The data loader must accept mode overlays (imba diff protos)
for entertainment modes.

## 4. Milestone breakdown

Difficulty is relative to completed project milestones (7J-1 = very high, large). Sizes:

- **S** is a few days of focused work.
- **M** is EQ-1-sized.
- **L** is 7I-1 or 7J-1-sized.

| # | Milestone | Content | Prerequisites | Difficulty | Size | Validation (beyond the full suite and golden neutrality) | Main risks |
|---|---|---|---|---|---|---|---|
| 1 | **7K-0 Kit contract spike** (no production) | (a) offline: generated data, notify schema and port-checklist tooling, hash-locked; (b) device `RUN_ENV_SERVER` probe: 4 shape types, the bullet types used by kits (2, 8, 3, 6, 5, 4, 9 + guided), `LEAP`/`LEAP1`/`TELR`, knock-up, teleport/nearest-point; (c) Hero Training trace-oracle pilot (1001 + one ranged hero) | 7J-2 committed; device free | High | M | Native oracle exactness per case; pilot verdict | A 7J-0-style partial reproduction; observer scope creep |
| 2 | **7K-1A Cast, damage and buff core** | Lifecycle, input (489 action 3 for spell slots), learning, cooldown/charges/switch, generic packer, full damage pipeline, full attribute model, buff service (attr/sfx/shield/effect/damage/callback), hook registry, coroutines, shape selection, self LEAP. **Content:** 1001 spl2 + passive (active overlay) + `common_lv_up` + recall (`common_town_portal`/`return_end`) + Flash and Heal | 7K-0 | Very high | L | Live: dash, passive shield, recall, Flash, Heal on the original client; receiver ledger starts | Golden neutrality while generalising damage; F1 closure; shield/hook ordering |
| 3 | **7K-1B Projectile and displacement core** | Bullet service (crash, phy-acc, straight, track, bounce; guided unified), knock-up/knock-back, triggers/zones, basic summons, teleport. **Content:** 1001 spl1, spl3, atk2 → **1001 complete**; remaining 7 summoner spells | 7K-1A | Very high | L | Live: every 1001 skill; one projectile per type in the ledger; `IS_SYNC` force-move/knock receivers | Native residuals (§7); bounce selection |
| 4 | **7K-2 Roster shell** | All 91 hero templates (attributes, growth, resource types 0-6, radius, animation rows), 52 common basic attacks, passives through the engine, selection/AI allowlists | 7K-1A (1B preferred) | Medium | M | Integration: every hero spawns, levels and attacks; live: a sample of heroes picked | `res_type` variants; per-model animation rows |
| 5 | **EQ-2A Stat completion** | 29 stat-only items, `mutex`, crit/penetration/vamp/magic consumers, cooldown reduction on real skills, movement speed | 7K-1A; speed needs the human-movement speed path | Medium | M | Data-conformance for every item; live: buy and verify 261 for a sample | `mutex` semantics; speed versus the movement contract |
| 6 | **7K-3 AI batch 1** (12) | Scarlet Witch, Ronan, Polaris, Thor, Storm, Cull Obsidian, Black Panther, Angel, Lady Sif, Gambit, Quicksilver, War Machine (5,597 lines) | 7K-1B, 7K-2 | High | M-L | Per hero: data and port-checklist tests, per-spell scenarios; live: one batch sweep | Long-tail primitives |
| 7 | **7K-4 AI batch 2** (11) | Colossus, Executioner, Hawkeye, Iceman, Namor, Rocket Raccoon, Beast, Mantis, Hulk, Corvus Glaive, Phoenix (6,626) | 7K-3 | High | M-L | As above | Phoenix rebirth state |
| 8 | **EQ-2B Effects** | 53 effect items, 4 actives (489 action 4, 101 cooldown), 55 scripts | 7K-1B (hooks, buffs, shapes) | High | M-L | Per item: scenarios; live: actives plus a sample of passives | Hook ordering against kits |
| 9 | **7K-G1 Layers/tiles gate** | `SetParentTile`/`ReleaseLayerTile`/sub-tiles, cross-layer damage/selection, native contract | 7K-1B | Very high | M | Native contract plus 1 live family proof | Native tile semantics |
| 10 | **7K-G2 Dynamic obstacles gate** | D1-D3 alignment, OBB differentials, fresh registry per match, door-68 class, polygon obstacles | 7D-1/7D-2 evidence | Very high | M-L | Native differential plus 1 live proof | Collision mutation under the 7C-9 seal |
| 11 | **7K-G3 Control/vehicle gate** | `SwitchCtrlUnit`, `DriveMove` physics, `BindUnit`, `FollowMove`, summon AI hooks | 7K-1B; overlaps 7M | High | M | Native drive contract | AI overlap |
| 12 | **7K-5 AI gated** (8) | The Thing†, Vision, Magneto, Hela, Cloak & Dagger, Sandman†, Iron Man (+ equipment `gtx`), Groot (4,682) | G1, G3 (and G2 for †) | Very high | L | As 7K-3 plus gate families | Iron Man ↔ equipment coupling |
| 13 | **EQ-2C Economy items** | Support line (6, actives 1088/1091) now; jungle line (5) after 7L with Smite | EQ-2B; 7L for jungle | Medium | M | Reward-sharing scenarios; live: support gold/EXP | Opening the refused reward branches (`support_equipment`, `chengjie_penalty`) |
| 14-16 | **7K-6..8 Human ungated** (12, 12, 6) | Proposed batches in [proposed_batches.json](data/proposed_batches.json) (6,255 / 7,449 / 4,525 lines) | 7K-2 | High | M-L each | Batch sweeps | Volume |
| 17-18 | **7K-9..10 Human gated** (12, 8) | Includes Venom (+ curse 1159), Thanos, Ant-Man, Ghost Rider, Star-Lord, and others | G1-G3 | Very high | L each | Batch sweeps plus family proofs | Gates |
| 19 | **7K-11 Unique-mechanics tail** (9; may split in two) | Doctor Strange, Yondu, Sersi, Magik, Loki, Spider-Man, Hulkbuster, Mysterio, Black Cat (10,387 lines) | All gates | Very high | L (×2) | Per-hero live proof | Bespoke native features (different space, polygon obstacles, clones) |

Batch membership comes from a deterministic rule ([`tools/propose_batches.py`](tools/propose_batches.py)):

- the PvE computer pool first;
- ungated before gated;
- low residual first;
- at most 12 per batch;
- residual ≥ 17 goes to the tail.

Adjust the batch size upward once defect rates are known.

**Critical path for an authentic PvE Clash enemy roster:** 7K-0 → 1A → 1B → 2 → 3 → 4 → (G1, G3, G2)
→ 5. Until 7K-5 completes, the AI pool allowlist holds only kit-complete heroes, and the gap is
disclosed.

## 5. Validation design: testing every hero without a manual live proof for each identical mechanic

| Tier | Unit of proof | What | Where |
|---|---|---|---|
| S (source/data) | Every spell, buff and item | Generated assertions from extracted rows: damage lambdas at L1 and max level, cooldown, distance, buff duration and attributes, item stats/costs. Port-checklist completeness: every source function, `Action_*` call site and event subscription mapped | Phase runner |
| I (integration) | Every spell (L1 and max) and item | Deterministic scenario with a seeded RNG: cast against dummy/hero/soldier/tower targets; assert the state delta and the journal (notification names, arity and value types conform to `notify_schema`); zero `UnsupportedCombat` | Phase runner |
| N (native) | Each primitive type, once | `RUN_ENV_SERVER` probe cases (shape membership, bullet frames and hits, force-move paths, knock, teleport); exact or labelled residuals | Device, 7K-0 and gate milestones |
| T (trace, if the pilot succeeds) | Each hero, sampled spells | Hero Training notification-sequence comparison, non-geometric arguments only | Device |
| L (original client) | Each **notification class** once; each **family** once; each **batch** once | **Receiver ledger:** a class becomes live-verified at its first original-client receipt (ENTER/DONE, zero tracebacks). Each of the 28 `IS_SYNC` receivers is proven online. **Batch sweep:** one session picks each batch hero (allowlist) and casts every slot once; pass if every emitted class is already ledgered, the counts match and there are no exceptions | Device |

Live effort then scales with **new notification classes and families**, not with heroes. The greedy
curve shows new items per hero falling to 3-5, and most of those are not new notification classes.

Shared integration suites, run every milestone:

- damage-pipeline matrix (types × modifiers × victim classes);
- buff stacking/immunity/dispel;
- hook ordering;
- two-client fan-out of kit notifications (paired gateway);
- teardown and leak checks;
- historical golden replay.

## 6. Deferrals and their effect on PvE Clash completeness

| Deferral | Why | Effect on PvE Clash |
|---|---|---|
| Talents (18 options, 61 `tianfu` scripts, 3,153 lines) | Talent pages come from hall `avatar_info['talents']`. With none supplied, the source applies none | Authentic for a talent-less account; weaker than an original player with talents. The engine runs them unchanged once Phase 8 supplies pages |
| Human ownership of pay heroes 1054/1057/1121/1122 | Phase 8 ownership | Kits are still built (Phoenix is in the computer pool); humans cannot pick these four until Phase 8 |
| Bot skill casting | Master-scope D-1 limits 7M to lane, attack, retreat and respawn | Enemy computer heroes would not cast skills. Recommend revisiting D-1 after 7K-4, as data exists (`AIHeroParamProto` for 27 of 32) |
| Jungle items (5) | Need 7L camps and Smite | Refused at 496 until 7L; no meaningful loss before camps exist |
| Reconnect rebuild (`RegistRebuildSpell`, 45 heroes) | Reconnect deferred to 7N+ | None in normal play |
| Heroes behind unresolved gates | Gate failure | Removed from the human and AI allowlists. If G2 fails, The Thing and Sandman leave the computer pool (32 → 30), disclosed |
| Achievement broadcasts (51 heroes) | Presentation; Phase 8 statistics | Optional to emit; no gameplay effect |

No final Phase 7 gameplay requirement is silently reduced. Adopting "all 91 kits and all 100 items"
as the Phase 7 gate requires the owner's addendum (D-A). Until then the frozen M4 ("1001 + recall")
remains the gate, and this roadmap's later rows are proposed extensions.

## 7. Follow-up investigations needing the device after 7J-2

They are bounded and reversible, use the existing overlay/backup/restore discipline, and need owner
authorization.

1. **Native kit-primitive probe (`RUN_ENV_SERVER`, ARM64 installed client).** It mirrors 7J-0: one
   fresh mapper per case, hash-gated library `63a1f6e4…4e9f`. Cases:
   - `Aggregate` membership edges for shape types 1-4;
   - per-missile-type flight and the hit/crash frame against a stationary unit and an obstacle;
   - `LEAP`/`LEAP1`/`TELR` paths with wall stop;
   - knock-up timing;
   - `GetNearestPoint2` teleport snap.
2. **Hero Training trace-oracle pilot.** Extend the read-only practice observer to log
   `NotifyAll`/`NotifyOne`/`NotifyFaction` and selected state per cast for 1001 and one ranged hero.
   Decide whether natural levelling and the AI opponent permit usable traces without staging. Any
   staging needs explicit authorization.
3. **Passive receipt capture** of 489 action 3 skill frames and action 4 (active item), from a normal
   online run, before the 7K-1A/EQ-2B decoders are written (the EQ-1 U1 practice).

## 8. Owner decisions requested

- **D-A, Phase 7 kit gate.** (a) Keep M4 at 1001 + recall. (b) **Recommended:** add M11 "all
  selectable kits and buyable items", reached through the batches above, with gated heroes
  allowlisted only when their gate passes. (c) Limit to the 32 computer-pool kits plus 1001.
- **D-B, port method.** **Recommended:** hand ports against generated checklists, matching existing
  practice. The alternative, reviewed mechanical transpilation, relocates about 62k lines of
  recovered code into the repository; that is a policy and IP question for the owner.
- **D-C, selection allowlist.** Expose only kit-complete heroes to humans and to the AI pool (as
  recommended), or expose all heroes with inert skills (not recommended).
- **D-D, Hero Training trace tier.** Authorize the pilot in 7K-0 or not.
- **D-E, 7M scope.** Whether bots use skills, after the AI batches.

## 9. Handoff notes for the first milestone (7K-0)

These are ready for a later assignment to turn into an implementation-ready prompt.

- **Entry.** HEAD contains committed 7J-2. Run its latest runner with a fresh label. Verify the
  protected paths and goldens as recorded by 7J-2. No production change in 7K-0.
- **Offline part (no device).**
  - Promote [`tools/`](tools/) into a hash-locked, phase-owned extractor that writes per-hero
    `kit_data` and the notify schema to the phase folder, not to production.
  - Add value-type annotations for the notification classes reachable from 1001's kit.
  - Generate port checklists for the seven 1001 scripts.
  - Acceptance: reproducibility (`--check`) and agreement of the 1001 extraction with the accepted
    7F-2 `basic_attack_data.json` values.
- **Device part.** Run the two §7 probes with the 7J-0 harness pattern (`make_movement_probe.py`,
  `movement_probe.py`, one fresh mapper per case, a marker line, private raw evidence, restoration
  records). Stop when a case cannot be measured reproducibly, and report rather than infer.
- **Outputs.** `native_kit_oracle.json`, `trace_pilot.md`, `CONTRACT.md` (with a decision table like
  7J-0's) and the updated risk list.
- **Not in 7K-0.** Production code, tests in the accepted suite, goldens, and any hero beyond the
  pilot.

## 10. Risk register (kits and equipment)

| Risk | Severity | Likelihood | Mitigation |
|---|---|---|---|
| Native geometry is not reproducible exactly (as in 7J-0's B1) | High | High | Contract per primitive first; accept labelled residuals only by owner decision; never infer silently |
| Golden churn while generalising damage and bullets | High | Medium | Default-off flag, adapter-first migration, byte-identical replay gate |
| Volume of glue (62k lines) and review fatigue | High | Certain | Batches; generated checklists; data-driven tests; family-level live proofs |
| Hook-ordering divergences between kits and items | Medium | Medium | One hook registry in source order; shared ordering suite |
| Equipment–kit couplings (Iron Man `gtx`, Venom curse, support/Smite rewards) | Medium | Certain | Schedule with the owning hero or after the reward branches |
| Hero Training trace tier proves unusable | Low | Medium | Optional tier; rest on S/I/N/L |
| Merge conflict with 7J-2 | High if started early | Certain if early | Start after the 7J-2 commit |
| Policy (transpilation/IP) | High | Low (if hand port) | Decision D-B |
