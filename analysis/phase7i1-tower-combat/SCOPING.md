# Phase 7I-1: tower combat

Primary scoper/implementer: DeepSeek (DSH harness, Plan Mode). Frozen before production
or accepted-test edits. Baseline: `c2978b733756be38444f50cc135b680f6fcaeb47`, `main`,
initially clean. The accompanying `scope_freeze.json` pins this document, the baseline
inventory and the source evidence. Amendments must be separate addenda; this file is
never rewritten retroactively.

Recovered Python was read as text or restricted-literal data only; nothing recovered was
imported or executed as game code. No native (ARM64) work is claimed by this milestone
unless a bounded question arises, and none did during scoping.

## Objective and acceptance

Towers become authentic server-authoritative combat structures in the bounded playable
match. This follows master-scope §12 ("7I-1: attack core plus towers") and the
established 7E-1 / 7F / 7G / 7H foundations.

1. **Tower start-up.** A live tower owns its source attack spell: the `tower_atk`
   implementation creates a target-form spell, registers it in the building spell
   dictionary, installs the warn and attack triggers from `shape[0]`/`shape[1]`, and
   subscribes the guard-town `ON_ALL_DAMAGE_CALC_OVER` hook. The 7E-1 tower-spell
   ownership hook that 7E-1 left empty is populated by this path, not by a fixture.
2. **Target acquisition.** A tower recognises valid hostile units in its attack radius,
   selecting by the source order: keep a still-valid current hero target; then recent
   hate heroes that damaged an allied hero in range; then the nearest valid hero when no
   soldier is in range; soldiers by `SELECT_SOLDIER_PRIORITY` then nearest. Selectability
   requires alive, not on the wall, not `CANNOT_BE_SELECTED`/`TOWER_SELECT` immune, and
   in faction sight.
3. **Automatic attacks.** `ACTIVATE_NEED_TIME` 350 ms warm-up from the first valid target,
   cooldown `1000 / min(atk_speed, MAX_ATK_SPEED)`, one attack per cooldown, a
   smart-guided bullet notification, and arrival damage through the source
   `Action_DealDamage` path (target-bonus protos, resistance coefficient 500, tower
   stack ratio, hero damage-protection reduction before shields).
4. **Tower versus hero.** An enemy tower damages a human-controlled Captain America using
   that authoritative path. A tower-caused lethal hit runs the established 7H death,
   countdown, respawn, reward/statistics and client-synchronisation paths; no special
   tower-death code path is created.
5. **Tower damage reception.** Support legitimate incoming hero attacks against towers
   with correct eligibility (hero caster, allied-faction exclusion, alive target),
   source damage calculation (hero `phantom`/building ratio and `damage_reduce`
   convention), HP changes and state synchronisation.
6. **Tower destruction.** Tower HP can reach zero through supported combat, producing the
   source destruction lifecycle: `OnBuildingDie` spell/trigger clean-up, the 631
   tower-cure clear through the real tower spell, the 248 tower death packet, next-tick
   249, and the corresponding client-visible change.
7. **Original-client integration.** Demonstrate tower attacks, tower damage on the human,
   a tower-caused human death and respawn, and tower destruction in the original Android
   client wherever the frozen criteria require it.

All seven gates are required for milestone closure. Partial implemented/verified progress
must be labelled incomplete.

## What is explicitly NOT in 7I-1

These are master-scope distinctions, not omissions invented here:

- **prototype protector chain.** `pre_die_list` / `NO_SELECT_INVINCIBLE` ordering (tower 2
  protected until tower 1 dies) is **7I-2**. 7I-1 must not fabricate invulnerability.
- **Base destruction and natural victory.** `BUILDING_BASE` → `KILL_BASE` → 7G-1 tree ends
  the match is **7I-2**.
- **The well/fountain attacker.** `well_atk` (`BUILDING_WELL` 64) is 7I-2.
- **Soldier waves.** 7I-1 keeps `soldier_enemy_set` empty but source-complete; the
  `BD`-state defensive buff (index 2) is exercised only by its source edges.
- **Minion-wave AI, hero skill kits, jungle, bot AI, ten-human multiplayer**: 7J, 7K,
  7L, 7M, 7N.

## Source facts (CONFIRMED, read as text/literal data)

Paths resolve under `recovered-client/original/py/`; full virtual names and SHA-256 in
`source_hashes.json`.

| File | Facts used |
|---|---|
| `1a331826.py` (`building_system.py`) | `InitTowersAttackOrder`, `AddSpellForBuilding`, `InitBuildingTriggers` (warn `shape[0]`/attack `shape[1]`), `_StartGuardTown`, `_OnTownBeforeTakeDamage`, `_WarnTriggerCallback`, `_AttackTriggerCallback`, `_ModBDState`, `_ModifyBuildingDefenseAttr`, `_TryToLockHateTarget`, `_OnEnemyHeroMakeDamageInTower`, `UpdateFrame_Buildings`, `FindAttackTargetInEnemySet`, `_TowerCanSelectUnit`, `_StartCoolDown`, `_CheckCoolDown`, `StartFire`, `MissileHitCallback`, `_AddtionDamage`, `IsUnitInTowerAttackArea`, `OnBuildingDie`, `ClearTowerCure`, constants `HERO_RADIUS=7`, `DEFAULT_PRIORITY=20`, `SELECT_SOLDIER_PRIORITY`, `DAMAGE_PROTO_INDEX`, `ACTIVATE_NEED_TIME=350`, `ST_INACTIVE/ACTIVATING/FIRE` |
| `1711d7cf.py` (`tower_atk.py`) | `SpellStart` creates the target spell, sets `is_in_bd_state` False, calls `AddSpellForBuilding`, adds tower buff index 4, subscribes `ON_UNIT_DIE`/`ON_TAKE_DAMAGE`; `onLowHealth`; `_OnTakeDamage`; `_OnUnitDie` |
| `13d8d3de.py` (`tower_td_atk.py`) | Different variant (buff index 2). This map's towers resolve to `tower_atk`, so `tower_td_atk` is not used |
| `977033b8.py` (`damage_system.py`) | `_CheckCanImmune` building branch, `LimitDamage`, `DealDamage` ordering, `_CalcVictimResist`, `CalcTotalBonus`/`CalcAttackerDamage`, `DoModifyHealth`, `PackDamageData`, `DirectKill` (heroes only) |
| `0e910edd.py` (`damage_action.py`) | `Action_DealDamage` direct vs `DealDamage` routing, `_CheckCanDamage` |
| `1ca998be.py` (bullet action) | `Action_CreateSmartGuidedBullet`, `Action_CreateBullet` bullet-info contract |
| `688b555f.py` (`bullet_system.py`) | `NotifyAndCreateBullet`, `CreateCoreBullet` |
| `0861164f.py` (`bullet_notify.py`) | `NotifyCreateBullet` / `NotifyDestroyBullet` |
| `e385eb2c.py`, `a86f7b8a.py` | `ProcCommonBulletInfo` / `ProcMapperBulletInfo` / `ProcVisualBulletInfo` required fields |
| `be77493e.py` (`bullet_visual.py`) | `CreateVisualBullet` consumes the same info dict |
| `480f4d08.py` (`MapUnitSpellProto.py`) | Tower spell protos: `damage` 6-tuple, `shape` warn/attack data1, `user_defined` `(stack add_per, no-soldier reduce, ...)`, `buff_id` |
| `8f9ea8a0.py` (`MapUnitProto.py`) | Tower templates 4401/4214/4411/4417 and their `attr` `atk_speed`/`max_health`/`atk_damage`, `bd_damage_reduce`, base `base_level`, `spells`, `waypoint_id` |
| `6832c884.py` (`unit_system.py`) | `CreateServerUnit` → `InitUnitSpellComp` → `CastPassiveSpellInborn` → `tower_atk.SpellStart`; `KillUnit` building branch |
| `a5e7d797.py` (`spell_system.py`) | `CastPassiveSpellInborn` |
| `d52f40e4.py`, `cf552240.py` (`consts`, `consts2`) | `EDamageType`, `EDamageSubType`, `EUnitType`, `EUnitSubtype`, `EDamageEnhanceType`, `MAX_ATK_SPEED=6`, `RESIST_COEF=500`, `YARD_TO_METER=0.1` |

**CONFIRMED number assignments (faction 1 tower 4063 / id 23, lane 1, tier 1):**

- `attr`: `atk_speed 0.83`, `max_health 10000`, `pene_phy_percent -0.5`;
  lambda `atk_damage = 520 + 34 * int(level / 2)` → **520** at `base_level` 0;
  `phy_armor`/`mgc_resist` 200.
- Template `bd_damage_reduce` 0.0, so `_ModifyBuildingDefenseAttr` returns early and adds
  no defense modifier. The tower's own `damage_reduce` modifier is therefore whatever the
  extracted template says, and every change must be derived from the pinned table.
- Attack spell `206310` (`tower_atk`), `active=False`.
  `shape = ({'data1': 100.0}, {'data1': 80.0})`; `gdata.CalcSpellDistance` returns
  the lambda value (100 m warn / 80 m attack).
  `damage[4]` (HERO index) = `{'target_bonus': [{'power': 0.24, 'source': -50}], 'type': 1}`;
  `damage[5]` = `{'target_bonus': [{'power': 0.02, 'source': -50}], 'type': 3}`.
  `user_defined = (0.4, 0.1, 0.3, 40235.0, 40236.0, 2.0)` → stack `add_per = 0.4`,
  no-soldier reduce = 0.1. `buff_id = (205111, 205112)`.
- `pene_phy_percent -0.5`, `pene_phy = 0`, so `active_resist = (200 - 0) * -0.5 = -100`
  and `resist_reduce = -100 / (500 - (-100)) = -1/6`. Damage is therefore **increased** by
  1/6 — a real tower property, not a bug.

**INFERRED (project reconstruction policy):** the external scheduler's exact tie order;
the exact frame position of bullet arrival relative to the damage flush (the source
simulates bullets in the native mapper during the move/bullet phase before the damage
flush); and the sight query model for `IsInSightOfByFaction` on a no-fog map.

**UNKNOWN:** original dedicated-server parity; native guided-bullet flight timing and
radius; exact `mapper.IsInSightOfByFaction` height occlusion.

## Dependency analysis (the mandatory check)

| Proposed dependency | Exact mechanic requiring it | Recovered source proof | Existing support | Resolvable inside 7I-1? |
|---|---|---|---|---|
| Soldier waves (7J) | `soldier_enemy_set` non-empty changes tower selection and the defense buff | `_AttackTriggerCallback`, `FindAttackTargetInEnemySet` | None; `soldier_enemy_set` stays empty | **Not a dependency.** Master scope §12 states 7I-1 uses hero targeting only; the soldier branch stays source-complete but unreachable. Deferring removes no 7I-1 acceptance criterion |
| Buff service (`NO_SELECT_INVINCIBLE`) | Tower 2/3 protection | `InitTowersAttackOrder`, `OnBuildingDie` | None | **7I-2**, not 7I-1. Deferring protects no tower that 7I-1 must destroy |
| Guided bullet (native mapper) | Arrival timing | `Action_CreateSmartGuidedBullet`, `UpdateFrame_Bullet` | No bullet system | **Bounded in 7I-1:** emit the source `NotifyCreateBullet` and derive arrival from the source `missile` distance and speed, labelled reconstructed. Native timing stays UNKNOWN |
| Sight query | `_TowerCanSelectUnit` | `mapper.IsInSightOfByFaction` | No sight service | **Bounded in 7I-1:** tower sight is `sight_day` from the pinned building table (105 m) versus tower-to-target distance; the map is no-fog. Labelled INFERRED |
| Trigger service | Radius entry/exit sets | `AddTriggerUnit` | 7E-1 delay-show uses distance polling | **Bounded in 7I-1:** evaluate set membership per frame from authoritative positions, the established reconstruction |
| Hero death/respawn | Lethal tower damage | 7H lifecycle | **Exists and is accepted** | Reused, not rebuilt |
| Level-up | Tower `atk_speed` from level | 7G-2B `HeroAttributes` | Exists for heroes | Towers use `base_level` 0 from their own table; no hero growth is borrowed |

No 7I-1 acceptance requirement is removed by any deferral above.

## Ownership and production changes

One authoritative match clock only. Towers are evaluated inside the existing
`MatchRuntime` frame, using `CombatDamage.lock`, the existing journal, GUID allocator and
`BasicAttack`/economy/hero-lifecycle components. No second HP store, timer, clock or
delivery queue.

Planned modules:

- **New `server/combat_gateway/tower_combat.py`** — match-owned tower spell ownership,
  per-frame targeting and firing, the tower damage maths, and destruction hand-off.
- **New `server/combat_gateway/tower_data.json`** — restricted-literal extraction of the
  tower templates, spell protos, enums and constants this phase uses.
- **`building_entities.py`** — expose the tower records and the 7E-1 spell hook to the new
  module, and let destruction reuse `kill_tower` (`OnBuildingDie` shape) without a second
  death path.
- **`combat_damage.py`** — a bounded hero-versus-tower damage entry that reuses
  `_apply_health`/`_drain_deaths`; no parallel pipeline.
- **`match_runtime.py`** — one new phase slot for `UpdateFrame_Buildings` in source order,
  before the damage flush.
- **`basic_attack.py`** — accept a registered tower as a valid attack target for the
  existing human melee path.
- **`startup_data.json` regeneration is NOT required**; its tower templates are already
  source-derived (`base_level` 0 for buildings) and were re-verified during scoping.

Every changed production file gets a pin with exact before/after digest.

Packet/ordering contract: tower spell start and bullet creation precede damage; nonlethal
tower damage batches in 252, exact-lethal uses 253; tower destruction emits 248 then
next-tick 249 with the 631 cure's nested 248 and 362 in the 7E-1 accepted order.

## Verification and historical contracts

New focused tests cover: start-up and spell ownership; radius and sight edges; faction
and eligibility rejection (friendly, dead, walled, unselectable, tower-immune, different
space); target retention, hate switch and nearest-hero selection; 350 ms warm-up; cooldown
from `atk_speed`; repeated attacks; stack ratio across 0/1/2 hits; no-soldier reduction;
resistance coefficient and the negative-penetration branch; lethal tower damage running
the 7H death and respawn; hero-versus-tower damage, `turret_damage_ratio` and
`damage_reduce`; tower death, cure clear, 248/249 and idempotence; multiple towers;
simultaneous/racing events, dead and stale targets, game over and teardown.

Numeric expectations come from an independent oracle using `Fraction` over the pinned
tables; production helpers are never imported to compute expectations.

The full suite is run by a new phase-owned runner over the complete discovered tree,
including real PostgreSQL, with N1 the sole expected failure, and the accepted 7H-2
runner's five owner-approved replacements retained unchanged. All protected historical
paths and golden scenarios must stay byte-identical. **No additional supersession is
requested or authorised by this scope.** If a new correct tower behaviour makes an old
accepted assertion obsolete, work stops and a proposal is raised; the test is never
edited.

## Live plan

Reuse the phase-local copy of the 7H-1/7H-2 guest watcher, bridge, read-only observer,
113-document backup and restore tooling. Verify UI by screenshot before every meaningful
gesture; dismiss the Google chooser with Back; confirm the retained guest; never create a
credential. Fixtures, if geometry forces one, must be disclosed, narrowly bounded,
preserve entity identity and stats, and must not inject fabricated attacks, damage or
deaths.

## Exclusions and stop conditions

Excluded: `pre_die_list` protection chain and `NO_SELECT_INVINCIBLE`; base destruction and
`KILL_BASE`; `well_atk`; waves and soldier AI; hero skills; bots; ten-human multiplayer;
reconnect; UDP/KCP; N1/F2/F4; persistent settlement. These exclusions remove no gate from
the objective above.

Escalate only for a material scope/architecture change, additional accepted-contract
supersession, destructive or security-sensitive action, or a fixture that changes the
meaning of a proof. Ordinary implementation, debugging and bounded live retries continue
autonomously.
