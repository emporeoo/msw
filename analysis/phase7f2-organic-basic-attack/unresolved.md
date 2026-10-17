# 7F-2 limits and carried gates

## CONFIRMED within scope

Original UI selection/489, 1001/level 1/current 100101, stationary 4039/level 0, source
animation events, physical type 1/flags, repeat/cooldown, real movement/297 pause and
resume, ten 100 hits plus 226, one death/reward/deletion and three later reward syncs.
NB-1 and paired/concurrent ownership are server-tested. Device/DB restoration is
recorded separately. Independent review remains pending.

## Capture and evidence limits

- Final attempt 4's private writer failed with WinError 5 after three later reward 235s.
  The optional six-second aggregate is absent. Immutable state files, raw packets,
  client observations and images prove the minimum checks. A held-reader reproduction
  confirms this writer failure mode; attribution to the frequent gameplay.json reader
  in the original run is INFERRED. Future capture helpers should read immutable files.
- Attempt 2 observer state failed on `level`; only the corrected `lv` observer in
  attempt 4 supports installed timing/stats. Attempt 1 and 3 produced no combat evidence.
- Immediate selected-target HUD showed 1000/1000 briefly; its cause is UNKNOWN. Initial
  HP 1226 is confirmed by the unit observer, followed by visible 1126 and later bars.
- The observer's unused `no_select` lookup returned None. No measured flag value is
  claimed from it; real selection and the ordinary constructor are confirmed.
- Faction 2-only vision is source/test evidence; the one human is faction 1. No opposing
  live human or full server sight effect is claimed.516 was not sent or implemented.
- Stun/force-move, modifier changes, non-root states and multiple swing/reward victims
  reject as explicit supported-boundary restrictions. They are not generalized parity.

## UNKNOWN or deferred

Original dedicated server and external scheduler; full fog/LOS/AOI; moving-minion
geometry/crowding/push-out; radius input 3 versus observed native 4; arbitrary heroes,
enhanced/switch attacks, skills, projectiles, chase, pathfinding, AI/waves, equipment,
buffs, crit/shield/penetration engines, hero death/respawn, towers/objectives/results.
No new native probe or two-client live combat run was performed.

Carry N1, F2, F4, UDP/KCP loss/reorder, reconnect/state rebuild, external SendGameLoaded
and dependent hall return/results, D1/D2/D3, door 68 OBB and fresh dynamic-registry
ownership before authentic collision mutation, and concurrent production matches.
The native radius 4 observation and earlier attempt 2-only placement offset are not
promoted to matching native geometry. Passive salary remains absent.

## Review corrections (FINAL_REVIEW.md)

- Live 297 was the first stop signal but was followed by rocker-downs that also stop
  repeats; 297-alone stop and pending-hit survival after 297 are source/test only.
- `live_proof.json` `pause_duration_ms` 2734 is the interval between two pause
  snapshots, not the pause; the 297-to-resume cast gap was 41934 ms.
- Secondary-exclusion containment is INFERRED (native fan query not inspected).
- Repeat cadence and auto-attack/client-input ordering depend on the UNKNOWN external
  scheduler. Disconnect 84 DEATH 4 is development policy.
- No-wave DirectKill cutoff 0 must become SOLDIER_CLOSE atk_damage once waves exist.

Next action: owner decision on commit; no later implementation phase is started.
