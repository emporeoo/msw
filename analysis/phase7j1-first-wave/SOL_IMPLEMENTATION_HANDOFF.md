# Phase 7J-1 — First Minion Wave: Sol implementation handoff

2026-10-20. Prepared by Opus (research and scoping only). This is the **single authoritative
scope and brief** for 7J-1. Evidence is in [RESEARCH.md](RESEARCH.md), derived data in
`wave_research_data.json` and `lane_geometry.json`, and open items in [unresolved.md](unresolved.md).
Project rules in [CLAUDE.md](../../CLAUDE.md) apply in full.

**Research verdict: READY FOR SOL IMPLEMENTATION.** No blocker was found. Two native
dependencies are unmeasured, but the established oracle procedure can measure both:

- chase and blocked-segment path follow;
- trigger edges.

## 0. Assignment and authority

When the owner starts this assignment, **Sol owns 7J-1 end to end as one continuous task**:
research follow-up, native measurement, implementation, tests, live original-client validation,
fixes, documentation and the final review package.

- Sol works autonomously. Research uncertainty, native discoveries, ordinary test failures,
  design revisions and repeated live attempts are Sol's to resolve. They are not reasons to
  return to the owner.
- There are no intermediate approval gates and no mandatory research-only checkpoint. The
  device-side client-native oracle (7J-0 Stage A procedure, reversible overlay) and
  original-client live runs are authorized within this scope.
- Only the genuine STOP conditions in §10 may halt execution.
- Finish **READY FOR OPUS REVIEW**, or **BLOCKED** with an evidence-backed, unavoidable reason.
  Do not manufacture success.
- No staging, commit or push. The owner performs Git actions.

## 1. Required outcome

In one online vs-computer match on `pvp_5v5_match_pre_com`, the server spawns the **source first
wave** at its source times. The wave walks its lanes server-authoritatively and meets the
opposing wave. It acquires targets, attacks with source timing and damage, and takes damage
from soldiers, towers and the human hero. It dies and pays source rewards. The unmodified
original Android client renders all of this.

Labelling requirements:

- It is a source reconstruction, never a dedicated-server parity claim.
- Every inferred mechanism is labelled INFERRED.
- Continuous waves (wave 2 onward) are explicitly out of scope (§11).

## 2. Source-backed behaviour to implement (CONFIRMED source unless marked)

### 2.1 Composition, place and time

These are exactly the 24 units in RESEARCH §2:

- Top (way 1) and bottom (way 3), per faction: melee, melee, ranged, ranged, due at
  `8000/9000/10000/11000` ms.
- Mid (way 2), per faction: the same order, due at `13000/14000/15000/16000` ms.

Unit ids: F1 side lanes 4124/4125, F1 mid 4041/4042; F2 side lanes 4122/4123, F2 mid 4039/4040.
Spawn positions and facings come from the event `pos` (x, rot, z): `rotate_y = -radians(rot)`.
Every soldier is level 0 because `cur_soldier_level` stays 0 during the first pass.

### 2.2 Spawn mechanics

Port `map_spawn_component` and `unit_system` spawn queues (RESEARCH §1) with a **`max_waves=1`
cap**. Only the first firing of events with `init_spawn_time < spawn_diff` runs, and nothing is
pushed after it. This cap is 7J-1's single bounded deviation from source scheduling. Label it,
and make it a parameter that 7J-2 removes.

- A due event is pushed in the map phase. The soldier is **created in the next frame's
  spawn-queue phase**.
- Lane queues are round-robin with the source starting index.
- Per lane per frame, `pop()` creates F2 first, then `popleft()` creates F1.
- At most one lane is served per frame.

### 2.3 Creation

Each creation is `NotifyCreateUnit` 245 to ALL, with the source argument list:

- `visible_dict` per player faction comes from the sight model (§5.6). Own faction is True;
  an enemy is visible only if eligible.
- The unit template, attributes and mods come from `MapUnitProto` level-0 lambdas, extended
  from the 7F-1 `extract_damage_data.py` template pattern.

Also on creation:

- `NotifySoldierEvent` 472 to ALL, once per `(faction, sub_type)` per match.
- `direct_kill_damage = atk_damage` (24) when a melee soldier is created.
- Immediately `MovePathPoints(full lane)`: F1 forward, F2 reversed, forward-trimmed.
- Two hostile unit triggers: sight 55, and attack 12 (melee) or 55 (ranged) with tick 100.
- The `soldier_ai` tree, which ticks once.
- The source allocates the attack trigger's id from the shared GUID stream. Mirror this only
  if it does not disturb any accepted golden (§7.4).

### 2.4 Soldier AI

Port `soldier_ai` (7d9b9e3f) node by node as Python functions, not as an interpreter, with:

- `soldier_nodes`, `ai_comp` soldier callbacks and the active/sleep deque;
- the 300 ms tick throttle and `len/5` per frame;
- the attack-set preference, priorities (soldier 30, building 40, hero 60, base 70; nearest on
  ties), hate (2000 ms; `NotifySetSoldierHateTarget` 296 to the hero's player);
- the leash (>60 from way, checked at most every 1500 ms) and lane resume via `MovePathPoints`.

The target-validity sight check uses §5.6.

### 2.5 Attack

`soldier_atk` with `AI_SOLDIER_ATK_MODE_2` = True.

- `NotifySoldierCastSpell` 127 goes to ALL on a new target or every 5th attack, carrying
  `(soldier, target, int(cool_down*100), int(anim_rate*100), magic_bullet_guid)`.
- `NotifySoldierStopCastSpell` 128 goes out when an attack is abandoned, on a move or on sleep.
- Melee: damage at the `hit` event (414/1000 animation ms, scaled by the anim rate) if the target
  is within 1.5 × 12.
- Ranged: at `missile` (256), a **core-only** smart-guided bullet (speed 60), with **no
  601/602**. Damage lands on arrival. Reuse the 7I-1 straight-line flight, which is INFERRED (U8).
- Cooldown and anim rate come from the recovered spell system (`CalcSpellAnimRate`, U9).

### 2.6 Damage

`Action_DealDamage(damage[idx])` with `idx` other 0, building 1, hero 2. The physical type and
`base 1 + power × atk_damage` give, before resistance and rounding:

| Attacker | vs soldier | vs building | vs hero |
|---|---:|---:|---:|
| Melee (atk 24) | 34.6 | 21.4 | 13 |
| Ranged (atk 60) | 61 | 52 | 31 |

Notify through the existing 252/253 batching. Apply `DirectKill` to hero-on-soldier damage
(below 20 % max HP or below the cutoff).

### 2.7 Death and rewards

Victims are soldiers killed by heroes, soldiers or towers. Port `_CalcGoldAndExp_Monster` fully:

- `SelectAroundHero` within 103: attacker faction, alive, including computer heroes.
- `ExpGoldShareProto` unit_type 4 rows by hero count.
- Last-hit kill ratio for a hero attacker; share ratio for the others.
- `GetLevelDiffExpRatio`, then the EXP pool. With no recipient, the soldier's EXP goes to
  `exp_soldier_pool[attacker faction]` and the gold is dropped. The pool bonus uses
  `hero_average_level`.
- `NotifyUnitDie` 248 with the soldier or tower as attacker, then `NotifyDelUnit` the next frame.
- Remove the triggers, the AI entry and the mover.

Level-0 values:

- melee 38 gold / 52 EXP; ranged 33 / 39;
- a lone hero last hit gets 38 / 52 × ratio;
- a soldier kill with one hero within 103 gives that hero `int(38*0.65)=24` gold and
  52 × 1.0 × ratio EXP.

### 2.8 Towers vs soldiers

Fill the 7I-1 `soldier_enemy_set`:

- `SELECT_SOLDIER_PRIORITY` (8), with the hero-first rules exactly as `FindAttackTargetInEnemySet`;
- `DAMAGE_PROTO_INDEX[sub_type]` (melee 0, ranged 1);
- remove the stack buff on a non-hero hit;
- toggle `_ModifyBuildingDefenseAttr(soldier_in)` with its `NotifyUnitMod`, and `_ModBDState`
  buff index 2;
- the guard-town reduction applies only while no soldier is present.

Soldiers can damage and destroy towers through the existing 7I-1/7I-2 destruction and reward
path. Its protection order is unchanged.

### 2.9 Heroes vs soldiers

- The human 1001 basic attack must accept any registered, live, visible enemy wave soldier as a
  target, with 7H-2-style `MoveToUnit` chase to moving soldiers.
- A soldier that kills a hero follows the hero death branch. `ExtractAssistsInfo` credits the
  most recent hero damager; otherwise there is no reward. Generalize the 7I-1 tower-kill credit
  to "non-hero killer".

## 3. Movement (generalize 7J-0)

`ai_movement.AIMovement` becomes the mover for all wave soldiers. The 4039 fixture path, its
`grant_visibility`, `create_target` and all accepted 7J-0 tests and replay stay
**byte-identical**.

| Primitive | Basis | Requirement |
|---|---|---|
| `MovePathPoints` on clear segments | 7J-0 exact model | Generalize identity and speed: `int(speed*100)`, `f32(speed)/30` per 33 ms substep; all wave-1 speeds are 22. **The 7J-0 11-case replay stays 11/11 exact.** |
| Top/bottom lanes | `lane_geometry.json`: every segment clear for both factions | Use the existing clear-segment model |
| Mid-lane blocked segments | UNKNOWN (U1) | Measure natively, then reproduce. §6.4 gives the fallback. |
| `SetTarget` chase | UNKNOWN (U2) | Measure natively, then reproduce |
| `CheckMoveLocation` / `MoveToPos` | UNKNOWN (U3) | Measure natively, then reproduce |
| `StopMove` on cast / `Action_StopAICmd` | 7J-0 C4 | Reuse |
| Several movers per frame | UNKNOWN (U6) | Follow the measured pool order; never impose a global GUID sort |
| Crowding / push-out | UNKNOWN (U7) | **Not implemented.** Overlap is allowed and documented. |

Each mover's authoritative position feeds every consumer: triggers, sight, tower sets, reward
distance, attack range and `mapper_units`.

## 4. Native evidence to collect (bounded; Sol decides the details)

Use the 7J-0 Stage A tooling pattern on the exact ARM64 client mapper in `RUN_ENV_SERVER`:

- `make_movement_probe.py` / `movement_probe.py`;
- a fresh mapper per case and the same 42 static buildings;
- a reversible overlay with a byte-identical restoration record;
- raw captures kept private.

Hash-gate every tool. Use only headless `arm64-final` `-readOnly -noanalysis` for static work;
the interactive Ghidra MCP is ARMv7 and must not be used. Recommended minimum cases:

1. Mid-lane spawn path: `MovePathPoints` from (-344,-344) over the real way-2 list. Also do the
   F2 mirror if it is not symmetric by construction.
2. `SetTarget(distance 0)` toward a stationary target 40–55 units away.
3. `SetTarget` toward a target that is itself on `MovePathPoints` (head-on lane approach).
4. `CheckMoveLocation` back to a lane point from about 60–80 units off the lane.
5. Two movers started in the same frame (record order per faction).
6. Optional: `AddGadgets` `GADGET_TRIGGER_UNIT` (r 12 and 55, tick 0/100), with
   `UpdateTrigger` enter/leave across a moving pair (U4).
7. Optional: sight with the server configuration (100/100 ms, fade 350, height 12) for a
   lane-meeting geometry, to calibrate §5.6 (U5).

Measure all fields 7J-0 measured: per-frame positions, records per faction, and frames.
Native bindings for orientation: `SetTarget 0xa17f78`, `CheckMoveLocation 0xa2246c`,
`PathFollowing 0xa18080`, `AddGadgets 0xa13234`, `UpdateTrigger 0xa214a8`, `GetTriggerInfo 0xa219d4`.
These come from the 7D-2 private binding table and must be re-verified against the ARM64 hash
before they are cited as ARM64 evidence.

## 5. Recommended modules and minimal production changes

### 5.1 New production files (authorized)

| File | Content |
|---|---|
| `server/combat_gateway/wave_data.json` | Generated projection: events (wave 1), waypoints, unit templates/stats, spells, anims, gold/EXP, share rows, priorities, constants |
| `server/combat_gateway/wave_spawn.py` | Spawn component, lane queues, creation (§2.1–2.3), `max_waves` |
| `server/combat_gateway/soldier_ai.py` | Tree, nodes, polled triggers, hate, leash, active/sleep (§2.4) |
| `server/combat_gateway/soldier_combat.py` | `soldier_atk` cast/cooldown/hit/core missile, 127/128, `Action_DealDamage` for soldier attackers (§2.5–2.6) |
| `server/combat_gateway/wave_sight.py` | Faction visibility masks for wave units and their AOI lifecycle (§5.6) |

Module names are a recommendation. Sol may restructure if the boundaries stay as clear.

### 5.2 Existing production files Sol may change for this milestone (authorized successors)

| File | Change |
|---|---|
| `ai_movement.py` | Wave identity, speed, new commands, sight-driven visibility, multi-mover order |
| `combat_damage.py` | Typed wave-soldier registry; generalized soldier death and rewards; non-hero killer credit; DirectKill cutoff. The existing fixture paths stay unchanged. |
| `match_runtime.py` | Wave phases in source frame order; enable switch |
| `tower_combat.py` | Soldier enemy sets, targeting, damage index, defence toggle |
| `basic_attack.py`, `attack_input.py` | Wave-soldier targets and chase |
| `match_economy.py` | Only if needed for `hero_average_level` / pool |
| `server.py` (and minimal session/gateway wiring) | Operator switch for live runs |
| `server/combat_gateway/README.md` | Operations for the switch |

Sol may change another existing production file only if the scoped milestone genuinely needs
it. Record each one with its reason in the pins and the REPORT. No owner approval is needed.

### 5.3 Wave enable switch (historical-integrity protection)

Waves run only when the match is constructed with waves enabled. That is the source
`SOLDIER_LINE_OPEN` analogue, passed through `MatchRuntime`/`CombatDamage` construction and an
explicit `server.py` flag for live runs. **Default off**, so every accepted golden, seal and
scenario stays byte-identical. Sol may make it default-on in production entry points only if
the full suite and every accepted golden/seal remain byte-identical. Otherwise default-on
moves to 7J-2.

### 5.4 Data extraction

Add `analysis/phase7j1-first-wave/extract_wave_data.py`: hash-gated, restricted literal only,
built on `extract_wave_research.py`. It writes `wave_data.json` deterministically. A test
asserts that regeneration reproduces the committed bytes.

### 5.5 Fail closed

Unknown unit ids, layers, factions or targets are refused with no partial mutation. A wave
match never mutates the fixture's single-target contracts, and a non-wave match never creates
wave state.

### 5.6 Visibility model (bounded, labelled)

**CONFIRMED native lifecycle (7J-0):**

- the own-faction bit is always set;
- an enemy faction gains its bit only when eligible;
- the newly visible faction receives AOI-enter `[guid,4,x,z,1]`, then the current-state WALK
  or STOP;
- the newly hidden faction receives AOI-leave `[guid,4,x,z,0]`;
- non-entitled factions receive no ordinary records;
- NEUTRAL is never sent.

**Eligibility (INFERRED, label it):**

- An enemy faction F sees a wave unit U when a live F unit (hero, wave soldier, or tower/building
  with sight) is within its sight radius of U.
- Sight radii: soldier 100; hero from the active `HeroUnitProto` (base 135, U11); building
  `sight_day`.
- Use the server's 100 ms refresh and 350 ms fade, with no height or grass occlusion
  (`is_grass_block_sight_on` False).
- The same predicate serves `visible_dict` at creation, `Soldier_InvalidTarget`'s
  `IsInSightOfByFaction` and tower selectability for soldiers.
- It is not native sight-grid parity. Calibrate it with oracle case 7 if one is run, and record
  any divergence.
- The explicit 4039 entitlement remains fixture-only. There is no unconditional broadcast.

## 6. Implementation order and dependencies

1. **Entry and runner.** Record `implementation-entry.json`: HEAD, clean index, DB state.
   - Write `preflight.py` and `run_tests.py` for 7J-1. They must re-verify the 7J-0 entry-protected
     paths (1,886), the 7J-0 freeze, pins v9 and its two authorized successors, plus every
     inherited EQ-1/7I-2/7H-2/7I-1 contract. The 7J-0 HEAD lock is not used: it refuses at
     `7810efd` (U12).
   - Load modules under phase-unique names, the module-shadowing lesson from 7J-0.
   - Run the baseline. The expected result is the 7J-0 total, **826 run / 825 successful / N1**.
     Explain any difference before changing anything.
2. **Data:** `extract_wave_data.py` → `wave_data.json`, with tests.
3. **Native oracle** (§4) → `native_wave_oracle.json`, a tracked summary with raw data private.
4. **Movement generalization**, then replay: the 7J-0 11 cases exact, plus each new case.
5. **Sight model and spawn/creation** (switch off by default) → frame-level integration tests.
6. **Soldier AI and triggers.**
7. **Soldier combat, damage, death and rewards** (combat_damage generalization).
8. **Towers vs soldiers.**
9. **Hero vs soldier** (attack, chase, DirectKill) and **soldier vs hero** (death credit).
10. **Full-wave deterministic golden.** This is a new 7J-1-owned seal of a headless first-wave
    match from spawn to the end of the first engagements. It is reproduced twice byte-identically.
11. **Full suite**, then **live proof** (§8), then docs, pins, audits and the review package.

### 6.4 Fallback rules (pre-authorized; not STOPs)

- **Exactness.** Target exact replay, as 7J-0 achieved, for each new deterministic single-unit
  oracle case. If a new primitive's residual remains after a bounded, documented audit like
  7J-0's `stage_a_audit.md`:
  - implement the closest source-consistent model;
  - record the residual per case;
  - label the primitive INFERRED;
  - proceed.

  The existing 11-case exactness is never relaxed.
- **Mid lane.** If native blocked-segment path following cannot be established or reproduced,
  mid-lane spawns are excluded from 7J-1. Record the evidence for this single permitted
  reduction. Top and bottom lanes (16 soldiers) must then be complete. Do not route around the
  tower with an invented pathfinder presented as native.
- **Sight.** If the client does not reveal an enemy unit created hidden (U10), diagnose the
  receiver before changing anything. A source-shaped correction is acceptable. Revealing every
  wave unit unconditionally is not acceptable.

## 7. Test plan and historical integrity

### 7.1 Runner and history

- The 7J-1 runner is the authoritative full suite. Use fresh labels. Never run an older runner.
- All accepted tests, goldens, seals, pins, frozen files, the 7J-0 evidence and every protected
  historical path stay byte-identical.
- New tests live in `analysis/phase7j1-first-wave/tests/`.
- N1 is the only expected failure. Any other failure, error, skip, exclusion or unexpected
  success is a regression.
- Report exact counts and what was not rerun.
- Use the real retained PostgreSQL: start it without reset, and return it to its entry state.

### 7.2 Independent oracles, not built from production helpers

The new tests must cover:

- **Data:** extractor determinism; the composition and due-time table; level-0 stats; reward
  rows; active == base for the used spell/anim rows.
- **Spawn:**
  - due-frame push and next-frame creation;
  - lane round-robin and F2-then-F1 order;
  - 245 bytes (independent packer) with a correct `visible_dict`;
  - 472 once per `(faction, sub_type)`; the `direct_kill_damage` update;
  - the `max_waves=1` cap: nothing at 38 s or later; the 30–33 s mid events are not fired.
- **Movement:**
  - the 7J-0 replay is 11/11 exact and unchanged;
  - each new oracle case replays exactly (or with a documented residual, §6.4);
  - WALK speed 2200; trim; death, OVER and teardown removal;
  - cross-match isolation.
- **Sight:**
  - AOI-enter precedes the refresh; leave; own faction always; no neutral output;
  - no wave record for a non-entitled faction;
  - the fixture entitlement is unchanged.
- **AI:** node-level tests for priority, tie-break, attack-set preference, hate start and
  expiry with 296, the leash, active/sleep, the 300 ms throttle and `len/5`, and trigger enter/leave.
- **Combat:**
  - cooldown and anim-rate derivation;
  - melee hit at the scaled 414 and the 1.5 × range check;
  - ranged missile with no 601/602, damage on arrival;
  - damage per index;
  - 127/128 cadence (new target, every 5th, stop cases);
  - DirectKill.
- **Rewards:**
  - lone hero last hit (38/52 × ratio);
  - two-hero sharing with a computer ally within 103;
  - soldier kill with the human within 103 (24 gold);
  - no hero → pool, and a later pool bonus;
  - a tower killing a soldier;
  - a hero killed by a soldier (credit, no-reward case);
  - 248 frames with soldier/tower attackers.
- **Towers:** soldier priority over heroes; hero hate override; the defence toggle and its
  NotifyUnitMod; index 0/1; stack-buff removal.
- **Lifecycle:** death mid-walk, mid-cast and mid-missile; the triggers, AI, mover and pending
  missiles are cleared; OVER freezes the wave; teardown; two concurrent matches isolated.
- **Switch off:** all accepted goldens/seals are byte-identical; a 180 s non-wave match produces
  no 6/127/128/472 records and no wave GUIDs.
- **Golden:** the full first-wave seal (§6 step 10).

### 7.3 Pins

`implementation_pins_vN.json` lists every new/changed production and phase file, the
superseded originals' hashes, and the reason for each change.

### 7.4 GUIDs

Wave creation consumes GUIDs only in wave-enabled matches. Non-wave GUID streams stay unchanged.

## 8. Live original-client verification

Follow the 7J-0 completion procedure:

- a fresh device backup;
- the established reversible overlays and pass-through observer, with nothing synthesized;
- the PvE Easy online path and the retained guest;
- the server started with waves enabled;
- screen recording plus client samples;
- byte-identical restoration of 113 documents/configs/packages/NPKs, and the guest unchanged;
- the DB returned to its entry state.

The human may reach a lane with genuine rocker input. A disclosed staged hero start near a lane
is also allowed, as in 7J-0; disclose it either way. The live gates:

| Gate | Criterion |
|---|---|
| L1 Spawn | Own-faction soldiers appear at the source spawn points at the source times (±1 frame relative to the server trace) in at least one observed lane, and walk the lane: at least 10 distinct client positions per observed soldier over at least 3 s, with run/idle animation. |
| L2 Enemy reveal | At least one enemy soldier created hidden to faction 1 becomes visible through AOI-enter plus a current-state record when it enters sight, then walks visibly. |
| L3 Engagement | The opposing waves engage: 127 attack loops render, HP bars drop through 252, and at least one soldier dies to a soldier (248, then `NotifyDelUnit`). |
| L4 Human last hit | The human kills at least one enemy wave soldier. The receiver gold/EXP delta equals the source formula exactly. |
| L5 Shared reward | At least one soldier dies to a non-hero while the human is within 103. The receiver shows the source share (for example +24 gold for a melee soldier). If it does not occur naturally across attempts, prove it at integration tier and say so. |
| L6 Health | Zero Python tracebacks, observer errors, or receiver/notify exceptions after wave start (time-located scan, as in the 7J-0 review). |
| L7 Integrity | Restoration, guest, DB and gateway shutdown records all pass. |

Towers attacking soldiers, soldiers attacking the human, and mid-lane behaviour are live gates
when observed. Otherwise they are integration-tier, explicitly labelled. Keep the raw video and
logs private and git-ignored. Record hashes.

## 9. Evidence locations and source hashes

- Recovered sources and full SHA-256: `analysis/phase7j1-first-wave/source_hashes.json`
  (38 entries: data tables, updater decodes and every cited code module).
- Derived data: `wave_research_data.json`. Lane geometry: `lane_geometry.json`.
  Entry state: `research-entry.json`.
- ARM64 image `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`. Use headless
  `arm64-final` only.
- 7J-0 assets to reuse:
  - `analysis/phase7j0-native-movement/` `movement_probe.py`, `make_movement_probe.py`, `replay_movement.py`;
  - `native_movement_oracle.json` (hash `4cb8d21a…`);
  - `SIGHT_FINDINGS_2026-10-20.md`, `live_driver_movement.py`, the `live/` observer, `preserve_completion.py`.
- 7I-1 tower model: `tower_combat.py` and `analysis/phase7i1-tower-combat/unresolved.md` U5 (polled triggers).
- 7F-1 template extraction: `analysis/phase7f1-direct-damage/extract_damage_data.py`.
- Open questions: `unresolved.md` U1–U14.

## 10. Genuine STOP conditions (only these)

Stop and finish BLOCKED, with evidence, only if one of these holds:

1. Completing 7J-1 would require changing an accepted test, golden, seal, pin, frozen 7J-0 file
   or protected historical path, and no byte-preserving design exists. A versioned successor
   would need the owner. Write `CONTRACT_CONFLICT.md` and stop.
2. It would require executing recovered client code, modifying the APK/OBB/NPK/native library,
   client-side authority, packet spoofing or an emulated-native execution architecture.
3. The original client systematically rejects or crashes on a required wave packet, and no
   source-shaped correction exists after a documented diagnosis.
4. Device restoration or guest integrity fails and cannot be repaired. Or the retained DB would
   need a reset.
5. Delivering a visible first wave would provably require a fundamental scope change. One
   example is complete native sight-grid parity before any enemy unit can be shown.

Anything else is an ordinary technical problem for Sol to solve. That includes residuals,
failed attempts, flaky setup and unexpected native values (explain them, as CLAUDE.md requires).

## 11. Deferred (not 7J-1)

- **7J-2:**
  - wave 2 and later (the `max_waves` cap is removed), soldier level/speed scaling,
    `soldier_enhance`;
  - super/special/baigui soldiers, super-minion triggers, kill-boss and replace events;
  - crowding/push-out, performance at scale and default-on waves if not done here.
- **7M:** computer-hero AI. Computer heroes stay stationary, but they are valid targets and
  reward recipients when in range.
- **Elsewhere:** 7K hero kit, 7L jungle, EQ-2.
- **Not in scope at all:** full sight/AOI/fog parity, greedy pathfinding, reconnect, UDP/KCP,
  matchmaking, F2 WAN backpressure, N1/F4, D1–D3, and dedicated-server parity (never claimed).

## 12. Completion deliverables

All of these go in `analysis/phase7j1-first-wave/`:

- `REPORT.md` and `REVIEW_PACKAGE.md`;
- an updated `unresolved.md` and `checkpoints/`;
- the oracle and replay records, pins, test records, live and integrity records;
- a publication/secret audit.

At completion, rewrite HANDOFF.md's current state in place, including the stale 7J-0
commit status, and update the ROADMAP 7J-1 row. Touch `server/combat_gateway/README.md` only
for the new operational switch. Finish **READY FOR OPUS REVIEW** or **BLOCKED**.
