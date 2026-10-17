# 7E-1 boundaries

## Scoped limitations

- CONFIRMED: `kill_tower` is a lifecycle entry point. Only the opt-in analysis gateway
  supplies death and tower-spell registration during the live proof. Normal play has no
  damage or spell engine, no attacks, and no tower targeting.
- CONFIRMED from source and tests: 351 is per faction. An early hostile hero informs
  only its faction; the timer informs the remaining hostile factions plus the owner.
  Live early-trigger and opposite-faction delivery are not established by a one-client
  timer run. No second client is staged for this claim.
- UNKNOWN: exact native trigger boundary geometry and same-deadline ordering between
  the external trigger scheduler and the timer. The bounded runtime samples hero center
  distance at the source distance (80 units here), processes due timers first, and does
  not claim native AOI parity.
- CONFIRMED: the server rejects orientation-zero cure creation without a source-backed
  visual main-unit orientation. The pure helper supports the source-facing fallback;
  position still uses the tower direction. All six current towers are nonzero.
- CONFIRMED: the existing `sync` diagnostic stays clock-only. Lifecycle updates run in
  the ordinary `move` path, with an engine shared by the bounded paired match.
- UNKNOWN: original dedicated-server behavior. Recovered source and exact client ARM64
  remain the evidence, including the accepted 7D-2 native probe. No new native probe is
  performed for 7E-1.
- UNKNOWN: exact original GUID numbers, full enemy fog/AOI, native spatial/sight queries
  on the replacement server, and death-before-delay same-tick edge ordering. Source
  ownership and packet types are reproduced; isolated startup IDs remain project-owned.
- INFERRED (added by independent review): in source, `tower_td_atk.SpellStart` registers
  the tower attack spell via `AddSpellForBuilding`, so a live tier-1 tower normally holds
  the entry and its death clears the cure. The no-spell branch is a source edge; the
  live tower-38 case is a staged precondition. A future damage caller must populate it.
- Healing effects, cooldown simulation, tower passives/attacks and other spell behavior
  are outside this lifecycle phase. The client uses its original visual/passive setup.

## Carried gates, unchanged

- N1 early-disconnect intro reparenting, still the intentional expected failure.
- F2 socket-send locking / WAN backpressure; F4 simultaneous duplicate hero picks.
- UDP/KCP loss/reordering/lost-stop; reconnect and dead-building footprint rebuild.
- SendGameLoaded external callback, results/game-over/hall return.
- D1 trace-reset, D2 push-out timing, D3 target-bound movement, and door-68 OBB parity
  before an authentic collision-changing object is introduced.
- The older development dynamic-obstacle registry remains process-scoped. The new
  collision-neutral entity lifecycle is match-owned and does not use that registry.
- Multiple concurrent production matches, generalized authentication, minion/jungle/
  objective/respawn systems and progression remain unimplemented.

Next bounded action: independent review of the 7E-1 package. No later implementation
phase is designed or started by this work.
