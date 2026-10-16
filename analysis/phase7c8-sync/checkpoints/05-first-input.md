# First genuine input

Attempt `sync-02`, original joystick drag/release at 2026-10-16T00:57:23Z.
14 genuine gate-7 packets: thirteen ROCKER_DOWN=1 and one ROCKER_UP=2, all opcode489
NotifySetInputAction. Exact sanitized frames: `first_gameplay_input.json`.

First decoded packet:
`[EXT43('11'),1,[3448,0],false,null,true,null,489]`.
Release: `[EXT43('11'),2,null,false,null,true,null,489]`.
Angles are radians*10000 and turn delta*10000. Main unit11 belongs to actor1 and
the existing human. No absolute position, speed, gameplay tick, input sequence or
client timestamp is present. Ordered, persistent compressed TCP carries these
packets in this deployment. Repeating a direction is normal held-input traffic;
there is no source-backed per-input replay token to invent or validate.

Source: `f4e6c5de.py:InputVisual.SetInputAction/UpdateFrame_InputVisual`;
`85d433af.py:NotifySetInputAction.RunNotify`. Server decodes direction, sets mapper
rocker state, appends movement commands, and records input. Every local input is
also saved in local_rockers. In this live control test, with no opcode12 snapshot,
receive_new_packet stays false, snapshot_count stays0 and position remains
(-495,-519), despite the genuine input. Thus local rocker state alone does not
establish healthy movement. Client interpolation/extrapolation needs server state.

Source native mapper.MoveOneStep provides world collision and stepping. The minimal
replacement planned for the next attempt uses the source's free-space speed*time
equation and server-owned coordinates. Native collision/pathing parity remains
UNKNOWN and is explicitly outside this free-space movement proof.
