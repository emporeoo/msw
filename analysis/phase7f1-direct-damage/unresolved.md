# 7F-1 limits and carried gates

## CONFIRMED within scope

One source-derived stationary 4039 fixture, authoritative type-7 direct actions,
absolute HP 1226/1126/1026/0, source packet/reference ordering, one ordinary soldier
death/release/deletion, correct hero attribution and empty soldier assists, 38 gold
and 52 EXP once, persistent later 235 gold/bounty state. Paired ownership, delayed
cursors and allocator safety are covered by the new server tests. Attempt 3 provides
the visible bar/death/reward proof against one original retained client.

## INFERRED or limited reconstruction

Source spell metadata anchors provenance for a separately controlled direct action;
no source caller establishes an organic type-7 attack for the selected hero. The
chosen visible location and stopped fixture are analysis inputs, not lane spawning.
The explicit state records model the supported absence of buffs, shields, callbacks,
AI, spell execution and reward proxies. Active unsupported states fail closed.

Review RF-2 labels:
- The game-over no-op is a bounded fail-closed simplification. In source, damage still
  applies during game-over and only `KillUnit` returns.
- `expose_vision=False` and the absent hit FX are controlled inputs. Source
  `Action_DealDamage` defaults to vision exposure.
- Source `AddUnitExp` multiplies by `newbie_exp_ratio`, so EXP is the float 52.0. The
  server sends the int 52, which the client accepted. A ratio of 1.0 is INFERRED for this
  map, because only newbie/stress-test map spells change it.

## UNKNOWN / deferred

- Original dedicated-server behavior and parity.
- Native moving-minion radius, crowding, push-out and creation-coordinate behavior.
  The client observer reports native radius 4 while recovered 4039 radius input is 3;
  in attempt 2 only, its initial mapper position differed from the constructor
  coordinates by about 11 units; in attempt 3 it matched exactly (review RF-1). The target
  is stationary, and no native radius-3 parity is claimed. No new native call probe
  was run to resolve this geometry observation.
- Live overkill UI. Tests preserve signed intermediate HP; the live proof is exact lethal.
- Organic attack-command validation, configured attack formulas, animation/hit timing,
  skills/projectiles, armor/magic/crit/shield/vamp, healing and general buff logic.
- Multi-recipient rewards, support equipment, proxies, EXP pools, Chengjie penalties,
  level-up and broader statistics/assist/bounty branches.
- Minion AI, waves, monsters/objectives, tower damage/startup/targeting/protection,
  hero death/respawn, match ending/results and external SendGameLoaded callback.
- Two-client live combat: shared-state requirements are server-tested, not a fresh
  two-device live proof. The final identity-drift and root-only fixture rejections were
  unit/full-suite tested after the live run, without repeating that run.
- The 7E-1 timer/proximity tie/native boundary, deleted-tower 351, full enemy fog/AOI
  and tower-spell startup obligations remain carried. Accepted tower/cure live release
  evidence is reused; it was not repeated in this milestone.

Carry **N1**, **F2**, **F4**, **UDP/KCP**, reconnect, SendGameLoaded-dependent results/
game-over/hall return, **D1/D2/D3**, door-68 OBB and fresh per-match dynamic-registry
ownership before authentic collision mutation. Static masks and the development-only
dynamic registry are unchanged. No concurrent production-match architecture claim.

HANDOFF.md kept its pre-existing bytes through implementation under the owner's
exception (`preexisting_handoff.diff`). After the independent review
([FINAL_REVIEW](FINAL_REVIEW.md), SOUND WITH REQUIRED FIXES, documentation-only, applied),
normal HANDOFF maintenance resumed. No later implementation milestone is scoped.
