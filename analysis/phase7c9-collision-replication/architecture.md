# Architecture

The existing hall and combat TCP streams remain independent. PostgreSQL owns only proper guest/account/player state. A paired launch uses two GuestBridge credentials, two hall endpoints and two combat endpoints. No fake persistent AI/player identity is introduced.

## Modules

| Surface | Responsibility |
|---|---|
|mapper.py / mapper_data.json|Fail-closed hash validation, cached map/mask queries, intro layer transitions. Raw assets stay ignored/private.|
|collision.py|VANT grids, float32 native stepping,32-node rocker search, steering smoothing and correction.|
|movement.py|Validate owned489 direction/release; drain elapsed frames before applying new input; update one owned actor.|
|fountain.py|Narrow source-backed100025 speed state,408/261 notifications.|
|replication.py|Original idle12 policy; full position encoding.|
|frame_loop.py / gameplay_start.py|Declared15Hz clock, at most five catch-up steps, dropped-time accounting and one overdue235.|
|paired_match.py|Exactly two independently authenticated humans, match/confirmation/loading barriers, canonical roster and bounded per-recipient queues.|
|paired_server.py|Explicit two-device runner with fixed separate endpoints and required private mapper assets.|
|session.py / actors.py / pregame.py|Connection-specific entity/member/role and owned main unit.|
|gateway.py|Wire dispatch, local send and coordinator fanout, combat cleanup. Native pathfinding stays outside this file.|

The match stores a common map GUID and monotonic/wall epochs. Each connection runs its own unit simulation and sends that authoritative unit to its peer. Other humans' logical actor records are not a general synchronized world simulation. State is in memory and destroyed on connection/runner teardown. This is one bounded development match, not a general lobby/match service.

Shared notifications are selection1405/1406, actual loading227, position12, movement modifier261 and fountain408. Main246, ping802, clocks235 and startup chains stay local. Both clients instantiate the same two humans/eight ephemeral AI and own exactly one main hero. No simulated AI movement, skill, damage, salary, minion or tower loop exists.

Each recipient queue is capped256 records; overflow fails that recipient. Local scheduled-send errors close only combat. Source and recipient operations use a lock and connection-local threads/queues. A send timeout can temporarily hold the coordinator lock; there is no WAN/backpressure stress claim. Selection uses local roster copies and peer updates, so simultaneous conflicting picks need a wider concurrency audit before a general multiplayer service.

Private capture keeps the established ordered4096-record worker,256-event tail and1Hz gameplay summaries. Complete JSONL is the source of truth; the tail is not a full transcript. Temporary UI helpers only operate original controls. The read-only observer adds bounded1Hz human position/model samples; it does not synthesize489.
