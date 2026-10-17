# Phase 7E-1 independent review

2026-10-17. Reviewer: independent adversarial pass (Claude Code, Opus 5.5). Baseline
`64b6525`, reviewed working tree uncommitted. No commit or push. No later phase started.

## 1. Verdict

**SOUND WITH REQUIRED FIXES. The required fix is documentation-only and has been applied.**

The bounded-complete claim stands. All 36 delay-show placements are modelled with the
source audiences. Six authentic tower cures are created through ordinary 245. Cure
removal depends on the tower-spell entry. Building release is sight-only. Static
collision is unchanged. No damage engine is claimed. Production code needs no change.

## 2. Executive conclusion

I re-derived every source contract independently from the pinned recovered files, read
as text or AST data only. Each one matched the implementation:
`building_system`, `unit_system`, `unit_comp`, `model_comp`, `unit_action`,
`combat_unit_mgr`, `yield_mgr`, `building.py` and `MapUnitProto`.

An edge-case probe exercised paths the accepted tests do not reach:
- same-tick timer and trigger;
- delayed cursors;
- paired peer sampling;
- survivor teardown;
- death before delay;
- spell-hook staleness.

The probe is `review_probe.py`, with results in `review_probe.json`. It found no
duplicate, missed, early or cross-faction 351, and no duplicate cure. It found no stale
spell entry, lifecycle leak or collision effect.

The full suite was rerun with the review label and matches the accepted baseline exactly.
The live evidence supports each attempt-2 claim. I checked the raw observer timing
myself, beyond the summariser's assertions.

There is one required fix. The docs stated "no spell → cure remains" without the source
context: authentic towers normally hold that entry once their attack spell starts. A
reader could take the no-spell branch, staged in the live proof, as the normal
tower-death outcome. That is now corrected (§18).

## 3. Critical findings

None. No core source interpretation is wrong. The evidence supports the bounded claim.
Collision is unchanged. The lifecycle architecture is safe for the fixed one- and
two-client match.

### Required fix (documentation-only, applied)

**RF-1, documentation, applied.** In source, the tower-spell entry is populated by
`tower_td_atk.SpellStart`, which calls `AddSpellForBuilding` for the tower's attack spell
(`13d8d3de.py:19`, `building_system:294-298`). It is not an exceptional state.

So, INFERRED: in authentic play a live tier-1 tower whose attack spell has started holds
the entry, and its death clears the cure. The no-spell branch is source-faithful (it is
the `if not spell: return` at `building_system:172-176`), but it is the edge case. The
tower-38 live case is a staged precondition, not the expected outcome of an ordinary
tower death.

Consequences:
- Any future damage caller must populate the hook, or no cure will ever clear.
- The server's normal state has no spell entries, because it has no spell engine.

Applied to HANDOFF §3, `unresolved.md` and the combat README; recorded in §18.

## 4. Non-blocking findings

| ID | Class | Finding |
|---|---|---|
| NB-1 | evidence pin | `delay_show_distance * YARD_TO_METER` uses `both.consts2.YARD_TO_METER = 0.1` (`cf552240.py:74`). `consts2` is not in `source_hashes.json`, and `building_entities.py:47` hard-codes `.1`. The value is correct. Pin it in a future phase. |
| NB-2 | test strength | `test_shared_match_one_registry_independent_faction_cursors` registers no gateways. It never exercises peer-position sampling, delayed or diverged cursors, or survivor-after-first-disconnect. `review_probe.py` shows all three behave correctly. Add them to the next phase's suite. |
| NB-3 | test strength | `test_350_carries_relative_ms…` compares 350 rows with the engine's own `due` (self-mirroring). The inventory test and `review_probe` independently confirm 36 GUIDs and 6/8/10/13 s. Prefer comparing with `delay_show_inventory.json` `delay_ms`. |
| NB-4 | test strength | `test_actual_static_masks…` is structural. `BuildingEntities` holds no reference to grids or `DynamicObstacles`, so masks cannot change. That is the correct design (radius 0 needs no grid path), but the test proves isolation, not a radius-zero grid behaviour. Native radius-zero evidence remains 7D-2's. |
| NB-5 | paired timing | The shared lifecycle advances to the highest peer `total_tick` (`advance` ignores `now <= tick`). A peer whose clock lags receives 351/245 up to that skew earlier than its own 350 deadline. This is bounded by the existing synchronized prepare/gameplay start. Visual only; no duplicates or losses. |
| NB-6 | paired lifecycle | `bind_building_entities` uses `now=0` (`paired_match.py:38`); single-player passes `total_tick` (`static_world.py:97`). Both are 0 at building creation, because the pregame gate requires clocks at 0. A late bind after a cure exists fails closed (`ValueError`, building list mismatch). It is unreachable in the bounded flow. |
| NB-7 | paired lifecycle | After a peer disconnects, its hero's proximity position reverts to the survivor's spawn record. That is the fountain, more than 80 units from any delayed placement, so it can only suppress a trigger, never cause one. Reconnect and AFK presence remain carried. |
| NB-8 | source parity | Tower death before its delay timer: the timer still sends 351 for the deleted tower, and no cure is created. This matches source, where `tower_delay_show_dict` is not cleared in `OnBuildingDie`. The client effect of 351 for a deleted GUID is UNKNOWN, and the case is unreachable without damage. It is already listed as UNKNOWN. |
| NB-9 | wire fidelity | 248 uses fixed `fake_dead=False, gold/exp=None, play_visual=True`. In source, `_GetDeathRecord` / `ExtractAssistsInfo` may substitute the real attacker and supply gold. That is acceptable without a damage/economy engine, and must be revisited with one. |
| NB-10 | live proof | The proof kills faction-1 tower 37 with the client's own faction-1 hero as the 248 attacker. This is correctly labelled a mechanism, not gameplay. Noted so no one cites it as attacker semantics. |
| NB-11 | record | `live_proof.json` calls the 36 receipts "faction-1 timer 351s", but the summariser only counts them. A count of 36 cannot tell timer delivery from early delivery. Raw observer timing (§14) confirms 351 at ≈5.9/7.9/9.9/12.9 s client tick, i.e. timer deadlines. The claim is supported, but by this review, not by the published record. |

## 5. Independent source-contract re-derivation

All CONFIRMED from pinned recovered source (hashes re-verified: all 17 match) unless marked.

**Delay-show** (`building_system` 1142-1204):
- `InitBuildingDelayShow` covers every building with nonzero `delay_show_time`.
- AST parse of `building.py`: 42 placements, **36** delayed. Subtypes: 66 ×18 (pedestals),
  631 ×6, 632 ×6, 633 ×6, so **18 towers + 18 pedestals**.
- All distances are 800 yards × 0.1 = **80**.
- The 631 map IDs are 3/4/10/11/17/18, which are GUIDs 23/24/30/31/37/38.
- The four delayed placements with facing 0 (map IDs 8/9/35/36) are 633/632 towers and
  pedestals, never 631.
- `is_autocard` returns at `CreateBuildings` line 128 **before** `CreateBuildingImpl`,
  `InitTowersAttackOrder`, triggers and `InitBuildingDelayShow`. Line 1149 also re-guards.
  So autocard skips construction itself, not only delay-show. The server matches this:
  `static_world.py:84` returns `[]` with no buildings or lifecycle. No major finding (§11).
- **350**: one `NotifyAll` of `(guid, show_time - now)`, i.e. relative ms.
- **Early trigger** (`_OnDelayShowTriggleCallback`) requires all of:
  - an enter event;
  - a live, found hero;
  - an entry still in the dict;
  - the hero's faction in `delay_show_other_faction`.

  It then discards that faction, sends `NotifyFaction` 351 to it only, and calls
  `_TowerCureCreate`. It does not delete the trigger, so later enters are ignored only by
  set membership.
- **Timer** (`_DoBuildingDelayShow`) deletes the trigger, adds the owner to the remaining
  set, sends `NotifyFaction` 351 to each member, then calls `_TowerCureCreate`.
- **Simplified by the server, INFERRED:**
  - the native trigger enter event becomes sampled centre distance `<= 80`;
  - `GetAllFactions()` becomes `{1, 2}`;
  - "is hero" becomes `unit_type == 1` and not dead.

**"Due timers are processed before sampled proximity"**: classified as an **explicit
bounded implementation choice under UNKNOWN scheduler ties**. It is not source-backed and
not incorrect.

The trigger is native/external and the timer is a `yield_mgr` generator. Same-tick
ordering is not recoverable from Python. `review_probe` shows both orders give the same
per-faction audience set: exactly one 351 per faction and one cure. They differ only in
the owner client's relative order of 245 and 351:
- timer-first: 351 then 245;
- trigger-first: 245 then 351.

Both orders are source-reachable.

**Cure creation** (`building_system` 1199-1220; `model_comp` 75-77; `unit_system` 1422+):
- `_TowerCureCreate` requires `FindUnit(build_guid)`, which returns dead units still in
  `unit_dict` (`combat_unit_mgr` 197-211), and subtype 631. It is deduplicated by
  `tower_cure_dict`.
- Position is `position - direction * 20`, with `direction = (cos o, 0, sin o)`.
- `CreateTowerCure` replaces only a falsy *orientation* with `visual_env.main_unit.orientation`.
  Position is already computed. The server reproduces this exactly.
- `CreateServerUnit(4999, faction, x, z, o)` with `actor=None` is an ordinary unit, so 245.
- `MapUnitProto[4999]`: unit_type 6, sub_type 73, radius 0.0, model_radius 7.0, sight 70.0,
  and no `atk1`.
- There is no special cure packet.

**Cure removal**:
- `KillUnit` calls `_DeathLogic`, which calls `OnBuildingDie` (`unit_system:833`). That
  happens *after* the tower's `unitDie` and *before* the tower's `_DeathRemove`/248.
- `OnBuildingDie` pops the spell. With no spell it returns early, leaving the cure.
- With a spell, `ClearTowerCure` runs. That gives a nested `KillUnit(tower, cure)`:
  cure `_DeathRemove` (`unitReleaseForMapper`), then 248(cure), then the cure generator
  yields.
- `Action_RemoveTowerCureUnit` then sends 362 `[guid], False, True` (`unit_action:594-596`).
- Back in the tower's `KillUnit`: tower `_DeathRemove`, then 248(tower).
- Next tick, the generators resume in registration order: 249(cure), then 249(tower).
- `ClearAllTowerCure`: the only recovered reference is its definition (`building_system:1233`).
  It has no caller.

**Release** (`unit_comp:415-428`):
- Buildings call `SetDisableQuery(guid, True)` and `SetSightRange(guid, 0, 0)`.
- `RemoveBuilding` is called only for 68/35/74/73.
- The native no-op of `SetDisableQuery` for buildings, and its False return for cures,
  are CONFIRMED by accepted 7D-2 ARM64 evidence and not re-probed. Dead-building
  targetability is unit state.

## 6. Implementation review by file

- **`building_entities.py`**:
  - Pending audience is initialized as `{1,2} - {owner}` (line 46).
  - The timer adds the owner (line 116).
  - The early trigger discards only its own faction (line 127). Membership is re-checked
    for every hero, so two same-faction heroes cannot both trigger.
  - `timer_done` makes timer ticks idempotent.
  - `_create_cure` deduplicates by tower.
  - `_show` validates orientation before any emit, with no partial transition.
  - `kill_tower` returns False for a dead tower before touching the spell.
  - The spell is popped exactly once; the cure is popped before release.
  - Pending deletes run before timers on the next advance.
  - `remove()` refuses catalog identities, so static unregister is impossible.
  - `close()` clears every container, including spells.
  - Every mutation is under one `RLock`. Events are only appended, and `frames_since`
    copies them out under the lock.
- **`building_lifecycle.py`**:
  - `disable_query` is documented as call intent only.
  - `release()` keeps the real `remove()` return in `building_removed`.
  - `collision_cells_removed = removed and radius > 0`, so a repeated failed removal
    claims nothing.
  - Static subtypes never call `remove`.
  - `match_placements` is keyed and fails closed on missing, duplicate, ambiguous or
    non-finite input.
  - `tower_cure_positions` checks the 631 ⇔ six-ID and config identity.
  - `cure_position` rejects zero orientation without an explicit finite fallback, and
    uses the tower direction for position.
- **`lifecycle_data.json`**: the hash matches `data_hashes.json`. The cure block matches
  `MapUnitProto` 4999.
- **`static_world.py`**:
  - 42 ordinary 245s, then exactly one 36-entry 350 (test-confirmed).
  - The autocard guard comes first.
  - The lifecycle is created once, guarded by `buildings_initialized`.
  - Shared match: bind, and `close()` does not close the shared instance.
- **`gameplay_start.py`**:
  - The lifecycle runs only when `movement` is set (move stage), so the `sync` diagnostic
    stays clock-only. Its accepted test is unchanged and passes.
  - It uses the current owned position, or peer positions when paired.
  - Movement, clock and fountain ordering are untouched; the block is inserted after them.
  - `advance` ignores non-increasing ticks, so scheduler repeats cannot re-transition.
- **`paired_match.py`**:
  - One instance per match.
  - Lock order is always paired then lifecycle, never the reverse, so no deadlock.
  - `frames_since` is called outside the paired lock.
  - No sends happen under either lock: frames are returned to the gateway.
  - The last gateway's disconnect closes and clears the instance.

## 7. 351 audience and timing (risk A)

`review_probe.json` counterexample attempts:

| Case | Result |
|---|---|
| Owner faction only, near own tower | no trigger (accepted test) |
| Enemy hero inside before timer | 351 → enemy only; timer later → owner only |
| Normal timer, no trigger | one 351 each to both factions, individually; zero broadcast 351 |
| Same-tick timer + hostile hero | one 351 per faction, one cure |
| Repeated proximity (12999/13000/13001/20000) | no repeats |
| Delayed peer consumption (polling every tick vs one final read) | identical per-faction sequence |
| Cross-faction | f1 cursor never contains f2-only events, and vice versa |

No duplicate, missed, early or foreign-faction 351 was found. The only timing caveat is
NB-5 (paired clock skew).

## 8. Tower-spell ownership (risk B)

`register_tower_spell` accepts only:
- a catalog tower (631/632/633);
- the exact source `atk1` id;
- a tower that is alive and present.

It stores only the source precondition. There is no targeting, triggers, damage or
cooldown, so it does not imply a spell system.

- **Bypass:** no gateway or RPC path calls it or `kill_tower`. Only `run_live.py` does.
- **Staleness:** popped on death; cleared on `close()`. Re-registering after death is rejected.
- **Repeated kill:** the second `kill_tower` returns False and emits nothing.
- **Source context:** see RF-1. Modelling the precondition is correct. The default empty
  state is a consequence of having no spell engine, not a claim about authentic play.

## 9. Release-result analysis (risk D)

| Case | `remove` called | `building_removed` | `collision_cells_removed` |
|---|---|---|---|
| Cure 73, r=0 | yes | True | False |
| Removable 68, r=4, first | yes | True | True |
| Same, repeat | yes | False | False |
| Static 61/631/632/633/64/65/66 | no | False | False |

`collision_until_teardown` stays as the source-intent field. Unit-list removal is the
separate 249 step on the next tick. The release semantics are correct.

**Zero orientation (risk C):** the helper's fallback is source-faithful, and the runtime
rejects before emitting. No reachable case exists: none of the six cure towers has zero
facing, and the zero-facing delayed placements are not 631. No blocker.

## 10. Paired-client and race analysis (risk E)

- One shared lifecycle; each `GameplayStart` keeps its own cursor and faction.
- Events are append-only until close, so a lagging peer cannot miss events.
- The faction filter happens at read time.
- Concurrent `advance` calls from two gateway threads are serialized by both locks. A
  lower tick is a no-op.
- The survivor keeps running after the first disconnect (6 cures, lifecycle open). The
  final disconnect closes and clears the instance.
- Disconnect runs on the departing gateway's own thread after its loop ends, so no update
  races the close.
- 7E-1 introduces no new F2 violation: no sends occur under the lifecycle lock.

Caveats: NB-5 to NB-7.

## 11. Autocard (risk F)

The source returns at `CreateBuildings` before building construction, so it is **not**
"skip delay-show but still create buildings". The server matches this exactly. The
`BuildingEntities(is_autocard=True)` path is a redundant guard that mirrors line 1149.
It is not live-proven, and that is labelled.

## 12. Collision neutrality

- The six collision/movement files are byte-identical to `64b6525` (`git diff` and pins).
- `BuildingEntities` imports no collision, mapper-grid or `DynamicObstacles` code. It owns
  only its own dicts, so there can be no grid or revision change.
- Cure add/remove touches only its own `mapper_buildings`.
- Static release changes sight only. The footprint keeps radius 6 (test and live).
- Live (§14): the tower-37 centre stayed blocked, and the 361-cell window was identical
  from before cure creation through both releases.
- The four server mask hashes were asserted equal around each kill.

The 7D-2 native radius-zero/removal evidence is sufficient, and nothing in 7E-1
invalidates it. That evidence keeps its stated positive-control limit. No fresh native
probe is required. D1/D2/D3 remain deferred.

## 13. Test review and rerun

```
dev_db status (before)   -> not running (connect failed)
dev_db start             -> healthy, PostgreSQL 18.1, msw_development
run_tests.py review      -> 374 run, 373 successful, 1 expected failure (N1), 0 failures,
                            0 errors, 0 skips, 0 unexpected successes;
                            254 combat / 101 dev / 19 PostgreSQL
                            pins: 29/22/36/37 test-source, 17 recovered, 7 data — all matched
dev_db stop              -> stopped, data retained (initial state restored)
```

- Rerun record: `tests-review.json`, with raw output in `private/tests-review.txt`.
- Accepted `tests.json` SHA-256 is `6507DCA8…175ABC`, identical before and after.
- No DB reset.
- No earlier test file is modified: `git status` shows only the new
  `test_phase7e1_entities.py`.

The 31 tests are generally specific, with real negatives:
- own/dead/non-hero/exit;
- missing/duplicate/wrong catalog;
- orientation rejection without partial emit;
- dead-tower guard;
- unrelated spell id.

Weak spots: NB-2 to NB-4. One more gap: same-tick timer/trigger has no accepted test
(covered by `review_probe`). None of these are required for closure.

Not rerun: native probes and live client (separate evidence tiers, not needed for this
verdict).

## 14. Live-evidence audit

I audited the existing records only. No new run was needed: no verdict question
required one.

`summarize_live.py` asserts every published attempt-2 claim from raw private data:
- six distinct 4999 245s;
- one 36-entry 350;
- 36 351s;
- death order `248,362,248,249,249,248,249`;
- receiver completion order equal to sender order;
- collision hashes equal;
- final cure state;
- zero tracebacks and observer errors;
- zero protocol-error events;
- peak radius-zero 4999 models;
- after release: cure 66 mapper and unit absent, cure 67 present, towers 37/38 mapper `r=6`;
- all nonempty masks identical, with centre index 180 blocked.

My independent checks of `private/attempt2/runtime-final.txt`:
- **50** samples, all faction 1.
- 351 at client ticks ≈5.9 s (12), 7.9 s (12), 9.9 s (4) and 12.9 s (8). These match the
  6/8/10/13 s inventory deadlines, so delivery was timer-driven (NB-11).
- The mask window is 19×19 = **361**, centred on (−111, −81). That is tower 37's position,
  cure 66 + 20·(cos o, sin o). Cure 66 (−125.14, −95.14) lies inside the window.
- The first nonempty mask is at 7.95 s with cure_count 0, so pre-cure samples exist.
- 37 nonempty masks run through 23 s, all identical, **98** blocked.

Attempt 1 is correctly recorded as having no mapper snapshots.

Every claim is supported, within these limits (unchanged):
- early hostile trigger, opposite-faction delivery, autocard and zero orientation are not
  live-proven;
- no hero traversal across cures;
- native boundary and tie scheduler UNKNOWN;
- dedicated-server parity UNKNOWN;
- not damage gameplay.

## 15. Integrity audit

These records are consistent with the reviewer's own checks:
- `integrity.json`, `db_integrity.json` (2/2, unchanged, no reset, nothing transient persisted);
- `device_integrity.json` (113 documents, neox, APK/OBB/native/NPK identical, guest unchanged);
- `secret_audit.json` (0 matches).

Reviewer's own checks:
- `analysis/**/private/` and `__pycache__` are git-ignored.
- Ports 22104/22105/22114/22115/55432 had no listener after this review.
- No master paths are modified in `git status`.
- The review added only `review_probe.py`, `review_probe.json`, `tests-review.json`,
  this file and the doc edits in §18. None contain secrets.
- No device or client action was taken.

## 16. CONFIRMED / INFERRED / UNKNOWN corrections

- **Add, INFERRED:** in authentic play, a live tier-1 tower whose attack spell
  (`tower_td_atk`) has started holds the `building_spell_dict` entry, so its death clears
  the cure. The no-spell branch is a source edge, and the tower-38 live case is staged.
  *(Previously stated only as the conditional.)*
- **Reclassify:** "due timers before sampled proximity" is a **bounded implementation
  choice** under UNKNOWN tie order. It is audience-equivalent, but the owner client sees
  351 before 245 (versus 245 before 351 when trigger-first).
- **Add, CONFIRMED:** the 36 live 351 receipts were timer-driven (raw timing), not only
  counted.
- **Add, CONFIRMED:** `consts2.YARD_TO_METER = 0.1` backs the 80-unit distance (not
  hash-pinned; NB-1).
- All other phase labels stand as written.

## 17. Carried gates

These are unchanged and not worsened by 7E-1:
- N1 (intentional expected failure), F2, F4, UDP/KCP;
- reconnect and dead-building footprint rebuild;
- the SendGameLoaded callback and results/game-over/hall return;
- D1/D2/D3, door-68 OBB and a fresh per-match dynamic registry;
- full fog/AOI;
- concurrent production matches.

New carry-forward for any damage milestone (not a gate on 7E-1):
- populate the tower-spell hook from the real spell lifecycle (RF-1);
- derive 248 attacker/gold from the death record (NB-9);
- decide the client behaviour for 351 on a deleted GUID (NB-8).

## 18. Closure requirements

1. **RF-1 (documentation, applied):**
   - HANDOFF §3 adds the authentic-precondition sentence.
   - `unresolved.md` gains a matching INFERRED bullet.
   - The combat README lifecycle bullet gains the same caveat.
2. **Status docs (applied, per CLAUDE.md):**
   - HANDOFF current status: review complete, verdict recorded.
   - ROADMAP 7E-1 row and section updated to "complete, independently reviewed".
   - Combat README header updated.
   - No later phase invented.

Nothing else is required. NB-1 to NB-11 are recommendations. 7E-1 can close as is; the
owner decides whether to commit.

## 19. Recommended next action

The owner reviews and commits the 7E-1 working tree, including this review. The owner
then scopes the next bounded milestone explicitly. Do not infer it from this review.

When a damage/death milestone is scoped, it should start from the RF-1/NB-9/NB-8
carry-forward and NB-1 to NB-3 test and pin hardening.
