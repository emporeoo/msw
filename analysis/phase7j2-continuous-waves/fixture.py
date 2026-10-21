"""Continuous waves on the accepted real map and stationary ten-hero roster."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('phase7j2_prior_fixture',
    ROOT / 'analysis/phase7j1-first-wave/fixture.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def full_match(*, schedule='continuous', base_health=None):
    from server.combat_gateway.match_end import MatchEnd, ResultContext, build_result
    combat, runtime = prior.full_match(enabled=False)
    combat.towers.start_objectives()
    combat.enable_waves(schedule=schedule)
    actors, members = {}, {}
    for hero in combat.heroes.values():
        member_guid = ('fixture-%d' % hero.actor_guid).encode()
        actors[hero.actor_guid] = SimpleNamespace(member_guid=member_guid,
            position=hero.actor_guid, player_name='Fixture %d' % hero.actor_guid)
        members[member_guid] = {}
    bases = {row['faction']: guid for guid, row in combat.towers.buildings.units.items()
             if combat.towers.sub_type(guid) == 61}
    context = ResultContext(combat, actors, members, 'phase7j2-fixture')
    combat.match_end = MatchEnd(context.map_guid, {11: 1},
        lambda tick, faction: build_result(context, tick, faction, 0), bases, lock=combat.lock)
    combat.match_end.bind(runtime.lanes[11].movement)
    if base_health is not None:
        hp_max = combat.towers.buildings.hp_max
        combat.towers.buildings.hp_max = lambda guid: base_health if guid in bases.values() else hp_max(guid)
        for guid in bases.values():
            combat.towers.buildings.hp[guid] = base_health
    return combat, runtime


def frames(until):
    for frame in range(1, ((until + 1) * 15 - 1) // 1000 + 1):
        yield frame * 1000 // 15


def current_rows(rows, tick):
    fresh = []
    for row in reversed(rows):
        if row.get('tick') != tick:
            break
        fresh.append(row)
    return reversed(fresh)


def journal_rows(runtime):
    return [[index, list(scope), name, frame.encode().hex()]
            for index, scope, name, frame in runtime.journal]


def positions(combat):
    return [[unit.guid, unit.unit_id, unit.faction, unit.x, unit.z, unit.health,
             bool(combat.ai_movement.movers.get(unit.guid)
                  and combat.ai_movement.movers[unit.guid].moving)]
            for unit in combat.wave_units.values()]


def drain(runtime, lane_cursor, recorder_cursor, *, recorder='seal'):
    lane_cursor, _ = runtime.drain(lane_cursor, 1, 11)
    recorder_cursor, _ = runtime.drain(recorder_cursor, consumer=recorder)
    return lane_cursor, recorder_cursor
