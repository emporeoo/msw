# Phase 7I-1 independent review (Opus)

Reviewer: Claude Opus 5.5 (independent of the DeepSeek scoper/implementer). Workspace
`D:\projects\superwar`, `main` at `c2978b7`, phase uncommitted. Nothing was staged,
committed or pushed.

This file has two parts:

- **Part A: frozen original findings.** This was written before any repair and is not
  edited afterwards, except to add this note.
- **Part B: repair record, verification and verdict.** This was written after the repairs.

---

## Part A: frozen original findings (pre-repair)

### A.0 Method

I derived the expected behaviour from recovered source first. Recovered Python was read as
text only. Where the proto data was needed, I used the phase's own AST literal extractor
(`extract_tower_data.py`'s `expand`) from a scratch script; no recovered module was imported
or executed. The key sources were:

- `1a331826.py` (`building_system`)
- `1711d7cf.py` (`tower_atk`)
- `977033b8.py` (`damage_system`)
- `0e910edd.py` (`damage_action`)
- `6832c884.py` (`unit_system`)
- `7d99c710.py` (`statistic_system`)
- `0fed64ac.py` (`unit_mod` component)
- `84b05cb8.py` (`mod_data`)
- `3bf1b4b8.py` (`buff_system`)
- `9c168119.py` (`common_add_buff`)
- `480f4d08.py` (`MapUnitSpellProto`)
- `7f32f5ca.py` (`MapUnitBuffProto`)
- `3054e21d.py` (`AttrProto`)
- `d52f40e4.py` (`consts.ATTR_DICT`)

I also ran the delivered suite before touching anything (`tests-review-asdelivered.json`).
It gave 728 run, 727 successful and N1 as the only expected failure. The 7H-1, 7G-2B, 7H-2
and 7I-1 golden hashes matched the report, and 1,622 protected paths were verified. The
delivered tree therefore reproduces its own claims. Most of the findings below concern
whether those claims are true to the source.

### A.1 Findings

Severity: **H** invalidates an acceptance claim; **M** is a wrong source behaviour inside
the milestone; **L** is hygiene or labelling.

| # | Sev | Finding | Evidence |
|---|---|---|---|
| F1 | H | **Hero→tower damage (gates 5–7) is not reachable in production.** `attack_input.receive` resolves a target only through `combat.heroes`/`combat.units`, and `BasicAttack.validate` accepts only a `HeroState` or the 4039 soldier fixture. A client attack on a tower GUID is rejected. `CombatDamage.tower_victim` and `apply_tower_victim_damage` have no production caller; only tests call `TowerCombat.hero_attacks_tower` directly. Tower HP changes emit **no** 252/253, so the client could never see them either. The "integration" tier claimed for gates 5 and 6 is unit-level only. U2 says live reception "was not captured" because the attempt budget ran out, but it could not have been captured. | `attack_input.py:46-47`, `basic_attack.py:121-134`, grep of callers, `tower_combat.py:497-538` |
| F2 | H | **The tower no-soldier defence is inverted.** `_ModifyBuildingDefenseAttr(tower, soldier_in=False)` with `weak_defense_attr=True` calls `modUpdateAttr('damage_reduce', bd_damage_reduce, 'pctr', True)`. The fourth argument is `is_add`, so this **adds** the 0.7 `pctr` and `damage_reduce` becomes 0.3. It also adds `real_damage_reduce` `pctr` 1, giving REAL immunity. ADDENDUM A1-1 says this is "a remove … leaves 1.0", which is wrong. This is exactly master-scope §12's "the tower takes no-soldier-reduced damage". | `1a331826.py:856-872`, `0fed64ac.py:197` (signature), `84b05cb8.py:UpdateResult` |
| F3 | H | **Hero→tower ignores tower armour.** For a non-building attacker, `DealDamage` applies `victim.damage_reduce`, then `_CalcVictimResist(victim.phy_armor, …)` for every non-autocard victim, buildings included. Tower `phy_armor` is 200, so the factor is 5/7. The docstring claim that "the source building branch reads no resist" is false. | `977033b8.py:270-292`, `tower_combat.py:497-521` |
| F4 | M | **Guard-town reduction is inverted.** `_OnTownBeforeTakeDamage` appends `real_damage * (1 - user_defined[1])`, which is 0.9 × real, so 10% remains. The code subtracts `real_damage * 0.1`, leaving 90%. The oracle mirrors the same error, so it is circular. | `1a331826.py:318-327`, `tower_combat.py:519-520`, `tower_oracle.py:101-102` |
| F5 | M | **The opening 3-minute tower protection is ignored.** Every tower's passive list includes `common_add_buff` 205112/205113/205114, which `SpellStart`s buff 2051x01 onto the tower. That buff resolves to attr 1056 (`damage_reduce`, `pctr`) of 0.6 (top/mid) or 0.4 (bottom) for `max_duration` 180000 ms. SCOPING lists `spells` as a source fact but never resolves them. | `9c168119.py`, `7f32f5ca.py:100-115`, `3054e21d.py:125` |
| F6 | H | **Tower penetration is mis-modelled.** `modInitAttrFromProto` applies a plain attr as `'org'` with `is_add=True`, which adds it to the `ATTR_DICT` default. For `pene_phy_percent` the default is 1.0, so the effective value is 1.0 + (−0.5) = **0.5**. The code uses −0.5, which clamps active resist to 0 and ignores hero armour entirely. SCOPING's "+1/6 amplification" and the oracle's "clamps at 0" are both wrong. On Captain America (armour 79), the source main hit is `int(400·r·(1−39.5/539.5))`, not `400·r`. | `0fed64ac.py:125-147`, `84b05cb8.py:UpdateAttr`, `d52f40e4.py:6344` |
| F7 | M | **The tower's execute addition is omitted.** Spell 206310 has `spell_type` 1 (NORMAL). `is_trigger_atk` therefore defaults True and `ON_ATK_DAMAGE` fires. `MissileHitCallback` subscribed `_AddtionDamage` for hero targets, which merges `damage[5]` (REAL, 0.02 × target max HP × stack ratio) into `extra_damage_list`. U6's "needs the buff-6 path" is false. | `1a331826.py:929-961`, `977033b8.py:217-226,317`, `0e910edd.py:102-115` |
| F8 | M | **Stack buff limits are ignored.** Buff 2051001 has `max_amount` 3 and `max_duration` 3000 with a REFRESH timer, so the ratio caps at 2.2 and resets 3 s after the last hit. The code stacks without bound and never expires. | `7f32f5ca.py:84-85`, `3bf1b4b8.py:ModifyBuffAmount` |
| F9 | M | **Missile speed exists in source.** Resolved 206310 carries `missile[0] = {speed: 100.0, type: 3, …}`, as every tower attack spell does. U3's "carry no `missile` row" and the reconstructed 60 m/s are both wrong. The extractor simply did not copy the field. | resolved proto dump |
| F10 | M | **Warm-up never re-arms.** The source resets `KEY_ACTIVE` to `ST_INACTIVE` when the tower's `total_enemy_set` empties, and clears `target_unit` when that unit leaves. The code never resets either, so a tower that fired once fires on re-entry without the 350 ms warm-up. | `1a331826.py:367-371,412-418`, `tower_combat.py:277-286` |
| F11 | M | **An unselectable current target stops the tower.** The source falls through to hate heroes and then the nearest hero. The code returns `None`. | `1a331826.py:789-814`, `tower_combat.py:346-350` |
| F12 | M | **Hate-hero injection is not wired.** `_OnEnemyHeroMakeDamageInTower` (an enemy hero damaging a hero allied to the tower inside `80 + HERO_RADIUS − attacker.radius`) has no production caller. `mark_hate` also overwrites the target unconditionally, where the source only replaces a dead or non-hero target, and it skips the distance gate. Gate 2's hate claim is test-only. | `1a331826.py:554-578`, `tower_combat.py:366-369` |
| F13 | H | **U1 is mischaracterised.** For every hero victim, source `KillUnit` runs `ExtractAssistsInfo`, which hands the kill to a hero who damaged the victim inside the window. It then runs `_DeathRecord` → `statistic_system.KillHero(tower, victim, …)`. That calls `RecordKillHeroCount` (`faction_kill_info[tower faction] += 1`, victim death and combo reset, `event=[NORMAL_KILL]`) and **always emits `NotifyUIKillHeroEvent` (461) with the tower as killer**. Only the *bounty* is absent, because `_CalcGoldAndExp` returns None for a non-hero killer, so `gold_infos`/`exp_infos` are `None`, not `{}`. The code skips 461, does not increment the faction kill score, and never credits the recent hero. `is_shutdown` is hard-coded False. | `6832c884.py:724-842,1251-1279`, `7d99c710.py:121-170,214-260,322-351` |
| F14 | M | **Hero-damaged-tower state is not owned by the frame.** `apply_tower_victim_damage` computes `reduce_ratio` and discards it, and doubles the source melee reach (`2 * reach()`) as an invented tolerance. The tower death sends no tower-kill record. Master §12 places `_CalcGoldAndExp_Building`/`NotifyUIKillTowerEvent` under "Death and objective", and SCOPING neither implements nor excludes them. | `combat_damage.py:806-832` |
| F15 | L | **The implementation pins are incomplete.** `paired_match.py` and `static_world.py` changed but are absent from `implementation_pins(_v2).json`, contrary to "every changed production file gets a pin". | `implementation_pins_v2.json` |
| F16 | L | **Encoding hygiene.** A UTF-8 BOM was inserted at the top of `combat_damage.py`, and `extract_tower_data.py` has a BOM plus a literal `\r\n` inside a comment. | `git diff` line 1 |
| F17 | L | **Selectability and trigger proxies are unlabelled.** `_can_select` substitutes `immune_attack_select`/`immune_spell_select`/`no_select` for the source `CANNOT_BE_SELECTED`/`TOWER_SELECT` and adds `in_different_space`. The enemy-set radius is `80 + HERO_RADIUS` while the source trigger radius is 80, with native radius semantics UNKNOWN. Both should be labelled INFERRED. | `tower_combat.py:317-338` |
| F18 | L | **The test fixture uses separate GUID allocators.** `fixture.full_match` gives `CombatDamage` its own `RuntimeGuids()`, while production shares `lifecycle.guids`. Bullet and cast GUIDs therefore come from different allocators in tests only. | `fixture.py:51` |

### A.2 What holds (verified, pre-repair)

- **Scope boundary.** 7I-2 items (the `pre_die_list` protection chain, base kill and
  `well_atk`) were not pulled in. The soldier branch is honestly empty rather than faked.
  The 7J/7K/7M exclusions are genuine.
- **Authority.** There is one match clock, because `update_frame` runs inside
  `CombatDamage.advance` before `_flush_damage` under `combat.lock`. There is one hero HP
  store, one production GUID allocator and no socket I/O under the lock.
- **GUID derivation.** Deriving `900000 − tower_guid` for the spell GUID is acceptable. It is
  internal: the GUID is never sent to the client in this milestone. It keeps the accepted
  stream intact.
- **Layer guard.** The repair is source-correct: neither `DealDamage` nor `DoModifyHealth`
  compares structural layers. The `different_space` early return is stricter than source,
  because `DoModifyHealth` skips the space check for building attackers. That is acceptable
  as a bounded refusal but should be labelled. No other guard was loosened.
- **Warm-up, cooldown and bullet create/destroy.** `ACTIVATE_NEED_TIME` 350,
  `1000/min(atk_speed, 6)` and the create/destroy bracketing are correct.
- **Retention, then hate, then nearest.** The order is correct as an order, subject to F11
  and F12.
- **Historical integrity.** This was reproduced, as above.
- **Live run attempt-6.** The fixture moved only guid 11's x/z. The provenance shows no
  injected input, damage or death. The tower attack, the HP loss and the tower-caused
  death/respawn are the server's own. They used F6/F7-wrong numbers (400/560/720/880 where
  source gives 412/577/744/909 including the addition), but the four-hit kill and the
  8000 ms respawn are unaffected.
- **Publication.** `private/` is ignored (`.gitignore:134`). The untracked non-private files
  are tooling, JSON records and docs, and contain no credentials or device identifiers. The
  environment record documents the restored base interpreter.

### A.3 Verdict at freeze

**NOT SOUND as delivered.** Gates 5–7 are unreachable in production (F1). The tower damage
model diverges from source in both directions (F2–F8). U1 and U3 rest on incorrect source
readings (F9, F13). U1 and U2 are not acceptable as limitations in their stated form.

---

## Part B: repair record, verification and verdict

### B.1 Verdict

**SOUND WITH REQUIRED FIXES. The fixes were applied by this review and independently
verified.** After repair, every frozen gate holds at the tier stated below. Two owner
decisions remain (B.6).

### B.2 Repairs (all inside the approved 7I-1 milestone, source-derived)

As-delivered digests, for traceability:

| File | Digest |
|---|---|
| `tower_combat.py` | `0963d36c…` |
| `tower_data.json` | `2a0d5ff6…` |
| `combat_damage.py` | `c6976c7e…` |
| `basic_attack.py` | `6abda47b…` |
| `building_entities.py` | `a4055d78…` (unchanged by the review) |
| `test_phase7i1_tower.py` | `542a17b9…` |
| `golden_tower.json` | `80664569…` (kept unmodified) |

The delivered `tower_oracle.py` was edited in place without its digest being recorded
first. Its errors are described in F4 and F6.

| # | Repair | Where |
|---|---|---|
| F1 | `attack_input` resolves a live enemy tower through `CombatDamage.tower_target` → `TowerCombat.target` (a `TowerTarget` view over the building record and `BuildingEntities.hp`). `BasicAttack.validate` delegates tower eligibility to `TowerCombat.validate_hero_attack`, which checks enemy faction, alive, no `pre_die_list` (protected tier-2/3 towers are refused as 7I-2), the hero-side guards and the accepted range/at-hit tolerance. `apply_physical_damage` computes the building hit and applies it through the accepted `_apply_health`, so the client receives 252, or 253 when lethal. A lethal hit runs `on_tower_die` + 7E-1 `kill_tower`. The dead `tower_victim`/`apply_tower_victim_damage` were removed. | `attack_input.py`, `basic_attack.py`, `combat_damage.py`, `tower_combat.py` |
| F1b | **Live-found (review-2):** the client attacks from outside melee reach and expects `MoveToUnit`. The accepted 7H-2 chase now also covers a tower victim. The soldier-fixture refusal is unchanged. | `basic_attack._command` |
| F2, F5 | `damage_reduce` = `1.0 × (1 − bd 0.7) × (1 − opening pctr)` while it is active. The opening pctr is 0.6 (top/mid) or 0.4 (bottom) for 180 000 ms on the match clock. This gives 0.12 / 0.18 → 0.3. The extractor now resolves the passive `common_add_buff` buffs and the AttrProto type. | `tower_combat.damage_reduce`, `extract_tower_data.py` |
| F3 | The tower's `phy_armor` 200 applies through `_CalcVictimResist`, after `damage_reduce` and `max(.., 1)`. | `hero_hit_amount` |
| F4 | The guard-town share is `1 − user_defined[1]`, so 10 % remains. | `guard_town_reduction` |
| F6 | The effective `pene_phy_percent` is `ATTR_DICT` default 1.0 + proto −0.5 = 0.5. The default is extracted. | `TowerRow.pene_phy_percent` |
| F7 | The `_AddtionDamage` REAL `damage[5]` (0.02 × target max HP × ratio) is merged as `int(main + addition)`. `spell_type` 1 is extracted and asserted at start-up. | `tower_damage`, `_missile_hit` |
| F8 | The stack caps at `max_amount` 3 and expires 3000 ms after the last add, processed in the timer phase. | `TowerStack` |
| F9 | Bullet arrival uses the source `missile[0].speed` (100), not 60. | `_start_fire` |
| F10 | An emptied enemy set returns the tower to `ST_INACTIVE` and clears the target. `_DelayActiveTower` timers live in a list and run in the timer phase. | `_refresh_enemy_sets`, `_run_timers` |
| F10b | **Frame order** follows `CoreGameUpdateFrame`: bullets → timers → triggers → `UpdateFrame_Buildings`. A warm-up ending in a frame fires in that same frame, and the hate list is cleared for every tower with enemies. The cooldown keeps its fraction, as the source does. | `update_frame` |
| F11 | An unselectable current target falls through to hate heroes, then the nearest hero. This rests on an INFERRED `else` arm, reasoned from the decompiled `fake_hero` flow. | `_find_attack_target` |
| F12 | `_OnEnemyHeroMakeDamageInTower` is wired from `_apply_health`. It fires only for towers holding the attacker in `hero_enemy_set`, only for a damaged ally inside `80 + 7 − r` (r = native hero mapper radius 2, INFERRED), and replaces only a missing or dead current target. | `on_hero_make_damage`, `mark_hate` |
| F13 / U1 | `ExtractAssistsInfo` credit applies: the newest hero damage maker inside the window takes the kill through the accepted hero branch, and the record keeps `immediate_killer`. With no such hero, `KillHero` runs with the tower as killer: `faction_kill_info[tower] += 1`, `event [NORMAL_KILL]`, **461 emitted** (`gold_obtain_info None`), 248 with `None` infos, `is_shutdown` computed. No bounty, EXP or assist is paid, which is source-correct. | `_drain_deaths`, `_tower_kill_credit`, `_settle_tower_kill`, `apply_tower_damage` |
| F15 | `implementation_pins_v3.json` (written by `pin_review_repair.py`) pins all six changed files and both added files, including `paired_match.py`, `static_world.py` and the review's `attack_input.py`. v1/v2 are kept unmodified. The runner reads v3. | `run_tests.py` |
| F16 | BOMs removed and the literal `\r\n` comment fixed. | `combat_damage.py`, `extract_tower_data.py` |
| F19 | **Live-found (review-1, and also present in delivered attempt-6):** every `NotifyCreateBullet` raised `KeyError: 21` in the original client's `CreateVisualBullet`, so no tower bullet ever rendered. The payload is now the `EBulletData`-keyed dict that `Action_CreateSmartGuidedBullet`/`Action_CreateBullet` build. `BULLET_TYPE_SMART_GUIDED` = **3**, CONFIRMED from the ARM64 int-constant table at `0x0276b628` (`native_bullet_types.json`; read-only, hash-gated, `ExportBulletTypes.java`). The delivered value 2 is STRAIGHT. `EExplodeType.BLOCK` is 3, not 2. | `_emit_create_bullet`, extractor |

The 7I-1 contract module was rewritten: 41 tests, against 31 delivered. Each delivered
contract that encoded a misreading was replaced by a source-derived one, and every
behavioural repair above (all except the F15 pins and the F16 encoding hygiene) has a test
that fails on the delivered code. The independent oracle was rewritten
from the pinned tables; it imports no production helper.

The delivered `golden_tower.json` is kept unmodified as evidence. The repaired replay is
`golden_tower_v2.json` (4 scenarios, now including the tower-kill record and a production
client attack on a tower), SHA-256 `4c18dbce4e2dce92f884d8e5fdc994a55937f029c4ff19f10e2676ed508e1e1b`.

**No accepted test, golden or freeze was edited. No supersession was requested.** The only
historical-file changes are `attack_input.py` and the in-scope production files, none of
which are in the 1,622 protected paths.

### B.3 Verification

| Check | Result |
|---|---|
| Delivered tree (`tests-review-asdelivered.json`) | 728 / 727 / N1. Reproduces the delivered claim. |
| After the first repairs (`tests-review-repair-1.json`) | 737 / 736 / N1 |
| **Final tree (`tests-review-repair-2.json`)** | **738 run / 737 successful / N1 the only expected failure**. Zero failures, errors, skips or unexpected successes. Real PostgreSQL included. `coverage_complete`. Runner `83046532…`, pins v3 `ea7a0112…`. |
| Goldens | 7H-1 `09e26578…`, 7G-2B sealed `2df0c2db…` (15 / 1,427 frames) and 7H-2 `6a16aa90…` are byte-identical to the accepted values. 7I-1 v2 is `4c18dbce…`. |
| Historical protection | 1,622 protected paths and the five owner-approved 7H-2 replacements re-verified before and after each run. |
| Standalone module note | Running `test_phase7f2_attack` outside the runner fails `test_secondary_enemy_rejected_before_any_cast_effect`. That is expected: it is one of the five approved replacement slots, which only the runner substitutes. It is identical at HEAD. |
| Python environment | `.venv` (3.13.16 on the restored base interpreter) imports `msgpack`/`psycopg` and runs every command. The restoration is recorded in `environment-record.json`; this review did not touch the interpreter. |
| Publication (`publication_audit_review.json`) | 63 proposed paths, 0 findings, nothing staged, `private/` ignored. Re-run after the documentation edits; see B.7. |

### B.4 Original-client evidence (review runs, retained guest, MuMu 16384)

Each run used the delivered `live_driver.py` unmodified, through `live_review_driver.py`,
whose only difference is the disclosed spawn offset. The review observer
(`client_observer_review.py`) additionally samples tower 24's client-side HP. No input,
damage, death, HP or position was injected after spawn (`proof-provenance.json`).

| Run | Fixture | What the original client showed (server record + client receiver log) |
|---|---|---|
| review-1 | spawn 30 m from tower 24 | Tower hits 412/577/744/909 (main 370/518/667/815 + addition 42/59/77/94; stack 1.0/1.4/1.8/2.2). Warm-up fired at 466 in the same frame. Client HP 1728/1159/421/0. **461 received with killer 24**: the client `death_count` became 1 and the score showed 0:1. 248 with `None` infos accepted, 251, 249, and the 247 well respawn at full HP. Exposed F19: 4 × `KeyError: 21`. |
| review-2 | spawn 95 m (outside the 87 m area) | Bullet visibly rendered (purple guided beam). Exposed F1b: 35 attacks refused as "out of range; chase unsupported", tower HP 5000. |
| **review-3** | spawn 95 m, joystick walk-in | **Hero→tower reception in the original client.** The server chased (10 commands) and then 3 hits of **8** landed (`damage_reduce` 0.12, guard 0). The client's own tower 24 HP read **5000 → 4992 → 4984 → 4976**. The target panel showed 4984/5000 with a floating "8". Tower→hero 412/577/744/909, 461 with the tower as killer, 248, 247. **0 KeyError, 0 Traceback.** |

Device: every run was cleaned up (`live/device_integrity-review-{1,2,3}.json`): 113
documents, `neox.xml`, APK/OBB/native/NPK identical, retained guest unchanged, overlay
removed, client stopped. The Google chooser was dismissed with Back each time and no
account was selected.

### B.5 Assessment of U1 and U2

**U1 (tower-kill record): not an acceptable limitation as delivered, now repaired.**
The source never pays a bounty to a non-hero killer, so that part was correct. But it
always runs `KillHero`: 461 with the tower as killer, the faction kill score and the
victim statistics. It also hands the kill to a recent hero damage maker. All of this is
now implemented, unit-tested and live-proven (review-1/3).

**U2 (reception and destruction live): mostly repaired.**
- Reception was *unreachable* in production. It is now wired and CONFIRMED in the original
  client (review-3).
- Destruction is CONFIRMED at integration tier through the production input path
  (`test_lethal_hit_destroys_the_tower_in_the_accepted_order`, using a test-only HP preset
  that is disclosed in the test). The 248/362/248/249 lifecycle itself was already proven
  in the original client by 7E-1.
- Live destruction is not captured. With source numbers, a lone level-1 Captain America
  needs **625** unanswered hits in the opening 180 s, or **239** afterwards, while the tower
  kills him in about 4.6 s. That is the source's no-soldier tower design, not a server
  defect.

My recommendation is to **accept live destruction as a labelled bounded limitation**,
because every link is otherwise proven at its tier. Proving it live would need a disclosed
HP fixture, which changes the meaning of the proof: that is an owner decision (B.6).

### B.6 Outstanding owner decisions

1. **Live tower destruction.** Choose one:
   - **(a) recommended:** accept integration-tier destruction plus the 7E-1 live lifecycle
     as a labelled limitation; or
   - **(b)** authorise a disclosed tower-HP fixture (for example, starting tower 24 low) for
     one original-client destruction capture.
2. **Tower-destruction rewards and announcement.** Master §12 places
   `_CalcGoldAndExp_Building`, `statistic_system.KillTower` / `NotifyUIKillTowerEvent` and
   the building assist extraction under tower death. The frozen 7I-1 gates do not list
   them, and SCOPING neither implements nor excludes them. Decide whether they are a 7I-1
   addendum or belong to 7I-2. They are currently absent: a destroyed tower pays no gold
   and shows no kill banner.

### B.7 What still holds as INFERRED or UNKNOWN (labelled, not defects)

INFERRED:
- the sight model (`sight_day` distance);
- the `80 + HERO_RADIUS` trigger polling;
- the hero unit radius of 2 in the hate gate;
- the selectability proxies;
- straight-line bullet arrival at the source speed;
- the decompiler `else` arm (F11);
- the opening-buff clock anchored at combat tick 0;
- in-flight bullets blocked when their tower dies;
- 461 → 248 → 251 drained at the damage flush.

UNKNOWN or not modelled:
- `BuildingLevelUp` over match time (towers stay at `base_level`);
- the tier-3 opening shield `tower_passive1` (tier 3 is protected until 7I-2);
- tower low-health effects (visual only);
- original dedicated-server parity.

Publication: `publication_audit_review.json` was re-run after these documents (see the
file). `private/` (screenshots, runtime logs, native export) stays ignored. The new
`native_bullet_types.json` records only a library hash, an address and four integers.
