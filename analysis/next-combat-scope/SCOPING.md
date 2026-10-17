# Next combat milestone: scoping only

2026-10-17. Baseline: `20fa26e829a6946b6977dbc38dac73acdfb25622`.

## 1. Recommendation

**Recommend Phase 7F-1: authoritative direct damage and one non-hero death.**

**Goal:** Apply controlled, source-backed direct-damage events from an existing hero to
one ordinary melee minion, replicate real HP changes, and complete one attributed,
reward-correct death through the original 248/249 receivers.

Choose **candidate B**, specifically a single `MapUnitProto` **4039**, type SOLDIER 4,
subtype SOLDIER_CLOSE 42, at its source initial soldier level 0. Its derived initial HP
is **1226**. Use the existing human hero as the opposing attacker and one real client.

This is a proposal, not implementation authorization or an active phase. The proof
driver supplies a controlled damage action and a bounded target placement. It must be
reported as a **source-backed damage-subsystem proof**, not a working player attack,
normal lane spawn, AI fight, or original dedicated-server behavior. No inspected
gameplay caller/proto establishes that this hero naturally casts DIRECT_DAMAGE.

**CONFIRMED preconditions:** HEAD commits 7E-1, including its independent review;
`git status --porcelain=v1 --untracked-files=normal` was empty before this investigation.
All 17 accepted recovered-source hashes match. Required canonical documents, the seven
specified 7E-1 evidence files, and the five specified production modules were read.
[source_hashes.json](source_hashes.json) records 49 recovered sources and 12 baseline
runtime/evidence/reader files. Recovered Python was read as text or restricted AST data,
never imported or executed as game code.

## 2. Why this boundary

**INFERRED engineering judgment:** A kill timer or a new death-record wrapper would
extend lifecycle plumbing without proving combat. The minimum useful step owns HP,
applies damage, sends its HP result, resolves a lethal transition once, and attributes
the resulting death. Those are reusable combat responsibilities, so the phase is
**7F-1**, even though its supported victim catalog initially contains one minion.

The source has a narrower action than normal physical/magic attacks:
`Action_DealDamage` with DIRECT_DAMAGE 7. It calculates base/target bonuses directly,
sets subtype ADDITION 5, and bypasses `DealDamage`'s armor, crit and shield calculation.
It still checks damage eligibility and enters the ordinary HP/death pipeline. Support
only a positive integral base and no bonuses for this first slice. The base is an
explicit proof input, not a guessed attack formula or a client-authoritative value.
Use the source action's explicit `expose_vision=False` option for this already-visible
fixture, no hit-FX index, no DOT/debuff, and `make_death=True`. Preserve actual spell
identity/flags in the event context without executing a full spell. These choices
bound the proof without silently skipping the default action's vision behavior.

A normal melee minion needs one constructor and a narrow reward slice. It avoids
tower startup, protection progression and cure ownership, and avoids hero respawn,
death replay, first blood and hero kill UI. Full lane waves, autonomous AI, normal
attack commands, projectiles and a general spell interpreter add independent systems
without strengthening this particular HP/death proof.

This does not eliminate the cost of generic unit death: `kill_tower()` cannot kill a
soldier, and its current death packet placeholders are unsuitable for this new path.
Reuse proven wire/reference and deferred deletion conventions where they fit. Keep
7E-1's building-specific release and conditional cure sequence intact.

## 3. Source architecture

All source conclusions in this section are **CONFIRMED in recovered client source**,
unless explicitly marked. This is reconstructed server behavior, not dedicated-server
parity. File names below resolve under `recovered-client/original/py/`; full virtual
names and SHA-256 values are in the pin file.

| Source file | Virtual source and relevant functions/lines |
|---|---|
| `0e910edd.py` | `gcore/action/damage_action.py`: `Action_DealDamage` 8-88; `_CheckCanDamage` 284-289 |
| `977033b8.py` | `gcore/systems/damage_system.py`: `_CheckCanImmune` 35-54; `DealDamage` 153-327; `DoModifyHealth` 376-434; `CalcTotalBonus` 456-479; `_OnDamage` 675-688; packing/flush 690-709 |
| `0fed64ac.py`, `51b65e1b.py` | `components/mod_comp.py`: `modReset` 17+; `systems/mod_system.py`: `ModifyUnitHealth` 61-80 |
| `59510414.py` | `entities/combat_unit.py`: `PackBaseData` 68+ and `UnpackBaseData` 95+ |
| `61300108.py` | `components/unit_comp.py`: owner resolution 236-262; initialization 303+; mapper release 415-430; death state 432-448 |
| `61ccb70a.py` | `gcore/combat_update.py`: `CoreGameUpdateFrame` 269+; damage flush 300, clock sync 337, death check 340 |
| `6832c884.py` | `systems/unit_system.py`: `KillUnit` 724-789; record/hooks/release 791-858; rewards 913-1285; constructor 1422-1517; lane spawning 1839-1905; `SyncGoldPer5Sec` 2449-2457; death drain 2465-2477 |
| `7d99c710.py`, `edeeb57f.py` | `systems/statistic_system.py`: assists 121-190, hero/tower/soldier/any-unit records 322-426; `components/statistic_comp.py`: damage history 331+ |
| `01913d0a.py`, `2268c82d.py` | `notifys/unit_notify.py`: death 515-564, deletion 658-668, damage 752-817, HP 821-835, exp 889-903; `both/opcode.py`: 248-258 mappings |
| `775572af.py`, `c4edaf55.py`, `b5abcd99.py` | `systems/exp_system.py`: `AddUnitExp` 35-65; `gvisual/visuals/unit_visual.py`: `DisplayExpAndGold` 96-123; `notifys/game_notify.py`: `NotifyTickTimeSync` 488+ |

### End-to-end path

```text
existing hero + explicit action proto + non-null source spell context
  -> Action_DealDamage(type=7, base=N, target_list=[soldier])
       reject missing/dead/invincible/immune target
       CalcTotalBonus -> direct amount; subtype ADDITION
       _CheckCanDamage (including type-specific immunity checks)
  -> DamageSystem.DoModifyHealth
       different-space / HP-floor / fatal-interception checks
  -> ModSystem.ModifyUnitHealth(-amount, is_notify=False)
       unit.health changes now
  -> PackDamageData
       health == 0: immediate NotifyDamage 253
       otherwise: cache hit; frame flush NotifyDamageList 252
  -> damage callbacks, exclusive-owner attribution, statistics
       health <= 0: append (real_attacker, victim, spell) to death_unit_list
  -> CoreGameUpdateFrame: damage flush, then later CheckUnitDeath
  -> UpdateFrame_CheckUnitDeath: health <= 0 and not is_dead
  -> KillUnit (generator starts before its first yield)
       _GetDeathRecord -> killer, assists, gold_infos, exp_infos
       before-kill interception; stop spells/commands/movement; unitDie
       _DeathRecord -> _DeathLogic -> _DeathRemove
       NotifyUnitDie 248
       yield 1
       NotifyDelUnit 249, unless a source delay/rebirth branch applies
```

**HP owner/state:** `ModComponent` initializes mutable `unit.health`. `max_health` is a
derived mod attribute, not the current HP field. `CreateServerUnit` evaluates level
attributes and sets health to max. Existing replacement hero/building records contain
positions and constructor templates, not mutable authoritative HP. Add actual match
state rather than editing serialized startup templates after each hit.

**Guards:** The action checks IS_NO_DIE and live target/INVINCIBLE/IMMUNE_DAMAGE. Its
second check calls `_CheckCanImmune`, which also distinguishes tower, physical, magic
and true damage. DIRECT_DAMAGE must not be confused with REAL 3: type 7 has no separate
true-damage immunity branch. `DoModifyHealth` handles different spaces, an
`immune_health_pct` floor, before-health callbacks, `make_death=False` leaving 1 HP,
and fatal-damage proxy callbacks. `KillUnit` separately rejects game-over/dead/missing
victims and honors before-kill interception. A no-buff/no-shield/no-proxy supported
state must be explicit and validated; absent subsystem support cannot mean ignoring
an active guard.

**Scheduling and deduplication:** HP mutation is synchronous. Death is queued until the
frame's death check; list insertion is not itself deduplicated. `unitDie()` sets health
0, `is_dead=True`, death tick and DIE status before the generator yields. Both the
drain and `KillUnit` guard the dead state, preventing a second death/reward payout.
Additional hits before the drain are different from hits after death. Do not invent a
rule that all same-frame damage is discarded after the first queued lethal hit.

**Important signed-HP detail:** `ModifyUnitHealth` clamps its local return/notification
health to zero on underflow, but does **not** assign zero back to `unit.health` in that
branch. `PackDamageData` tests `health == 0`, not `<= 0`. Thus exact lethal damage uses
253; overkill can leave negative intermediate HP and enter the 252 cache before
`unitDie` normalizes it. Do not silently replace this with `max(0, hp-damage)` and claim
source fidelity. The first live fixture uses exact lethal damage; signed overkill and
multiple hits require source-derived regression expectations. Live negative-bar
presentation is **UNKNOWN**, not a reason for native investigation during scoping.

**Attribution:** The action defaults a missing attacker to `spell.caster`. Damage
notifications use that immediate attacker. `DoModifyHealth` later uses
`attacker.GetExclusiveMaster() or attacker` for statistics and the death queue.
`KillUnit` keeps this input as `ori_attacker` before adopting the death record's real
attacker. Thus damage source, exclusive owner and credited killer can differ. In the
chosen unsummoned-hero case they are the same existing hero, with a unit GUID, not an
actor GUID or account/player identity. The non-null spell context must retain real
source identity/flags for attribution; do not fabricate a working normal attack or
describe the harness's type-7 proto as that hero's configured attack proto.

**Death hooks:** `_DeathLogic` dispatches AI/drop/dynamic-data hooks and, for buildings,
`OnBuildingDie`, then unit/attacker/assist events. `_DeathRemove` releases death state,
mapper state, AI logic, buffs and passives. For a bare soldier, mapper release is
`StopMove` + `RemoveUnit`; it is not the static-building release branch. A normal hero
also enters hero statistics/replay/UI and registers rebirth (251). A tower enters
building rewards/UI, spell-trigger cleanup, possible cure removal and successor
protection changes before its 248. These branches explain the target choice.

## 4. Candidate comparison

The relative cost and proposed implementation areas are **INFERRED** from the traced
branches; protocol calls and existing prerequisites are **CONFIRMED** from source/code.

| Candidate | Source complexity and missing runtime | Protocol and live visibility | Likely files and test burden | Expansion risk |
|---|---|---|---|---|
| A: tier-1 tower | Existing entity/release; missing attack-spell startup, trigger ownership, protective buffs, defense state, building reward/stat hooks | 252/253, reward exp as applicable, 462 tower UI; nested 248(cure), 362, 248(tower), next-tick 249s; visible HP/tower/cure change | Damage/state + `building_entities.py`, spell/building logic, `gameplay_start.py`, `paired_match.py`, `sync.py`; tests for protection order, spell ownership, rewards and nested clear | High; merely registering the old test hook is insufficient |
| B: one ordinary melee minion, **chosen** | No soldier exists yet. Add one source constructor, mutable HP, bare-unit death and one-recipient reward branch. Waves/AI are separate callers | Ordinary 245, 252/253, 258, 248/249, updated 235; one visible target/bar/model death, one real client | Narrow damage/unit state/data + `static_world.py`, gameplay/shared-match wiring, `sync.py`; tests for constructor, HP, bare-unit release, payout and ordering | Moderate and bounded if explicitly isolated from lane spawning |
| C: existing normal hero | Constructor already exists, but death invokes assist/history, hero kill statistics, replay, first blood/shutdown, reward logic and rebirth; main hero also changes camera/UI | 252/253, 258/reward state, 461 hero kill UI, 248, 251 and deletion branch; visible hero bar/death | Damage/state + hero/death/rebirth bookkeeping, gameplay/shared match, sync; test hero UI/stat/rebirth ordering and behavior through the proof stop | Higher than B; choosing an AI victim removes main-camera work but not normal hero death semantics |
| D: cure/helper as victim | Existing construction is tempting, but helpers are hidden/protected; cure 4999 has max HP 1, immunity template 104 and a building-specific cleanup role | No positive integral nonlethal hit on the cure; its enemy model is hidden | Would exercise unrelated helper cleanup with weak HP observability | Reject; type 7 is not automatically blocked by template 104, but this still does not provide the required visible nonlethal proof |

Do not relabel an existing normal AI hero as HERO_FAKE or disable its source rebirth
just to reduce the scope. Likewise, do not choose an obsolete zero-reward minion
configuration simply to avoid implementing the normal reward record.

For B, use a **single isolated source constructor**, not the normal lane-spawn event.
`CreateServerUnit` 1422+ can construct a unit before any lane AI is attached;
`_CreateSoldierUnit` 1855+ adds `InitCreatureImpl` separately. A proof target that remains
stationary is a declared controlled fixture, not a reconstructed autonomous minion.
Its placement and injected damage are analysis inputs. Do not add a general spawn GM
endpoint, reproduce the entire tutorial, or claim normal wave cadence. Source passive
204303 (`soldier_enhance`, `2dcd8c81.py`) depends on lane/tower/level state; do not execute
it without that state. Use the source constructor's explicit `learn_spell=False` option
for this isolated target, so no unfinished soldier passive runs against missing lane
state. The supported direct-damage fixture excludes that combat
modifier and claims no parity for AI or ordinary minion attacks.

## 5. Tower spell lifecycle decision

**Tower-spell startup is out of the proposed milestone.** No tower is damaged or killed.
The 7E-1 precondition remains mandatory before a future authentic tower death.

**CONFIRMED:** both `tower_td_atk.SpellStart` (`13d8d3de.py:14-24`) and
`tower_atk.SpellStart` (`1711d7cf.py:14-24`) create a target-form spell instance and call
`AddSpellForBuilding`. The former adds buff index 2, the latter index 4; they are not
interchangeable spell implementations.

**Source citation refinement:** this map's tower 37/config 4051 uses atk1 **205110**;
config 4063 uses **206310**. `MapUnitSpellProto` resolves both to code **`tower_atk`**,
`active=False`. `tower_td_atk` is a different variant. The 7E-1 review's example is real
but does not identify the current map's actual module. The accepted conditional-clear
conclusion remains supported by `tower_atk` independently; no production fix follows.

The normal creation path is:

```text
CreateServerUnit
  -> InitUnitSpellComp -> spellLearnFromProto / spellLearnFromProtoCore
       -> learn atk1 and other configured spells (SpellLearn registers rebuild)
  -> NotifyCreateUnit 245
  -> CastPassiveSpellInborn -> FastCastSpell for active=False spell
       -> yield manager calls tower_atk.SpellStart
       -> new target-form spell owned by the tower
       -> AddSpellForBuilding
            spell_guid_dict[spell.guid] = spell
            building_spell_dict[tower.guid] = spell
            InitBuildingTriggers: warn + attack triggers and guard-town event
       -> tower buffs and death/damage event subscriptions
```

Sources: `6832c884.py:1481-1501`, `f3484e0b.py:776-800,901-939`,
`a5e7d797.py:287-311,668-696`, `1a331826.py:294-327`.
`active=False` is the relevant passive classification; initialization is not the same
as firing the tower's attack (`entities/spell.py`, `598332bf.py:89-91`). Starting it does
not require that an enemy was hit.

**CONFIRMED ownership:** both dictionaries retain the new spell; `OnBuildingDie` pops
it and unregisters its triggers/collections. Without it, the function returns before
clearing a cure. With it, the tier-1 branch calls `ClearTowerCure`. `SpellClear` also
clears its rebuild registration. These are real lifecycle obligations, not an ID-only
association. Startup also interacts with tower protection/defense and other passives.

**INFERRED:** an ordinarily initialized, live tier-1 tower holds this entry until death.
**UNKNOWN:** external scheduler tie order and full live startup behavior of the future
replacement spell runtime. Neither needs to be resolved to choose a non-building victim.

## 6. Required death record and reward scope

**CONFIRMED:** `_GetDeathRecord` returns `(attacker, assist_list, gold_infos, exp_infos)`.
Normal hero, boss and building victims call `ExtractAssistsInfo`. That routine uses
`be_attacked_dict` timestamps within **10000 ms**, recent friendly buffs/support and
victim enemy-buff history. A non-hero killer can be replaced by a recent hero damage
maker; same-faction participants and the killer are removed from the final assist list.
Building UI attribution also has a separate nearby-hero assist calculation.

**For the chosen normal soldier:** `_GetDeathRecord` does not call that assist extractor.
Its assist list is genuinely `[]`, not an unimplemented assist placeholder. Preserve the
unsummoned attacking hero as the killer. `_DeathRecord` increments soldier last-hit and
any-unit statistics; no hero/tower kill event is emitted for this victim.

Gold/exp cannot be omitted while claiming an authentic normal-soldier death.
`_CalcGoldAndExp` selects `_CalcGoldAndExp_Monster` for soldier/monster victims. It joins
nearby allied heroes within source distance **103**, uses level-indexed victim reward
tables and hero-count share tables, then handles last hit, support items, level bonuses
and any soldier exp pool. Limit the implemented branch to one eligible unsummoned hero,
all heroes level 1, soldier level 0, empty exp pool, no support equipment, no reward
proxy and no active Chengjie gold penalty. Validate these conditions.

For config **4039**, level 0: base gold **38**, base exp **52**. With the above state,
`ExpGoldShareProto` 11/16 gives a 1.0 last-hit multiplier, and the level bonus is 1.0.
Therefore pay +38 gold and +52 exp once. This is below the level-1 180-exp threshold;
no hero level-up/skill-point machinery is needed for this single kill. Values are
derived via restricted literal/arithmetic readers, not `eval` or recovered execution.

Required record fields for this slice:

| Field | Required value/meaning |
|---|---|
| immediate damage source | Existing attacking hero unit GUID; retained with source spell/action context |
| credited killer | Same hero after the source owner/record rules for this restricted case |
| victim | Newly allocated 4039 unit GUID, never a reused cure GUID |
| assists | `[]`, source soldier branch; internal record, not a tenth 248 argument |
| `gold_infos` | Source GUID-string-keyed map: `((current_gold, total_gold), displayed_add_gold)` after payout; +38 here |
| `exp_infos` | GUID-string-keyed map of recipient's post-award current exp; 52 here |
| `fake_dead` | False, source normal soldier state |
| `play_visual`, `destroy_model`, `cache_model`, `is_shutdown` | True, False, False, False under the supported state; derived and tested rather than unexplained defaults |
| death tick/status/release/deletion | Match-owned, one transition, next scheduler-tick 249 for default `delay_del_time=-1` |

248's argument order is exactly `(attacker, victim, fake_dead, gold_infos, exp_infos,
play_visual, destroy_model, cache_model, is_shutdown)`. Use extension 43 unit references
for attacker/victim. Reward GUID strings use the existing Python-2-compatible wire
string representation. Do not add assists or spell IDs to this packet.

**Client requirement versus authentic semantics:** the original 248 receiver tolerates
`None` reward fields; `DisplayExpAndGold` consumes gold only when present and does not
apply `exp_infos`. That makes placeholder packets parse, but does not make omitted
earned rewards correct. The source sends **258 NotifyUnitExp** while awarding exp,
before 248. Supply both its current-exp and total-exp fields. Maintain the resulting
gold/exp in match state and subsequent sync packets. Null rewards are valid only for
source no-reward branches such as self/fake death or disabled settlement, none of which
is the proposed opposing-hero/normal-soldier case.

Full assist history, multi-recipient sharing, hero bounties, support equipment,
level-ups, monsters/bosses and tower rewards are deferred with explicit rejection of
unsupported inputs. They are not silently approximated by this one-recipient slice.

## 7. HP and protocol scope

| Notification | Supported contract and ordering |
|---|---|
| 245 `NotifyCreateUnit` | Ordinary non-hero constructor with source base/mod data, actor 0 and a unique GUID; before any damage |
| 252 `NotifyDamageList` | Nonlethal frame batch: hit tuples `(attacker_guid,victim_guid,0,type,damage,is_crit,hit_flash,touch_shield,show_text)` plus separate absolute `(victim_guid,int(health))` rows. Integer GUIDs here, not extension refs |
| 253 `NotifyDamage` | Immediate exact-zero result: extension-43 attacker/victim refs, absolute health, type, damage and crit/flash/shield/text flags. Not a universal `HP <= 0` shortcut |
| 255 `NotifyUnitHealth` | Direct non-damage HP modification uses absolute health. Trace/recognize it; it is not the damage path's substitute, since `DoModifyHealth` calls ModifyUnitHealth with `is_notify=False` |
| 258 `NotifyUnitExp` | Recipient ref, post-award current and total exp, before 248 for the selected branch |
| 248, then 249 | Record-correct death after HP replication and source death hooks; deletion after the generator's yield |
| 235 `NotifyTickTimeSync` | Later gold snapshots must use authoritative updated reward/bounty-counter values and source scaling |

HP is **absolute**, not a delta and not a continuous broadcast. Nonlethal hits are
batched per frame; 252's third hit-tuple slot is a placeholder, not the HP result.
Constructor base health is `int(health*100)`; 252/253/255 health is in ordinary HP units.
Do not reuse constructor or gold scaling for damage packets.

`NotifyDamageList.RunNotify` applies the separate health list and updates bars;
`NotifyDamage.RunNotify` assigns health before hit/UI handling. 248's `PostNotify`
releases state/mapper before visual `RunNotify`. Thus nonlethal bars can visibly fall
before death, and exact-lethal 253 precedes the death packet. Receiver compatibility is
source-confirmed; new live bar/death presentation remains **UNKNOWN until tested**.

The client suppresses floating combat numbers for DIRECT_DAMAGE
(`b94d0ee9.py:135-136`). **Do not require floating damage text as acceptance evidence.**
Record the HP bar and read-only health observations instead.

Same-frame ordering is not simply "252, then 253": a prior nonlethal cached hit can be
followed by immediate 253, then the later 252 frame flush, then 258/248. Multiple
separate-frame hits make the basic proof easy to inspect; tests must also cover the
source same-frame ordering. Source `CoreGameUpdateFrame` flushes damage before the death
drain. The injected action must run in that part of the replacement frame schedule.

## 8. Expected production scope

These are proposed responsibilities, not files created in this pass. Prefer a small
concrete implementation over a general entity/component/event framework.

- One new combat state/damage module, for example `server/combat_gateway/combat_damage.py`:
  registered target state, bounded direct application, hit batching, death queue,
  one-recipient record/payout, bare-unit release and deferred deletion.
- A minimal extracted data file for 4039, the supported damage/enum contract, reward
  tables and thresholds. Reuse existing literal readers and `unit_frame`; do not copy
  recovered modules or assets into production.
- `static_world.py`: one explicitly opted-in source-configured target constructor and
  its lifecycle ownership, using `learn_spell=False` for this bare fixture. Keep normal
  map/wave construction behavior bounded.
- `gameplay_start.py`: match-state initialization, controlled-event integration,
  source-relative damage flush/death drain, event delivery and teardown.
- `paired_match.py`: share authoritative state/event cursors if the bounded paired
  runtime is enabled; no per-connection HP, double payment or cross-match state. Reuse
  its lock ordering. No two-device live proof is required for this phase.
- `sync.py`: build subsequent 235 gold rows from the updated match state. Its current
  startup-only `Sync.gold` would undo a 248 payout on the next sync. Include the source
  `cur_shangjin_gold` and opposing `cur_enemy_shangjin_gold` effects of soldier rewards
  rather than continuing fixed zero counters.
- `building_entities.py`: only a small shared reference/packet/deletion helper if
  concrete duplication warrants it. Do not extend `kill_tower` to accept soldiers or
  restructure accepted tower lifecycle without need. `building_lifecycle.py` remains
  building-only. Existing cure/tower behavior remains regression evidence.

No SQL schema, profile, guest credential, collision-grid implementation, client code,
APK/OBB/NPK or recovered-master changes. The opted-in analysis driver submits damage
inputs to this production path; it must not set HP, invoke `kill_tower`, or send a
crafted 248 to fake the outcome. No new arbitrary network damage RPC is needed.

## 9. Explicit exclusions and carried gates

Exclude tower damage/startup/targeting, tower cure changes, hero deaths/respawn/replay,
organic player attack handling, animation-hit scheduling, skill execution, projectiles,
armor/crit/shield/vamp formulas, healing, autonomous minions/monsters, lane waves,
objectives, match ending and a general combat engine.

Keep N1, F2, F4, UDP/KCP, reconnect, SendGameLoaded/results/game-over/hall return,
D1/D2/D3, door-68 OBB, full fog/AOI and concurrent production matches as **old gates**.
The chosen constructor uses AddUnit/RemoveUnit, not a collision-changing building.
It does not require opening the door/dynamic-building gates. No moving radius-3 native
collision parity or full unit-crowding behavior is claimed.

The deleted-tower-GUID 351 edge is also old and irrelevant to a soldier death. The
tower-spell precondition and full tower 248 fidelity remain deferred tower obligations,
not blockers for this target. Do not register a tower spell merely for the new proof.

## 10. Testing plan

No gameplay/unit/DB suite was rerun in this scoping pass. Accepted 7E-1 evidence remains
**374 run, 373 pass, one intentional N1 expected failure**: 254 combat, 101 gateway,
19 PostgreSQL. Native/live probes were not rerun; neither was needed to decide scope.

For implementation, retain and verify every earlier accepted test/fixture pin and the
17-source 7E-1 set. Adopt the new source pins, including `cf552240.py`'s
`YARD_TO_METER=0.1`, the review's NB-1. Pin the accepted test files when the new phase
runner is created. Never edit accepted expectations to accommodate a regression.

Required focused tests:

1. Independently derive 4039's level-0 HP **1226**, base/mod construction and reward
   **38/52** from pinned table inputs. Check actor 0, unique allocation and actual unit
   lookup/release. Allocate from the same match namespace as cures; `66` is not a safe
   hard-coded minion ID because 7E-1 already allocates cures from it.
2. From HP 1226, integral base-100 direct events give **1126**, then **1026** on distinct
   frames. Exact remaining-1026 damage reaches zero and queues one death. Assert known
   packet values/types, not values copied from the implementation's own result object.
3. Cover missing/stale/cross-match refs, wrong victim catalog, wrong unit/actor identity,
   game-over/dead state, invalid numeric input, INVINCIBLE/IMMUNE_DAMAGE, different
   spaces, HP floor and `make_death=False`. Unsupported shields/proxies/reward states
   must fail explicitly. Distinguish type-7 eligibility from type-3 true damage.
4. Cover zero/overkill and multiple same-frame lethals with source-signed intermediate
   HP and real batching order. No duplicate death, payout, release or deletion; late
   queued work cannot resurrect or re-award. Preserve the before-death/after-death
   distinction. An unimplemented branch is rejected, not silently clamped.
5. Verify damage-source/killer identity, empty soldier assists, exact 248 flags/maps,
   258 before 248, and 249 on the following scheduler tick. Verify next 235 preserves
   all awarded gold/counters, current exp and total exp.
6. Keep the fixture below level-up and enforce single-recipient/no-equipment/no-pool
   assumptions. Reject multi-recipient payout, proxy rewards or a level transition
   until their real branches are implemented. Verify payout survives repeated syncs.
7. Verify shared-match one-application ownership, diverged/delayed cursors, recipient
   delivery, first-peer disconnect survival and last-peer teardown. Add focused new
   tests for the 7E-1 NB-2 cases and compare 350 deadlines with the accepted inventory
   for NB-3. Do not rewrite old accepted tests.
8. Assert static mask/revision stability and preserve all existing tower/cure event
   sequences. This is static-grid isolation, not new native radius-zero proof.

Run the full **new phase runner**, with a rerun label when appropriate, using
`.venv\Scripts\python.exe`. Before that runner exists, the only valid inherited full
runner is `analysis/phase7e1-combat-entity-lifecycle/run_tests.py <label>`. Start the
retained PostgreSQL cluster normally first, never reset it, and restore its initial
running/stopped state. Record exact new/inherited totals and all non-rerun tiers.

## 11. Minimum live-client proof

One retained client, one existing human hero, one opposing 4039 controlled target.
Use fresh reversible backups/observer staging; keep raw evidence private. The proof
can place the target in ordinary visible playable space near the hero after intro
protection, away from tower/fountain effects. That placement is a declared fixture,
not a claim about normal lane spawning or pathfinding.

1. Capture ordinary 245 receipt, target model/bar, initial server/client HP 1226 and
   a unique GUID that does not collide with actors, heroes, helpers or cures.
2. Submit two separate source-equivalent direct actions, base 100, through the actual
   authoritative implementation. Observe server and client HP 1126 then 1026 and a
   visibly smaller bar before death. Preserve action provenance and spell context;
   do not claim original attack-button or skill-cast behavior.
3. Submit the exact remaining 1026. Capture 253 with the real hero source, the correct
   reward/258/248 sequence, mapper release, and next-tick 249. The credited killer is
   the opposing hero. A fake timer calling a death method does not satisfy this.
4. Observe +38 gold and +52 exp, plus at least two later 235 syncs that preserve the
   reward. Submit a post-death repeat and show no second death/reward/deletion.
5. Confirm no receiver traceback, unresolved ref or malformed packet; retain ordinary
   movement/clock behavior and unchanged static masks/building/cure lifecycle. No
   traversal over the target, player fight, second client or native probe is required.
6. Restore documents/config/packages byte-identically, preserve the retained guest,
   retain DB data, restore process/DB state and run the phase secret audit.

This proves the implemented damage event, authoritative HP and non-hero death pipeline
against the original client. **Organic combat initiation remains UNKNOWN/deferred.**

## 12. Risks, UNKNOWNs and implementation acceptance

**New implementation blockers to resolve inside 7F-1, not discovered parity claims:**

- Live 4039 model/bar/ordinary constructor acceptance and source-context serialization.
  Source supports the path; this target has not been live-tested by the replacement.
- One allocator must cover cures and the new unit. Separate allocators starting at 66
  would corrupt references despite each subsystem passing its own tests.
- Damage flush/death ordering, signed overkill and late records must survive the real
  frame loop. Preserve observed return distinctions; `ModifyUnitHealth`'s dead branch
  returns scalar 0, whereas the normal branch returns a tuple. Caller guards matter.
- Reward mutation must have one owner across 248, 258 and subsequent 235s. The existing
  fixed gold snapshot is a concrete integration hazard, not a hypothetical economy task.
- The controlled event needs non-null, source-consistent spell metadata. It is not
  authorization to invent a spell id or rewrite a hero's normal attack into type 7.

**UNKNOWN/deferred:** actual attack-command validation and hit timing; the original
dedicated server; full spell/buff/AI/fog behavior; moving minion collision parity;
overkill UI presentation beyond the exact-lethal proof; broad assist/reward branches.
No ARM64 or Ghidra work was required. Python source resolves the architecture boundary;
existing accepted native collision evidence is sufficient for this planning decision.

Implementation may claim bounded completion only when:

1. It implements the registered-state direct-action path, not direct HP edits or a kill
   hook, with source guards and explicitly rejected unsupported states.
2. One 4039 has source-derived HP and unique match-owned identity, plus the bare-unit
   release/deletion behavior. HP, event queues, rewards and allocation are transient
   match state, shared where the existing paired runtime needs them.
3. The **1226 -> 1126 -> 1026 -> 0** separate-frame sequence passes server/packet tests
   and real-client bar/state observation, with original 252/253 semantics.
4. Death pays exactly once, uses the real source/killer, true empty soldier assists,
   earned 248 gold/exp maps, source flags, 258 exp replication and later correct 235s.
5. Same-frame/overkill, guards, idempotence, teardown and stale-reference tests pass
   without weakening any accepted tolerance or expectation.
6. Existing lifecycle/static collision and inherited suite pass. Record exact counts,
   all source/data/test locks, native/live tier limits and the independent review result.
7. Live evidence, restoration and secret audit meet section 11. Document the synthetic
   trigger/placement boundary prominently. No claim of working attacks, waves, hero
   death, tower death or dedicated-server parity is made.

If a correct single target/record requires new unsupported behavior, report that
specific blocker and rescope with the owner. Do not quietly expand into waves, general
combat formulas or tower spells to finish this milestone.

## 13. Suggested independent review

Ask the reviewer to derive packets and rewards from the pinned recovered source before
reading implementation assertions. Attack especially:

- type 7 versus REAL damage, guard omission, fabricated spell context and fake triggers;
- constructor HP scaling versus absolute damage HP, exact-zero versus overkill routing,
  252 placeholder HP and frame/death/yield ordering;
- killer unit versus actor/player GUID, owner substitution, authentic empty soldier
  assists, 248 reward shapes, 258 exp and 235 reward rollback;
- allocator collisions with cures, double application/payment across peer clocks,
  delayed cursors and last-peer teardown;
- accidental tower/buff/AI/hero-respawn claims and tests that mirror implementation;
- real pre-death HP/bar evidence, tracebacks, private evidence and byte-identical cleanup.

Review the new source-contract tests and live record independently. No independent
review was performed or represented as complete during this scoping pass.

Publication checks for this pass: see [secret_audit.json](secret_audit.json). Only this
planning package and the factual committed-status correction in HANDOFF are changed.
ROADMAP, ARCHITECTURE, server operations, production code and accepted phase evidence
are unchanged. No implementation, test-suite run, device run, native work, DB operation,
commit or push was performed.
