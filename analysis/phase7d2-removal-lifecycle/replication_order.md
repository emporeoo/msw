# Lifecycle replication order (Checkpoint 8)

## Original game (source-backed)

There is no dedicated "remove obstacle" or "add obstacle" message. Each client mirrors
the mapper state implicitly, by running the same `unitInitForMapper` /
`unitReleaseForMapper` on generic unit notifications. All of these arrive on the
reliable gate channel.

| Step | Server action | Wire | Client mapper action |
|---|---|---|---|
| Building or cure creation | `CreateServerUnit` → `AddBuilding` | `NotifyCreateUnit` 245 | `unitInitForMapper` → `AddBuilding` |
| Delay-show start / stop | timers / trigger | 350 / 351 | none (visual) |
| Death (same tick) | `_DeathRemove` → release | `NotifyUnitDie` 248 | `PostNotify` → `unitReleaseForMapper` |
| Cure UI removal | `Action_RemoveTowerCureUnit` | `NotifyShowTowerCureCd` 362 | none (UI) |
| List removal (next tick) | after `yield 1` | `NotifyDelUnit` 249 / `NotifyDelayDelUnit` 390 | none (lists, model) |
| Match end | `ServerGameOver` | `NotifyGameOver` 230 | later `mapper.Terminate` on env release |

The server mutates its own mapper **before** broadcasting 248, inside `_DeathRemove`.
Every client applies the same mutation when 248 arrives. For a building, the client's
release does exactly what the server's did: sight-only at the mapper (`SetDisableQuery` is called by Python but is a native no-op on buildings),
plus `RemoveBuilding` only for 68/35/73.

## This project

- Normal play produces **no collision mutation**: towers persist and cures have radius 0.
  So no authoritative obstacle mutation needs replicating in this map.
- The bounded server does not yet implement tower death, cures or summon doors. When it
  does, the contract in `server/combat_gateway/building_lifecycle.py` is the reference:
  - a release changes the shared world only for a listed removable subtype with
    radius > 0;
  - it is applied once, under the world lock, before the 248 notification;
  - the notification is sent after the lock is released;
  - a repeated release is idempotent (`DynamicObstacles.remove` returns False with no
    revision change).
- The F2 rule carries forward: no world mutation while holding a socket-send lock. A
  sender failure must not partially apply world state. Disconnect never rolls back the
  shared world, because it is owned by the match, not the peer.
- Late or slow peers would receive 248 in order on TCP. Reconnect rebuild is out of
  scope; see [unresolved.md](unresolved.md).

No message-order capture was produced. No live lifecycle was exercised, because no
authentic collision-changing lifecycle exists to exercise.
