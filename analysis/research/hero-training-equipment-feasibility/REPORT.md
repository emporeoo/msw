# Hero Training architecture and in-match equipment feasibility

Research only, 2026-10-19. No production code, tests, goldens, pins, frozen scope,
HANDOFF/ROADMAP, device or database was changed. Nothing was staged or committed.
Recovered client Python was read as text, and data modules were read through the
existing AST literal reader (`analysis/phase7i1-tower-combat/extract_tower_data.py`).
Nothing recovered was imported or executed. No native, Ghidra or live work was done.

Evidence labels: **CONFIRMED** means read directly in recovered client source/data or in
accepted project evidence. It is *not* original dedicated-server parity. **INFERRED** is
reasoned from that source. **UNKNOWN** is unresolved. Client native running as
`RUN_ENV_SERVER` is a stand-in and not proof of the original dedicated server.

## 0. Answers in brief

| Question | Answer | Confidence |
|---|---|---|
| Can Hero Training's execution machinery be shared with the online server? | **NO.** The rules it runs are the same `gcore` source the project already ports; that gives no *new* saving. Training can still serve as an on-device numeric oracle. | High |
| Should in-match equipment become a required Phase 7 deliverable? | **Proposed YES, for a bounded core only** (buy, compose, sell and stat change for stat-only items). The accepted `P7-COMPLETE` gate is unchanged until the owner amends it. | Medium (product judgement) |
| Placement | Separate bounded milestone **EQ-1, after 7I-2 closes and before 7K**. It is independent of 7J. Special items (**EQ-2**) go **after 7K**. | Medium-high |
| Cross-project finding | **F1:** the published decompiled `.py` misrenders some module-level constant lists. It prints const indices in place of values, as in `SHOW_EQUIP_TYPE_LIST` and `mod_system` lists. Bounded audit P4 is proposed. | High (2 confirmed instances); scope UNKNOWN |
| Does the owner's training observation reduce online effort? | **Only marginally.** It shows the client UI and data are intact. It does not exercise the online receiver branch or any wire packing. | High |

## 1. Baseline (read-only)

- Branch `main`, HEAD `3b47b2a0936a527c448855bd562278973ee9361b` ("Phase 7I-1", 2026-10-19).
  **7I-1 is committed.** HANDOFF.md still says that 7I-1 is uncommitted and gives
  baseline `c2978b7`. That line is stale. This research does not correct it, because it
  must not change HANDOFF.
- The working tree has uncommitted **7I-2** work: seven modified `server/combat_gateway`
  files, plus untracked `structure_combat.py`, `structure_data.json`, two 7I-2 test
  files and `analysis/phase7i2-structure-victory/`. None of it was opened for editing.
  This report neither depends on nor changes it.
- Active client: base archive 3.23.1293 plus updater `script.npk` 3.23.1327
  (sha256 `a06eb4d5…7b7e`, [runtime alignment](../../runtime-alignment/REPORT.md)).
  Where the updater replaces a module, the active copy was used (§7).

## 2. Investigation A: what Hero Training actually runs

### 2.1 Entry path (CONFIRMED, from Phase 6C plus source)

HallUI → Match → Training (UI330) → Hero Training → `Panel.OpenHeroesTraining` →
`visual_main.StartLocalGame(301)` ([6C report](../../phase6c-practice/REPORT.md),
[paths](../../phase6c-practice/practice_paths.md)). `MatchIdProto[301]` is "英雄特训"
(Hero Training), map **`m1`** ("m1测试图", a test map, two born points at ±165),
`hero_select_type test_pick_formal`, `match_type 100` and no `match_class`. The online
mode is a different match, `MatchIdProto[6]` on map `pvp_5v5_match_pre_com` with rule
`sync_5v5_basic_com` and `match_class ('pve','match')`. **Training is a 1-human versus
1-AI-fill battle on a different map, under a different rule chain, from the online 5v5.**

### 2.2 Execution model (CONFIRMED)

- `CombatEnv.InitCombatEnv(combat_info, is_sync_mode)` (`gcore/combat_env.py`):
  - With `is_sync_mode=True` it creates a **server** mapper (`mapper_module.Create`,
    `SetRunEnv(RUN_ENV_SERVER)`, `MESSAGE_REMOTE`) and calls
    `notify_mgr.SetSyncMode(True, True)`.
  - With `False` (training, `game_type 2`, `visual_sync false` in
    [battle_runtime.json](../../phase6c-practice/battle_runtime.json)), it sets only
    `NO_TAKE_OVER`. No server mapper is created.
- `NotifyManager` (`gcore/bases/notify_manager.py`):
  - When `not _is_sync`, `NotifyServer` calls `RunNotify` **in-process**.
  - `NotifyAll`/`NotifyOne` call `_RunInLocality`, which passes live Python objects to
    the receiver's `RunNotify`. Nothing is serialized, and `UnpackParms` is not called.
  - Only in sync mode does `NotifyServer` serialize (`_RunInSender`) and send through
    `PlayerAvatar.CallCombatNotifyMethod`. Only there does the server path
    `core_env.SendNotifyToPlayer` run.
- Phase 6C observed no combat endpoint, handshake or replication. The only gateway
  traffic was `StartLocalGame{}`, `ClientCombatGameOver` and `LeaveCombatGame`.

**Consequence:** in training, the full `gcore` rule simulation runs inside the client,
alongside its UI, on the client's own mapper. The client is the authority. No
server-shaped message exists.

### 2.3 Representative traces

| Action | Training path (local) | Online path (our server) | Label |
|---|---|---|---|
| Captain America skill | UI → `NotifySetInputAction` (489, `EInputAction.BTN_SPELL=3`, spell key `spl1..3`) → `RunNotify` in-process → core cast → `meiguoduizhang_spl*` on `action_env` → local damage/buffs | Same 489 bytes reach the gateway. `attack_input.receive` accepts only action 3 with `atk1`; skill keys are ignored. The 7K port is needed. | CONFIRMED route; 7K content |
| Battle (summoner) spell | Same 489 route; defaults `SummonerComponent.summoner_spells=[10005,10009]` | Not implemented. Not in the `P7-COMPLETE` M4 wording ("three skills plus passive and recall"). | CONFIRMED gap |
| Equipment purchase | Shop `btnBuy` → `EquipVisual.NotifyBuyEquipment` (2 s client debounce) → `NotifyServer('NotifyBuyEquipment')` → in-process `visual_notify.NotifyBuyEquipment.RunNotify` → `EquipSystem.UnitBuyEquipment` → `NotifyAll('NotifyModifyEquipment')` runs the receiver locally with **`visual_env.IS_SYNC False`** | Client serializes opcode **496**. The gateway currently logs it as `gameplay_unhandled_capture`, and nothing happens. | CONFIRMED |
| Black Widow NPC | AI fill (`is_ai_fill`) → `AISystem.InitUnitAI` → `GetUnitAiId` picks the brain (goal/utility/tree/chess/beyond) from the map AI grade → full source AI runs locally, including `ai_func.HeroBuyEquipment` for computer heroes | Nine computer heroes idle; the D-1 bounded subset goes in 7M | CONFIRMED path; exact training brain/AI id **UNKNOWN** (needs m1 rule/AI grade resolution) |

### 2.4 What each observed behaviour actually is

| Observed in training | Category |
|---|---|
| Skill/buy animations, shop panels, gold corner mark | UI, client-local (also present online) |
| Damage, stat change, buff, gold deduction | **Authoritative effects computed by the client's local `gcore`** (training only). Online, the server must compute them. |
| Black Widow decisions and casts | Local source AI (training only) |
| Movement, collision, AI walking | Client-native engine work on the *client* mapper, not `RUN_ENV_SERVER` |
| Any external server dependency during combat | **None** (6C CONFIRMED) |
| Mocked or reconstructed responses | **None in combat.** The project supplied only hall `open_heroes` and a lifecycle record. |

The owner's report that purchases worked is consistent with this source path. It is
**not** in recorded 6C evidence: 6C's `additional_input_observed` lists only
`NotifyUpgradeSpell` and `NotifyLeftAutoAttack`, and the shop panels appear only as loaded
panel names in `runtime_samples.json`. One training session does not establish that every
item or hero works.

### 2.5 Can it be reused? Blockers

1. **Wrong authority.** Reuse would make an online client the simulator. That breaks
   server authority and cannot give two clients one state.
2. **Different branch.** The online receiver runs the `if visual_env.IS_SYNC:` branch of
   `NotifyModifyEquipment` (§3.5). In training that branch is skipped because core and
   visual share unit objects. Training therefore never exercises the code the online
   client will run, or `UnpackParms`, or the 7I-1/462 class of serialization defects.
3. **Different mapper and map.** Training uses the client mapper on `m1`. The online
   match uses `pvp_5v5_match_pre_com`, served by our ported/native-checked mapper.
4. **Policy and runtime.** Recovered code is Python 2.7 NeoX bytecode with native
   dependencies (`mapper_module`, `_compress_dict`, `gencoder`). CLAUDE.md forbids
   executing it as host game code.

**What is reusable:**

- The *rules source*. It is the same `gcore` modules, and the project already ports from
  them, so the saving is not new.
- The intact client shop UI and data.
- Training as a **differential numeric oracle**: run training, buy item X, and read
  `unit.atk_damage`/`gold`/`equipments` with the read-only observer, then compare with our
  server. The `EquipSystem`/`ModSystem` maths are CONFIRMED the same modules in both modes
  (they live in `gcore`, not `gvisual`). This oracle checks maths only, never wire
  shapes.

## 3. Investigation B: in-match equipment contract

All modules below are base 3.23.1293 and are **not** replaced by the updater, unless
marked *(active)*.

### 3.1 Opening and eligibility (CONFIRMED)

- **No range, well or alive check in core purchase or sale.** `UnitBuyEquipment` and the
  496/497 handlers have none. The shop panel is created hidden and toggled by
  `equip_ui`.
- `forbid_buy_equip` is set only through `SetUnitForbidBuyEquip`. Its callers are
  `dld_5v5_passive` (forbids outside Quanshui) and the tower-defend ride component.
  Neither applies to this map/mode (INFERRED from callers).
- Purchase guards, in order (`gcore/systems/equip_system.py:51-108`):
  1. `forbid_buy_equip`, unless free.
  2. Curse item 1159 needs `GetCurseEquipSlot() >= 0`.
  3. `IsCanRecommendEquip`: `type ∈ SHOW_EQUIP_TYPE_LIST`
     (`both/data/data_components/equip_comp.py`). That list is **`[1, 2, 3, 4, 5, 6]`**
     (CONFIRMED from raw bytecode). The published decompiled `.py` wrongly shows
     `[2, 3, 4, 5, 6, 7]`; see finding F1 in §3.8. So attack (1) through support (6)
     items are buyable, and type 7 (500, active 1041) and type 8 (2000) are not.
  4. The actor's `ban_equip_list`, from `avatar_info.base`; it defaults to `[]`.
  5. The proto exists (`type` truthy).
  6. Hunting type 4 needs summoner spell CHENGJIE.
  7. `CheckEquipInBattle` by `match_class`. No active row has `match_class`.
  8. Gold ≥ need.
  9. A free slot unless composing.
- `NotifyBuyEquipment` (*active* `visual_notify`) first rejects
  `FORBID_PLAYER_BUY_EQUIP_ID_LIST=[2000]`. `NotifySellEquipment` rejects the curse slot
  and `[1159, 2000]` (*active* `consts`).

### 3.2 Purchase, compose and sell (CONFIRMED)

- **Slots:** `EQUIPMENT_SLOT_NUM = 6` (*active* consts). `unit.equipments` is a list of
  six, `None` when empty. A purchase goes into `equipments.index(None)`, after compose
  slots are freed.
  - The decompiled line 97 reads
    `slot = (is_curse_equip or unit.equipments.index)(None) if 1 else -1`. That is a
    decompiler artefact; INFERRED meaning: index of the first free slot, or −1 for
    curse.
- **Compose:** `_GetComposeEquipments` walks `sub_item` recursively, up to three
  layers. It consumes owned sub-items once each, and sums their `gold`.
  `need_gold = max(gold − owned_sub_gold, 0)`. Consumed slots are cleared through
  `ModifyEquipSlot(unit, slot)`, which removes their attributes. A consumed item's spells
  are forgotten only if no other copy remains.
- **Sell:** `gold += int(proto.gold * proto.sell_gold)`. Active rows use 0.6, and
  `2000`/`500` use 0.0. The sell removes the attributes and forgets the spells.
- **Undo/refund:** **none in source.** Sell at 60 % is the only refund path.
- **AI buys** use the same `UnitBuyEquipment(..., not_ai=False)`. This skips ban and
  statistics, and refuses duplicates.

### 3.3 Data (CONFIRMED; active `EquipProto` decoded as data, §7)

- Rows use `compress_dict` inheritance `(parent, keys, values)`. The native
  `_compress_dict` is used (`USE_C_COMPRESS_DICT=True`), and the Python fallback is the
  INFERRED semantics, as in 7I-1.
- **Active catalogue:**
  - 103 rows. **100 are buyable** (types 1-6). Type 7 holds 500 (heal component, an
    active spell) and 1041 (changed to type 7 by the updater); 2000 is type 8.
  - Of the 100 buyable items: **36 stat-only and 64 special** (passive, active or
    summoner switch). Six buyable items carry `spell_active_id`: 1062, 1073, 1080,
    1085, 1088 and 1091.
  - 52 rows carry Iron Man `gtx_self`/`gtx_friend` extra attributes
    (`new_gangtiexia_passive`).
  - 22 attribute entries are `mutex`.
- **Active versus base:** nine rows differ (1040-1045, 1088, 1089, 1091; hunting/support
  passives). The `equipSpellProto` row count grows 105 → 120 and `equipBuffProto` grows
  229 → 260. **An implementer must extract from the active tables, not base.**
- Attribute value = `value × AttrProto.py_arg`, applied to `AttrProto.attr_type`. The
  shop uses 24 attribute IDs, mostly `val` (185), then `pct` (37) and `pctr` (6).

### 3.4 Attribute recalculation, stacking and effects (CONFIRMED)

- `ModifyAttrFromEquipment` → `ModSystem.ModUnitAttr(..., is_equip=True)` →
  `modUpdateAttrWrapper` → `ModComplexType.UpdateAttr`/`UpdateResult`:
  `(org + val⁺ + val⁻·(1−nr)) · (1 + pct⁺ + pct⁻·(1−nr)) · Π(1−pctr) …`, then
  min/max/ratio. Equipment `val` lands in `val_positive`.
- **The project model `hero_attributes.AttrMod` has only `org` and `pct`.**
- `mutex` attributes go through `_UpdateMutexAttr` (unique-stat rules). They are not
  ported.
- Change is notified by `CombineModifyUnitMod`, then once per frame by
  `UpdateFrame_NotifyUnitMod` → **261 `NotifyCombineUnitMod`**, with `PackNotifyData` ×1000
  as `org` or `(org, calc)`. The project already emits 261 (7G-2B
  `match_economy.flush_mods`).
- `attr_trigger.OnModAttr` side effects that matter:
  - `max_health`/`max_mana` with `is_equip`: current value scales proportionally
    (`health/old·new`), and **255 `NotifyUnitHealth` is sent immediately** (or 256).
  - `atk_speed`: rescales the remaining attack cooldown. This overlaps the accepted 7G-2B
    F1 UI limitation.
  - `speed`: native `mapper.SetSpeed`, which reaches movement.
  - `cd_reduce`: skill cooldown rewrite (7K).
  - `crit`/`atk_damage`/`abt_power`: events with no current subscriber.
- **Passives:** `LearnEquipSpell` learns `spell_active_id` and `spell_passive`. Passive
  spells are `FastCastSpell`-ed at once. `only`/`priority` give unique-passive mutex
  through `equip_spell_mutex`. `ForgotEquipSpellById` deletes non-timed buffs.
- **Actives:** `CheckActiveSpellCooldown` → 101 `NotifyEquipSpellCooldown`
  (`EQUIP_SPELL_BASE_CD = 0`). Client input is 489 `EInputAction.BTN_EQUIP_SEPLL = 4`.
- **Events:** `eventPublish(ON_BUY_EQUIPMENT=57)` fires after purchase. `OnChangeEquip`
  handles curse eligibility and `summoner_spell` switching (active 1040 now has
  `summoner_spell [10001,10002]`).

### 3.5 Wire contract, packing and original-client consumption

| Dir | Name | Opcode (active) | Arguments, in source order | Label |
|---|---|---|---|---|
| C→S | `NotifyBuyEquipment` | 496 | `(unit, equipment_id)` | CONFIRMED args; frame shape `[unit_ref, id, 496]` through method 7 INFERRED from the 489/297 analogue, **no capture** |
| C→S | `NotifySellEquipment` | 497 | `(unit, slot)` | same |
| C→S | `NotifySetRecommendEquipments` | 546 | already handled in pregame | CONFIRMED (project) |
| S→C | `NotifyModifyEquipment` | 265 | `(unit, compose_slot_list, gold, equipment_id, slot, forbid_equip_effect)` | CONFIRMED |
| S→C | `NotifyCombineUnitMod` | 261 | existing 7G-2B packer | CONFIRMED |
| S→C | `NotifyUnitHealth`/`Mana` | 255/256 | existing | CONFIRMED |
| S→C | `NotifyEquipSpellCooldown`, `NotifySetForbidBuyEquip`, `NotifyAdd/RemoveEquipExAttr` | 101, 344, 397/398 | EQ-2 only | CONFIRMED names |

**Packing details (source):**

- **Buy** sends `int(unit.gold)`, the compose slot list, the new id and the new slot.
- **Sell** sends `unit.gold` *uncast* (a float in our model), `[slot]`, `0` and `-1`.
- `forbid_equip_effect` initialises to **`[]`, a list and not a bool**
  (`equip_comp.__init_component__`). Byte-faithful output sends `[]`.
- `unit` is the ExtType 43 unit reference (7I-1 R1 lesson).
- 265 is `NotifyAll`, so in a paired match both factions receive it.

**Original-client consumption** (*active* `unit_notify.NotifyModifyEquipment`,
`IS_SYNC` branch):

1. `unit.spellLearnBySpellId` for each `spell_passive` of the new proto.
2. `unit.gold = gold`; `forbid_equip_effect` stored.
3. For each compose slot, `ModifyEquipSlot(..., is_modify_value=False)`.
   - Source quirk: the slot is read *after* it is cleared, so passive forgetting there
     never fires.
   - The sell proto check uses `if proto:` (the *buy* proto), which is `None` on sell.
4. Curse handling.
5. `ModifyEquipSlot(slot, proto, is_modify_value=False)`: the client never recomputes
   stats. **Stats arrive only through 261.**
6. Then the shop record, recommendation, full-equipment honour broadcast and UI
   refreshes.

The decoder needs every argument present and correctly typed. `compose_slot_list` must be
iterable, and `slot` is compared with `>= 0`.

**Update order** (CONFIRMED within core; frame placement INFERRED):

- Gold reduced → compose slots cleared (attributes removed) → new slot set (attributes
  added; for max_health an **immediate 255**) → spells learned → **265** →
  `ON_BUY_EQUIPMENT`.
- **261** follows at that frame's `UpdateFrame_NotifyUnitMod`.
- Where the original server processed client notifies relative to its frame phases is
  **UNKNOWN**, the same external-order unknown already carried since 7F-2.

### 3.6 Persistence boundary

**Match-local:** `equipments`, gold spent, sell refunds, recommendation state, equip
spells, `PackRebuildData_Equip` (reconnect, deferred). These belong to the match runtime,
with no SQL. **Hall/Phase 8:** loadouts, recommendation *plans* (the client stores
`equip_recommend_local_config` in documents), hall inventory and `hall_equip_ui`.
Results: `match_end.py:72` currently sends `equipments=[]`. With EQ-1 it should report the
final match-local slots, still not persisted (§24 of the master scope unchanged).

### 3.7 Complexity classification (active catalogue, 100 buyable items)

| Class | Count | Contents | Depends on |
|---|---|---|---|
| **A core-now** | 7 | 1001 军用佩刀 (+20 atk), 1004 乌木剑 (+80 atk; sub 1001), 1011 深渊阔斧 (+35 atk, +400 HP; subs 1001/1029), 1027 作战服 (+45 armour), 1029 龙血石 (+300 HP), 1030 无畏水晶 (+760 HP; sub 1029), 1031 合金盾牌 (+120 armour; sub 1027) | Engine already consumes `atk_damage`/`max_health`/`phy_armor`; needs `val` field |
| **B stored/near-core** | 11 | `atk_speed`, regen, `mgc_resist`, `abt_power`, `max_mana` | Stored and synced now; effect latent until magic damage/skills (7K). `atk_speed` reuses the cooldown rescale (F1) |
| **C new branch** | 18 | crit, penetration, vamp, `cd_reduce`, `speed`, `control_reduce`, mutex stats | Damage branches (master §7 "guarded"), 7K skills, `mapper.SetSpeed`/movement (7J/D-gates) |
| **D special** | 64 | passive/active/summoner items. 139 `eqp_*` scripts, median 41 lines, max 197 | Hook registry (`ON_MAKE_DAMAGE` etc.), hero buff system, spell lifecycle, 489 action 4, 101; often bullets/AoE |

**Worked case 1: stat modifier and compose**

- **Buy 1001 at L1 Captain America (org `atk_damage` 100):**
  - need 235;
  - 265 `[unit, [], gold−235, 1001, 0, []]`;
  - 261 `[[guid, [[1, (100000, 120000)]]]]`.
- **Then buy 1004:** compose consumes slot 0, need 865 − 235 = 630.
  - 265 `[unit, [0], gold−630, 1004, 0, []]`;
  - 261 code 1 → `(100000, 180000)`.
- **Sell slot 0:** gold + `int(865·0.6)` = +519.
  - 265 `[unit, [0], gold, 0, -1, []]`;
  - 261 → `100000`.
- 1001 and 1004 rows are **identical in base and active** (CONFIRMED).

**Worked case 2: passive.** 1016 芬里厄之牙 (525; +25 atk; sub 1001; passive 400102
`eqp_zhongshang1_passive`, 21 lines):

- `SpellStart` subscribes `ON_MAKE_DAMAGE`.
- On physical damage to an enemy hero it adds buff 4001003, a 2000 ms debuff on
  `heal_factor`, AttrProto 1052/1054, 0.25.
- Rows 400102 and 4001003 are identical base/active.
- Needs:
  - a hook on the damage path;
  - a hero debuff with duration;
  - the `heal_factor` `pctr` mutex rule (`modUpdateAttr` forces
    `heal_factor_reduce_mutex`);
  - a heal consumer for the debuff to have any effect.
- **EQ-2 / after 7K.**

### 3.8 Finding F1: a decompiler defect in published recovered sources

This affects evidence beyond equipment.

- In `both/data/data_components/equip_comp.py` (stem 94ae9f2d), the module code is
  `LOAD_CONST 2..7; BUILD_LIST 6; STORE_NAME SHOW_EQUIP_TYPE_LIST`.
  - Its `co_consts` are `[-1, None, 1, 2, 3, 4, 5, 6, 'DataComponent', <code>]`. The
    raw marshal bytes at offset 92 are `69 01…69 06`.
  - The published `.py` prints `[2, 3, 4, 5, 6, 7]`, which are the *const indices* and
    not the values.
- The same pattern is in `gcore/systems/mod_system.py` (stem 51b65e1b).
  - `NEED_NOTIFY_MOD_NAME` is printed `[3..9]` and `HERO_NEED_NOTIFY_MOD_NAME` is printed
    `[10..16]`.
  - The bytecode constants there are attribute-name strings (`'max_health'`, `'speed'`,
    `'atk_speed'`, …).
- **Counter-example:** function-level `SummonerComponent.__init_component__` prints
  `[10005, 10009]` correctly; its consts are `[None, 10005, 10009]`.
- Two modules are CONFIRMED affected. The scope is **UNKNOWN**. INFERRED: module-level
  `BUILD_LIST` over `LOAD_CONST`.
- Data-module rows (tuples/dicts) used in this report are unaffected. The AST literal
  reader takes tuple constants, and the sample rows were cross-checked against the
  base/active diff.
- Earlier phases that relied on a module-level list literal read from published `.py`
  text may hold wrong values. This report does **not** audit them, and recovered sources
  were not modified. Proposed follow-up: P4.

## 4. Investigation C: AI and skills relevance (bounded)

- Black Widow in training is the *full* source hero AI running locally: brain chosen by
  `GetUnitAiId`, goal/utility subsystems, and `HeroBuyEquipment` buying from
  `HeroUnitProto[ai_recommend_equip]` every ~5 s. This is the ~76k-line system the master
  scope (D-1) declined to port.
- Seeing it work shows that the source AI is complete in the client. It does not shorten
  7M, whose accepted subset is lane follow, target, basic attack, retreat and respawn.
- **Primitives shared with 7K/7M:**
  - the generalized attribute model (`val`/`pct⁺⁻`/`pctr`/mutex), which buffs need as
    well;
  - `UnitBuyEquipment` as the single buy path (bots could later reuse it);
  - the hook registry (`ON_MAKE_DAMAGE`, `ON_BUY_EQUIPMENT`);
  - 489 action dispatch, which 7K extends from `atk1` to `spl1..3`, summoner spells and
    action 4.
- No all-hero AI or skill reconstruction is proposed.

## 5. Decision memo

**1. Reuse verdict: NO** for the execution machinery (high confidence). The blockers are
in §2.5: client-as-authority, the unexercised `IS_SYNC` receiver branch with no
serialization, a different mapper/map, and policy/runtime. The rules it executes
(`gcore/systems/equip_system.py`, `mod_system.py`, `mod_data.py`, `attr_trigger.py`) are
already the project's reference, so the effort saving is **not material**. The one new,
cheap asset is an optional on-device oracle for numbers (§8, P2).

**2. Equipment priority.** *Accepted gate:* `P7-COMPLETE` M1-M9 leaves the shop optional
(SCOPING §3), and this memo does not amend it. *Proposed change (owner decision O1):* add
**M10 "bounded equipment core"**, covering buy, compose, sell and stat effects for class A
items, with original-client receipt. The whole catalogue stays optional.

Rationale:

- For a revival, a working shop is part of the basic loop players expect.
- Gold already accumulates since 7G-2B, with nothing to spend it on.
- The client UI and data are complete.
- The core needs no native work and no 7J/7K dependency, and reuses 7G-2B gold/261.

**3. Placement.** A separate bounded milestone, provisionally **EQ-1** (the owner assigns
the final label; no approved phase is renumbered):

- **After 7I-2 closes.** Do not touch 7I-2.
- **Before 7K.** EQ-1 generalizes the attribute model that 7K buffs need, and lowers 7K
  risk.
- **Independent of 7J.** It can sit before or after 7J-0. Waves only add gold income.

**EQ-2** (passive/active/summoner items, crit/pen/vamp, speed) goes **after 7K**. It needs
7K's hook/buff/spell lifecycle and, for speed, the movement gates.

Impact on the other milestones:

- 7J: none.
- 7K: smaller attribute/buff groundwork.
- 7M: optional "bots buy their recommended list" becomes cheap. It stays outside D-1
  unless the owner adds it (O4).

**4. Minimal implementation scope (EQ-1).**

In scope:

- Server-authoritative 496/497 handling: ownership check on the unit reference, id/slot
  validation, and every §3.1 guard in source order.
- Compose from the active `EquipProto`, six slots, 60 % sell.
- 265 packing exactly as in §3.5, including `[]` and the uncast sell gold.
- Attribute `val` support (plus `pct⁺/pct⁻` split, if touched) in `hero_attributes`, with
  `matches()` extended so that equipment is part of the authoritative model, not
  bypassing it.
- 261 through the existing flush, max-health proportional scaling with an immediate 255,
  and a match-owned teardown.
- Results `equipments` from match-local slots, with no SQL.
- Accept 7 class-A items only. Every other id is refused, fail-closed and logged, with no
  partial effect.

Acceptance tests (unit/integration):

- (a) 1001 buy: gold, slot, 265 bytes, 261 `(100000,120000)`;
- (b) 1001→1004 compose: need 630, slot 0, 261 → 180000;
- (c) 1029 at partial health: proportional health and 255-before-265 order;
- (d) sell: +519, 265 sell shape, 261 back to org;
- (e) refusals: insufficient gold, full slots, unknown/forbidden id 2000, class B/C/D id,
  wrong unit owner, dead or game-over state. Each leaves state and journal unchanged;
- (f) damage after purchase: an existing organic 1001 melee uses 120/180 attack, through
  `matches()`;
- (g) paired match: both clients receive 265;
- (h) teardown releases equipment state;
- (i) hash-pinned literal extraction from the *active* `EquipProto`/`AttrProto`;
- (j) the full current suite, with N1 the only expected failure, and zero changes to
  earlier goldens.

Original-client live criteria (one client, existing fixture policy):

- The real shop button sends 496, and its frame bytes are captured and asserted.
- The slot icon, gold and stat panel update (`atk_damage` 120 → 180).
- One sell restores gold and stat.
- A subsequent hit on a 4039 or tower reflects the new attack.
- No client Python exception. Use the device log scan already in practice.
- Device/DB restore is byte-identical.

Deferred: classes B (except storage), C and D; active-item input (489 action 4);
recommendation/teammate notifies (594-600); curse items; Iron Man `gtx` extra attributes;
bot purchasing; reconnect `PackRebuildData_Equip`; hall loadouts (Phase 8).

**5. Risks and unknowns.**

- **F1** (§3.8) published recovered `.py` can misrender module-level constant lists;
  affected scope UNKNOWN.
- **U1** 496/497 frame shape: no capture (INFERRED). Mitigate first with the gateway's
  existing `gameplay_unhandled_capture` frame hex.
- **U2** where the original server handled notifies within a frame (UNKNOWN; affects the
  265/261 placement only).
- **U3 RESOLVED in this pass:** the buyable types are 1-6, read from raw bytecode (§3.8).
  The apparent exclusion of attack items came from decompiler defect F1. The module is
  not in the updater, so base is active. **Implementers must not take constant-list
  literals from the published `.py` text without a bytecode cross-check.**
- **U4** `_UpdateMutexAttr` and `pct⁻`/`negative_reduce` semantics not ported. Class A
  avoids them.
- **U5** client tolerance of `False` versus `[]` for `forbid_equip_effect` (send `[]`).
- **U6** whether the original server credited sell gold to `total_gold`/statistics. The
  source shows plain `unit.gold +=`.
- **U7** training AI brain/ID for `m1`.

Owner decisions:

- **O1** add M10 or keep the shop optional;
- **O2** the EQ-1 label and slot;
- **O3** whether `atk_speed` items (with the F1 limitation) join EQ-1;
- **O4** bot purchasing in 7M.

**6. Next implementation prompt outline (for a future Sol implementer; not code).**

1. Preflight: CLAUDE/HANDOFF/ROADMAP, this report, the 7G-2B attribute model, the 7I-1
   unit-ref lesson. Confirm 7I-2 is closed and committed before starting. Do not start
   7J/7K.
2. Plan the U1 capture before any production change. Cross-check every module-level
   constant list used against bytecode (F1).
3. Hash-gated literal extractor for active `EquipProto` rows 1001/1004/1011/1027/1029/
   1030/1031 plus `AttrProto` 1001/1003/1009 → `server/combat_gateway/equipment_data.json`.
4. `equipment.py`: match-owned slots and the buy/compose/sell port of `equip_system`,
   guards in source order, fail-closed outside class A.
5. Extend `AttrMod` with `val`. Fold equipment into `matches()` and max-health scaling.
   Reuse `queue_mod`/`flush_mods`.
6. Gateway: decode 496/497 next to `attack_input`, emit 265 through the runtime journal
   (`ALL`), and fill the results `equipments`.
7. Tests (a)-(j), a new phase runner, and pins/goldens versioned without editing earlier
   records.
8. One live original-client run per §5.4, with device/DB restore records.
9. Phase folder with REPORT/REVIEW_PACKAGE/unresolved, a secret audit, and doc updates
   per CLAUDE.md.

## 6. Recommended next step

1. The owner decides O1/O2.
2. Separately, and regardless of equipment, the owner should consider **P4**, the F1
   decompiler audit, because it can affect earlier accepted evidence.
3. If EQ-1 is wanted, schedule it after 7I-2 acceptance, with the passive U1 capture (P3)
   folded into its first live run.

## 7. Source and call-path table

Recovered base paths are under `recovered-client/original/py/<stem>.py`, sha256 prefix
given. *(active)* marks an updater module.

| Virtual path | Stem | sha256[:16] | Used for |
|---|---|---|---|
| gcore/systems/equip_system.py | 099b639a | 60003dbbd595894a | buy/compose/sell/spells/order |
| gcore/components/equip_comp.py | 954f93ef | ddd158a9a9f8bf2d | slots, init `[]`, rebuild, curse |
| both/data/data_components/equip_comp.py | 94ae9f2d | 5e657ed2e35938f0 | `GetEquipProto`, `IsCanRecommendEquip`, `CheckEquipInBattle` |
| gcore/systems/mod_system.py | 51b65e1b | 6196fd3d7e573aa2 | `ModUnitAttr`, 261 flush |
| gcore/bases/mod_data.py | 84b05cb8 | c341ae8e83a06a81 | `UpdateResult`, `PackNotifyData` |
| gcore/components/mod_comp.py | 0fed64ac | a03b81619782aa04 | `modUpdateAttr`, mutex coercions |
| gcore/events/attr_trigger.py | 4bf6b2f4 | 34dce8f67f5a9e3e | equip max-HP scaling, atk_speed/speed/cdr |
| gcore/bases/notify_manager.py | 85a212ac | 011f84abe2813948 | local versus sync routing |
| gcore/combat_env.py | 49a0d5ef | 7abeca645351b2af | sync/server mapper versus local |
| gvisual/visuals/equip_visual.py | 4d36bf52 | d6d49a867decf9bb | client buy request, debounce |
| game_ui/dialog/equip_shop/equip_main.py | 83fee8bf | be8ac4c69daf40cf | buy/sell buttons |
| gcore/spells/eqp_zhongshang1_passive.py | 0108d103 | 33129fc01fed701f | passive case |
| gcore/systems/ai_system.py | 1c5f43ae | f5b7dc996b64d65b | AI brain selection, bot buying |
| gcore/ai/aifunc/common_func.py | 71ab5aa6 | b9d223eb09bfb48b | `HeroBuyEquipment` |
| both/data/compress/compress_dict.py | 6563ecaa | badbeb445262fdd3 | row inheritance |
| game_data/AttrProto.py | 3054e21d | dcc5f070c8fc0dfa | attribute ids/types |
| game_data/MatchIdProto.py | 054d4d1a | 8164c0ba35f5e595 | match 301 versus 6 |
| game_data/MapInfoProto.py | 02cb45cc | 6f092ecf02fa6beb | m1 versus online map |
| gcore/notifys/visual_notify.py *(active)* | 85d433af | 523f715b7b568964 | 496/497 handlers (6C `private/active-source`) |
| gcore/notifys/unit_notify.py *(active)* | 01913d0a | 16da2d7473fbc27d | 265 receiver (7C-8 `private/active-source`) |
| both/opcode.py *(active)* | 2268c82d | be181201b1063234 | opcodes (7C-1 `private/active-source`) |
| both/consts.py *(active)* | d52f40e4 | 4bfb1c605f082a60 | slots, forbid lists, `EInputAction`, `DUAL_NOTIFY_ATTR` |
| game_data/EquipProto.py *(active)* | 7e211f6b | blob `06e46222dd9b9348` | catalogue |
| game_data/equipSpellProto.py *(active)* | d1425e92 | blob `83795129c6374c71` | 400102 |
| game_data/equipBuffProto.py *(active)* | 8c6fb876 | blob `ca20e8a17cb303c4` | 4001003 |

The three active data tables were extracted from the installed `script.npk` (entry hashes
above) and decoded with `tools/msw_script_decoder.py` into the session scratch directory
only. No decoded proprietary file was written into the repository. A future implementer
should regenerate them under an ignored `private/` folder with a hash gate, as 6C did.

Project files read: `server/combat_gateway/{hero_attributes,match_economy,combat_damage,
attack_input,gameplay_start,gateway,match_end,pregame}.py`, `economy_data.json`.

## 8. Proposed bounded follow-ups (not performed; need authorization)

- **P1:** done in this pass (U3 resolved by bytecode).
- **P2 (device, one session, read-only observer):** Hero Training oracle.
  - Buy 1001, then compose 1004, then sell.
  - Log `unit.gold`, `equipments`, `atk_damage`/`phy_armor` and the `mod_atk_damage`
    fields.
  - Restore device byte-identically.
  - It validates maths and U3, never wire shapes.
- **P3 (live online, passive):** in the next authorized online run, press Buy once and
  keep the 496 `gameplay_unhandled_capture` frame hex. That closes U1 with no production
  change.
- **P4 (tooling/evidence, no device):** bounded F1 audit.
  - Scan every normalized `.pyc` for `BUILD_LIST`/`BUILD_TUPLE`/`BUILD_SET` over
    `LOAD_CONST`, and compare against the published `.py`.
  - List the affected modules, then check them against the sources earlier phases cited
    (master-scope and phase `source_hashes.json`).
  - Write a corrections record, and do not modify `recovered-client/`.

## 9. What was read, changed and left unknown

- **Read:** CLAUDE.md, HANDOFF.md, ROADMAP.md, ARCHITECTURE.md, AI_WORKFLOW.md, master
  scope §§1-8, 10, 20, 23-24, Phase 6C REPORT/paths/dependency map/readiness/unresolved/
  battle_runtime, runtime-alignment REPORT/updater diff, the sources in §7.
- **Added:** this file only
  (`analysis/research/hero-training-equipment-feasibility/REPORT.md`).
- **Changed:** nothing else. No tests were run, because the change is documentation only.
- **Unknown:** U1, U2 and U4-U7 above, and the scope of F1. Equipment behaviour on the dedicated server itself remains
  unknowable, with no parity claimed. No hero other than Captain America, and no item
  beyond the two worked cases, is characterized end to end.
