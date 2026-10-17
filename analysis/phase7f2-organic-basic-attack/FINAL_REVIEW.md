# 7F-2 independent review: one organic melee basic-attack path

Reviewer: independent adversarial review, 2026-10-17. Baseline `4361022`; 7F-2 uncommitted;
no commit or push. Recovered client Python was read as text only, never imported or
executed. No Ghidra session, native probe or live-client run was started. Review helpers:
`review_live_audit.py` / `review_live_audit.json` (read-only raw-evidence audit) and
`review_probes.py` / `review_probes.json` (adversarial probes against production code).

## 1. Verdict

**SOUND WITH REQUIRED FIXES (documentation/evidence-label only, applied).**

## 2. Executive conclusion

The bounded claim stands. In attempt 4, real ADB taps on the original attack control
made the client's own `AutoAttackVisual.SelectAttackTarget` choose GUID 72. The client
then sent two genuine 489 packets, `[EXT43(11),3,[1,72],false,null,true,null,489]`, and
those two packets produced eleven server-owned 100101 casts. Each hit crossed 181→241
animation ms through the source integer rule. All eleven used PHYSIC type 1. HP went
1226→…→226→0, with exactly one death, +38 gold and +52 EXP, and three later 235s kept
the reward. There is no type-7 fallback, injected cast or damage, or HP manipulation.
NB-1 is fixed. GUID and paired ownership hold under probes. Production code needs no
change. The required fixes are label corrections, mainly how much the live run proves
about 297.

## 3. Critical findings

None. The fatal conditions in the review standard were not found: no fake input, no
hidden type 7, no duplicate settlement, no lost NB-1 death and no unsafe ownership.

## 4. Required fixes (all documentation/evidence-label; applied)

| ID | Class | Fix |
|---|---|---|
| RF-1 | Evidence label | REPORT claimed live confirmation that "297 stops future repeats while an already valid pending hit may finish". Raw journal: hit 4 (252) at 231182.6 ms, 297 at 231191.1 ms, then nine rocker-downs, which in source also call `LeftAutoAttack(unit, accept_time)` and broke POST_CAST (84 MOVE at 231315.8). Live confirms a real 297 as the first stop signal, not 297 alone and not a pending hit surviving 297. Those are source/test CONFIRMED. Corrected in REPORT, unresolved.md and HANDOFF. |
| RF-2 | Evidence label | `live_proof.json` `pause_duration_ms: 2734` is the interval between the `cancel-settled` and `cancel-paused` snapshots. The real gap between cast 4 and the resumed cast is 41934 ms, which is what triggers the combo reset. Recorded in unresolved.md; accepted JSON not edited. |
| RF-3 | Label | Containment of the 85-unit secondary-exclusion bound is INFERRED. The source fan query is native `mapper.Aggregate` (shape type 2, 25/180°) and was not inspected. Corrected in REPORT. |
| RF-4 | Label | The 1000-ms live repeat cadence assumes `CoreGameInputUpdate` (auto-attack) runs before `CoreGameUpdateFrame` in the same tick. That order is external and UNKNOWN; the other order gives ≈1067 ms. Corrected in REPORT/unresolved. |
| RF-5 | Label | 84 DEATH 4 on disconnect is a development policy with no source disconnect path, so INFERRED. Corrected in notification_order.md. |
| RF-6 | Typo/status | ROADMAP "successor7F-2". Status rows and next action updated in ROADMAP/HANDOFF. |

## 5. Non-blocking findings

- **NB-a (tests).** The paired test uses `SimpleNamespace` gameplay with real registered
  gateways, not two `GameplayStart` loops with divergent `delta_ms`. Faction-2 delivery
  in the paired path is not asserted. There is no disconnect-in-POST_CAST or
  disconnect-with-blocked-death test; `review_probes.py` covers both and both pass.
- **NB-b (evidence completeness).** `ui-actions.json` records the three acceptance
  gestures but not the earlier positioning rocker. The client sent action-1 inputs at
  client ticks 31232–34679, before fixture placement. That rocker is irrelevant to the
  attack claim.
- **NB-c (bounded divergence).** On an invalid retarget, source calls `UpdateIfExist`
  and may `SmartSelectTarget`; the implementation rejects without touching repeat. It
  fails closed and only one target is supported.
- **NB-d (tooling).** `summarize_live.py` writes several literal fields (`cancel_297`,
  `movement_resumed`, `gold_awarded` and others), some backed only indirectly by asserts.
  Rerunning it overwrites `live_proof.json`/`visual_qa.json`. The facts were
  independently re-derived here (§19).
- **NB-e (future waves).** The no-wave DirectKill cutoff 0 is correct now. Source
  `unit_system` sets `direct_kill_damage = soldier.atk_damage` when SOLDIER_CLOSE waves
  spawn, so any wave milestone must replace the literal.
- **NB-f.** `advance(now, delta_ms)` raises if `delta_ms > now - tick`. This is
  unreachable while peers share the 15 Hz grid `frame_index*1000//15` from the shared
  `gameplay_clock`. That safety is INFERRED and untested across divergent peers.
- **NB-g.** A ROCKER_DOWN received in MAIN_CAST does not end the later POST_CAST; a
  subsequent rocker packet does. The client resends about every 35 ms, as seen live.

## 6. Independent input-path derivation (recovered source)

- `input_visual.SetInputAction` → `NotifyServer('NotifySetInputAction', main_unit, 3,
  [slot→INPUT_ACTION_MAP 1, guid], auto_cast, custom, True, private)`. The optional
  `RE_SEND_DATA` resend uses unit None.
- The server receiver (`visual_notify.NotifySetInputAction`) maps BTN_SPELL `data[0]`
  back to `'atk1'` and calls `cmd_system.AppendInputCommand` immediately. It does not use
  `input_system`; unit None returns.
- From there: `_ConvertSpell` (two-item form: `FindUnit(data[1])`; slot `'1'`) →
  `AppendSpellCommand` → `UpdateFrame_Command` → `_ProcSpellCommand`.
- In `_ProcSpellCommand`:
  - `UpdateIfExist` runs, then `_GetSpellTarget`.
  - `_IsDistanceOk` requires `GetDistanceUnitToUnit(…, False) < 25` for a non-hero target.
  - The normal-attack cooldown check comes next.
  - In SPELL status, `_CheckSpellBreakSpell` returns False during MAIN_CAST (same
    priority) and True during POST_CAST, which breaks with SELF.
  - Then `EnterAutoAttack` → `CommandCastSpell`.
- After that: `common_close_atk.SpellStart` → `Action_PlayMainAnimation` (crit roll,
  `ProcNormalAttack`, `CalcSpellAnimRate`, `StartSpellCooldown`) → `DefaultRegAnimEvent`
  → `SpellHit` → `Action_DealDamage(type 1)` → `DealDamage` / `DirectKill` /
  `DoModifyHealth`.
- `attack_input.py`/`basic_attack.py` follow this active `cmd_system`/`auto_attack_system`
  path. No legacy command class is used.
- Shape and ownership checks:
  - Hero must be EXT43 owned by the session (`unit_ref(movement.unit_guid)`).
  - The nested target must be a raw int in `(0, 2^31-1]`. Slot is 1/`'atk1'`, with bool
    excluded. No timestamp, sequence or direction is added.
  - The target comes from `combat.units` and must be the match's registered
    `engine.target`, so it is not hard-coded.
  - Malformed, foreign or detached inputs raise `ValueError`/`UnsupportedCombat` (tested;
    probe `detached_rejected`). A null-unit resend is inert, matching source.
- 297: `NotifyLeftAutoAttack` → `LeftAutoAttack(unit)`, with no tick and no spell
  break. The implementation matches: it pops repeat/entered and leaves the cast alone.
- 170 ms: `IGNORE_ROCKER_BREAK_TIME = 170`, applied to the move `accept_time` against the
  `EnterAutoAttack` tick (setdefault). Matches, including the falsy-tick behaviour.

## 7. Hero / spell / 4039 derivation

- `csSpellProto[100101]`: `common_close_atk`, `anim_name` attack1,
  `random_anim` (attack2, attack3), distance 25.0, damage
  `({'is_aoe':False,'self_bonus':({'power':λ1,'source':20},),'type':1},)`. There are no
  soldier ratios or limits, 2 hit_sfx and `select {'faction':1}`.
- It is not fast-cast (`anim_name` is present), so `CAN_NOT_RUN_CAST`: MAIN_CAST blocks
  movement and POST_CAST is breakable by a move.
- `CalcSpellAnimRate` (type 2): `NORMAL_ATK_LEN 1000 / 1.001 = 999.000999`. `end` is
  1000 ≥ that, so rate = 1000/1099.000999 = 0.9099172802472503.
- Cooldown `int(999.000999) = 999` (`spellGetMaxCooldownReal`); ready when
  `left = cur - tick <= 0`.
- Combo: reset if `last + interval < now`, cycle mod `len(random_anim)+1 = 3`; initial
  `last = -5000`.
- Animation rows 201/202/195 hit, 300/301/300 break and end 1000 were re-derived through
  the phase's restricted reader, which test 1 compares to the data file. They were also
  observed live from the installed model.
- Captain America's passive switches atk1 only on shield events (skills). It is
  unreachable here, and live `atk1 = 100101` throughout.
- Victim 4039: L0, type 4/42, HP 1226, armor 0, model_radius 2.5, faction 2 (7F-1
  derivation plus live observer).
- Inactive modifiers are equality-guarded against `ATTR_DICT` defaults at start and at
  hit. Live: modifiers default, AD 100, speed 1.001.

## 8. Physical provenance

- `apply_physical_damage` requires the current cast object, `'hit' in cast.fired` and
  not yet consumed. It then revalidates at hit and calls `physical_damage`, which is
  AD × power, `max(·,1)`, `max(int(·(1-a/(500+a))),1)`, int, then DirectKill.
- It then calls `_apply_health(…, 1, hit_flash=True, make_death=True)`, giving flags
  F/T/F/T.
- `apply_direct_damage` is never called. The test patches it to raise.
- Live wire: all 11 damage codes are 1 and zero type 7 (`review_live_audit.json`). Every
  hit's cast GUID equals its start's cast GUID.
- The value 100 comes from the formula on the guarded AD and is not hard-coded.
- Crit 0, no penetration, shield, block or enhance, `RESIST_COEF 500.0`.

## 9. DirectKill

- Source `DirectKill`: attacker is hero, victim is soldier, subtype ∈ {RANGE, CLOSE,
  SUPER, TANK}, and `victim.health < max*0.2 or < direct_kill_damage` (0 without waves),
  checked before ModifyHealth.
- Threshold 245.2, strict, tested at `nextafter`. Ten hits of 100 leave 226 < 245.2, so
  the 11th hit deals 226 and gives an exact-zero 253.
- Live sequence `1226…226→0`, reductions `[100]*10+[226]`. The fixture never touches HP
  and no finisher exists.

## 10. Timing / cooldown / repeat

- Implementation order matches `_UpdateAnimControl`: `prev`; `+= dt*rate` using the
  movement delta; `int`; `+1` if unchanged; fire events in `(prev, now]`. A new cast gets
  `dt = 0` and becomes 1 in its acceptance frame.
- Commands run before animation, matching the cmd→anim order in `CoreGameUpdateFrame`.
  The full rate is used internally; the wire carries 90.
- Live: every hit crossed 181→241, 267 ms after start (frames 67/66/67/66), which follows
  from the source rule. No 221/267 constant exists.
- Fired-set plus `hit_consumed` prevent duplicates on equal, lagging or huge advances
  (tested).
- Repeats only once cooldown has expired, and MAIN_CAST returns `main_cast` instead of
  starting a parallel cast.
- Live: two 489s and two `started` commands; starts at 56866+1000k and 101800+1000k;
  indexes `0,1,2,0,0,1,2,0,1,2,0`, with the reset after a 41934 ms gap.
- Probe: a 489 during cooldown right after 297 is dropped, as in source, where the
  cooldown check precedes `EnterAutoAttack`.
- Repeat cadence depends on scheduler order (RF-4).

## 11. 297 / movement

- MAIN_CAST suppresses steering in `update_movement`. A POST_CAST move ends the cast with
  MOVE 1, and the held direction resumes using the same 2000 ms rule as `Movement.update`.
- ROCKER_UP has no attack effect, matching source `is_move=False`.
- The 170 ms boundaries 235/236 are tested.
- Live: 297, then rocker-downs, then 84 MOVE; HP held at 826; movement resumed; a later
  real tap resumed attacks. See RF-1 for the attribution limits.

## 12. Per-cast target identity

`Cast.target` is fixed at start, and the hit revalidates identity
(`target is engine.target`, registered and mapped).
- An invalid retarget leaves the pending cast unchanged (tested).
- Death or deregistration during windup prevents the hit (tested).
- A recreated target object cannot inherit the hit (probe: both HP stay 1226, rejected).
- Out of start range but within 52.5 still hits; beyond 52.5 it does not (tested).

## 13. Range / secondary isolation

- `GetDistanceUnitToUnit(need_both_radius=False)` subtracts only the target model_radius.
- Start is `< 25`, which is center distance < 27.5; hit is `<= 50`, center ≤ 52.5. Exact
  boundaries are tested.
- Collision radius 3 and native radius 4 are not used, and a target with model_radius
  3 or 4 is rejected.
- Out of range means no chase, no cooldown and no damage.
- Secondary handling: any live non-dead other-faction hero, combat unit or world unit
  within 85 rejects the start or hit with a recorded reason, so nothing is silently
  ignored. This is a bounded restriction and makes no AoE claim. Containment: RF-3.

## 14. Notification / wire

- 16, 1 (only when moving), 85 (resource ×100, no rollback), 183 (CD 999, `{4:90}`, key 1
  for attack2/3), 84 (NONE/MOVE/SELF), 58 (index 0/1/0) and 252/253 match the scoped
  contract. Live 85 carries 214000/33000/0.
- Refs and raw GUIDs follow the contract, and cast GUIDs are consistent across 85/183/84.
- 238 is tagged victim-faction-only through `event_factions`. Zero were delivered to the
  faction-1 attacker live, which is correct.
- 258→248, then 249 on the next advance (71 ms later live).

## 15. GUID allocator

- `RuntimeGuids.allocate` is locked and monotonic. Cast and sight IDs come from the
  match's lifecycle allocator (`lifecycle.guids` / `building_entities.guids`), with no
  separate counter.
- Probe: 803 IDs across 8 threads interleaving external allocations with attack frames,
  all unique.
- Target 72 and casts 73…93 are observed values, not constants. `close()` clears attack
  state; a new match gets a new allocator.

## 16. NB-1

- On `UnsupportedCombat`, the drain keeps `queue[index:]` in order. It does no partial
  payout, release or death, and nothing escapes.
- The diagnostic is replaced only when the reason changes, and repeated blocked frames
  neither grow the queue nor the diagnostics (tested).
- Settlement happens once when state becomes valid (tested; probe across disconnect:
  338/52, one 248, empty queue). Teardown clears everything.
- Duplicate entries for the same victim settle once through the `is_dead` skip.
- Same-frame physical lethality cannot be blocked between hit and drain: positions update
  at the top of `advance`.

## 17. Paired / concurrency

- Attack state lives in the match's `CombatDamage` and owners are bound per hero. A peer
  cannot enqueue for another hero (tested).
- `advance` is idempotent per tick under the lock, with 8-thread tests and probes.
- Lock order is always shared → combat (`update_movement`, `update_lifecycle`,
  `disconnect_gateway`). Frames are returned and sent outside the locks.
- `disconnect_gateway` runs before `sessions.close()`, so `movement` is available.
  Probe: disconnect in POST_CAST gives 84 DEATH 4, no further starts, and later input
  rejected.
- Faction filtering uses per-cursor indices. F2 is unchanged.

## 18. Test review and rerun

- The 47 tests use independent constants: rate from 0.65×1.54, the crossing oracle,
  `RESIST_COEF` arithmetic, and the `nextafter` DirectKill boundary. Range boundaries are
  exact, and type 7 is excluded by patch.
- No accepted test changed: `inherited_test_hashes` 55/55 and baseline evidence 44/44
  verify.
- Weaknesses are listed in NB-a.
- Rerun (DB started from stopped and stopped again; port 55432 free afterwards):

  `run_tests.py review` → **465 run, 464 pass, 1 intentional N1 expected failure; 345
  combat, 101 dev, 19 PostgreSQL; 0 failures/errors/skips/unexpected successes**
  (`tests-review.json`).

- Accepted `tests.json` SHA-256 `5b7cd104…f969695` is unchanged. All phase manifests
  verify: source 80, data 6, tool 16, implementation 8, inherited 55, baseline 44, and the
  observer source hash.

## 19. Live-evidence audit (attempt 4, raw/private)

- **Gestures and timing.** `ui-actions.json` lists a tap at (1425,749), a joystick
  swipe and a resume tap. Their wall times match client log 489/297/489 within about
  100 ms.
- **Selection.** `PHASE7F2_SELECTION` shows target 72 before each 489.
- **Observer.** It only wraps `NotifyServer`, `RecvNotifyMessage` and
  `SelectAttackTarget` and calls the originals, with no `SendAttackCmd`.
- **Driver.** `run_live.py` only calls `create_target` (24 units ahead) and saves
  snapshots.
- **Inbound traffic.** Gate-7 opcodes contain no attack-relevant unhandled codes: the
  extras are loading, ping, shop, voice and selection. 516 count is 0.
- **Installed state.** First 183: 1001/L1/100101/AD100/1.001, all three timing rows,
  target HP 1226.
- **Receiver.** 11×85/183/84/58, 10×252, one each of 253/258/248/249, and 3 later
  33800/3800 syncs. No traceback or observer error.
- **Screenshots** (inspected directly): attack-first shows 1126/1226; attack-repeat
  shows the airborne swing, "100" and 926/1226; cancel-paused shows 826/1226 with the
  hero moved; resume-hp-0 shows 226, the dead soldier, +38 and HUD 338.
- **Earlier attempts.** Attempts 1–3 are not promoted.

## 20. Capture-failure assessment

`EvidenceWriter` failed on `gameplay.json.tmp → gameplay.json` (WinError 5) at about
282.05 s elapsed. That is after the death (279.12 s), after 249 and after three 235s
retaining 33800/3800 (280.05/281.05/282.05). Every required fact is in the journal,
`attack-state-0-24.json` (written at the death) and the client log. The missing aggregate
was optional. This is a capture-tool failure, not a combat failure: no combat exception
appears, and the combat state was final before it.

- **CONFIRMED:** the failure mode. The held-reader probe reproduces WinError 5.
- **INFERRED:** that it collided with the screenshot poller in the original run.

Acceptable; no new live run is needed.

## 21. Integrity

- **Device:** all 113 documents, neox and APK/OBB/NPK/native hashes restored; guest
  unchanged; staging removed; client stopped.
- **DB:** `before-db`/`after-db` are equal apart from volatile fields: 2 accounts,
  2 players, no reset.
- **This review** left PostgreSQL stopped again, matching the initial state.
- **Secret audit and privacy:** the secret audit is clean, `private/` is gitignored, and
  no combat state is persisted.

## 22. CONFIRMED / INFERRED / UNKNOWN corrections

- **CONFIRMED (live):**
  - genuine 489 ×2 and natural selection of 72;
  - PHYSIC type-1 path; first hit 100; eleven-hit sequence ending 226;
  - one +38/+52 settlement, kept by three later 235s;
  - a real 297 as the first stop signal, POST_CAST MOVE break, movement resume and attack
    resume.
- **CONFIRMED (source/tests):** 297 alone stops repeats; a pending hit survives 297; the
  170 ms exception; NB-1 retained ordered queue; test totals.
- **INFERRED:**
  - the WinError 5 poller collision;
  - 85-unit secondary containment;
  - same-frame auto-attack ordering and 1000 ms cadence;
  - disconnect DEATH 4;
  - delta safety for divergent paired peers.
- **UNKNOWN:** dedicated-server parity; native radius 3 vs 4; external scheduler frequency
  and ties; full fog/LOS/AOI; moving-minion crowding/collision; the initial 1000/1000 HUD
  flash.

## 23. Carried gates

N1, F2, F4, UDP/KCP, reconnect, SendGameLoaded/results, D1–D3/door 68/fresh registry,
full fog/AOI, concurrent production matches. NB-e (wave DirectKill) applies to any future
wave milestone. 7F-2 introduces no new concrete problem in these gates.

## 24. Closure requirements

All required fixes are applied, and production code is unchanged. 7F-2 can close as
complete and independently reviewed. The owner decides on commit.

## 25. Recommended next action

Owner decision on committing 7F-2, then owner scoping of the next milestone. The Phase 7
master scoping pass is not started here.
