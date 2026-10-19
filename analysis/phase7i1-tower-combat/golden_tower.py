"""Phase 7I-1 golden scenarios: deterministic tower-combat frames.

Each scenario drives the real match runtime and returns the decoded ``(scope, name, frame)``
rows. The bytes are compared against ``golden_tower.json``; numeric expectations live in the
test module and are derived independently by ``tower_oracle.py``.
"""
import json
import msgpack
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PHASE))

# Review repair: the delivered ``golden_tower.json`` encoded the misread damage model and
# is kept unmodified as evidence; the repaired replay is a separate v2 candidate.
TARGET = PHASE / 'golden_tower_v2.json'
TOWER = 23          # faction-1 lane-1 tier-1 tower, unit 4063
ENEMY_TOWER = 24    # faction-2 lane-1 tier-1 tower, unit 4066


def _rows(runtime):
    return [[list(scope), name, frame.hex() if isinstance(frame, (bytes, bytearray))
             else (frame.payload.hex() if hasattr(frame, 'payload') else repr(frame))]
            for _, scope, name, frame in runtime.journal]


def _settle(module, hits, offset=30.0):
    """Place an enemy hero in tower range and drive until ``hits`` have landed."""
    engine, runtime = module.full_match()
    spell = engine.towers.spells[TOWER]
    building = engine.towers.buildings.units[TOWER]
    hero = engine.heroes[16]
    hero.x, hero.z = building['x'] + offset, building['z']
    now = 0
    while spell.hits < hits and not hero.is_dead and now < 30000:
        now += 66
        runtime.advance_to(now)
    if hero.is_dead:
        runtime.advance_to(now + 66)
    return engine, runtime


def scenarios():
    import fixture

    out = {}
    engine, runtime = _settle(fixture, 3)
    out['tower_attacks_hero_three_hits'] = _rows(runtime)

    engine, runtime = fixture.full_match()
    out['tower_startup_only'] = _rows(runtime)

    # Review repair scenarios: the source tower-kill record and a production client attack
    # on an enemy tower (input -> cast -> hit -> 252).
    engine, runtime = _settle(fixture, 99)
    out['tower_kills_hero_with_record'] = _rows(runtime)

    out['human_hits_enemy_tower'] = _human_hits_tower(fixture)
    return out


def _human_hits_tower(module):
    from types import SimpleNamespace
    from server.combat_gateway.attack_input import receive
    from server.combat_gateway.movement import Movement
    from server.combat_gateway.tests.test_phase7f2_attack import attack

    engine, runtime = module.full_match()
    building = engine.towers.buildings.units[ENEMY_TOWER]
    radius = engine.towers.buildings.mapper_buildings[ENEMY_TOWER]['model_radius']
    hero = engine.heroes[11]
    movement = Movement(11, hero.actor_guid, building['x'] + radius + 2.0, building['z'], 36)
    engine.attacks.bind_owner(movement)
    runtime.register_lane(movement, 1)
    hero.x, hero.z = movement.x, movement.z
    now = 66
    runtime.advance_to(now)
    receive(attack(movement, SimpleNamespace(guid=ENEMY_TOWER)), movement, engine)
    while not any(r['event'] == 'hit' for r in engine.attacks.results) and now < 3000:
        now += 66
        runtime.advance_to(now)
    runtime.advance_to(now + 66)
    return _rows(runtime)


def encoded():
    return (json.dumps(scenarios(), separators=(',', ':'), sort_keys=True) + '\n').encode()


def main():
    if TARGET.exists():
        raise SystemExit('golden candidate already exists; refuse to overwrite')
    TARGET.write_bytes(encoded())
    print('candidates', list(scenarios()), TARGET.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
