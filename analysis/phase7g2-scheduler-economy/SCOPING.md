# Phase 7G-2 scoping: match scheduler, passive economy, regen and level-up

2026-10-17. Scoping and architecture only. No production code, test, accepted
evidence, device, database or native state was changed. Nothing was staged,
committed or pushed.

Evidence labels:

- **CONFIRMED** means read directly in recovered client Python/data or in accepted
  project code/evidence. It never means original dedicated-server parity.
- **INFERRED** is a reasoned reconstruction policy.
- **UNKNOWN** is unresolved.

Recovered Python was read as text. Data rows came from the project's AST literal
reader (`analysis/phase7c7-pre228-startup/extract_pregame_data.py` `table()`). No
recovered module was imported or executed. Cited sources are hash-pinned in
`source_hashes.json`, and the derived rows are in `derived_economy.json`.

---

## 1. Preflight and baseline

| Check | Result |
|---|---|
| Branch / HEAD | `main` at `4e78ff37e4c6b532255c2cb6f19efdc85fc85a7e` ("Complete Phase 7G-1 match-end lifecycle") |
| Pushed | `origin/main` equals HEAD after fetch |
| Working tree | Clean before this pass |
| 7G-1 closure | REPORT and FINAL_REVIEW present; SOUND WITH REQUIRED FIXES, R1–R5 applied, bounded-complete |
| Canonical docs read | CLAUDE, HANDOFF, ROADMAP, ARCHITECTURE, README, both gateway READMEs, master SCOPING, 7G-1 REPORT/FINAL_REVIEW |

**Preflight passed.** One stale fact was found: HANDOFF and ROADMAP still said
"owner decision on committing and pushing 7G-1". 7G-1 is committed and pushed at
`4e78ff3`. Only that fact and the next action were corrected (§28).

Accepted implementation inspected: `gameplay_start.py`, `frame_loop.py`,
`sync.py`, `paired_match.py`, `combat_damage.py`, `basic_attack.py`,
`match_end.py`, `gateway.py` (poll, update, match-end and teardown paths),
`static_world.py` (match object creation), `attack_input.py`, `movement.py`
(input) and the accepted tests that assert gold, EXP or level.

---

## 2. Exact 7G-2 completion target

7G-2 is complete when all of the following hold:

1. **One match-owned advancement path.** Each match has exactly one
   `MatchRuntime` that owns the match frame clock and runs every match-global
   timed phase once per match frame, in a documented source-derived order. This
   does not depend on which session polls or how many sessions exist.
2. **Passive gold.** Source `UpdateFrame_HeroSalary` gold, from `MapSalaryProto`
   row 1, goes to every hero (alive or dead), is visible through the source 235
   sync, and stops at OVER.
3. **Passive EXP.** Source salary EXP, from row 2, goes to every hero below level
   18 through source `AddUnitExp`, with one 366 `NotifyAllUnitSalaryExp` per
   payout.
4. **Hero level-up.** It follows the `ExpConfigProto.exp_per_lv` thresholds and
   source `UnitLvlUp`. That means the `HeroUnitProto.lv` growth lambdas through
   the source attribute model, the max-HP/mana triggers, 262 `NotifyUnitLevel`,
   261 combined mods, average level and spell-point bookkeeping with 92 to the
   owning human.
5. **Passive regen.** Source `UpdateFrame_UnitHealthRegen` and
   `UpdateFrame_HeroResourceRegen` run in the 500 ms (third) phase, with
   source clamps and no notification (the source passes `is_notify=False`).
6. **No regressions.** Existing movement, lifecycle, 7F-1/7F-2 damage and attack,
   7G-1 surrender/OVER/shutdown/results/hall return and the paired lost-hall
   teardown all pass, and the full suite passes with N1 as the only expected
   failure.
7. **Live proof.** One original client shows 235 gold rising at the derived
   tick, salary EXP, and at least one natural level-up, with byte-identical
   restore.

Not in the target: the unit-level timer for towers/monsters (§20), the
spell-upgrade request handler (§12), and anything in §20.

---

## 3. Current architecture diagnosis

CONFIRMED from accepted code:

- **Time lives in the session, not the match.** Every `GameplayStart` owns its own
  `FrameLoop`, `Sync` accumulator and `session.startup.current_tick/total_tick`.
  In paired mode both loops share the start origin (`PairedMatch.gameplay_clock`),
  so their frame grids agree, but there are still two clocks.
- **Shared state is advanced idempotently, not by one owner.**
  `CombatDamage.advance`, `BuildingEntities.advance` and `MatchEnd.advance` ignore
  `now <= self.tick`. In paired mode, whichever session reaches frame N first
  advances the shared state for that frame (`PairedMatch.update_lifecycle`). The
  later session's call becomes a no-op. This prevents double-advance today, but:
  - **the simulation's owner is "whoever polls first"**;
  - **per-frame inputs to shared phases come from the calling session.**
    `delta_ms` for `attacks.advance` is that session's frame delta.
    `update_lifecycle` reads peer positions out of other gateways' `Movement`
    objects under `PairedMatch.lock`.
  - **The 235 sync is per session.** Each session emits its own 235 from its own
    accumulator. Source emits one `NotifyAll` from the match 1000 ms phase.
  - **Coarse locking.** In paired mode `GameplayStart.update` holds
    `PairedMatch.lock` around the whole simulation, then `combat.lock` inside it.
- **Catch-up.** `FrameLoop.advance` replays at most 5 frames. The rest of the
  backlog is dropped from per-frame work but is still added to `total_tick`.
  `Sync.accumulator` is capped at 1000, so a stall emits one 235. That is safe for
  clock-only sync, but **it would lose salary time** if economy reused it.
- **There is no `Match` object in single mode.** The de facto match root is
  `CombatDamage`. It owns the RLock, which `BasicAttack` and `MatchEnd` share, plus
  `match_end`, `attacks` and the GUID allocator. It is created in
  `StaticWorld.init_combat` (single) or `PairedMatch.bind_combat` (paired).
- **Several assumptions are pinned to level 1.** 7F-1/7F-2 code assumes level 1
  everywhere:
  - `BasicAttack.validate` requires `level == 1`, the pinned `attack_damage
    100.0`/`attack_speed 1.001`, and module-constant `INTERVAL/COOLDOWN/RATE`;
  - `CombatDamage._reward_state` requires every hero at level 1 and raises
    `'hero level transition is unsupported'` before EXP would reach 180.

**Biggest architectural risk.** Two things change at once: who advances the
simulation, and adding economy. Salary changes every hero's gold, EXP and level
from 39 s onward. That invalidates the level-1 guards above at 89 s, and may
change frame sequences that accepted tests pin (§17). Making the scheduler move
behaviour-identical first is the main reason to split (§23).

---

## 4. Current timed-system inventory

| System | Current owner | Caller | Time base | Session-driven | Move into match scheduler now? | Migration risk |
|---|---|---|---|---|---|---|
| Gameplay start clock (`FrameLoop`, `total_tick`) | `GameplayStart` per session | `gateway.update_gameplay` via `poll` (10 ms) | Monotonic ms → 15 Hz grid, `frame*1000//15` | Yes | **Yes** (one per match) | Medium: every accepted gameplay test goes through it |
| Intro layers (1 s/7 s `NotifySetParentTile`) | `GameplayStart.intro_layers` | Per-frame `_update` | `total_tick` | Yes | **Yes**, as an owner lane (§6) | Medium: N1 and peer-layer tests |
| Human movement (`Movement.update` via `attacks.update_movement`) | Session `Movement`, under `combat.lock` | Per-frame `_update` | Frame delta | Yes | **Yes**, as an owner lane | Medium-high: 7C-8/7C-9 replication |
| Fountain (well speed 261, Quanshui) | `GameplayStart.fountain` | Per-frame `_update` | `total_tick` | Yes | **Yes**, as an owner lane | Low |
| Building lifecycle (delay-show, cure, release, 249) | `BuildingEntities` (shared in paired) | `_update` / `PairedMatch.update_lifecycle` | Match tick, idempotent | Indirectly | **Yes**, as a phase | Low |
| Collision/static mapper | Session `Movement.mapper` | Movement only | — | — | No (no timer) | — |
| Attack command/repeat/animation (`BasicAttack.advance`) | Match `CombatDamage.attacks` | `CombatDamage.advance` | `combat.tick`, plus the caller's `delta_ms` | Indirectly | **Yes**, inside the combat phase | Medium: 7F-2 timing tests |
| Scheduled direct damage (7F-1 analysis fixture) | `CombatDamage.scheduled` | `CombatDamage.advance` | `due <= now` | Indirectly | Yes, inside the combat phase | Low |
| Damage flush 252, hit FX 58, death drain 258/248, next-tick 249 | `CombatDamage` | `CombatDamage.advance` | Per frame | Indirectly | Yes; split into source sub-phases in 7G-2B | Medium: event order |
| Surrender poll/team/game-over deadlines | Match `MatchEnd` (`combat.lock`) | `_update`, plus gateway pending path | `>=` deadlines on match tick | Indirectly | **Yes**, as a phase | Low: tests pin semantics, not the caller |
| OVER shutdown (+3000) | `MatchEnd` | `_update`, or `gateway.poll` when no session | `now - loop.start_ms` | Partly | Yes; `poll` keeps calling `runtime.advance_to` | Low |
| Paired update exclusion | `PairedMatch.lock` around `GameplayStart.update` | Each session | — | Yes | **Replaced** by the runtime lock | Medium: R1 tests |
| 235 tick sync | `Sync` per session | Per-frame `_update` | Session accumulator, capped 1000 | Yes | **Yes**, as a 1000 ms match phase | Medium: test pinning (§17) |
| Gameplay ping/pong 801/802 | `Sync.receive` | Receive path | Client values | Request/response | **No**: per-session reply, no timer | None |
| Paired replication queue flush | `PairedMatch.flush` | `gateway.poll` | — | Yes | No: send-path fix only (§8) | Low |
| Hall teardown callbacks | Owner inbox (`PairedMatch.post`) | Teardown | — | — | No | None |

---

## 5. Recovered-source derivation

### 5.1 Frame loop (CONFIRMED, `gcore/combat_update.py`)

`CoreGameUpdate(delta, cur_tick)` dispatches by status. PLAYING calls
`CoreGameUpdateFrame(delta)`. OVER waits for `shutdown_battle_tick <= cur_tick`,
then calls `CombatGameShutdown`.

`CoreGameUpdateFrame` order:

1. Return immediately if `is_gameover` (or paused).
2. `frame_index += 1`; `total_tick_time += delta`.
3. `move_system.UpdateFrame` (AI movement); bullets.
4. `timer_mgr.UpdateFrame_TimerMgr(total)`.
5. Commands, triggers, AI, summons, spawn queue, buildings, anim, map components,
   `damage_system.UpdateFrame_Damage`.
6. 500 ms phase 1 (from total ≥ 100): `UpdateFrame_UnitReborn`.
7. 500 ms phase 2 (from total ≥ 200): `UpdateFrame_HeroCombatStatus`.
8. 500 ms phase 3 (from total ≥ 300): `UpdateFrame_Events`, then **if `IS_SYNC`:
   `UpdateFrame_UnitHealthRegen`, `UpdateFrame_HeroResourceRegen`**.
9. 1000 ms phase: sfx expiry, poison, gaming MVP, hero interact, then **if
   `IS_SYNC`: `UpdateFrame_HeroSalary(delta_1000, total, AddUnitsSalaryExp,
   AddUnitGold)`**, then `UpdateFrame_UnitLevel()`, then
   **`NotifyAll('NotifyTickTimeSync', total, SyncGoldPer5Sec(), False, multi)`**.
10. `UpdateFrame_NotifyCreateHitFx` (58).
11. `mod_system.UpdateFrame_NotifyUnitMod` (one combined 261).
12. `UpdateFrame_CheckUnitDeath`.

Each phase accumulator adds the frame `delta`. When it reaches `>= period`, the
phase runs with the **accumulated** delta and the accumulator is **reset to 0,
with no carry**.

Human rocker movement is **not** in `CoreGameUpdateFrame`. It is a separate entry
point, `CoreGameMovementUpdate_Interpolation`, which iterates every human actor
and sends one `NotifyAll('NotifyPosToAllList', …)` with all of them. Its call
cadence relative to `CoreGameUpdate` is decided by the unrecovered external host:
**UNKNOWN**.

### 5.2 `IS_SYNC`

`combat_env.IS_SYNC = is_sync_mode` (CONFIRMED). For an online match the client
deletes `core_env` and runs only `visual_env` with `IS_SYNC=True`
(`visual_main.PostInitSync*`). That the server's `core_env.IS_SYNC` is True for
online matches is **INFERRED**, but strongly: otherwise no side would pay salary,
and the client's sync-mode salary path deliberately returns early (§5.3).

### 5.3 Client readers (CONFIRMED, `gvisual/visual_update.py`, `unit_notify.py`)

- In sync mode the client **predicts HP and resource regen locally** (its own
  500 ms visual accumulator calls the same `UnitSystem` regen functions on visual
  units). Server regen emits no notification. The client converges on server
  values only through other HP/mana messages.
- `UpdateHeroSalary` **returns immediately when `IS_SYNC`**. Client gold comes only
  from the 235 sync list, and client EXP only from 366/258/262.
- 366 `NotifyAllUnitSalaryExp(units, exps, total_exps)` sets EXP per unit and
  refreshes the EXP bar.
- 262 `NotifyUnitLevel` has wire parameters
  `(guid, lv, fake_level, exp, health, max_health, mana)`. The client sets level,
  fake level, EXP, HP, max HP and mana, plays the level-up SFX
  (`EFixFightSfxId.HERO_LEVEL_UP`), and refreshes the HP, resource, level and EXP UI.
- 261 `NotifyCombineUnitMod`: per-attribute `org` or `(org, calc)` in ×1000
  integers (`mod_data.PackNotifyData`). `fountain.py` already emits this shape.
- 92 `NotifySpellLvState(unit, spell_lv, need_upgrade[, update_spell_infos])`
  updates the client's spell levels and the upgrade buttons for the main unit.
- Units inside lists serialize as `ExtType(43, str(guid))` through the default
  msgpack hook (`lib/msgpack/bson_msgpack.msgpackext`). So 366 carries a list of
  unit refs.

### 5.4 Notifications and opcodes (CONFIRMED, `both/opcode.py`)

235 TickTimeSync · 255 UnitHealth · 256 UnitMana · 257 UnitResource ·
258 UnitExp · 261 CombineUnitMod · 262 UnitLevel · 366 AllUnitSalaryExp ·
92 SpellLvState · 124 NotifyUpgradeSpell (client→server request).

### 5.5 Dependence on unrecovered services

The **UNKNOWN** items are the external host's scheduler: `CoreGameUpdate`
frequency, the order relative to movement interpolation, and tie order. One more
host-side value matters: `core_env.start_salary_tick` is initialized to −1 and
never assigned in recovered Python, so the external host might set it. It affects
only `UpdateFrame_UnitLevel`, which is out of scope. Salary, EXP, level-up and
regen need **no** external service and **no** native code.

---

## 6. Scheduler ownership design

### 6.1 The answer

**`MatchRuntime` owns the authoritative match tick.** There is exactly one per
match, in a new module `server/combat_gateway/match_runtime.py`. It is created
when the match's `CombatDamage` is created: in `StaticWorld.init_combat` for
single mode and in `PairedMatch.bind_combat` for the shared paired match. It is
reachable as `combat.runtime`, and each session holds only a reference to it
plus its own journal cursor.

`MatchRuntime` owns:

- the **only** `FrameLoop` for the match. Its origin is the match gameplay start:
  the single session's start, or `PairedMatch.gameplay_ms` as today;
- `frame_index`, `total_tick`, the per-phase accumulators (`500_1`, `500_2`,
  `500_3`, `1000`) and the lag lump (§7);
- an ordered, explicit phase list (§6.3);
- **owner lanes**: one per bound human unit, keyed by unit GUID, registered by
  that human's session. A lane holds that hero's `Movement`, intro layers and
  fountain;
- the **match journal**: an append-only list of
  `(frame_index, scope, name, frame)`. Scope is `ALL`, `FACTION(f)` or
  `RECIPIENT(unit_guid)`;
- per-match economy state (copied salary tables, phase accumulators) and the
  closed flag.

Sessions own their socket, their input decoding, their journal cursor, and the
per-session ping/pong reply. **Sessions never advance simulation.** They call
`runtime.advance_to(now_ms)`, which is idempotent and exactly-once per frame, then
drain their cursor. That makes any session, or the gateway's pending-OVER poll, a
**driver**. A driver supplies "now". It does not own time or ordering.

### 6.2 Why this is not "whoever polls first"

The frames computed for wall time `t` are a pure function of: the match origin;
`t`; and the inputs already accepted into the runtime, in arrival order under the
runtime lock. Any driver calling `advance_to(t)` produces the same frames, the
same phase order and the same journal. A driver that loses the race sees the
frames already run and only drains them. More connected sessions add drivers,
not frames, so **the simulation rate cannot increase with client count**.

Lanes make each human's movement a per-frame step run **by the runtime** for every
bound human, in ascending unit-GUID order. It is no longer run by the owning
thread. Positions used by match phases therefore come from the same frame for
every human, whichever thread drives.

### 6.3 Per-frame order

For each match frame (source order CONFIRMED where cited; the lane position is
INFERRED):

1. **Time advance:** `frame_index += 1`, `total_tick += delta`. If the match is
   already OVER, only step 11 runs (CONFIRMED: `is_gameover` returns first).
2. **Owner lanes** (INFERRED position): for each bound human in GUID order,
   intro layer transition, movement step (`attacks.update_movement`), then
   fountain. Lane output is journaled with scope `RECIPIENT(owner)`, so existing
   paired replication is unchanged (§8).

   Rationale: source human movement is a separate host call. Running it first
   keeps today's single-session order (movement before lifecycle/combat), and it
   is the order every accepted single-session test already exercises.
3. **Match-end timers:** `MatchEnd.advance(total_tick)`, covering surrender polls,
   237 and 230. If this frame reaches game over, the frame stops here.

   Rationale (INFERRED): surrender is a `yield_mgr` coroutine. Coroutine resumption
   sits at source step 4 (`timer_mgr`, before damage); 7G-1 placed it at frame
   start, and that is retained.
4. **Lifecycle:** `BuildingEntities.advance(total_tick, heroes)`, then its events
   (source: buildings phase).
5. **Combat damage sub-phase:** pending deletes (249), scheduled 7F-1 damage,
   `attacks.advance(delta)`, then the 252 flush. This corresponds to source
   commands, anim and damage.
6. **500 ms phases** (500_1 and 500_2 are reserved and empty in 7G-2), then
   **500_3: regen** (7G-2B).
7. **1000 ms phase: salary gold/EXP with level-ups** (7G-2B), then
   **235 `NotifyTickTimeSync`** with the post-salary gold rows. The unit-level
   timer slot is reserved, not implemented.
8. **Hit FX flush** (58).
9. **Combined mod flush** (261) for level-up attribute changes (7G-2B).
10. **Death drain** (258/248), using the same reward code generalized in 7G-2B.
11. **OVER shutdown deadline** check (`>=`), only once game over has happened.
12. **Journal append** happens inline as each step emits, so the journal order is
    exactly the generation order above.

In **7G-2A**, steps 5, 8 and 10 remain the single existing `CombatDamage.advance`
call, and step 7 is only the moved 235. The order must reproduce today's
single-session frame sequence byte for byte (§13 gate A1). 7G-2B splits
`CombatDamage.advance` into `advance_damage` and `finish_frame`. The existing
`advance()` stays as a wrapper that calls both, so accepted direct callers keep
identical behaviour.

**Ordering deviation, INFERRED:** today the 235 is emitted after the frame's
combat events, but source emits it before hit FX and deaths. 7G-2A keeps the
current position. 7G-2B moves it to the source position, **unless** an accepted
test pins the old position; then the old position is kept and labelled. The
client handles 235 independently, because it is an absolute-value sync.

### 6.4 Future multiplayer (Phase 8) constraints honoured

No API assumes one or two humans, one session per simulation, allied-only humans
or a single callback target:

- lanes are keyed by unit GUID for any number of humans on any faction;
- journal scopes cover `ALL`, `FACTION` and `RECIPIENT`;
- drivers are an unbounded set;
- the runtime never calls into a gateway (sends are pulled by owners).

The only paired-specific code left is `PairedMatch`'s hall/peer bookkeeping and
the replicated-message queue. Phase 8 can retire that queue by switching lane
outputs to scope `ALL`, which is the source `NotifyAll` shape. A dedicated driver
thread can later call the same `advance_to`; nothing in 7G-2 requires it. **No
Phase 8 feature is added.**

---

## 7. Timing and catch-up semantics

| Property | Definition |
|---|---|
| Time source | `time.monotonic_ns() // 1_000_000` read by the driver. Tests inject integers. |
| Monotonicity | `advance_to(now)` with `now <=` the runtime's last-seen time is a **no-op**, not an error. The per-session `FrameLoop` raised "frame clock regressed", but two driver threads can read the clock in one order and acquire the lock in the other, so a stale read must be harmless. A `now` before the origin is still rejected. |
| Model | **Fixed-step 15 Hz frames** on the existing integer grid `total = frame*1000//15` (project policy, carried; original cadence UNKNOWN). **Elapsed-delta phase accumulators** inside frames, as in source (`>=` period, reset to 0, no carry). |
| 15 Hz relationship | 15 frames = exactly 1000 ms, so the 1000 ms phase fires at every whole second. The 500 ms phases fire every 533/534 ms with that accumulated delta. Regen is proportional to the delta, so the rate is exact. |
| Catch-up | Up to 5 frames are replayed individually (existing `FrameLoop` bound, unchanged). Older backlog is collapsed into **one lag lump** applied before the replayed frames. The lump advances `total_tick`, `MatchEnd`/lifecycle deadlines and **all phase accumulators by the full lumped ms**. Each phase fires at most once, with its full accumulated delta, which is exactly what source does for one large `delta_time`. Movement, animation and attack timing consume only replayed frames, as today (accepted 7C-8/7F-2 policy). |
| Max catch-up bound | 6 phase iterations per `advance_to` call, whatever the stall length. Salary stays proportional (a 10 s stall pays 10 s of salary once), and only **one** salary change point is consumed per call, as in source `_CalcAddExpAndGoldPerSec`. |
| Deadlines | Shutdown `>=` (source `shutdown_battle_tick > cur → return`). Salary change points use strict `>`. Phase periods `>=`. Phase start thresholds are total ≥ 100/200/300. |
| Zero delta | `advance_to(last)` does nothing. A frame always has delta 66 or 67. |
| OVER/frozen | After game over, no lane, phase, salary, regen or 235 runs. `total_tick` freezes at `over_tick` (as today). Journals already queued still drain. Only the shutdown deadline is evaluated. |
| Shutdown | Unchanged 7G-1 semantics: `MatchEnd` owns the deadline. With no session, `gateway.poll` keeps driving it through `runtime.advance_to(now)`. `runtime.close()` runs from `CombatDamage.close` / `PairedMatch.release_ended_match`. After close, `advance_to` returns without effect and cursors are invalid. |
| Fresh match | A new `MatchRuntime` per allocation. Salary change-point lists are **deep-copied per match**, because source pops them. No module-level mutable state. |
| Paired / two clients | Each session's poll is a driver. At most one advances a given frame. Both drain the same journal through their own cursors. |
| Zero clients / disconnect | Before OVER, the existing policy is unchanged: when no paired gateway remains (or the single session closes), combat and the runtime are closed. A paired peer that disconnects has its lane unregistered (movement closed, `MatchEnd.offline`). Its hero **keeps receiving salary**, matching source `GetAllHeroes`, which includes reborn-pending heroes and has no online check. |
| One peer thread gone | The survivor's poll drives the runtime. The departed lane is unregistered by `disconnect_gateway`. The R1 teardown barrier is unchanged. |

---

## 8. Lock, thread and send-isolation model (F2)

### 8.1 Rule

> Simulation and state mutation happen only under the match runtime lock.
> Network sends happen only from the owning session's thread, after mutation,
> outside every match/combat/paired lock, by draining that session's
> journal cursor.

### 8.2 Locks

- **Runtime lock = the existing `combat.lock` RLock.** `BasicAttack` and `MatchEnd`
  already share it. `MatchRuntime` adopts it, so there is no new lock and no new
  ordering.
- **`PairedMatch.lock`** keeps hall/peer bookkeeping only: registry, departed set,
  pending replication queues, teardown barrier. **Lock order:** `PairedMatch.lock`
  may be held when acquiring the runtime lock, never the reverse.
- `GameplayStart.update` no longer holds `PairedMatch.lock` around simulation.
  `PairedMatch.update_lifecycle` is removed from the frame path: lifecycle runs as
  a runtime phase, and positions come from the runtime's lanes.

### 8.3 Existing violations and cross-thread writes found (CONFIRMED by code reading)

| # | Location | Issue | 7G-2 action |
|---|---|---|---|
| S1 | `PairedMatch.flush` | `gateway.send_local` (blocking `sendall`, 2 s timeout) runs **inside `with self.lock`**: socket I/O under the paired lock | **Fix in 7G-2A**: pop the deliverable frames under the lock, send after release, and keep the 256-frame failure rule |
| S2 | `GameplayStart.update` (paired) | Holds `PairedMatch.lock` across the whole simulation | Replaced by runtime lock (7G-2A) |
| S3 | `GameplayStart._update` intro layers | `movement.set_grid` and `movement.x/z` written outside `combat.lock` (inside `PairedMatch.lock` in paired mode) | Moves into the lane under the runtime lock (7G-2A) |
| S4 | `PairedMatch.update_lifecycle` | Reads other gateways' `Movement` objects | Removed; positions come from runtime lanes (7G-2A) |
| S5 | `CombatGateway.report_match_end` | Assigns `peer.ending` on another gateway from the reporting thread (7G-1 review N4, GIL-atomic) | **Quarantine in 7G-2A**: set it from the owner inbox callback that already exists |
| S6 | `Movement.receive` | Writes `movement.direction` on the owner thread outside any lock. Today only that owner's thread reads it; once a lane can be stepped by another driver thread, it is a cross-thread write | **7G-2A**: apply input under the runtime lock (or enqueue it for the next frame; source `cmd_system` processes queued commands in the frame) |
| S7 | `send_local` blocking `sendall` | WAN backpressure | Carried F2 remainder to 7N (unchanged) |

Already compliant (CONFIRMED): `update_gameplay` sends after `update` returns;
`shutdown_ended_match` and the hall callbacks go through owner inboxes and send
outside locks; `MatchEnd.frames_since` and `CombatDamage.frames_since` copy under
lock.

No event bus is introduced. The journal is a list plus integer cursors, the same
pattern as today's three journals.

### 8.4 Journal compatibility

`CombatDamage.events`, `BuildingEntities` events and `MatchEnd.events`, together
with their `frames_since`, stay intact for accepted tests. The runtime copies
each subsystem's new events into the match journal as each phase completes.
Sessions read only the match journal. Journal growth is about 2 entries/s from
235+366, which is negligible; compaction belongs to 7J/7N.

---

## 9. Passive gold specification

Source: `unit_system.InitGoldExpPerSec`, `_CalcAddExpAndGoldPerSec`,
`UpdateFrame_HeroSalary`, `AddUnitGold`, `unit_comp.unitAddGold`;
`MapSalaryProto`; `MapRuleProto`; `MapInfoProto['pvp_5v5_match_pre_com']`.

| Item | Value | Label |
|---|---|---|
| Rule chain | `sync_5v5_basic_com` → `sync_1v1` → `editor`. No `salary_gold`, `salary_exp`, `init_lv` or `gaming_settlement_salary` on any row | CONFIRMED rows; inheritance expansion as accepted in earlier phases (reader) |
| Row | `MapSalaryProto[1]`: `init_val 300, source_type 'gold', time_point (30, 480), val_per_sec (3, 4)` | CONFIRMED |
| Change points | `[30000 + 8000, 480000]` ms. Only the first point gets `combat_vx_time 8000`, because `combat_vx == 1 == COMBAT_5V5_VX` | CONFIRMED |
| Start | The rate is 0 until a 1000 ms phase sees `total > 38000`. The first payout is at **total 39000: +3.0 gold** | CONFIRMED arithmetic on the project 15 Hz grid |
| Cadence | Each 1000 ms phase, `gold += gold_per_msec × delta_1000` (exactly 1000 at 15 Hz) | CONFIRMED |
| Amount | 3 gold/s from 39000; 4 gold/s from the phase at **481000** | CONFIRMED |
| Units | Float gold. 235 carries `int(gold*100)`, `int(total_gold*100)` and the two bounty fields | CONFIRMED |
| Recipients | `GetAllHeroes()`: every hero, human and computer, **including dead/reborn-pending** heroes. No online, alive or faction filter | CONFIRMED |
| Distance bonus | `val_per_sec_dis` is absent from row 1, so `gold_dis_2 = 0`: no distance branch | CONFIRMED |
| Cap/rounding | No cap. No rounding at add time (`unitAddGold` adds the float). Rounding only in the 235 `int(x*100)` | CONFIRMED |
| Statistics | `statisticGold(gold, SALARY)` per hero; total_gold rises, so the 7G-1 result `g` rises | CONFIRMED; result field already reads `total_gold` |
| Bounty | Salary does not touch `cur_shangjin_gold` (only soldier/monster sources do) | CONFIRMED |
| Freeze | No payout once OVER (`CoreGameUpdateFrame` returns) | CONFIRMED |
| Newbie ratio | 1.0 | CONFIRMED (initialized 1.0; no assignment on this path) |
| Example | Gold 366 at 60000; 453 at 89000; 726 at 180000 (`derived_economy.json`) | Arithmetic |

---

## 10. Passive EXP specification

Source: `MapSalaryProto[2]`, `exp_system.AddUnitsSalaryExp`/`AddUnitExp`,
`combat_env.GetLvExp`, `ExpConfigProto`.

| Item | Value | Label |
|---|---|---|
| Row | `MapSalaryProto[2]`: `init_val 0, 'exp', time_point (30, 60, 240, 360, 600), val_per_sec (3, 4, 5, 6, 7)` | CONFIRMED |
| Change points | `[38000, 60000, 240000, 360000, 600000]` (only the first gets +8000) | CONFIRMED |
| Start / cadence | First payout at total **39000: +3.0 EXP**, then each 1000 ms phase | CONFIRMED arithmetic |
| Rates | 3/s, then 4/s from 61000, 5/s from 241000, 6/s from 361000, 7/s from 601000 | CONFIRMED |
| Recipients | All heroes from `GetAllHeroes()` (including dead), skipping `lv >= 18` or `lock_exp` | CONFIRMED |
| Notification | `AddUnitExp(..., is_salary_exp=True)` sends **no 258**. After all heroes are processed, **one 366** `NotifyAllUnitSalaryExp(units, exps, total_exps)` goes to everyone | CONFIRMED |
| Distance branch | `exp_dis_2 = 0` (no `val_per_sec_dis`). The source reuses the loop's last `dis_2` for EXP, a quirk with no effect here | CONFIRMED |
| Kill/lane EXP | Separate source paths (`_CalcGoldAndExp_*`). Out of 7G-2 except where the existing 4039 kill must stay correct after level-up (§12.4) | CONFIRMED separation |
| Map modifiers | `exp_key_list` absent, so `exp_per_lv` / `reborn_time_pvp` / `base_kill_exp` | CONFIRMED |
| Level timeline | Level 2 at **89000** (EXP 182 → remainder 2); level 3 at **161000** (exactly 290 → remainder 0) | Arithmetic |

---

## 11. Regen specification

Source: `unit_system.UpdateFrame_UnitHealthRegen` / `UpdateFrame_HeroResourceRegen`,
`mod_system.ModifyUnitHealth/Mana/Resource`, `HeroUnitProto.attr/lv`,
`MapUnitProto`.

| Item | Rule | Label |
|---|---|---|
| Phase | 500_3, accumulating from total ≥ 300. First fire at **800** (delta 534), then every 533/534 ms | CONFIRMED arithmetic |
| HP amount | `health_regen × delta/5000`, clamped to `max_health − death_energy − health` | CONFIRMED |
| HP skip | `health_regen == 0`, dead, already at the cap, or a `NO_REGEN` buff (no buff system exists, so never) | CONFIRMED |
| HP scope | **All units** with nonzero `health_regen`. On this map that is heroes (1001 → 27/5 s at L1) and monster templates only (type 6; jungle is out of scope). The 4039 soldier, towers and bases have no regen attribute | CONFIRMED (`MapUnitProto` scan) |
| Resource | Heroes only. Skip if dead or `res_type == 0`. MANA (1): `mana_regen` toward `max_mana`. Other types: `res_regen` toward `max_res` | CONFIRMED |
| Hero resource types | 1001 Captain America `res_type 0`, so **no resource regen**. 1002, 1004 and 1018 use MANA. 1013 uses ENERGY (`res_regen 50`, `max_res 200`) | CONFIRMED |
| Notifications | **None.** Regen uses `is_notify=False`; the client predicts regen locally | CONFIRMED |
| Events | `ModifyUnitResource` publishes `ON_RESOURCE_CHANGE`/`ON_MAX_RESOURCE`. There are no subscribers in the current runtime (no passives/buffs) | CONFIRMED source; INFERRED none needed now |
| Level scaling | Through `lv` growth of `health_regen`/`mana_regen` (§12) | CONFIRMED |
| Combat-state modifiers | None in these functions | CONFIRMED |
| Fountain/well bonus | A separate system (`UpdateMainUnitBuffRegen`, Quanshui buff). **Out of scope** | CONFIRMED separate |

**Important limit (CONFIRMED in accepted state):** every hero starts at full HP,
mana and resource, and nothing in the current runtime reduces a hero's HP or
mana. There is no hero damage before 7H-1/7I-1 and no spell cost before 7K.
Level-up raises current HP/mana by the max delta (§12), so heroes stay full.
**Regen is therefore a functional no-op in live play during 7G-2.** It can be
proven only at source/test tier, by placing a hero below max in a test. Live
proof that regen "happens" is not available authentically.

---

## 12. Level-up specification

Source: `exp_system.AddUnitExp`/`UnitLvlUp`/`AddSpellPoint`,
`mod_system.ModUnitAttr`, `mod_comp.modUpdateAttrWrapper`/`modParseAttrType`,
`mod_data.UpdateResult`/`PackNotifyData`, `attr_trigger._ModUnitAttr_MaxHealth`/
`MaxMana`/`AtkSpeed`, `math_util.CalcValueFromLambda`,
`spell_comp.spellLearnFromProto`/`spellRefreshCanUpgrade`,
`spell_system.OnNotifyUpgradeSpell`.

### 12.1 Thresholds

- **Per level, not cumulative.** `need = exp_per_lv[lv]`. While `exp >= need`:
  `exp -= need`, `lv += 1`, then `UnitLvlUp`. The loop allows several levels from
  one grant (CONFIRMED).
- Table `exp_per_lv[1..18]`: 180, 290, 400, 510, 620, 730, 840, 950, 1060, 1170,
  1280, 1390, 1500, 1610, 1720, 1830, 1940, 2050.
- **Max level `UNIT_MAX_LEVEL = 18`.** When the level reaches 18:
  `total_exp -= exp; exp = need_exp(18)`. After that, `AddUnitExp` returns early.
  This is a source quirk, kept.
- Initial level is 1 (`init_lv` absent), and EXP starts at 0.

### 12.2 Stat growth (CONFIRMED)

On reaching level `L`, `UnitLvlUp` evaluates every key in the hero's `lv` proto as
`lambda level: c × (0.7025 + 0.0175 × (2L − 3))`. `CalcValueFromLambda` passes the
new `unit.lv`. The result is **added** to the attribute field named by
`modParseAttrType`: `_pct` → `pct`, otherwise `org`.

Captain America coefficients `c`:

| Attribute | `c` |
|---|---|
| atk_damage | 9 |
| atk_speed_pct | 0.01 |
| health_regen | 2.4 |
| mana_regen | 0.6 |
| max_health | 254 |
| max_mana | 45 |
| mgc_resist | 6 |
| phy_armor | 13 |

All five hero templates are in `derived_economy.json`.

Effective value follows `mod_data.UpdateResult`:
`(org + val) × (1 + pct)`, plus pctr/extra/min terms, which are unused here.

**Captain America at level 2** (factor 0.72): max HP +182.88, attack +6.48,
attack-speed pct +0.0072, so attack speed = 0.65 × 1.5472 = 1.00568.

### 12.3 HP and resource on level-up (CONFIRMED)

- `_ModUnitAttr_MaxHealth`: when max HP rises (not equipment), current HP rises by
  the **same delta** through `ModifyUnitHealth(diff)` with notify, giving a **255**
  to all.
- `_ModUnitAttr_MaxMana`: likewise for mana, with a **256** to all.
- `_ModUnitAttr_AtkSpeed`: a pending atk1 cooldown is **rescaled** by
  `old_cd/new_cd`.
- Every modified attribute is queued for the frame's single **261**.
- `UnitLvlUp(is_notify=True)` then sends **262**
  `(guid, lv, fake_level, exp, health, max_health, mana)` to all, publishes
  `ON_UNIT_LV_UP` (there are no 1001 subscribers in the pinned
  `meiguoduizhang_*` scripts), and runs `AddSpellPoint`.
- `CalcAverageLevel` updates the overall and per-faction averages.

The order of 255 and 256 within one level-up follows Python 2 dict iteration of
the `lv` dict: **UNKNOWN**, and harmless because both carry absolute values.
Several heroes level on the same salary frame (all ten get the same salary), so
expect ten 262s, ten 255s, nine 256s (all except res_type-0 Captain America) and
one combined 261 on that frame.

### 12.4 Required generalization of 7F level-1 assumptions (in scope, minimal)

Salary levels **every** hero by 89 s. Two changes are therefore required to keep
the accepted 7F-2 attack working (regression gate):

1. **Hero attribute model.** `HeroState` gains source attribute mods (`org/val/pct`)
   initialized from `HeroUnitProto.attr`, with `max_health`, `max_mana`,
   `atk_damage`, `atk_speed`, `health_regen`, `mana_regen`, `res_regen` and
   `max_res` derived from them. `BasicAttack` derives `INTERVAL`, `COOLDOWN` and
   `RATE` from the **caster's current `atk_speed` per cast**, using the 7F-2
   formulas unchanged. The level-1 inputs must reproduce today's exact constants
   (1.001, 999, 0.9099…). The `level == 1` and pinned attack/speed guards become
   "matches the authoritative attribute model". All other 7F-2 guards stay.
2. **Kill EXP through `AddUnitExp`.** The soldier reward path (`_drain_deaths`)
   drops the `'hero level transition'` guard and the all-heroes-level-1 guard.
   It applies source `GetLevelDiffExpRatio` (`ExpBonusProto` by enemy average
   level difference) and `_GetExpPoolBonus`. The pool is CONFIRMED to stay 0 on
   this path, because it is filled only when no hero shares the kill. Then it
   calls the shared `AddUnitExp`, which sends 258 when the level is unchanged or
   the level-up notifications otherwise.

   This is source-backed, bounded and needed because levels diverge as soon as
   the human earns kill EXP. Multi-recipient soldier rewards, assists, support
   equipment and the other unsupported-reward guards stay fail-closed.

### 12.5 Spell points and unlocks

- Source `spellLearnFromProto` sets `spell_point = lv`, so a level-1 hero has 1
  point. `AddSpellPoint` adds 1 per level, refreshes `spell_need_upgrade`
  (slots whose next `need_lv <= lv`), and sends **92 `NotifyOne` to the human
  owner**. Computer heroes call `aiHeroLearnSpell`.
- The client upgrade button sends **124 `NotifyUpgradeSpell(unit, slot)`**. The
  server `OnNotifyUpgradeSpell` then mutates spell levels and points and replies
  with 92 to all. On first learn it also touches spell amount timers and the
  ultra notification, which is casting-resource state.

**Scope decision.** 7G-2B implements server-owned `spell_point`,
`spell_lv_dict`, `spell_up_lv` and `spell_need_upgrade` bookkeeping for humans,
and sends **92 on level-up**, because that is part of the source level-up notify
path. **Handling 124 is deferred to 7K** (skills), because its first-learn branch
enters cast-resource state. Until then 124 is recorded unapplied, the
same as other unsupported notifies. Computer-hero `aiHeroLearnSpell` is AI and
deferred to 7M.

This is server-authoritative state whose only visible effect today is the
upgrade-button presentation, because skills cannot be cast. The level-1
client's current upgrade-button state is **UNKNOWN** and must be observed at
implementation preflight (§15.4).

### 12.6 Client-visible minimum

262 (level, EXP, HP/max/mana, plus level-up SFX), 261 (stats), 255/256
(HP/mana deltas), 366 (salary EXP bar), 235 (gold), and 92 to the owner.

---

## 13. Client notification and sync requirements

| Event | Opcode | Scope | When | Phase |
|---|---|---|---|---|
| Gold sync | 235 `(total, [[guid, g*100, tg*100, sj*100, esj*100]…], False, 1)` | ALL | Every 1000 ms phase, after salary | 7G-2A (moved), 7G-2B (content) |
| Salary EXP | 366 `([unit refs], [exp], [total_exp])` | ALL | Every payout once EXP rate > 0 | 7G-2B |
| Level | 262 `(guid, lv, fake_level, exp, health, max_health, mana)` | ALL | Per level gained | 7G-2B |
| HP delta | 255 `(unit, health, play_anim)` | ALL | Max-HP increase | 7G-2B |
| Mana delta | 256 `(unit, mana)` | ALL | Max-mana increase (mana heroes) | 7G-2B |
| Stats | 261 `[[guid, [[attr_code, org or (org, calc)]…]]…]` | ALL | Mod flush in the level-up frame | 7G-2B |
| Spell state | 92 `(unit, spell_lv, need_upgrade)` | RECIPIENT(human owner) | Per level gained | 7G-2B |
| Kill EXP | 258 `(unit, exp, total_exp)` | ALL | Kill without a level change (existing) | Unchanged, now via `AddUnitExp` |

The exact `PackParms` of 255/256/92 and `fake_level` semantics must be derived at
implementation from `unit_notify.py`/`spell_notify.py`, using the existing
literal-extraction pattern. Those packers were not needed for this scope's
decision.

---

## 14. Migration plan

**7G-2A: authoritative scheduler, behaviour-preserving.**

1. Record **golden replay traces** from the *current* code before any production
   edit. Script single-session and paired scenarios, using an injected clock,
   through `GameplayStart.update` and the paired harness: movement, intro layers,
   fountain, delay-show/cure, 7F-1 scheduled damage, 7F-2 organic attack to kill,
   surrender to OVER to shutdown, stall/catch-up, and peer disconnect. Store the
   per-session frame name/hex sequences under `analysis/phase7g2-…/checkpoints/`.
2. Add `MatchRuntime`: one `FrameLoop`, lanes, phase list, journal, monotonic
   no-op and lag lump. Create it in `init_combat`/`bind_combat` and close it on
   teardown.
3. Move per-frame work from `GameplayStart._update` into lanes and phases. Move
   235 to the 1000 ms phase with the same accumulator semantics (including a
   single 235 after a stall). `GameplayStart.update` becomes
   `runtime.advance_to(now)`, then drain the cursor.
4. Remove the frame-path use of `PairedMatch.update_lifecycle`. Replace S2–S6
   (§8.3). Fix S1.
5. Gate: all accepted tests pass unchanged, and golden traces are byte-identical
   for single-session scenarios. For paired scenarios the multiset per session is
   identical, and order is identical within each frame. Paired frame interleaving
   across sessions is allowed to change only where the old code depended on poll
   order, and every such difference must be listed.

**7G-2B: economy, regen, level-up.**

6. Add a `match_economy_data.json` extractor (hash-pinned, AST literal reader)
   covering the salary rows, rule defaults, `exp_per_lv`, hero `attr`/`lv` text
   (lambdas evaluated by a restricted arithmetic evaluator of the single
   `c*(a+b*(2*level-3))` form, which rejects anything else), `ExpBonusProto`, spell
   slot `need_lv`, and the opcode/packer shapes.
7. Hero attribute model and level-scaled attack derivation (§12.4.1). The level-1
   equivalence test must pass first.
8. Passive gold, then 235 content.
9. Passive EXP plus `AddUnitExp`/`UnitLvlUp` and level-up notifications. Kill EXP
   routed through `AddUnitExp` (§12.4.2).
10. Regen (500_3 phase).
11. Spell-point bookkeeping plus 92.
12. Split `CombatDamage.advance` into source sub-phases, keeping the wrapper, and
    move 235 to its source position subject to §6.3.
13. Focused live proof (§16), full regression, independent review.

Challenge to the suggested order: **regen moves after level-up**, because
regen's only live relevance comes through level-scaled `health_regen` and the
max-HP trigger. **The attribute model moves before economy**, because salary
makes the level-1 attack guards fail at 89 s, so that dependency is real.

---

## 15. Automated test plan

All new tests live in new files. Accepted test files are not edited. A new phase
runner `analysis/phase7g2-scheduler-economy/run_tests.py` pins earlier test and
evidence hashes, following the 7G-1 pattern.

### 15.1 Scheduler (7G-2A)

- One session advances; frame and total ticks match the 15 Hz grid.
- Two sessions calling `advance_to` with the same `now` run one frame set. Each
  phase counter is incremented once per frame.
- Concurrent drivers from two threads, with random interleaving and a barrier:
  the journal is identical to a single-driver run, with no duplicate frame index.
- Stale `now` from a racing thread is a no-op, not an error.
- Delayed poll of 3 frames replays exactly 3 frames. Large delta (60 s) gives 5
  replayed frames plus a lump; the 1000 ms phase fires once; `total_tick` is
  exact.
- Exact boundaries: the 1000 ms phase does not fire at frame 933 and fires at
  frame 1000; 500_3 does not fire at frame 733 and first fires at frame 800.
- Zero delta does nothing.
- OVER freeze: no lane, phase or 235 after `over_tick`; queued events drain; the
  shutdown deadline fires at `>=`.
- Shutdown/release: `advance_to` after `close()` is inert; cursors are rejected.
- A second match gets a fresh runtime, fresh copied change points and empty
  journals, and no object is shared with match 1.
- Disconnected peer: its lane is gone, the survivor still drives, the peer's hero
  stops moving, and match phases continue.
- One peer's hall thread gone (R1 scenarios) still tears down once.
- Golden-trace equivalence (§14 step 5).
- F2: a sending stub that blocks while the test asserts the runtime lock and
  `PairedMatch.lock` are free (S1); no socket call happens under either lock.

### 15.2 Passive gold (7G-2B)

- Zero at 38000 and at the 38999 boundary; +3.0 at 39000.
- Cadence 3/s; switch to 4/s at 481000 (not 480000).
- Multiple intervals; delayed catch-up (a stall of N s pays N×rate once and
  consumes one change point).
- A dead or offline hero still paid; computer heroes paid.
- Two drivers give one payment.
- No payment after OVER.
- 235 rows reflect `int(gold*100)`.
- 7G-1 result `g` reflects salary.

### 15.3 Passive EXP and level-up (7G-2B)

- The same boundary, cadence and catch-up coverage as gold.
- Exact threshold crossing at 89000: level 2, remainder 2.
- Multi-level crossing from one large grant.
- Max-level clamp and the quirk at 18.
- Dead hero receives EXP.
- No duplicate from two drivers.
- 366 shape (unit refs, floats), and no 258 for salary.
- 262 argument shape.
- 255/256/261 emitted once per level, and 92 only to the owner.
- Stat deltas for all five templates against the lambdas.
- Current HP rises by the max-HP delta.
- Attack cooldown rescale when atk_speed changes mid-cooldown.
- Average level.

### 15.4 Regen (7G-2B)

- Partial HP gains `health_regen×delta/5000`; full clamp; `death_energy` cap.
- Dead hero skipped; res_type 0 skipped.
- Mana and energy heroes.
- Delayed catch-up is proportional.
- No duplicate from two drivers; no notification emitted.

### 15.5 Regression

- All accepted combat, dev and persistence tests are unchanged.
- The 7F-2 organic attack sequence is identical at level 1. A new test kills the
  4039 at level 2 and level 3, with correct level-diff EXP and source timing.
- Movement, lifecycle and paired replication.
- 7G-1 surrender/result/hall teardown, including the four R1 tests.
- DB rows unchanged.

---

## 16. Live proof plan

**One original client, one run.** The stock 180 s combat window is enough:
gold at 39 s, level 2 at 89 s and level 3 at 161 s. No proof-duration driver
change is needed.

1. Preflight: verify the observer and restore set as in 7G-1. Before the
   economy-enabled build is used, record the level-1 skill-upgrade button state
   on the current build (§12.5 UNKNOWN).
2. Enter match 6 normally. Move the hero, without attacking.
3. Observe:
   - the 235 gold row at total 38000 (unchanged 300) and at 39000 (303);
   - the HUD gold rises;
   - 366 from 39000, and the EXP bar moves;
   - 262/261/255 for all heroes at 89000; the level-up SFX and level 2 in the HUD;
   - the 92 upgrade-state change for the owner;
   - level 3 at 161000;
   - client log free of receiver errors.
4. Optional, only if the opt-in 7F-2 fixture driver is reused: one attack/kill
   after level 2. This proves the generalized attack and level-diff EXP live.
   Otherwise it stays test tier.
5. Regen: **not live-provable** (§11). Record the server snapshot showing HP and
   resources clamped at max with zero regen-induced changes. Claim regen at
   source/test tier only.
6. Restore byte-identically and record integrity (documents, config, package,
   guest, DB).

A two-client run is **not required**. Double-grant safety is a deterministic
property proven by the threaded and multi-driver tests. A paired run would only
add fan-out evidence, and the owner may request it. This is not a Phase 7
integration run.

---

## 17. Risks and blockers

| Risk | Severity | Mitigation |
|---|---|---|
| Accepted tests that pin frame sequences or gold/EXP over horizons ≥ 39 s (for example `test_sync` 235 bytes, `test_phase7g1_match_end` jumps to 434000, 7F tests asserting gold 300/EXP 0) might observe salary. Accepted tests cannot be edited | **High** | 7G-2A is behaviour-preserving, with no economy. 7G-2B preflight runs the accepted suite with economy enabled and lists every affected assertion. **Stop condition**: if any accepted assertion contradicts source salary, stop and ask the owner to approve a recorded supersession. No silent edits, and no economy-disable flag made only to keep tests green |
| Multi-driver clock races | Medium | Monotonic no-op rule (§7) and threaded tests |
| Paired cross-session frame interleaving changes | Medium | Golden traces; differences listed; R1 tests |
| Level-up invalidates the 7F level-1 guards | High (certain at 89 s) | §12.4 in 7G-2B before salary |
| `ExpBonusProto`/level-diff details | Low-medium | Data-derived; tests at L1–L3 |
| Intra-frame 235 position | Low | §6.3 rule |
| Python 2 dict order of `lv` keys | Low | Absolute values; labelled UNKNOWN |
| Skill-upgrade UI expectation | Low-medium | 92 sent, 124 deferred, live pre-check |
| Regen unobservable live | Certain | Claimed at test tier only |
| 2.2 result score | Low | `CalcHeroScore` uses level only in the AFK penalty (≥ 5 below average), which salary cannot produce. Recheck when hero kills exist (7H-1) |
| Original scheduler cadence/ties | Certain (UNKNOWN) | 15 Hz recorded, as in every phase |

No blocker was found.

---

## 18. Native questions

**None.** Salary, EXP, level-up, attribute mods, regen and the frame order are
pure recovered Python and data. No ARM64 or ARMv7 work is needed, and none was
started. The only UNKNOWNs (host scheduler cadence, ties, `start_salary_tick`)
lie in the unrecovered external host, not in `libclient.so`.

---

## 19. CONFIRMED / INFERRED / UNKNOWN

**CONFIRMED** (recovered source/data, accepted code):

- `CoreGameUpdateFrame` order and phase gating, including `IS_SYNC` on regen and
  salary, 235 in the 1000 ms phase, and accumulators that reset without carry.
- Human movement is a separate host entry point.
- Salary rows 1 and 2, the rule-chain defaults, `combat_vx_time` on the first
  point only, the strict `>` switch, one change point per call, all heroes
  including dead, no gold cap.
- `exp_per_lv` table; per-level thresholds; max level 18 and its quirk.
- Level-up attribute lambdas and their evaluation at the new level; max-HP/mana
  triggers that add the delta.
- 262/261/255/256/366/92/124 shapes at the handler level; unit ExtType 43 in lists.
- Regen formulas, clamps and no notify; client-side regen prediction; client
  salary disabled in sync mode.
- Captain America has `res_type 0`; the 4039 soldier, towers and bases have no regen.
- Every hero starts full; nothing reduces hero HP or mana today.
- Per-session clocks, idempotent shared advance, the paired coarse lock, and the
  `PairedMatch.flush` send under lock (S1).
- 7F level-1 guards that salary will trip.

**INFERRED** (reconstruction policy):

- Server `IS_SYNC=True` online.
- Lane position (movement first) and match-end at frame start.
- Lag-lump catch-up and the 5-frame replay bound.
- Monotonic no-op for stale drivers.
- 235 intra-frame position rule.
- Kill-EXP generalization as the minimal correct extension.
- Deferring 124 and computer-hero spell learning.
- No event subscribers needed while passives and buffs are absent.

**UNKNOWN:**

- Original dedicated-server and host scheduler cadence, tie order, and the
  movement-versus-frame call order.
- `start_salary_tick` host assignment.
- Python 2 `lv` dict iteration order (255/256 order).
- The level-1 client upgrade-button state.
- Original server behaviour for any of this (parity is never claimed).

---

## 20. Explicit non-goals

- Hero death/respawn (7H-1), tower combat (7I-1), structure/base-kill victory
  (7I-2).
- Native AI movement (7J-0), minion waves (7J-1/7J-2).
- Captain America kit and the 124 spell-upgrade handler (7K).
- Jungle and monster regen (7L), computer-hero AI including `aiHeroLearnSpell`
  (7M), integration (7N).
- Phase 8 human 5v5 PvP, reconnect, UDP/KCP, WAN/backpressure (F2 remainder).
- Persistence, progression, settlement, rank/MMR.
- Fountain/well regen and buffs.
- **Unit-level timer** (`UpdateFrame_UnitLevel`: tower `BuildingLevelUp`, boss
  level). The master scope listed it under 7G-2, but this milestone's scope does
  not. Its slot is reserved in the 1000 ms phase. It belongs to **7I-1**, where
  tower attributes first matter, and to **7L** for monsters. This needs owner
  acknowledgement.
- The master scope's "typed hook registry" and "statistics accumulation". No
  7G-2 consumer exists: salary statistics only affect `total_gold`, which the
  results already read. They move to the first milestone that needs a hook
  (7H-1/7I-1).

---

## 21. Implementation acceptance gates

**7G-2A:**

- A1: golden replay identical (§14.5).
- A2: all accepted tests unchanged and passing; full suite with N1 as the only
  expected failure.
- A3: multi-driver, threaded and race tests pass.
- A4: S1–S6 resolved, with a test proving no socket I/O under the runtime or
  paired lock.
- A5: second-match freshness of the runtime.
- A6: no production behaviour change visible to a single client. No live run is
  needed for 7G-2A alone. If the owner wants one, a short stock-gateway
  regression run is enough.

**7G-2B:**

- B1: all §15.2–15.5 tests pass; accepted tests unchanged, or owner-approved
  supersessions recorded (§17).
- B2: level-1 attack constants are reproduced exactly from the attribute model.
- B3: live proof §16 items 3 and 6.
- B4: secret audit; DB unchanged (2 accounts / 2 players); byte-identical device
  restore.
- B5: independent review.

---

## 22. Recommended implementation sequence

7G-2A steps 1–5, then independent review (or combined with 7G-2B's review if the
owner prefers), then 7G-2B steps 6–13.

**Next step:** owner authorization of **7G-2A**. Its first action is recording
golden replay traces from the current code (§14 step 1) before any production
edit.

---

## 23. Split decision

**Option B: split.**

- **7G-2A: authoritative match scheduler and send isolation.**
  `MatchRuntime`, lanes, journal, 235 relocation, S1–S6, behaviour-preserving
  (golden-trace gated).
- **7G-2B: passive gold/EXP, level-up (including the minimal attribute-model and
  kill-EXP generalization), regen, and spell-point state with 92.**

Reasons (not cosmetic):

1. The scheduler migration rewrites the per-frame path that every accepted
   gameplay, paired and match-end test exercises. Its correctness criterion is
   **"nothing changes"**, and that can only be verified cleanly with economy
   absent.
2. Economy deliberately **changes** gold, EXP, level, stats and frame contents
   from 39 s onward. Combining both would make any golden-trace or accepted-test
   difference ambiguous: scheduler bug, or intended salary?
3. 7G-2B carries a real second dependency (§12.4: level-scaled attack and
   kill-EXP generalization) that is independent of scheduler ownership.
4. Each part has its own review surface: concurrency and locking for A,
   source-data fidelity for B.

7G-2A needs no live run. 7G-2B needs the one bounded live run in §16.

---

## 24. Canonical documentation (applied in this pass)

- HANDOFF: corrected the stale "owner decision on committing 7G-1" (it is
  committed and pushed at `4e78ff3`). The next action is now the owner decision
  on this scoping and its 7G-2A/7G-2B split. 7G-2 is **not** marked started.
- ROADMAP: 7G-1 committed fact; 7G-2 scoped (split proposed, owner decision
  pending), not started.
- No README, ARCHITECTURE or CLAUDE change: no operation or durable decision
  changed yet.

No implementation, production edit, test edit, live/native run, commit or push
occurred.
