# Phase 7 master scope: remaining gameplay and match-completion roadmap

2026-10-17. Planning only. Baseline HEAD `9ee3b3430dca3b349f6b2b2e48a699117e3c89b4`
(7F-2, equal to `origin/main`). No production code was changed, no milestone was
started, and nothing was committed or pushed.

Evidence labels: **CONFIRMED** means read directly in recovered client Python/data or
in accepted project evidence. It does not mean original dedicated-server parity.
**INFERRED** is a reasoned conclusion. **UNKNOWN** is unresolved. Recovered Python was
read as text only; nothing recovered was imported or executed. No Ghidra or native work
was started. Cited sources are hash-pinned in `source_hashes.json`.

---

## 1. Executive recommendation

1. **Define Phase 7 completion as one complete match loop on the current map**, then
   fill in the content between its start and end. The loop runs hall, combat, an
   authoritative game over by surrender and by base kill, results, return to the hall,
   and re-queue, all without a gateway restart. The content is towers, waves, hero
   death/respawn, the economy, one complete human hero kit and computer heroes. §3 has
   the exact gate.
2. **NEXT/LOCKED: 7G-1, the match-end skeleton.** An authentic original-client
   surrender (`NotifySuggestSurrender`) drives the source surrender vote, then
   `NotifyTeamSurrender`, `NotifyGameOver` and `ServerGameOver`. A 3 s shutdown follows,
   then the reconstructed hall game-over and results handshake, return to the hall and
   one clean re-queue. It depends on **no further combat work**, and it retires the
   carried SendGameLoaded/results/hall-return gate. It also fixes, now, the teardown
   contract every later system must honour. §21.
3. **Following LIKELY: 7G-2, the match runtime foundation and in-match economy.** It
   adds a match-owned scheduler in source frame-phase order (replacing session-driven
   advancement), timers, a small typed event-hook registry, passive salary, regen,
   hero EXP/level-up and the unit-level timer. §22.
4. **Then:** hero death/respawn, then a shared attack core with tower combat, then
   the structure chain and base-kill victory. The first base-kill victory comes
   **before** lane waves. Waves follow, gated by one bounded native spike on AI
   movement. The human hero kit, jungle, computer-hero behaviour and integration
   hardening come last (§20).
5. **Biggest choke point:** simulation is advanced per session inside
   `GameplayStart.update` (`server/combat_gateway/gameplay_start.py`), with
   idempotent shared advancement for the paired match. Waves, towers, AI, reborn
   timers and shutdown all need one authoritative, source-ordered **match** tick
   (`CoreGameUpdateFrame`, CONFIRMED order in `gcore/combat_update.py`).
6. **Combat generalization:** Strategy 2. Build a small caster-agnostic cast/damage/
   bullet core plus a primitive library, with per-skill and per-AI-tree ports on top.
   Reject a generic interpreter (§7).
7. **Native:** one known bounded blocker, for lane waves only. It is the
   AI-movement contract: server `mapper.MovePathPoints`/`GetAllMovementInfo` WALK
   segments, consumed by the client's native `clogic.handle_movement_info`. Several
   other native questions are "possibly needed later". The NEXT milestone needs none.
8. **Carried gates:** none must move before 7G-1. F2 send isolation should be designed
   into 7G-2's scheduler, because that is where per-tick fan-out begins to grow.
9. **De-risking finding:** the current map `pvp_5v5_match_pre_com` is labelled "5v5
   match, no fog, computers". Its rule chain resolves to `is_show_fog False` and
   `is_grass_block_sight_on False` (INFERRED by manual inheritance resolution). Full
   fog/AOI display parity is therefore **not** needed for Phase 7. A bounded
   server-side sight query is still needed, because towers and soldiers call
   `mapper.IsInSightOfByFaction`.
10. **Scope finding needing an owner decision (D-1):** the vs-computer match has
    **nine computer heroes** that exist but are idle today. Source drives them with
    roughly 76k lines of goal/utility/behaviour AI. Phase 7 should not reproduce that.
    §3 and §23 propose a bounded behaviour subset.

---

## 2. Current accepted Phase 7 state

CONFIRMED (HANDOFF, 7F-2 REPORT and FINAL_REVIEW, git):

- 7F-2 is committed and pushed at `9ee3b34`. Its closure files (REPORT,
  REVIEW_PACKAGE, FINAL_REVIEW SOUND WITH REQUIRED FIXES, all doc-only and applied,
  unresolved.md) are present. The tracked tree is clean; only ignored private/local
  material exists.
- Working end to end: login, hall, persistence, match-6 allocation, combat login,
  selection, loading, map startup, 15 Hz clock/sync, and TCP movement with native-exact
  static collision.
- Also working: two allied humans in one bounded match; 36 delay-show placements, six
  cures and sight-only release; one shared GUID allocator; and match-owned
  `CombatDamage` with HP, death drain and once-only rewards.
- Organic 489 melee works for 1001/100101 against one stationary 4039. This includes
  source animation timing, physical type 1, DirectKill (cutoff 0, no waves) and NB-1
  retained death candidates.
- The server knows ten heroes (11–20). One or two are human; the rest are
  `is_computer=True` and idle (7C-6). Both humans in the paired path are faction 1
  (7C-9).
- **Not implemented:** game over, results, hall return, surrender, salary/regen/
  level-up (level transition raises `UnsupportedCombat`), hero death/respawn, towers
  attacking, bullets, buffs, triggers, sight queries, waves, AI, jungle, skills,
  chase, reconnect, UDP/KCP and concurrent production matches.
- **SendGameLoaded** is bookkeeping only (`gameplay_start.py`,
  `external_callback_implemented=False`).

Retained cautions (unchanged): 297-alone and pending-hit survival are source/test
only; repeat cadence depends on UNKNOWN external update order; secondary-swing
containment is INFERRED; disconnect DEATH 4 is development policy; the no-wave
`direct_kill_damage=0` must be replaced by waves; native radius 3 versus observed 4 is
UNKNOWN; and external scheduler frequency/ties are UNKNOWN.

**Documentation staleness found:** HANDOFF still said 7F-2 was uncommitted. That
factual line is corrected in this pass. README.md "Current Status" still says "There
is still no damage". That is proposed for correction in §28, not applied.

---

## 3. Definition of Phase 7 completion

Phase 7 is "the match runtime is functionally complete for one map and mode". The map
is `pvp_5v5_match_pre_com`, match id 6, vs computer, with one or two allied humans.

### Must-have (gate **P7-COMPLETE**)

| # | Requirement | Why it is required |
|---|---|---|
| M1 | Hall → combat → **game over** → results → hall → **re-queue**, with no gateway restart, for end reasons **SURRENDER** and **KILL_BASE** | Defines "a match"; proves teardown |
| M2 | A match-owned scheduler in source frame-phase order that stops at game over and shuts down after 3000 ms; all match-owned state is released | Every timed system depends on it |
| M3 | In-match economy: salary gold/EXP, health/resource regen, hero EXP/level-up and the unit-level timer (soldiers/towers/monsters) | Any multi-minute match crosses level thresholds |
| M4 | Human basic attack against every supported unit class (soldier, monster, hero, tower, base), chase-to-range, plus one complete hero kit (1001: three skills plus passive) and recall | "Real player combat interactions" |
| M5 | Hero damage, death, kill/assist rewards and respawn at the well, for human and computer heroes | Towers/waves kill heroes |
| M6 | Towers and the well attack, using source target selection and protection order. The structure chain is destructible, and the base kill ends the match | Victory condition |
| M7 | Three-lane repeating waves with soldier AI, soldier combat, rewards, scaling and the DirectKill cutoff | Core MOBA loop and tower pressure |
| M8 | Computer heroes present, killable and respawning, with a bounded behaviour subset per owner decision **D-1** | Nine of ten heroes in this mode |
| M9 | One two-client allied live run through a full match end: both clients see results and return | Two-client correctness is not inferred from one client |

### Completeness/hardening that may still belong in Phase 7 (not gating P7-COMPLETE)

- Jungle/neutral camps (recommended inside Phase 7, after waves).
- In-match equipment shop. It changes stats, but the loop works without it.
- More hero kits beyond 1001.
- ALL_FLEE/disconnect game over, which replaces DEATH-4 development policy.
- F2 send isolation and backpressure, N1, F4.
- Concurrent-match isolation.
- Reconnect/state rebuild.
- UDP/KCP.
- Fuller computer-hero AI.

### Phase 8+ (must not block Phase 7)

- Hall settlement/progression persistence: account EXP/gold, hero proficiency,
  rewards, match history.
- Ranked/MMR, unlocks/skins, loadouts and talent pages.
- Social, events, account binding, production scaling/admin and monetization.

Phase 7 game over sends a source-shaped results payload with match-local values. It
does not persist rewards (§24).

**Explicitly not required for P7-COMPLETE:** UDP/KCP parity, WAN safety, full
fog/AOI display parity (the map is no-fog; §16), reconnect, concurrent production
matches and dedicated-server parity.

---

## 4. Remaining-system inventory

Native column: **N** not currently needed, **P** possibly needed later, **B** known
blocker requiring bounded native work.

| Domain | Maturity | Source evidence (recovered) | Main dependencies | Main UNKNOWNs | Native | Blocks complete match |
|---|---|---|---|---|---|---|
| A Combat expansion | One melee physical path | `damage_system`, `damage_action` `Action_DealDamage`, damage protos (types/self_bonus/soldier ratio indices) | Generic cast core, unit registry, event hooks, buffs | Crit/penetration branches (dormant for selected kits), interceptor ordering | N | Yes: towers/soldiers/heroes all deal damage |
| B Skills/spells | None | ~1228 `gcore/spells` scripts, per-hero ~6–11 small scripts on the shared `action_env` library | Cast core, bullets, Aggregate select, force move, buffs | Native `mapper.Aggregate` shapes, force-move/crash physics | P | Only one kit (M4) |
| C Hero lifecycle | None | `unit_system.KillUnit` hero branch, `_DeathRegisterReborn`, `CalcUnitRebornTime`, `RebornUnit` (well position), `statistic_system.ExtractAssistsInfo`, `_CalcGoldAndExp_Hero` | Economy/level-up, scheduler 500 ms phase, sight for `visible_dict` | Assist window details, shutdown/streak gold | N | Yes |
| D Lane/minions | None | `map_spawn_component`, `MapEventProto_sub_5v5`, `unit_system` spawn queue, `soldier_ai` BT (~300 lines) and nodes, `soldier_atk`, `soldier_enhance` | Scheduler, attack core, bullets, triggers, sight, **AI movement** | Movement-info semantics, trigger thresholds, crowding, radius 3 vs 4 | **B** | Yes |
| E Jungle/neutral | None | `map_monster_component` (591), `monster_ai`/`monster_fight`/`monster_back` | Same as D plus leash | Camp reset/leash constants | P | No (completeness) |
| F Tower/building combat | Lifecycle only (7E-1), `kill_tower` hook | `building_system` (attack order, triggers, `FindAttackTargetInEnemySet`, `StartFire`, `MissileHitCallback`, protection), `tower_atk`, `well_atk` | Attack core, guided bullet, buffs, triggers, sight, hero death | Trigger edge semantics, bullet arrival timing | P | Yes |
| G Objectives | Static base exists | `combat_system.OnKillUnit` (BUILDING_BASE→KILL_BASE), `pre_die_list` + `NO_SELECT_INVINCIBLE` buff | F | Map spell 10016 (computer base) effect | N | Yes |
| H Match ending | None | `surrender_system`, `combat_system.ServerGameOver`, `map_system._BuildGameOverInfo`, `game_over_info.py`, `game_notify.NotifyGameOver`, hall `player_combat_logic` | Statistics (zeros acceptable when no events) | Hall-side original result/billing service (unrecovered) | N | Defines the end |
| I Multiplayer/network | Two allied clients, TCP | `combat_update` movement path, rebuild packers | Scheduler | Loss/reorder behaviour, KCP | P (KCP) | No (M9 only) |
| J Server architecture | Per-session loop; process-scoped dev dynamic registry | `CoreGameUpdate`/`CoreGameUpdateFrame` order | — | External scheduler frequency/ties | N | Yes (M2) |
| K Fog/AOI | Sight-only release, faction cursors | `combat_env` mapper config (`EnableSightMap`, height threshold 12, grass blocker from rule) | Sight query service | Native sight map algorithm | P | No for display; a bounded sight query is needed by F/D |
| L Computer heroes | Ten units, idle | `ai_system._UpdateHeroAI`, ~76k lines behaviour/goal/utility | Attack core, AI movement, kits for bots | All of it | P | Per D-1 |

---

## 5. Dependency graph

Derived from the CONFIRMED source frame order and call paths cited above.

```text
F0  Match runtime scheduler (source phase order, match-owned)   [7G-2]
 │    timers · event hooks · statistics accumulation · teardown
 ├─> ME  Match-end pipeline (game over → shutdown → hall results/return)  [7G-1 first, minimal]
 │        ▲ end triggers: SURRENDER (7G-1) · KILL_BASE (7I-2) · ALL_FLEE (hardening)
 ├─> EC  Economy: salary, regen, EXP/level-up, unit-level timer          [7G-2]
 │        └─> HL  Hero damage/death/assist/reborn at well                 [7H-1]
 ├─> UR  Unit registry generalization (many victims/attackers/types)     [7H-1 → 7I-1]
 │
 ├─> AC  Shared attack core: caster-agnostic cast + anim events +
 │        Action_DealDamage(proto entry) + chase-to-range                 [7I-1]
 │        ├─> GB  Guided (tracking) bullet                                [7I-1]
 │        ├─> BF  Minimal buff service (NO_SELECT_INVINCIBLE, tower stack) [7I-1]
 │        └─> TS  Trigger-unit radius + faction sight query               [7I-1]
 │
 ├─> TW  Tower/well combat (startup, targeting, protection)  needs AC,GB,BF,TS,HL
 │        └─> OB  Structure chain + base kill → KILL_BASE → ME            [7I-2]
 │
 ├─> AM  AI movement (path follow + per-faction NotifyAIMovement)  ◄ native spike [7J-0]
 │        └─> WV  Lane waves: spawn, soldier BT, soldier attacks,
 │                rewards/shared EXP, DirectKill cutoff, scaling           [7J-1/7J-2]
 │                 ├─> JG  Jungle camps + monster BT + leash               [7L]
 │                 └─> BOT Computer-hero bounded behaviour (lane/attack/retreat) [7M]
 │
 ├─> SK  Human kit: primitives (Aggregate select, straight/crash bullets,
 │        force move, shield/CC buffs, cure) + 1001 skills, recall        [7K] needs AC,GB,BF,TS
 │
 └─> HD  Hardening: two-client end-to-end, F2, N1, flee, concurrency,
          (reconnect, UDP/KCP optional)                                    [7N]
```

**High-leverage shared foundations** (each blocks three or more later systems):
F0 scheduler; the AC cast/damage core; GB guided bullet; TS trigger and sight query;
UR unit registry; BF minimal buffs; ME teardown contract; EC level-up. The machine
version is `dependency_map.json`.

Cross-cutting placement:

- Scheduler/timing: F0.
- Target selection: TS plus per-attacker priority tables (tower, soldier, monster).
- Generic spell execution: AC (attacks), then SK.
- Entity lifecycle: UR, plus 7E-1 lifecycle and creation through ordinary 245.
- Shared damage and rewards: AC, plus the existing `CombatDamage` death drain,
  generalized.
- Reconnect: HD, after state systems settle.
- Fog/AOI: TS only.
- Results/hall return: ME.

---

## 6. Architectural choke points and shared foundations

| Choke point | Rework risk if skipped | Foundation first | Avoid |
|---|---|---|---|
| **Per-session advancement** (`GameplayStart.update` drives `combat.advance`; paired match relies on idempotent per-tick advance) | Waves/towers/AI/reborn would tick only when a client's loop runs; shutdown, disconnect and concurrency semantics would be retrofitted per feature | F0: one match-owned tick in source phase order. Sessions only drain journals | A general ECS rewrite; keep `CombatDamage`/lifecycle as phase handlers |
| **Single-fixture combat** (`CombatDamage` accepts one registered 4039, hero 1001 L1, fixed faction guards) | Every victim class would fork damage/death code | UR plus AC: registry keyed by GUID/type; one `deal_damage(proto_entry, caster, spell, targets)` with explicit unsupported-branch guards | Implementing crit/penetration/shield before a caller needs them |
| **Cast state tied to 1001/100101** | Soldier, tower and monster attacks re-implement animation timing | AC: per-caster cast instance fed by spell proto plus model animation rows (the 7F-2 crossing rule is already generic) | Re-deriving 7F-2 timing |
| **Guided bullets** (towers, ranged soldiers, ranged heroes, skills all call `Action_CreateSmartGuidedBullet`; flight is native `mapper.AddBullet`/`GetAllBulletInfo`) | Separate hit timers per feature | GB once in 7I-1, reused by 7J/7K | Straight/crash bullets until a skill needs them |
| **Triggers/sight** (`trigger_system.AddTriggerUnit` → native gadgets; `IsInSightOfByFaction` in tower and soldier target validity) | Ad hoc range checks with inconsistent edges | TS: one radius-trigger service plus one faction sight query, with an explicit INFERRED model, possibly native-checked | Full fog/LOS parity (no-fog map) |
| **Callbacks/interceptors** (tower no-soldier reduction `ON_ALL_DAMAGE_CALC_OVER`, `soldier_enhance`, tower stacking, passives; today any active callback fails closed) | A Python-style event system grows by accident | A typed hook registry with only named source hooks, each added by the milestone that needs it | A generic `eventSubscribe` emulator |
| **Hero death before reborn/level-up** | Hero-kill EXP and salary hit `UnsupportedCombat('hero level transition')` | EC before HL | — |
| **Match end before objectives** | — | ME pipeline first via surrender (independent of objectives); KILL_BASE only adds a trigger | Waiting for base kill to build ME |
| **Reconnect before state settles** | Every system's `PackRebuildData` would churn | Defer to HD; give every new system a snapshot/teardown method now | Implementing rebuild packers early |
| **UDP/KCP before send ownership** | KCP would inherit F2 locking problems | F2 send isolation in F0; KCP last | — |
| **Statistics for results** (`GameOverInfo.Create` reads `statistic_system`) | Results payload rebuilt per milestone | ME defines the payload schema in 7G-1. Each later milestone fills its counters (kills, damage, gold) | Fabricating non-zero stats |

---

## 7. Combat generalization strategy

| Area | Strategy | Rationale (evidence) |
|---|---|---|
| Spell/cast handling | **2: compact core now**, then 1 for content | `soldier_atk`, `common_ranged_atk`, `tower_atk`/`StartFire` and `common_close_atk` all reduce to: play main animation, then anim event (`SpellHit` / `SpellLaunchMissile`), then guided bullet or direct hit, then `Action_DealDamage` (CONFIRMED). Four or more attacker classes share it |
| Damage formulas | **2** | One `Action_DealDamage(proto_entry, …)` path with damage type 1/2/3, `self_bonus`, per-target-class proto index (`DAMAGE_PROTO_INDEX`, soldier index 0/1/2), resistance coefficient and DirectKill. Unused branches (crit, penetration, vamp, shield) stay guarded |
| Unit AI | **1: bounded per-tree ports** | The soldier BT is ~300 compiled lines over ~25 nodes; monster trees are ~500. Port node by node. No BT interpreter: trees are Python functions, not data. Hero AI (~76k lines) is out of scope beyond the D-1 subset |
| Objective scripting | **1** | Game-over triggers are five source branches (KILL_BASE, SURRENDER, ALL_FLEE, kill counts, GM). This map uses no kill counts (INFERRED from the rule chain) |
| Skills | **1 on top of the 2 core** | Each skill is a unique small script on `action_env` (e.g. `meiguoduizhang_spl2`: Action_PlayMainAnimation, RegisterAnimEvent, ForceMove, DealDamage, DealCure, Teleport, SwitchSpell). Port scripts against a growing primitive library |

Strategy 3 (an interpreter or framework) is rejected. Recovered Python must not be
executed as host code, so any "interpreter" would be a re-implementation of
`action_env` anyway. That primitive library is exactly Strategy 2.

---

## 8. Skills/spells architecture survey

Representative sample: Captain America (`meiguoduizhang_*`: atk2, passive,
shield_util, spl1 238 lines, spl2 79, spl3 245), Iron Man (`gangtiexia_*`), Black Widow
(`heiguafu_*`) and Thor (`leishen_*`, including `_defend` variants). Families observed
(CONFIRMED by primitive usage):

| Family | Primitives | Example |
|---|---|---|
| Melee direct hit | PlayMainAnimation, anim event, DealDamage | 100101 (done) |
| Ranged guided projectile | CreateSmartGuidedBullet, arrive callback | `common_ranged_atk`, tower, soldier |
| Skillshot/track bullets | CreateTrackBullet, BatchCreateBullets, crash callbacks | `gangtiexia_spl1` |
| Bounce/return projectile | CreateCrashUnitBullet, back bullet, DestroyBullet, distance checks | `meiguoduizhang_spl1` |
| Dash/force move | ForceMove, StopForceMove, crash callback, Teleport | `meiguoduizhang_spl2`, `heiguafu_spl1` |
| Shield/heal | DealCure, shield buff util | `meiguoduizhang_shield_util`, spl2 |
| Crowd control | AddBuffByIndex (stun/slow) | `meiguoduizhang_spl1` |
| Spell switching | SwitchSpell (atk1 swap on shield events) | 1001 passive |
| Talents/equipment | `tianfu_*` (61), `eqp_*` (139) | Deferred |

**Conclusions:**

- **INFERRED:** about eight primitive families cover the sampled kits.
- **CONFIRMED:** every skill also has unique glue.
- **INFERRED:** a generic runtime is realistic only as the primitive library plus
  spell lifecycle (start, anim events, cooldown, resource, break). Content is ported
  per skill.

Recommendation: deliver 1001's three skills, passive and recall in 7K, as the
representative kit. It exercises bounce bullets, dash/force move, shield, CC and
switch. Do not generalize to more heroes until that kit is live-proven. Skills are
**not** on the critical path to a complete match, so they follow towers and waves,
whose bullets/buffs/triggers they reuse.

---

## 9. Hero death/respawn

How hero death differs from soldier death (CONFIRMED in `unit_system.KillUnit`):

- Assist extraction (`ExtractAssistsInfo`).
- Hero gold/EXP branch with level-difference ratio and shutdown (`last_kill_count >= 3`).
- `statistic_system.KillHero`.
- `NotifyUnitDie(..., is_shutdown)`.
- `combat_system.OnKillUnit`: a hero kill checks kill-count game over; none applies on
  this map (INFERRED).
- In `finally`: `_DeathRegisterReborn`. Timer = `GetRebornTime(lv)` × time ratio
  (0 before 300 s), capped at 70000 ms; then `NotifyRegisterUnitReborn`.
- `UpdateFrame_UnitReborn` runs in the 500 ms phase.
- `RebornUnit`: `unitInitForBorn`, position = faction well (fallback born position),
  mapper re-add, then `NotifyUnitReborn(unit, x, z, born_sfx, visible_dict,
  dead_data, health)`.
- Death also breaks current/parallel spells, clears commands, stops movement and clears
  buffs/passives.

**Placement: after 7G-2, before towers.** Towers and waves kill heroes, so their
proofs need respawn. Hero kills also grant EXP, which leads toward level-up (EC).

The **bounded proof needs no new attacker**. The human uses the existing organic
attack against an idle enemy computer hero. That is authentic input against a real
source hero victim, so DirectKill does not apply. Human death is proven in 7I-1, by a
tower.

---

## 10. Minion waves / AI

Minimum runtime for one real wave (CONFIRMED paths):

- Spawn: `map_spawn_component._UpdateMapSpawnSoldierEvent` (event `5v5_marvel`, ~30 s
  cadence monitored), then `PushPvpSoldierEvent` (per-lane queues), then
  `UpdateFrame_EventSpawnQueue`, which creates up to two soldiers per frame through
  `CreateServerUnit`.
- On creation: `InitCreatureImpl` (waypoints plus AI); speed scaling above
  `soldier_speed_min_level`; and `direct_kill_damage = soldier.atk_damage` for
  SOLDIER_CLOSE.
- AI: the `soldier_ai` BT. It validates the target (alive, sight, selectable, same
  space), keeps attack/sight enemy sets fed by native radius triggers
  (`AddTriggerUnit`), uses priority/nearest selection, `MoveTarget` when out of range,
  `CastSpell(atk_spell)`, and `MoveWayPoints`/sleep.
- Idle soldiers walk via native `mapper.MovePathPoints`. The server's
  `move_system.UpdateAIMovement4Server` calls `mapper.Update`, syncs positions, then
  sends per-faction `NotifyAIMovement` from native `GetAllMovementInfo`. The client
  hands WALK tuples `(guid, type, x1,z1,x2,z2,x3,z3, speed)` to native
  `clogic.handle_movement_info`.

Answers:

- **Can lane routing reuse current movement?** Only partly. Hero movement is
  rocker/`MoveOneStep`. AI path-follow is a different native mode. The ported A*
  from 7C-9 may help chase but not segment semantics. **INFERRED.**
- **Does native pathing block progress?** Yes, for waves. Segment semantics and
  path-following/crowding cannot be resolved from Python. This is **B**: bounded spike
  7J-0.
- **Do soldier passives matter?** `soldier_enhance` changes damage by building/level
  difference (CONFIRMED). It matters once lanes are uneven. Include it in 7J-2.
- **Does wave spawn change DirectKill/reward assumptions?** Yes (7F-2 NB-e).
  Soldier rewards also share EXP among nearby heroes (`SelectAroundHero`, dist 103).
- **Can AI be bounded?** Yes. One wave per lane, one soldier BT, melee plus ranged,
  then repeats. Super minions and special soldiers come later.

---

## 11. Jungle / neutral AI

`map_monster_component` (591 lines) owns camp spawn and respawn. Monster trees
(`monster_ai`, `monster_fight`, `monster_back`) handle aggro and leash/return.
Rewards go through `_CalcGoldAndExp_Monster`. Buff monsters need the buff service.

Jungle depends on AM, AC and TS from waves, so it follows 7J. It does **not** block
a complete match. Bot behaviour (D-1) may want jungle only if bots farm, which the
recommended subset excludes. PROVISIONAL.

---

## 12. Tower/building combat

What already exists (7D-2/7E-1): static towers/base/well, delay-show, six cures,
the conditional cure clear needing a tower-spell entry, and `kill_tower`.

Missing (CONFIRMED source):

- **Startup:** `tower_atk.SpellStart` → `spellInitTargetTypeTarget` →
  `building_system.AddSpellForBuilding`. Its triggers are a warn radius and an attack
  radius from `shape[0/1]`. A stacking buff is added; die/take-damage hooks are
  subscribed. Startup through `CastPassiveSpellInborn` at creation is INFERRED. This
  populates the 7E-1 tower-spell hook.
- **Targeting:** `UpdateFrame_Buildings` → `FindAttackTargetInEnemySet`. It keeps the
  current hero target, then hate heroes (hero damaging an allied hero in range), then
  the nearest hero only when no soldiers are present, then soldier priority.
  Selectability requires sight. Activation delay (`ACTIVATE_NEED_TIME`); cooldown
  `1000/min(atk_speed, MAX)`.
- **Fire:** guided bullet → `MissileHitCallback`. The damage proto index depends on the
  target type. Against heroes, the stacking buff ratio applies.
- **Protection:** `InitTowersAttackOrder` adds `NO_SELECT_INVINCIBLE` to towers with
  `pre_die_list`, removed by `OnBuildingDie`. A hero attacking with no soldiers in the
  tower and outside the enemy's tower area takes reduced damage through
  `_OnTownBeforeTakeDamage` (`user_defined[1]`).
- **Death and objective:** `OnBuildingDie` handles spell/trigger clean-up, tier-1 cure
  clear, tower-3 counters and post-tower unlock. Rewards go through
  `_CalcGoldAndExp_Building`. The base kill triggers KILL_BASE game over.

**Order: towers before waves**, in two bounded milestones.

- **7I-1 (attack core plus towers):** towers attack the human, using hero targeting
  only. Soldier sets are empty but the code path is source-complete. The human can
  die and respawn (7H). The tower takes no-soldier-reduced damage and can be destroyed.
- **7I-2:** the protection chain across lanes, plus base kill → KILL_BASE → 7G-1
  pipeline.

That reaches authentic victory before the native-heavy wave work. Waves later only
populate the soldier enemy sets, with little rework (INFERRED).

---

## 13. Objectives / victory conditions

Source triggers (CONFIRMED, `combat_system`):

- `OnKillUnit`: BUILDING_BASE gives KILL_BASE. A hero kill can give WIN_KILLS,
  LOSE_DEATH or LEAD_KILLS if the `over_*` counts are greater than 0.
- `surrender_system._CheckSurrender` gives SURRENDER.
- `OnPlayerLogout` gives ALL_FLEE.
- `OnGmForceGameOver` and `OnCombatCancelGameOver` cover GM and cancel.

The `sync_5v5_basic_com` → `sync_1v1` → `editor` chain carries no `over_*` counts
(INFERRED), so on this map **base kill and surrender are the authentic player-driven
ends**. Map spell 10016 (`map_spell_f1`, faction-1 base passive) is likely the
vs-computer handicap. Its effect is UNKNOWN; investigate it in 7I-2. Other map
components (RES_OCCUPY, RIVER, RES_BUFFER, possibly BOOM) are map buffs/objectives.
They are not victory conditions, so they are completeness work. PROVISIONAL.

---

## 14. Match ending / results / hall return

CONFIRMED chain:

1. A trigger fires.
2. `_BuildGameOverInfo(failed_factions, reason)`: `GameOverInfo.Create` reads
   statistics, hero data, bans and match fields, then `PackData`.
3. `NotifyAll('NotifyGameOver', reason, event, base_unit, failed_faction, info)`.
4. `ServerGameOver`:
   - `is_gameover`;
   - status OVER;
   - `shutdown_battle_tick = cur + 3000`;
   - external `CombatGameOver(guid, map_name, info)`;
   - global ON_GAMEOVER.
5. `CoreGameUpdateFrame` returns immediately once game over is set.
6. `CoreGameUpdate` in OVER calls external `CombatGameShutdown()` after 3000 ms.

Client side:

- `NotifyGameOver` sets status IN_BILLING and stores `game_over_args`, then runs
  `ProcessGameOver`.
- The hall sends `CombatServiceCombatGameOver(map_guid)`. The client sends
  `GetCombatGameOverInfo` and expects `GetCombatInfoResult(combat_info, cb_id)` for
  the results UI.
- `BackToHall` leads to `visual_main.CombatGameOver`, then release and
  `LeaveGameOverUI`.

| Aspect | One client | Two clients | Depends on objectives | Phase 8 |
|---|---|---|---|---|
| Surrender vote (1 voter → success needs 1) | Yes | 2 voters → needs 2 (`SURRENDER_SUC_NUMS`) | No | — |
| NotifyGameOver, shutdown, connection close | Yes | Fan-out to both | No | — |
| Results UI payload | Yes | Per-player views | Stats only | Reward persistence |
| Hall return and re-queue | Yes | Both | No | Settlement/rank/rewards |
| KILL_BASE | Yes | — | Yes (7I-2) | — |
| ALL_FLEE | Yes (only human leaves) | Survivor semantics | No | — |

The persistent/transient boundary in Phase 7: match state stays transient. The
retained account/player rows are unchanged. No match-history SQL is written. The
original hall result service is not recovered, so that side is labelled
reconstruction. SendGameLoaded's hall-side meaning (marking the map started) must be
reconstructed in 7G-1, as a project hall state transition labelled INFERRED.

---

## 15. Multiplayer / reconnect / network hardening

| Gate | What it actually blocks | Before first complete match? | Unsafe if it stays open |
|---|---|---|---|
| N1 (peer leaves before 1 s/7 s intro) | Early-leave robustness only | No | None of 7G–7M; fix in 7N |
| F2 (socket-send locking, WAN backpressure) | A slow socket stalling the loop; more than 2 peers/WAN | Send isolation **yes in 7G-2**; WAN backpressure no | 7J (wave traffic: per-tick `NotifyAIMovement` for tens of units) if the scheduler sends inline |
| F4 (duplicate simultaneous hero selection) | Arbitrary selection | No | None (selection is fixed) |
| UDP/KCP | Loss/reorder/redundancy parity; client `use_kcp` env | No | None locally |
| Reconnect/state rebuild | Mid-match rejoin; every system's `PackRebuildData` | No | None if ALL_FLEE/disconnect end exists; until then DEATH-4 policy stays labelled |
| Backpressure, loss/reorder, late cursors | WAN quality | No | Monitor queue growth in 7J |
| SendGameLoaded | Results/game-over/hall-return lifecycle | **Resolved in 7G-1** | — |
| Concurrent production matches | Public hosting | No (7N isolation test) | Process-scoped dev dynamic registry must never be used by authentic objects (D1–D3 gate unchanged) |
| D1/D2/D3, door 68 OBB, fresh registry | Authentic collision-changing objects (summon door 68) | No (no such object planned before 7K; 1001 kit has none, INFERRED) | Any kit with a collision-changing summon |

---

## 16. Fog/AOI and visibility

The server mapper enables a sight map in `RUN_ENV_SERVER` (`EnableSightMap(True,
True)`, height threshold 12 off `5v5_yys`), with grass as a sight blocker taken from
the rule. That is False here (INFERRED). `is_show_fog` is never read by recovered
Python, so it is presumably a client/native display flag (INFERRED).

Consequences:

- No fog display or AOI recipient parity is needed for Phase 7. Current
  `NotifyAll`-style fan-out matches source (`NotifyAll` for unit/damage events).
- Target validity still calls `IsInSightOfByFaction` (towers, soldiers). The reborn
  `visible_dict`, 245 visibility and 238 also use sight. 7I-1 needs a bounded
  **faction sight query**: unit sight radius, no grass blocking, height-threshold
  handling INFERRED or native-checked.
- `NotifyAIMovement` is per faction, and native output includes a MOVEMENT_AOI type.
  Whether AOI entries occur on a no-fog map is UNKNOWN (7J-0).

---

## 17. Concurrent-match architecture

Today:

- One allocation generation is in the hall.
- The match's `CombatDamage`/lifecycle/GUIDs are match-owned. The bounded paired match
  shares one instance.
- The development dynamic-obstacle registry is process-scoped.

For Phase 7:

- 7G-1 must make **teardown** total, so a second match after re-queue starts clean.
  That is the first concurrency-adjacent proof.
- 7G-2's scheduler is per match by construction.
- 7N adds a two-matches-in-one-process isolation test (server-level), not public
  scaling.
- Production scaling, admin and monitoring are Phase 8.

UNKNOWN: original process model. Not needed.

---

## 18. Native-analysis needs

| Domain | Classification | Question |
|---|---|---|
| Match end, surrender, results, hall return | Not needed | — |
| Economy, level-up, regen, reborn | Not needed | — |
| Tower targeting/protection logic | Not needed | Python is complete |
| Trigger-unit radius edges (`GADGET_TRIGGER_UNIT`, tick interval) | Possibly needed (7I-1) | Center distance versus radius sum; enter/leave timing. 7C-9 already approximates fountain trigger edges |
| Guided bullet arrival (`mapper.AddBullet` track type) | Possibly needed (7I-1) | Speed/arrival frame and hit radius |
| Faction sight (`IsInSightOfByFaction`) | Possibly needed (7I-1/7J) | Height-threshold occlusion |
| **AI movement contract** (`MovePathPoints`, `MoveToPos/Unit`, `GetAllMovementInfo`, client `clogic.handle_movement_info`) | **Known blocker** (7J) | WALK segment semantics (x1..x3, speed), path following, stop/AOI emission, crowding. Python cannot resolve these |
| Radius 3 versus 4, crowding/push-out | Possibly needed (7J) | Soldier spacing; must not block 7G–7I |
| `mapper.Aggregate` shapes | Possibly needed (7K) | Fan/rect/circle membership |
| Force move/crash | Possibly needed (7K) | Dash collision |

Every native claim must use the ARM64 headless `arm64-final` (hash-gated), never the
interactive ARMv7 session.

---

## 19. Live-validation strategy

| Milestone | Minimum live proof | Clients | Notes |
|---|---|---|---|
| 7G-1 | Real surrender UI, then vote/team/game-over packets, results UI visible, hall reached, second allocation enters a fresh match | 1 | **Validate early**: biggest unrecovered-hall risk |
| 7G-2 | 235 gold rises by salary; hero levels up by salary/kill EXP with client level UI; regen visible | 1 | Packet/state plus screenshots |
| 7H-1 | Human kills idle enemy bot hero; death/reborn timers; bot respawns at well; rewards retained | 1 | Visual reborn proof |
| 7I-1 | Tower targets/fires/damages the human; human dies and respawns; human damages and destroys one tier-1 tower; cure clears through the real tower spell | 1 | Possible native differential (trigger/bullet) |
| 7I-2 | Destroy a lane chain and the base; KILL_BASE game over through the 7G-1 pipeline; hall return | 1 | Long run; allow staged fixtures only if labelled |
| 7J-0 | Native differential of the movement contract | — | No device run needed |
| 7J-1/2 | Waves walk and fight in all three lanes; tower/soldier interaction; rewards; repeat waves | 1, then 2 for fan-out | **Validate early** after the first spawned soldier walks |
| 7K | Each skill cast by original UI with visible effects | 1 | Per-skill |
| 7L, 7M | Camps/bot behaviour visible | 1 | — |
| 7N | Full match end with two allied clients | 2 | Required for M9 |

Unit tests never substitute for these tiers.

---

## 20. Proposed remaining Phase 7 roadmap

Numbering revises the 7F/7G boundary. 7F stays "combat foundations" (complete).
Letters group domains; this is a proposal, not authorization.

| # | Milestone | Confidence | Goal (one sentence) | Why here | Prereqs | Key dependencies | Key exclusions | Main UNKNOWNs | Live proof | Difficulty | Size |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **7G-1 Match-end skeleton** | **NEXT/LOCKED** | Authentic surrender ends the match through source game-over, then results, hall return and a clean re-queue | Independent of combat; defines teardown; retires the SendGameLoaded gate | 7F-2 | surrender_system, ServerGameOver, GameOverInfo, hall RPCs | Base kill, flee, stats beyond zeros/existing counters, rewards persistence | Hall result service contract; client results UI tolerance | 1 client | Medium–high | Medium |
| 2 | **7G-2 Runtime foundation and economy** | LIKELY | Match-owned source-ordered scheduler with timers/hooks, salary, regen, EXP/level-up and unit-level timer | Every timed system needs it; level-up blocks hero kills | 7G-1 | `CoreGameUpdateFrame`, exp_system, `UpdateFrame_HeroSalary/UnitLevel/Regen` | Skills casting; waves | Salary constants per map; level-up packet set; skill-point learn handling | 1 client | High | Medium–large |
| 3 | **7H-1 Hero death and respawn** | LIKELY | A human-killed enemy computer hero dies with hero rewards/assists and respawns at its well | Needed before towers/waves can kill heroes | 7G-2 | KillUnit hero branch, reborn timer, RebornUnit | Bot AI; human death (7I-1); recall | Assist window; streak gold | 1 client | Medium | Medium |
| 4 | **7I-1 Shared attack core and tower combat** | LIKELY (revalidate after 7H) | Caster-agnostic cast/damage/guided-bullet core drives source tower targeting and fire against the human, and the human can destroy a tower | First reuse of AC/GB/BF/TS by a stationary attacker | 7H-1 | building_system, tower_atk, Action_DealDamage, bullets, triggers, sight | Soldiers; skills | Trigger edge; bullet arrival; sight model | 1 client (+ possible native differential) | High | Large |
| 5 | **7I-2 Structure chain and base-kill victory** | LIKELY→PROVISIONAL | Protection order, well/fountain attack and heal, base destruction → KILL_BASE game over | Completes M1's second end reason before waves | 7I-1, 7G-1 | pre_die_list, well_atk, Quanshui trigger, OnKillUnit | Waves | Map spell 10016; well damage numbers | 1 client | Medium | Medium |
| 6 | **7J-0 AI-movement native spike** | PROVISIONAL (gate) | Resolve the WALK/STOP/AOI movement contract and path-follow model with a bounded ARM64 differential | Known blocker for waves | 7I-1 | arm64-final headless, mapper movement | Implementation | Everything in it | None (native only) | High | Small |
| 7 | **7J-1 First lane wave** | PROVISIONAL | One wave per lane spawns, walks, aggroes, fights soldiers/towers/heroes and dies with rewards | Tower pressure; DirectKill cutoff | 7J-0, 7I-1 | spawn component, soldier BT, soldier_atk, triggers, AM | Super minions, scaling | Crowding, radius | 1 client, early | Very high | Large |
| 8 | **7J-2 Continuous waves and scaling** | PROVISIONAL | Repeating waves, soldier level/speed scaling, soldier_enhance, super minions, cleanup | Long matches | 7J-1 | spawn replace events, OnSoldierLevelUp | Special/baigui soldiers | Performance at scale | 1–2 clients | High | Medium |
| 9 | **7K Human hero kit (1001)** | PROVISIONAL | Captain America spl1–3, passive shield/switch and recall via the primitive library | Real player interactions | 7I-1 (7J for minion targets) | Aggregate, crash/back bullets, force move, buffs, cure | Other heroes, talents, equipment | Aggregate/force-move native | 1 client per skill | High | Large (may split in two) |
| 10 | **7L Jungle minimal** | PROVISIONAL | Camps spawn/reset, monster BT aggro/leash, rewards | Completeness | 7J-1 | monster component/trees | Bosses/buff objectives unless trivial | Leash constants | 1 client | High | Medium |
| 11 | **7M Computer-hero behaviour (D-1)** | PROVISIONAL | Bounded source-subset bot behaviour (lane follow, target, basic attack, retreat/respawn) | M8 | 7J-1, 7H-1 | AI movement, attack core, hero trees | Utility/goal AI, bot skills unless D-1 says so | Subset fidelity | 1 client | Very high | Large |
| 12 | **7N Integration and hardening** | PROVISIONAL | Two-client full match end, F2 completion, N1, ALL_FLEE, two-match isolation | M9 and robustness | All | — | Reconnect/UDP unless re-scoped | WAN behaviour | 2 clients | High | Medium–large |

That is twelve milestones, three of them optional splits (7I-2 may merge into 7I-1;
7J-0 is a spike; 7K may split).

**Not built yet:** waves, AI, skills, jungle, bots, reconnect, UDP/KCP, concurrent
production hosting and fog display.

---

## 21. NEXT/LOCKED milestone: 7G-1 match-end skeleton (implementation-ready)

**Exact goal.** In a match-6 single-client match, the retained human presses the
original client's surrender control after the enable time. The server runs the source
surrender path, sends the source game-over notifications, stops simulation, shuts
combat down 3000 ms later and completes a reconstructed hall game-over/results
handshake. The client shows results, returns to the hall, and a second
allocation/combat login starts a fresh match with no leftover state.

**Bounded actors.** One human (actor 1, hero 11, 1001, faction 1). Nine idle computer
heroes are not voters: source counts only `hero.actor` that is not offline. In match
6 (not FULI_1V9), voters=1 and success needs 1. The paired two-voter path is
server-tested only.

**Source path (CONFIRMED):**

1. `setting_02.SurrenderOrExit`: before 600 s, a confirm box (prompt 5999) appears;
   then `NotifyServer('NotifySuggestSurrender', main_unit.guid, faction)`.
2. `visual_notify.NotifySuggestSurrender` → `surrender_system.OnSuggestSurrender`.
   - Enable check: `total_tick_time >= surrender_enable_time`. The default is
     `SURRENDER_ENABLE_TIME 420` s × 1000 + `combat_vx_time 8000`. Match 6's resolved
     proto has no `can_surrender_fast` (INFERRED).
   - CD 120 s.
3. `NormalSuggestSurrender` → `NotifySomeoneSurrender` (to online faction players) →
   `_CheckSurrender`.
4. Votes decided → `yield 1000` → `NotifyAll('NotifyTeamSurrender', faction, True)` →
   `yield 5000` → `_BuildGameOverInfo([faction], SURRENDER)` →
   `NotifyAll('NotifyGameOver', SURRENDER, None, base_unit, [faction], info)` →
   `ServerGameOver`.
5. `ServerGameOver` sets status OVER and `shutdown_battle_tick +3000`, then external
   `CombatGameOver` → `CombatGameShutdown`.
6. Hall: `CombatServiceCombatGameOver(map_guid)`, then client `GetCombatGameOverInfo`,
   then `GetCombatInfoResult(combat_info, cb_id)`.
7. Results UI `BackToHall` → `visual_main.CombatGameOver` → hall.

**Likely production modules:**

- New `server/combat_gateway/match_end.py`: surrender state, game-over builder, OVER
  state and shutdown deadline.
- New `match_end_data.json`: extracted constants, reason/event enums and the
  GameOverInfo key schema, extracted with a restricted literal reader.
- Edits to `gateway.py`: dispatch the two surrender RPCs; shutdown/close.
- Edits to `gameplay_start.py`: gate updates on game over; deliver
  NotifyGameOver/NotifyTeamSurrender through the existing journals.
- Edits to `paired_match.py`: shared single game over and two-voter state.
- Edits to `combat_damage.py`: honour the source game-over return; teardown.
- dev_gateway `hall.py` / `allocation.py` / `match_experiment.py`:
  CombatGameOver signal, billing status, `CombatServiceCombatGameOver`,
  `GetCombatGameOverInfo` responder, allocation release and re-queue.
- Exact file list is to be confirmed at implementation preflight.

**Required data.**

- SURRENDER_* constants and `SURRENDER_SUC_NUMS`.
- `EGameOverReason`/`EGameOverEvent`/`EGameStatus`/`EPlayerStatus` values.
- `GameOverInfo` and nested info field set from `game_over_info.py` (fields 123–503,
  `Create`, `PackData`).
- Match proto (6/13) and map info (`combat_vx_time`, surrender keys).
- Results `combat_info` keys read by the results UI (`game_over_ui_new`,
  `DoShowCombatDetail`).
- Hero/statistic values come from authoritative match state. A field is zero only
  where source semantics make zero true (no such event occurred); otherwise stop and
  report.

**Required tests (new; accepted tests unchanged):**

- Enable-time and CD boundaries (exact ms, including `combat_vx_time`).
- Malformed or foreign suggest/decide rejected; offline voters excluded.
- One-voter success timeline: 1000 ms then 5000 ms on the match clock.
- Two-voter yes/yes success and yes/no failure with reset.
- `SurrenderOrExit` packet shape.
- NotifyGameOver argument order and `failed_faction` list.
- GameOverInfo `PackData` schema versus source keys.
- `ServerGameOver` idempotence ("Already Over" path); no frames after game over.
- Shutdown at exactly +3000.
- Damage/kill after game over are inert, matching the source `KillUnit` early return.
  The 7F-1 RF-2 caveat (damage still applies in source during game over) is handled:
  `CoreGameUpdateFrame` stops all phases.
- Hall: billing transition, CombatServiceCombatGameOver once, GetCombatGameOverInfo
  response shape and cb_id echo.
- Allocation released; a re-queue gets a fresh generation, GUID allocator and empty
  journals.
- Teardown clears attack/damage/lifecycle state.
- Paired: one shared game over and both sessions closed.
- DB rows unchanged; no SQL.
- Full suite by the new phase runner, with N1 the only expected failure.

**Minimum live proof (one retained client, reversible overlays, byte-identical
restore):**

1. Enter combat and wait past the enable time; use the hero normally.
2. Tap surrender, then confirm.
3. Observe client and server NotifySomeoneSurrender, NotifyTeamSurrender and
   NotifyGameOver with reason SURRENDER and failed faction [1].
4. Screenshot the results UI.
5. See CombatServiceCombatGameOver, GetCombatGameOverInfo and the results request
   served.
6. Return to the hall UI.
7. Start a second match, enter combat and check that IDs and journals are fresh.

Record capture with immutable state files (7F-2 capture lesson).

**Stop/rescope conditions:**

- **(a)** The surrender control is disabled or hidden in the original client for this
  match. If server-sent data cannot authentically enable it, stop. Do not substitute a
  GM-force trigger without the owner relabelling the milestone as a mechanism proof.
- **(b)** The results UI or hall return needs unrecovered hall data. If it cannot be
  shaped from client-source readers without fabricating progression, stop and report
  the exact missing keys.
- **(c)** Clean OVER/shutdown cannot be owned by the per-session loop, especially in
  paired mode. Pull the minimal match scheduler from 7G-2 forward and re-scope.
- **(d)** Any accepted test/evidence would need editing.
- **(e)** Re-queue requires a gateway restart. Then teardown is incomplete, so fix it
  before claiming M1.

Exclusions: base kill, flee/ALL_FLEE, hero/tower/wave stats beyond existing
counters, reward persistence, rank/MVP accuracy (labelled), reconnect.

---

## 22. Following LIKELY milestone: 7G-2 runtime foundation and economy (medium detail)

**Goal.** Move all simulation into one match-owned tick that follows the CONFIRMED
`CoreGameUpdateFrame` phase order (below). Sessions only enqueue input and drain
journals; sends are isolated from the tick (the F2 send-isolation part). Add:

- `timer_mgr` equivalents;
- the typed hook registry;
- statistics accumulation;
- salary gold/EXP (`UpdateFrame_HeroSalary`, 1000 ms phase);
- health/resource regen (500 ms phase, IS_SYNC);
- hero EXP/level-up with attribute re-init and level notifications;
- `UpdateFrame_UnitLevel` (towers/monsters; soldiers when they exist);
- the tick-sync 235 cadence.

Source phase order: move/bullets → timers → commands → triggers → AI → summons →
spawn queue → buildings → anim → map comps → damage → 500 ms (reborn, combat status,
events/regen) → 1000 ms (salary, unit level, 235) → hit FX, mods → death check.

**Proof.** 235 gold grows without kills; the hero levels up from salary or kill EXP;
the client level UI and stats change; regen is visible; 7F-2 attack and 7G-1
surrender still pass live (regression).

**Open items to resolve at its scoping:**

- Salary constants for this rule chain (`InitGoldExpPerSec`).
- The level-up notify set.
- Whether the client sends skill learn/upgrade requests that need a server ack.
  Spell-level state only; no casting.
- The UNKNOWN external scheduler tick (keep 15 Hz; record it).

**Stop:** if level-up immediately requires skill casting state, split it out.

---

## 23. Later PROVISIONAL milestones

Architectural scope only; see §20.

- **7H-1:** reuses 7F-2 organic attack against an idle enemy computer hero. Hero
  formula uses hero armor. No DirectKill. Generalizes NB-1 drain to hero victims.
- **7I-1/2:** AC/GB/BF/TS foundations and building_system port. The human death uses
  7H. Base kill reuses the 7G-1 pipeline.
- **7J-0/1/2:** native spike first. Then soldier BT port, spawn queue, AI movement
  producer, soldier attacks, DirectKill cutoff update (NB-e), shared EXP, scaling and
  enhance.
- **7K:** primitive library plus 1001 kit and recall. A collision-changing summon is
  not expected (INFERRED). If one appears, the D1–D3/door-68 gate applies.
- **7L:** monster component plus three trees.
- **7M (D-1 options):**
  - (a) idle but killable/respawning bots, labelled;
  - (b) **recommended:** bounded subset (lane waypoint follow, nearest valid target,
    basic attack, retreat to well at low HP);
  - (c) full source AI, re-scoped as its own phase.
- **7N:** two-client end-to-end, F2 backpressure, N1, ALL_FLEE, two-match isolation.
  Reconnect/UDP only if the owner adds them.

---

## 24. Phase 8 boundary

Phase 8 (do not block Phase 7):

- Account settlement and progression persistence (gold/EXP/hero proficiency/rewards
  after a match).
- Match history.
- Ranked/MMR, MVP/credit evaluation accuracy.
- Hero/skin unlocks; loadouts, talent pages and inventory.
- Hall shop/economy.
- Friends/social, events and account binding.
- Production scaling/admin/monitoring.
- Monetization-related systems.

**Unexpected coupling:** the results UI reads hall-provided `combat_info`
(`GetCombatInfoResult`) and may display progression/reward fields. Phase 7 must supply
a source-shaped payload with neutral/local values, not Phase 8 persistence (7G-1 stop
condition (b)). Talents (`tianfu`) and summoner spells are selected pre-match. Phase 7
uses the existing selection defaults; editing them is Phase 8.

---

## 25. Risk register

Summary; machine version `risk_register.json`.

| Risk | Affects | Severity | Likelihood | Evidence | Mitigation / when |
|---|---|---|---|---|---|
| Scheduler ordering/frequency differs from the external original | 7G-2 onward (cadence, ties) | Medium | Certain (UNKNOWN) | UNKNOWN | Keep source phase order; record 15 Hz; label cadence-dependent claims |
| Native AI movement/crowding | 7J, 7L, 7M | High | High | CONFIRMED native dependence | 7J-0 bounded ARM64 spike before 7J-1 |
| Spell diversity (unique glue per skill) | 7K and beyond | Medium | Certain | CONFIRMED | Primitive library; one kit; no breadth claims |
| AI complexity (hero AI ~76k lines) | 7M | High | Certain | CONFIRMED size | D-1 bounded subset |
| Tower spell startup/trigger edges/bullet timing | 7I-1 | Medium | Medium | INFERRED startup path | Port source; optional native differential |
| Sight model without fog | 7I, 7J | Medium | Medium | INFERRED | Explicit model; native check if divergent |
| Reconnect/state serialization | 7N+ | High (if needed) | Medium | CONFIRMED breadth of PackRebuildData | Defer; teardown/snapshot hooks now |
| Results/hall return need unrecovered hall data | 7G-1 | High | Medium | UNKNOWN | Validate early; stop condition (b) |
| Two-client synchronization under combat load | 7J, 7N | Medium | Medium | INFERRED | F2 isolation in 7G-2; M9 live run |
| Concurrent matches | 7N, Phase 8 | Medium | Low (for Phase 7) | INFERRED | Total teardown in 7G-1; isolation test in 7N |
| Fog/AOI | 7J (movement AOI entries) | Low | Low | INFERRED no-fog | Confirm in 7J-0 |
| Surrender UI gating unexpected | 7G-1 | Medium | Low–medium | INFERRED enable data | Stop condition (a) |
| Level-up pulls in skill state | 7G-2 | Medium | Medium | INFERRED | Split rule in §22 |

---

## 26. Carried gates

| Gate | Status after this scope |
|---|---|
| N1 | Carried to 7N |
| F2 | Send isolation is designed into 7G-2; WAN backpressure carried to 7N |
| F4 | Carried; irrelevant while selection is fixed |
| UDP/KCP | Carried beyond P7-COMPLETE unless the owner adds it |
| Reconnect | Carried; becomes optional 7N or post-Phase 7 |
| SendGameLoaded/results/hall return | **Scheduled for 7G-1** |
| D1/D2/D3, door 68 OBB, fresh registry | Unchanged; triggered only by a collision-changing authentic object |
| Full fog/AOI | Downgraded for this map: display parity not needed; bounded sight query needed in 7I-1 |
| Concurrent production matches | 7N isolation test; production hosting Phase 8 |
| 7F-2 cautions (297-alone, cadence, secondary containment, DEATH-4, DirectKill 0, radius 3/4, scheduler ties) | Retained. DirectKill cutoff in 7J-1. DEATH-4 is replaced by ALL_FLEE in 7N |

No carried gate must move earlier than 7G-1.

---

## 27. CONFIRMED / INFERRED / UNKNOWN summary

**CONFIRMED (recovered source/data, project evidence):**

- `CoreGameUpdateFrame` phase order; game-over stops frames; `shutdown_battle_tick +3000`.
- Game-over triggers (KILL_BASE, SURRENDER, ALL_FLEE, kill counts, GM, cancel); the
  surrender algorithm and constants (420/120/15, `SURRENDER_SUC_NUMS`); the client
  surrender RPC and confirm prompt.
- NotifyGameOver client handling and the hall `CombatServiceCombatGameOver` /
  `GetCombatGameOverInfo` / `GetCombatInfoResult` names.
- Hero death/reborn formulas and well respawn.
- Wave spawn, soldier BT and soldier attack paths; AI movement through native mapper
  and per-faction `NotifyAIMovement`, consumed by native `clogic`.
- Tower startup/targeting/fire/protection code.
- Bullets simulated by the native mapper.
- Skills are per-hero scripts on the shared `action_env`.
- Ten heroes, nine idle computer heroes; two humans are both faction 1.
- Session-driven advancement in `gameplay_start.py`; level transition unsupported.

**INFERRED:**

- Rule-chain resolution (no `over_*` counts; `is_show_fog False`; grass not blocking;
  `is_allow_give_up True`).
- Match 6 has no fast surrender.
- Tower spell starts through inborn passive cast.
- Map spell 10016 is a computer handicap.
- Towers before waves causes little rework.
- The 1001 kit has no collision-changing summon.
- The primitive-family count.
- Results UI tolerance of neutral values.
- All roadmap ordering that relies on these.

**UNKNOWN:**

- Original dedicated-server and hall result-service behaviour.
- External scheduler frequency/ties.
- Native movement segment semantics, trigger edges, bullet arrival, sight occlusion,
  Aggregate shapes, crowding, radius 3 versus 4.
- Whether AOI movement entries occur on a no-fog map.
- The SendGameLoaded hall-side meaning.

---

## 28. Recommended next action

1. Owner reviews this master scope, decides **D-1** (computer-hero behaviour level for
   P7-COMPLETE), and accepts or revises the P7-COMPLETE gate (§3).
2. Owner authorizes the bounded **7G-1 match-end skeleton** implementation prompt,
   based on §21.
3. Proposed documentation changes, not applied here:
   - ROADMAP "Later work": replace the provisional domain list with a pointer to this
     scope's §20 table once the owner accepts it.
   - README "Current Status": replace "There is still no damage, skill or full match
     engine" with the current bounded damage/attack truth.
   - HANDOFF: next action becomes 7G-1 after owner authorization.

   Only the factual HANDOFF commit-status line was corrected in this pass.

No implementation, production change, native analysis, device run, commit or push
occurred.
