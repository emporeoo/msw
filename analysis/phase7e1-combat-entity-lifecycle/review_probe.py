"""Independent-review probe for 7E-1 (review artifact, not part of the accepted suite).

Re-derives the delay-show inventory from recovered building.py by AST literal parsing
(no recovered code executed) and exercises lifecycle edge cases the accepted tests do
not cover: same-tick timer/trigger overlap, delayed cursor consumption, paired peer
position sampling, survivor teardown and death-before-delay. Writes review_probe.json.
"""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
BUILDING_PY = ROOT / 'recovered-client/original/py/dd27448d.py'
EXPECTED = 'e9f03e1d0947f93ca691950117ee0fe79c2657d94c2d718d3f4fb3666e1b48dc'

from server.combat_gateway.building_entities import BuildingEntities, DATA  # noqa: E402
from server.combat_gateway.paired_match import PairedMatch  # noqa: E402
from server.combat_gateway.static_world import DATA as STARTUP  # noqa: E402
from server.combat_gateway.tests.test_selection_accept import unpack  # noqa: E402
from server.combat_gateway.tests.test_static_world import world_session  # noqa: E402


def source_inventory():
    data = BUILDING_PY.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise SystemExit('building.py hash mismatch')
    tree = ast.parse(data.decode('utf-8'))
    node = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], 'id', None) == 'DataList')
    rows = ast.literal_eval(node)
    subtype = {b['unit_id']: b['sub_type'] for b in DATA['buildings']}
    delayed = [r for r in rows if r.get('delay_show_time')]
    return dict(placements=len(rows), delayed=len(delayed),
                delayed_subtypes=dict(Counter(subtype[r['unit_id']] for r in delayed)),
                distances=sorted({r.get('delay_show_distance', 800) for r in delayed}),
                cure_towers=sorted(r['id'] for r in delayed if subtype[r['unit_id']] == 631),
                zero_facing_delayed=[r['id'] for r in delayed if not r.get('facing', 0)])


def engine():
    world, _, session, hall = world_session()
    world.create_heroes(session, hall)
    world.create_buildings(session, hall)
    world.lifecycle.close()
    return BuildingEntities(world.buildings, STARTUP['buildings']), world


def stop_audience(e, guid):
    return [f for f, n, fr in e.events if n == 'NotifyBuildingStopDelayShow' and unpack(fr)[0] == [guid]]


def per_faction(e, guid, faction):
    return [unpack(fr)[-1] for _, fr in e.frames_since(0, faction)[1]
            if unpack(fr)[-1] == 351 and unpack(fr)[0] == [guid]
            or unpack(fr)[-1] == 245 and unpack(fr)[0] == e.cures.get(guid)]


def main():
    r = dict(source_inventory=source_inventory())

    # Same-tick timer + hostile hero inside distance.
    e, _ = engine()
    m = e.mapper_buildings[23]
    e.advance(13000, [dict(faction=2, x=m['x'], z=m['z'])])
    r['same_tick'] = dict(audience=stop_audience(e, 23), f1=per_faction(e, 23, 1), f2=per_faction(e, 23, 2))

    # Trigger strictly before timer, then repeated proximity after timer.
    e, _ = engine()
    for t in (12999, 13000, 13001, 20000):
        e.advance(t, [dict(faction=2, x=m['x'], z=m['z'])])
    r['trigger_then_timer'] = dict(audience=stop_audience(e, 23), f1=per_faction(e, 23, 1),
                                   f2=per_faction(e, 23, 2))

    # Delayed consumer: one cursor polls every tick, the other once at the end.
    e, _ = engine()
    eager, collected = 0, []
    for t in range(66, 26000, 66):
        e.advance(t, [dict(faction=2, x=m['x'], z=m['z'])] if t > 5000 else [])
        if t == 18018:
            e.register_tower_spell(37, e.catalog[37]['tower_spell'])
            e.kill_tower(37, 11)
        eager, frames = e.frames_since(eager, 1)
        collected.extend(frames)
    _, lagged = e.frames_since(0, 1)
    r['delayed_cursor_identical'] = [unpack(f) for _, f in collected] == [unpack(f) for _, f in lagged]
    r['faction_isolation'] = dict(
        f1_351=sum(unpack(f)[-1] == 351 for _, f in e.frames_since(0, 1)[1]),
        f2_351=sum(unpack(f)[-1] == 351 for _, f in e.frames_since(0, 2)[1]),
        broadcast_351=sum(1 for a, n, _ in e.events if n == 'NotifyBuildingStopDelayShow' and a is None))

    # Death with spell before the cure exists, then the timer.
    e, _ = engine()
    e.register_tower_spell(23, e.catalog[23]['tower_spell'])
    e.kill_tower(23, 11)
    e.advance(1)
    e.advance(13000)
    r['death_before_delay'] = dict(cure_created=23 in e.cures, stop_351_after_death=len(stop_audience(e, 23)),
                                   spell_entry_left=23 in e.building_spell_dict)

    # Spell registered then teardown: no stale state; repeated kill is a no-op.
    e, _ = engine()
    e.advance(13000)
    e.register_tower_spell(24, e.catalog[24]['tower_spell'])
    first, second = e.kill_tower(24, 11), e.kill_tower(24, 11)
    try:
        e.register_tower_spell(24, e.catalog[24]['tower_spell'])
        reregister_dead = 'accepted'
    except ValueError:
        reregister_dead = 'rejected'
    e.close()
    r['spell_hook'] = dict(first_kill=first, repeat_kill=second, reregister_dead=reregister_dead,
                           spells_after_close=len(e.building_spell_dict))

    # Paired: peer movement positions, survivor after first disconnect, final close.
    _, world = engine()
    shared = PairedMatch()
    lc = shared.bind_building_entities(world.buildings, STARTUP['buildings'])
    def gw(entity, x, z, guid):
        mv = SimpleNamespace(unit_guid=guid, x=x, z=z)
        sess = SimpleNamespace(gameplay=SimpleNamespace(movement=mv))
        return SimpleNamespace(hall=SimpleNamespace(player_entity_id=entity),
                               sessions=SimpleNamespace(current=sess))
    hostile = next(h for h in world.heroes if h['faction'] == 2)
    m24 = lc.mapper_buildings[23]
    a, b = shared.entity_ids[0], shared.entity_ids[1]
    shared.gateways[a] = gw(a, 0, 0, next(h['guid'] for h in world.heroes if h['faction'] == 1))
    shared.gateways[b] = gw(b, m24['x'], m24['z'], hostile['guid'])
    shared.update_lifecycle(66, [dict(h) for h in world.heroes])
    peer_trigger = stop_audience(lc, 23)
    shared.disconnect_gateway(shared.gateways[b], None)
    survivor_open = not lc.closed
    shared.update_lifecycle(13000, [dict(h) for h in world.heroes])
    survivor_cures = len(lc.cures)
    shared.disconnect_gateway(shared.gateways[a], None)
    r['paired'] = dict(peer_position_trigger_audience=peer_trigger, survivor_open=survivor_open,
                       survivor_cures=survivor_cures, closed_after_last=lc.closed,
                       match_cleared=shared.building_entities is None)
    (OUT / 'review_probe.json').write_text(json.dumps(r, indent=2) + '\n')
    print(json.dumps(r, indent=2))


if __name__ == '__main__':
    main()
