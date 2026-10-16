# Frame architecture

`61ccb70a.py:CoreGameUpdate` resets clocks on LOADING->PLAYING and calls synchronous
StartServerGame. Subsequent PLAYING calls run CoreGameUpdateFrame(delta_time).

CONFIRMED order: game-over/pause checks; frame index and total milliseconds; server
move/mapper and bullets; timers; offline client input only; commands; triggers; AI;
summons; event spawn queue; buildings; animations; map components; damage; optional
autocard; staggered 500 ms rebirth/combat-status/events/regen; 1000 ms sfx expiry,
poison/MVP/interaction/salary/levels and 235; hit effects/modifications/death queue.

Human movement has a separate `CoreGameMovementUpdate_Interpolation` entry point and
`total_movement_tick_time`; native/server scheduling is absent from the Python tree.
It calls mapper.MoveOneStep, emits full opcode-12 snapshots, and handles a 2000 ms
lost-release safety timeout. It is not a lockstep input broadcast.

CombatGame defaults to server_frame_type 15 (`03257f9c.py`); source animation/bullet
logic recognizes 66.66 or 33.33 ms for 15/30 Hz. Exact proprietary scheduler behavior
and movement-vs-world scheduling phase are UNKNOWN. The replacement uses a 15 Hz
monotonic scheduler with integer 66/67 ms deltas and 1000 ms per 15 frames. This is a
declared development choice, not measured original-server timing.
