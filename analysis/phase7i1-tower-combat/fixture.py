"""Phase 7I-1 fixture: the real match world with tower combat bound.

Builds the 42 authoritative buildings, the pinned ten-hero roster and the match runtime
through the production constructors, then binds ``TowerCombat`` exactly as
``static_world.StaticWorld.init_combat`` does.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BUILDING_TIER_1_LANE_1 = 23   # faction 1, unit 4063, waypoint 1
BUILDING_TIER_1_LANE_1_ENEMY = 24  # faction 2, unit 4066, waypoint 1


def building_records():
    from server.combat_gateway.static_world import DATA
    return [dict(guid=21 + i, unit_id=p['unit_id'], faction=p['faction'], actor_guid=0,
                 x=round(float(p['pos'][0]), 2), z=round(float(p['pos'][2]), 2),
                 yaw=round(-math.radians(float(p.get('facing', 0))), 2),
                 map_building_id=p['id'])
            for i, p in enumerate(DATA['buildings'])]


def hero_records():
    from server.combat_gateway.static_world import DATA
    rows = []
    for position in range(1, 11):
        x, angle, z = DATA['born'][position - 1]
        rows.append(dict(guid=10 + position, unit_id=1001,
                         faction=1 if position <= 5 else 2, actor_guid=position,
                         x=round(float(x), 2), z=round(float(z), 2),
                         yaw=round(-math.radians(float(angle)), 2)))
    return rows


def full_match(*, origin=0):
    from server.combat_gateway.building_entities import BuildingEntities
    from server.combat_gateway.combat_damage import CombatDamage
    from server.combat_gateway.match_runtime import MatchRuntime
    from server.combat_gateway.runtime_guids import RuntimeGuids
    from server.combat_gateway.static_world import DATA
    from server.combat_gateway.tower_combat import TowerCombat

    buildings = building_records()
    lifecycle = BuildingEntities(buildings, DATA['buildings'], now=origin)
    engine = CombatDamage(hero_records(), {10 + 1}, RuntimeGuids())
    runtime = MatchRuntime(engine, origin, lifecycle=lifecycle,
                           gold_rows=engine.gold_rows())
    engine.runtime = runtime
    engine.towers = TowerCombat(engine, lifecycle)
    engine.towers.start(origin)
    for hero in engine.heroes.values():
        lane_position = {guid: (h.x, h.z) for guid, h in engine.heroes.items()}[hero.guid]
        hero.pos_snapshot.clear()
        hero.pos_snapshot.append(lane_position)
    return engine, runtime


def advance(runtime, until, step=66):
    now = 0
    while now + step <= until:
        now += step
        runtime.advance_to(now)
    if now != until:
        runtime.advance_to(until)


if __name__ == '__main__':
    engine, runtime = full_match()
    print('towers', sorted(engine.towers.spells))
