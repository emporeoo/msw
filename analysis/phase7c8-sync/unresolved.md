# Remaining compatibility boundaries after completed bounded Phase 7C-8

Bounded Phase 7C-8 is complete. Healthy one-human online free-space movement and
synchronization are proven. C1 gateway isolation, capture growth and legitimate
unsupported 489 disconnects are fixed; 288 tests pass and all 252 historical tests
and 22 source files remain unchanged. No broad combat simulation was added.

## SendGameLoaded compatibility gap

The original server injects core_env.SendGameLoaded(map_guid). The recovered client
contains only its callsite: after388, before the start flag, synchronous, return
ignored. Service route and downstream host effects remain UNKNOWN. The local
external_callback_implemented=False marker does not invent the missing callback.

This does not invalidate the movement/synchronization proof or block 7C-9 collision
and movement work. Re-gate before results/game-over, reconnect or hall match lifecycle.
Those paths require original host/adapter evidence or an explicit bounded contract.

## Next bounded work, not implemented in this pass

- Matching ARM64 mapper.MoveOneStep/Update collision/pathfinding/terrain resolution.
  The current Ghidra program is ARM32; no claim from mismatched native code is valid.
- Fountain/intro buffs100044/100045 affect QUANSHUI_LAYER/FLYING_LAYER tile state.
  Establish that mapper state with collision work; whether100045 restricts movement
  remains UNKNOWN. Do not enable the entire buff or spell simulation to solve it.
- Movement replication fidelity: original idle12 need_send gating, independent human
  movement cadence/phase, frame catch-up cap with explicit dropped-time policy, and
  snapshot/client smoothing behavior at obstacles and after stalls.
- Additional-human replication after one-human collision work. Original use_udp=True
  versus replacement TCP, UDP/KCP/loss/redundancy and visibility/AOI must be gated
  before multi-human or competitive parity claims. Automatic804 sight reports remain
  captured without reply; all-visible masks likely explain the discrepancy.
- Skills, attacks, damage, AI, minions, towers, salary, objectives, respawn, reconnect,
  results and hall match lifecycle remain outside this closure pass. 574 faction575
  shopping UI replication remains deferred independently of movement.
- combat_fx_playing remains true in observed samples despite restored HUD/joystick;
  normal camera follow and movement work. No speculative flag patch was applied.

## Closed findings and practical limits

Complete private events are append-only JSONL; the capture summary retains 256 events
at most every10s plus errors/disconnect/close. State/progress snapshots are1Hz plus
final state. One ordered worker serializes/writes evidence; its4096-record queue fails
explicitly on overflow/write errors, and shutdown drains it while closing listeners.
This removes capture-size coupling from frame processing. Sudden process or machine
failure can still lose queued writes; no production crash-durability claim is made.

Valid unsupported489 actions3..9, nonzero turn deltas and null-unit re-sends are
captured/ignored without mutating movement or its lost-release deadline. Bad action
shapes, non-finite/impossible values, unsafe metadata and wrong owner/session remain
fatal to combat only. Supported movement, frame schedule and wire encoding are unchanged.
No new live attempt was needed; move-04 remains the accepted180s proof.
