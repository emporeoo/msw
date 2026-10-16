# PLAYING frame lifecycle

Source: active gcore/combat_update.py (`61ccb70a`), CoreGameUpdate,
CoreGameUpdateFrame, CoreGameMovementUpdate_Interpolation, MapperMoveOneStep4Server.
Resolved hashes/paths: source_evidence.json. Exact normalized methods: bytecode_audit.json.

| Stage | Original work | Minimum replacement |
|---|---|---|
| Loading edge | all-loaded -> server PLAYING4; cur/total0; synchronous StartServerGame | historical startup + one228,388,internal loaded boundary |
| World-frame gate | gameover/pause/autocard pause return | active owned session only |
| Advance | frame_index++; delta_time; total_tick_time+=delta | monotonic15Hz; integer66/67ms; multiplier1 |
| Server start | move_system/mapper.Update; bullet system | human free-space movement only |
| Timers | timer_mgr(total_ms) | disabled apart from explicit sync accumulator and release timeout |
| Commands | offline input only; command processing | validated genuine human rocker state |
| World work | triggers; AI; summons; spawn queue; buildings; animations; map; damage | deferred |
| 500ms groups | offset100/200/300ms; rebirth, status, events/regen | deferred |
| 1000ms | sfx expiry, poison, MVP, interaction, salary, level,235 |235 with constant current/total300 gold |
| Flush | hit fx; unit mods; death check | deferred |
| Separate movement entry | movement clock, rocker saver, lost-release2000ms, mapper step, full12 | same15Hz schedule as world; human12 only |

Original cur_tick_time is supplied to CoreGameUpdate; its host scheduler is absent.
total_tick_time is elapsed game milliseconds. Movement wall_ms is a different clock,
used for interpolation offset estimation. The replacement anchors wall_ms at start
and advances it with simulated time so catch-up snapshots have distinct timestamps.
It mirrors cur_tick and total_tick during this minimal slice. Exact original host
clock/multiplier scheduling is UNKNOWN; no speed-up/pause functionality is added.

Recurring235: add delta to accumulator, if >=1000 send once and reset0. A hypothetical
1066ms crossing sends tick1066 and loses the66ms remainder. At our15Hz exact elapsed
schedule every15 frames lands on1000ms, so no accumulation drift occurs. Client235
stores pending server time; VisualUpdateFrame adopts it on its next logic frame.

The selector waits at most10ms while gameplay is active. Before applying each incoming
gameplay request, elapsed frames are processed using the prior intent. Thus a newly
arrived direction cannot be applied to all queued past frames. Capture emits every
event to the existing append-only JSONL and memory list, but only rewrites its full
snapshot once per second plus disconnect/close. The first movement attempt showed
why doing that rewrite per event can destabilize the scheduler.

Input is quantized to a frame boundary, up to about66.7ms. Exact movement-vs-world
phase of the proprietary server is not known. Large stalls can still cause catch-up
bursts; this is a bounded development listener, not a production real-time server.
