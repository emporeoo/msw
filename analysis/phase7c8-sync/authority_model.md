# Authority model

| Conclusion | Classification | Evidence |
|---|---|---|
| Human sends steering intent, not absolute coordinates/speed | CONFIRMED | actual489 frames and InputVisual.SetInputAction |
| Server owns movement position/speed/permission | CONFIRMED source; bounded live replacement | NotifySetInputAction -> moveSetRockerO/command; MapperMoveOneStep4Server; full12 |
| Original world collision/stepping comes from mapper | CONFIRMED call boundary; implementation UNKNOWN | mapper.MoveOneStep in combat_update |
| State snapshots plus client interpolation/extrapolation | CONFIRMED | NotifyPosToAll.ResetUnitPos, MoveVisual.MapperMoveOneStep_Interpolation; live12 acceptance |
| Local intent alone gives immediate visible prediction before any snapshot | disproven for observed starting state | sync-02 real489, no12, no movement |
| Once snapshots exist client can predict between them | CONFIRMED source; live smoothing observed indirectly | predicted pose uses speed*time offset; snapshot buffer |
| Smaller errors adjust speed; large errors force-sync | CONFIRMED source | ResetUnitPos, need_speed_modify, ForceSyncPos |
| Gold, damage, cooldowns, buffs, AI and objectives are server authority | CONFIRMED source architecture | world-frame systems and dedicated notifications |
| Original dedicated host runs15Hz in this exact allocation | INFERRED from default; not measured | CombatGame default15 and source15/30 frame intervals |
| Additional clients receive the same actor movement through NotifyAll | CONFIRMED source; untested live | NotifyPlayers/GetNotifyPlayerGuid/SendNotifyToPlayer |
| Exact original SendGameLoaded service and downstream state | UNKNOWN | injected callback implementation absent |

This is not lockstep: inputs are not rebroadcast for deterministic simulation. The
wire carries state, server wall time, and a final client-time value for movement.
The captured input has no tick/sequence/client time; the original handler initializes
client_time0 for this down/null-up shape. Opcode12's final value is therefore0 here.
Do not call it a proven command sequence number. The client snapshot names include
move_id, but the observed sender supplies action.client_time; broader variants remain
outside this proof.

TCP provides ordered delivery in the replacement. There is no evidence for inventing
a per-command anti-replay token. A repeated identical direction is normal held input.
It updates intent only and cannot directly add displacement; the scheduler owns
distance. A payload replay on a valid current connection cannot be distinguished
from the same real intent. Old/detached allocations and wrong actors are rejected.

Native mapper/collision parity, KCP/UDP redundancy, second-client visibility/AOI,
reconnect, lag compensation and proprietary scheduler behavior remain unproven.
