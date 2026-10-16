# Minimum movement model

Input path: original joystick -> visual_env.move_dir -> InputVisual.UpdateFrame_InputVisual
-> SetInputAction -> NotifyManager.NotifyServer -> gate7 NotifyMessage/489 -> owned
human unit -> server rocker state -> mapper movement -> full12 -> client snapshot
buffer/interpolation -> visible model/camera.

Exact first input, gate7:
`[EXT43('11'),1,[3448,0],false,null,true,null,489]`.
Exact release: `[EXT43('11'),2,null,false,null,true,null,489]`.
No unit position, actor GUID, speed, frame index or input sequence is sent. EXT43
resolves unit11, whose actor1 is the human belonging to the validated hall allocation.
Only observed zero turn-delta down and null up are supported in this stage; other
spell/turn-limited/release variants are rejected rather than guessed.

Source server behavior: angle/10000; optional turn limit; set rocker state; native
mapper.InitUnitTrace and movement target; append command/rocker saver; update last
move receipt time. Separate human movement callback steps native mapper using speed
and delta time; a missing release is forced up after >2000ms without an input.

Replacement free-space equation is x+=cos(angle)*speed*dt/1000 and
z+=sin(angle)*speed*dt/1000, with speed36 from existing source-derived mod14/1000.
This is also the explicit prediction equation in MoveVisual; native obstacle/terrain
resolution is not copied. No health/buff/AI/body-collision rules are invented.
Coordinates live in the per-session Movement object and are discarded on disconnect.

Each15Hz frame sends full state:
`[[[11,int(angle*100) or null,[int(x*10),int(z*10),1],server_wall_ms,0]],12]`.
Angle0 remains numeric0; null alone means stopped. Negative positions truncate toward
zero. Normalized NotifyPosToAll bytecode proves the FULL1 branch bypasses delta
addition; misleading decompiled indentation would otherwise add old coordinates to
full packets. Client scale is x/z /10 and heading /100.

The client records last_receive_pos/snapshot, updates rocker orientation, estimates
wall-clock offset, interpolates/extrapolates, and reconciles. Large main-unit errors
over squared distance6400 force-sync; the source has additional smaller speed/error
thresholds and other-unit thresholds. No native patch was used.

Live controls: sync-02 captured14 inputs but stayed at(-495,-519) with no snapshots.
move-03 moved but failed healthy timing. After fixing capture overhead and request
ordering, move-04 moved16.896 units to about(-478.8,-514.2), stopped and held there.
Server-client residual0.1171 is within the two-dimensional0.1-unit coordinate bins.
2700 snapshots/180s, zero receiver tracebacks, green10ms display, pong-age p95 135ms.

Limits: one human/one socket, flat free-space integration, no collision/pathing or
turn-limited hero movement, no production transport/reconnect, frozen economy and
static AI. These limits must stay explicit when extending this proof.
