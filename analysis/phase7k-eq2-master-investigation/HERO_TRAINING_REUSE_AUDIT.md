# Hero Training reuse audit

2026-10-21. Research only. No production code, test, golden, pin, accepted evidence, top-level doc or
master scope was changed. No device, ADB, gateway, runner or database was used. Recovered client
Python was read as text and parsed as literals or ASTs; nothing recovered was imported or executed.
Baseline is the committed 7J-1 tree at `2133472`; Sol's uncommitted 7J-2 work is not used as
evidence ([research-entry.json](research-entry.json)).

Labels: **CONFIRMED** means read directly in recovered source or data, or in accepted project
evidence. It never means dedicated-server parity. **INFERRED** is reasoned interpretation.
**UNKNOWN** is unresolved.

Source paths are virtual paths. [source_hashes.json](source_hashes.json) pins each one to its resolved
file (active 3.23.1327 overlay, then P4-repaired base, then published base) and its SHA-256.

This audit extends the 2026-10-19 feasibility research
([REPORT](../research/hero-training-equipment-feasibility/REPORT.md) §2). That research answered
"can the execution machinery be shared?" with **no**. This audit keeps that answer. It looks further
at what training *can* contribute to a 91-hero programme and where its evidence stops.

## 1. Answer in brief

| Question | Answer | Label |
|---|---|---|
| Is Hero Training a different engine from the online match? | **No.** The same `gcore` rule modules run, including every hero's `gcore/spells/*` script and the shared spell, buff, damage, bullet, move and equipment systems. Only the notification routing, the mapper environment and the map differ. | CONFIRMED |
| Can its execution be transplanted into our server? | **No.** It is client-authoritative Python 2.7 bound to a client-side native mapper. It must not be executed as host code. Even if allowed, it would put one client in authority over others. | CONFIRMED (policy and source) |
| Is its *rule source* reusable? | **Yes, and fully.** All 91 selectable kits, 673 hero scripts (61,781 distinct lines), 2,793 hero spell rows, 1,938 hero buff rows and all equipment effects are readable and data-extractable. This is the main asset, and it is the same source the project already ports. | CONFIRMED |
| Can training give per-hero behavioural reference evidence? | **Yes, as a new evidence tier.** An observer can record the ordered notification stream and state that the original core produces for each cast of any of the 91 heroes. Its limits are the client mapper environment, map `m1`, the non-sync receiver branches, randomness and an uncontrolled AI opponent (§5). | INFERRED (method); CONFIRMED (hooks exist) |
| Which parts depend on client-native behaviour? | Projectile flight and collision, shape selection (`Aggregate`), force-move and knock trajectories, teleport snapping, terrain height, layers and sight. All go through the native `mapper`. In training that mapper runs as `RUN_ENV_NOT_SYN_CLIENT`, not `RUN_ENV_SERVER`. | CONFIRMED |
| What must be new replacement-server code? | The authoritative runtime for every primitive; the generic notification packer and routing; input decoding (489 actions 3/4/5/7/8, `NotifyUpgradeSpell`); and the native-dependent geometry (bullets, shapes, force moves), each backed by a native contract. | CONFIRMED gap / INFERRED design |

## 2. What Hero Training actually runs

### 2.1 Entry and match (CONFIRMED)

The path is HallUI → Match → Training → Hero Training, then `visual_main.StartLocalGame(301)`
([6C report](../phase6c-practice/REPORT.md)). `MatchIdProto[301]` is 英雄特训 (Hero Training): map
`m1` (a test map with two born points at ±165), `hero_select_type test_pick_formal` and match type 100.

`MapHeroSelectProto['test_pick_formal']` has `hero_list ('allhero',)`, `com_hero_list 'allhero'` and
`limit_hero_list 'pay_hero_list'`. So:

- a training player can pick **any of the 91 heroes** in the active `allhero` list, with the four pay
  heroes (1054, 1057, 1121, 1122) limited unless owned;
- the opponent AI is drawn from **all heroes** too.

The online target is a different match. PvE Clash is match 6 on `pvp_5v5_match_pre_com`, with rule
`sync_5v5_basic_com`, hero select `aitrain` and computer pool `benefitaihero` (32 heroes). Those lists
are in `game_data/MapHeroListProto.py` (active overlay `d1a5db7a`).

### 2.2 Execution model (CONFIRMED)

`gcore/combat_env.py` `InitCombatEnv(combat_info, is_sync_mode)`:

- **Sync (online server).** `_InitServerMapper` creates `mapper_module.Create(...)`, then
  `SetFPS(30)`, `SetMessageMode(MESSAGE_REMOTE)`, `SetObstacleTable({(0, 12): 0, (1, 13): 0})`,
  `SetRunEnv(RUN_ENV_SERVER)` and the sight configuration. It then calls
  `notify_mgr.SetSyncMode(True, True)`.
- **Local (training).** Only `NO_TAKE_OVER = True` is set. No server mapper is created.

`gvisual/visual_env.py` (blob `a7bb5b37`, lines ~735-790) creates the client mapper:

- `RUN_ENV_SYN_CLIENT` when `IS_SYNC` (online client);
- `RUN_ENV_NOT_SYN_CLIENT` otherwise (training);
- `SetFPS(switches.RENDER_FRAME_RATE)`, `SetMessageMode(MESSAGE_LOCAL)`,
  `SetObstacleTable(both.consts2.OBSTACLE_TABLE)` and `SetUseWorldCoor(False)`.

So in training the `gcore` simulation runs on a mapper whose run environment, frame rate and obstacle
table all differ from the server mapper the dedicated server would have used.

`gcore/bases/notify_manager.py`: when not in sync mode, `NotifyServer` runs the handler in process,
and `NotifyAll`/`NotifyOne` pass live objects to the receiver's `RunNotify` (`_RunInLocality`).
Nothing is serialized. `gcore/bases/notify.py` `PackParms`/`NewPackParams` (trailing-default
trimming) run only on the sync path.

### 2.3 Representative trace: a Captain America skill

| Step | Training (local) | Online (our server) |
|---|---|---|
| Input | Button → `NotifySetInputAction` (489, `EInputAction.BTN_SPELL = 3`, slot key) → in-process `RunNotify` → `input_comp.InputAction` | Same 489 frame reaches the gateway. Committed `attack_input.receive` accepts only action 3 with `atk1`; skill keys are ignored |
| Cast | `spell_system` checks, then the script (`meiguoduizhang_spl2`) runs on `action_env` | Not implemented |
| Geometry | `Action_ForceMove` → native client mapper (`RUN_ENV_NOT_SYN_CLIENT`) | Needs the server's own force-move implementation against the 7C-9 collision model |
| Effects | `Action_DealDamage` / `Action_DealCure` → `damage_system` → `NotifyUnitHealth`/`NotifyUnitCure` run locally | Damage pipeline supports physical basic attack, direct damage and tower/soldier paths only (`combat_damage.py` at HEAD) |
| Receivers | `NotifyStartForceMove.RunNotify` runs its **non-sync** branch | The online client runs the **`IS_SYNC`** branch |

### 2.4 Receiver branches training cannot exercise (CONFIRMED)

Of **629** notification classes in `gcore/notifys/*` (all with opcodes in active `both/opcode.py`),
**28** branch on `IS_SYNC` ([notify_schema.json](data/notify_schema.json); regex count over class bodies).
For kits, the important ones are:

- **force move and knock:** `NotifyStartForceMove`, `NotifyStartKnockMove`, `NotifyStartTrackForceMove`,
  `NotifyLockTargetForceMove`, `NotifyBindUnitForceMove`, `NotifyStartTrackKnockMove`,
  `NotifyStartCircleMove`, `NotifyPendularForceMove`, `NotifyStopForceMove`;
- **stop, facing, drive and mirror:** `NotifyStopNormalMove`, `NotifyFacingTarget`,
  `NotifyStopDriveMove`, `NotifyMirrorMove`;
- **units and attributes:** `NotifyCreatePet`, `NotifyUnitCure`, `NotifyUnitMod`,
  `NotifyCombineUnitMod`, `NotifyUnitLevel`, `NotifyModifyEquipment`;
- **missiles and time:** `NotifyModUnitMissileNum`/`MaxNum`, `NotifySetHeadMissleState`/`List`,
  `NotifySetUnitTimeRate`.

The other ~600 receivers run the same code in both modes. A training run therefore *does* exercise
most kit receivers on the original client, including buffs, bullets, sfx, spell UI, health and
summons. It *does not* exercise the online branch of the displacement family, which is the family
most likely to show visible desync.

## 3. Shared versus mode-specific systems

| System | Shared between training and online? | Evidence |
|---|---|---|
| Spell lifecycle (`spell_system`, `spell_comp`, `entities/spell`, `spell_context`) | Shared source | CONFIRMED; same modules in both paths |
| Damage, cure, death (`damage_system`, `damage_action`, `unit_system.KillUnit`) | Shared source | CONFIRMED |
| Attributes (`mod_system`, `mod_data`, `mod_comp`, `events/attr_trigger`) | Shared source | CONFIRMED |
| Buffs (`buff_system`, `buff_comp`, `entities/buff`, `buff_cb_system`, `buff_codes/*`) | Shared source | CONFIRMED |
| Events/hooks (`event_system`, `event_comp`, `ECbEvent`, 360 `EEventType` names) | Shared source | CONFIRMED |
| Selection (`select_system` → `mapper.Aggregate*`) | Source shared; native environment differs | CONFIRMED |
| Bullets (`bullet_system`, `bullet_mapper_comp` → `mapper.AddBullet`/`GetAllBulletInfo`) | Source shared; native environment differs | CONFIRMED |
| Force move/knock (`move_system`, `entities/force_move`, `move_action`) | Source shared; native environment differs; receivers branch | CONFIRMED |
| Equipment (`equip_system`, `equip_comp`) | Shared source; receiver branches on `IS_SYNC` | CONFIRMED (prior research §3) |
| Notification routing and packing | **Different**: in-process objects versus serialized `PackParms` + opcode | CONFIRMED |
| Map, rule, AI grade | **Different**: `m1` versus `pvp_5v5_match_pre_com` | CONFIRMED |
| Talents | Shared code; input comes from `avatar_info['talents']` (hall) in both | CONFIRMED (§6) |

## 4. What is genuinely reusable

1. **Rule source for every kit (high value; already the project method).** Kits are mostly
   *data*: damage formulas, cooldowns, distances, shapes, missiles, force moves, knock-ups, buffs,
   shields and animation events all live in proto rows. Only the glue is code. Extraction is
   mechanical:
   - all 728 open-hero level lambdas share one shape;
   - all 91 hero models are in active `AnimSkDataProto`, 507 models with named animation events
     and socket offsets;
   - spell/buff/unit tables are horizontal merges of per-designer files
     (`both/data_consts.py HORIZONTAL_SPLIT_PROTO_LIST = ('UnitProto','SpellProto','BuffProto')`,
     `IGNORE_MERGE_LIST = []`), and no spell id is duplicated across tables.

   See [HERO_KITS_SOURCE_AUDIT.md](HERO_KITS_SOURCE_AUDIT.md).
2. **Notification schema (new finding; large saving).**
   - All 629 notification classes take their wire arguments from the `RunNotify` signature.
   - The base `Notify.PackParms` returns its arguments unchanged. `NewPackParams` trims trailing
     defaults, which is the rule behind the historical 255 trailing-default discussion.
   - Only **4** classes override `PackParms`/`UnpackParms`: `NotifyCreateActor`, `NotifyCreateUnit`,
     `NotifyUnitLevel` and `NotifyUIKillHeroEvent`. Earlier phases already hand-built all four.

   A source-derived packer table ([notify_schema.json](data/notify_schema.json)) can replace
   per-notification hand coding, given the project's existing value encoders (ExtType 43 unit
   references, float32 and so on). The encoders, not the schema, are where the 7I-1 462 defect
   occurred.
3. **Behavioural trace oracle (new tier, device).** See §5.
4. **Receiver smoke evidence.** Running a hero in training proves its visual receivers, effects,
   models and UI exist and run on the installed client without exceptions, except the 28 `IS_SYNC`
   branches above. That is useful pre-flight evidence before spending an online live proof.
5. **Numeric oracle** (from the prior research): gold, stats, damage numbers and buff durations.

## 5. Training as a behavioural trace oracle: method and limits

### 5.1 Method (INFERRED design; the hooks are CONFIRMED)

The accepted `dev-overrides/src/practice_observe.py` already wraps `NotifyManager.NotifyServer` and
logs JSON lines through a reversible overlay. A bounded extension would also wrap
`NotifyAll`/`NotifyOne`/`NotifyFaction` (the core → visual direction) and `eventPublish`. For each cast
it would record:

- the ordered notification names;
- the arguments, with units rendered as GUID and type;
- the core tick;
- selected state: HP, shield, buffs, cooldowns and position.

The result is a per-cast reference sequence produced by the original `gcore` for any of the 91
heroes. A server integration run of the same cast can then be compared at **sequence level**: which
notifications, in what order, with which non-geometric arguments (spell ids, buff ids, damage type,
amounts at a fixed level).

### 5.2 Limits (must label every comparison)

| Limit | Consequence | Label |
|---|---|---|
| Client mapper `RUN_ENV_NOT_SYN_CLIENT`, render-rate FPS, client obstacle table | Bullet arrival frames, crash and selection membership, and force-move endpoints are **not** server-environment evidence. Use the 7J-0-style `RUN_ENV_SERVER` probe for geometry | CONFIRMED |
| Map `m1`, not `pvp_5v5_match_pre_com` | Collision and terrain-dependent outcomes (dash stop, teleport snap, wall bounce) do not transfer | CONFIRMED |
| No serialization | Wire shapes, encoders and the 28 `IS_SYNC` receivers are not exercised | CONFIRMED |
| `random_system` (`random.Random()`, unseeded in source); 36 scripts and crit paths use it | Sequences with chance branches need seeding or tolerance. The observer must not seed the core without owner authorization | CONFIRMED source; policy |
| AI opponent runs full source AI | Targets move unpredictably. Many captures need a stationary or low-HP target. Staging state is beyond the read-only 6C observer contract and needs explicit authorization | INFERRED |
| Hero level and skill points start low; training has no GM level path in core notifies (only AI debug notifies 644/646/656/657 exist) | Max-level casts need natural levelling or an authorized fixture | CONFIRMED (no GM notify) / INFERRED |
| Same installed client, but a different process mode from the dedicated server | Never parity; evidence tier "original core, client-local" | Policy |

### 5.3 What the oracle is good for

- Detecting omissions in a port: missing buffs, wrong ordering, a forgotten `SwitchSpell`, an event
  hook not fired.
- Confirming data interpretation: the damage amount for a given level and attacker stats, buff
  duration, cooldown after cooldown reduction.
- Building per-hero regression fixtures that do not depend on geometry.

It is **not** good for movement and collision exactness, wire bytes or dedicated-server timing.

## 6. Talents, summoner spells and recall in training (scope notes)

- **Talents (CONFIRMED).** `unit_system` (blob `6832c884` ~1478) applies
  `modInitAttrFromTalents(select_page, talents)` and `unit.talent_spells = talents[page]['spells']`
  only when `actor.GetTalents()`, i.e. `avatar_info['talents']`, is non-empty. The talents are
  18 `TalentProto` options in 4 slots unlocking at levels 1/4/7/10, with 61 `tianfu_*` scripts
  (3,153 lines). The current project avatar supplies none, so a match without hall talent pages is
  authentic for a talent-less avatar. Talent pages are hall inventory (Phase 8). Their in-match
  execution is ordinary passive spells on the kit engine.
- **Summoner (battle) spells (CONFIRMED).** The committed gateway already advertises `[10009, 10005]`
  (Heal and Flash) in `NotifyCreateUnit` for its heroes (`startup_data.json`). The client therefore
  shows the buttons, but the server ignores their 489 input. There are nine selectable summoner
  spells, about 620 script lines in total; Flash is 28 lines and Heal is 29.
- **Recall (CONFIRMED).** Map `common_spells (10000, 10013, 10018, 10039)`:
  - recall `common_town_portal` (171 lines) plus `return_end` (138) uses `Action_CreateSummon`;
  - level-up regeneration `common_lv_up`;
  - well speed refresh `home_speed_refresh`;
  - jump pad `monster_jump`.

  These are kit-engine content that every hero shares.

## 7. Conclusions

1. Training adds **no shortcut to execution**. It confirms that **one engine, fully readable,
   governs all 91 kits and all equipment**. That makes a single shared spell runtime plus data
   extraction the correct architecture, not per-hero engines.
2. Training is worth a **bounded trace-oracle pilot** (two heroes) in the first kit milestone's
   device work. If it is cheap and stable, it becomes the per-hero reference tier. Without it, every
   hero's behaviour rests on source reading alone until an online live proof.
3. Geometry (bullets, shapes, force moves) must come from a **`RUN_ENV_SERVER` native contract**,
   as 7J-0 did for movement, never from training observations.
4. The 28 `IS_SYNC` receivers, especially force move and knock, need **original-client online**
   proof once each. The other receivers can rely on the training smoke tier plus the online
   receiver ledger proposed in the roadmap.

Follow-up that needs the live client after Sol finishes (not done here): the trace-oracle pilot and
the native kit-primitive probe ([roadmap §7](PHASE7K_EQ2_PROPOSED_ROADMAP.md#7-follow-up-investigations-needing-the-device-after-7j-2)).
