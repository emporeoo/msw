# 7E-1 notification contract

CONFIRMED from pinned recovered source, not original dedicated-server evidence.
Hashes and virtual filenames: `source_hashes.json`. No recovered game code is executed.

| Transition | Order and audience | Source |
|---|---|---|
| Startup | 42 ordinary 245, then one 350 carrying all 36 `(guid, delay_ms)` pairs to all | building_system CreateBuildings / InitBuildingDelayShow, lines 141, 1142-1168 |
| Autocard | CreateBuildings returns before construction or delay-show notifications | building_system 143-145 |
| Early trigger | Entering hero, enemy faction still pending, within placement distance: 351 `(building_guid,)` to that faction, then optional 245 to all | building_system 1172-1188 |
| Timer | Remove delay trigger, notify remaining enemy factions plus own faction with individual 351, then optional 245 to all | building_system 1191-1204 |
| Cure creation | Only subtype 631, once per tower; position from tower direction, then falsy orientation fallback for cure facing; ordinary unit 4999 creation/245 | building_system 1206-1220; unit_system 1422-1486; model_comp 75-77 |
| Tower death with spell | pop tower-spell entry, nested cure release, 248(cure), 362 `[cure_guid], False, True`, tower release, 248(tower) | building_system 169-203, 1221-1233; unit_action 594-596; unit_system 724-781 |
| Tower death without spell | Return from OnBuildingDie before cure clearing; tower release and 248 only | building_system 172-176 |
| Next scheduler tick | 249(cure), 249(tower), removing unit-list entries; mapper already released | unit_system 776-781; unit_notify 658-668 |
| Client mirror | 245 creates base unit and registers mapper; 248 PostNotify releases mapper before visual RunNotify; 249 drops unit-list entry | unit_notify 213-336, 515-562, 658-668 |

350/351 carry integer GUID lists. 248/249 carry unit references (MessagePack extension 43).
362 carries integer cure GUIDs. Cure creation uses actor 0, tower faction, config 4999,
subtype 73, radius 0. Cure is hidden from the enemy by original unit_visual 786-788.
The existing startup's building visibility argument is ignored for buildings in that receiver.

`ClearAllTowerCure` has no recovered caller and is never scheduled here. Tower-spell
registration remains a hook; the analysis trigger explicitly registers the pinned spell
before calling the same `kill_tower` lifecycle entry. It proves a mechanism, not damage.

Zero tower orientation: position is computed using the tower's direction first. Only the
cure facing falls back to `visual_env.main_unit.orientation`. The headless server has no
source-backed visual main unit, so the runtime rejects this transition before any event.

Same-deadline ordering relative to hero triggers is UNKNOWN in the original external
scheduler. This implementation processes due timers before sampled proximity. Both
paths preserve their source audiences and notification order. The exact trigger boundary
is native; the server uses center distance at 80 map units. No claim of native AOI parity.

Building release calls SetDisableQuery, a native building no-op, and zeroes sight.
Only the cure's mapper registration is removed. No collision grid revision changes.
Static footprints remain until teardown. Client native provenance remains the accepted
7D-2 ARM64 library and radius-gated probe; no new reverse engineering is required.
