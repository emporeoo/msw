# Checkpoint 6: minimum healthy movement proven

Accepted attempt `move-04`, after the capture-cost/input-ordering fixes.
One228 -> one388 -> internal loaded boundary/start flag ->15Hz frames/full12 ->
real joystick DOWN/UP489 -> server-owned position -> client interpolation -> visible
movement/release and stable connection.

180000ms,2700 frames/full12 snapshots,180 nonforce235,1610 pongs,14 genuine input
packets. Client position (-495,-519) ->(-478.799988,-514.200012), displacement16.896.
Server final(-478.866776,-514.296205), residual0.117106. Direction null after release.
The client held its final position for over100s and showed green10ms at game2:28.
Pong sample freshness: median68ms/p95 135ms/max313ms, not measured RTT percentiles.
Every entered receiver completed, zero tracebacks; all276 tests pass.

Private screenshots: move04before-screen.png, move04after-screen.png,
move04stable-screen.png. Runtime: move04final-runtime.txt. Exact sanitized data:
movement_contract.json, frame_cadence.json, recurring_235.json, runtime_evidence.json.

Superseded move-03 moved but did not meet healthy timing. It is retained in
attempts.json rather than counted as success. No skill/attack was operated, no broad
AI/combat or SQL state was added, and no native patch was used.

This checkpoint proves free-space movement. Native collision and the original
SendGameLoaded downstream implementation remain unproven. The latter keeps the
strict complete discovery milestone open, despite this successful movement proof.
