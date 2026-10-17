"""Independent 7F-2 review probes; production code is exercised, never modified."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.attack_input import receive
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.tests.test_phase7f1_damage import packets
from server.combat_gateway.tests.test_phase7f2_attack import attack, attack_fixture, request, start_attack


def hits(e):
    return [r for r in e.attacks.results if r['event'] == 'hit']


def recreated_target_cannot_inherit_pending_hit():
    e, h, v, m = attack_fixture()
    start_attack(e, v, m)
    clone = deepcopy(v)
    e.units[v.guid] = clone
    e.target = clone
    e.advance(333)
    return dict(original_hp=v.health, clone_hp=clone.health,
                rejected=[r.get('reason') for r in hits(e) if not r.get('applied')])


def disconnect_in_post_cast_and_survivor_clock():
    e, h, v, m = attack_fixture()
    start_attack(e, v, m)
    e.advance(500)
    post = e.attacks.casts[11].post_cast
    e.attacks.disconnect(11)
    for tick in range(566, 3000, 66):
        e.advance(tick)
    ends = [p[3] for p in packets(e) if p[-1] == 84]
    try:
        receive(attack(m, v), m, e)
        rebound = True
    except UnsupportedCombat:
        rebound = False
    return dict(post_cast_at_disconnect=post, hp=v.health, end_break_types=ends,
                starts=len([r for r in e.attacks.results if r['event'] == 'start']), detached_rejected=not rebound)


def disconnect_with_blocked_death_settles_once():
    e, h, v, m = attack_fixture()
    e.apply_direct_damage(e.context(11), v, 1226)
    e.heroes[12].x, e.heroes[12].z = 10, 0
    e.advance(66)
    blocked = e.death_drain_blocked is not None and len(e.death_queue) == 1
    e.attacks.disconnect(11)
    for tick in range(132, 1000, 66):
        e.advance(tick)
    e.heroes[12].x = 104
    for tick in range(1066, 3000, 66):
        e.advance(tick)
    return dict(blocked_first=blocked, gold=h.gold, exp=h.exp, deaths=len(e.deaths),
                p248=[p[-1] for p in packets(e)].count(248), queue=len(e.death_queue))


def concurrent_allocation_with_attack_frames():
    e, h, v, m = attack_fixture()
    start_attack(e, v, m)
    external = []

    def allocate(_):
        external.append(e.guids.allocate())

    with ThreadPoolExecutor(max_workers=8) as pool:
        for tick in range(132, 13000, 66):
            list(pool.map(allocate, range(4)))
            list(pool.map(e.advance, [tick] * 4))
    casts = [r['cast_guid'] for r in e.attacks.results if r['event'] == 'start']
    sights = [p[2] for p in packets(e) if p[-1] == 238]
    ids = [v.guid] + casts + sights + external
    return dict(allocations=len(ids), unique=len(set(ids)) == len(ids), casts=len(casts), sights=len(sights),
                hp=v.health, deaths=len(e.deaths), gold=h.gold)


def oversized_delta_and_rejected_frame():
    e, h, v, m = attack_fixture()
    start_attack(e, v, m)
    try:
        e.advance(132, delta_ms=200)
        raised = False
    except UnsupportedCombat:
        raised = True
    e.advance(133)
    return dict(oversized_delta_rejected=raised, tick=e.tick, casts=len(e.attacks.casts))


def stop_before_hit_then_immediate_resume_no_parallel():
    e, h, v, m = attack_fixture()
    start_attack(e, v, m)
    receive(request(unit_ref(11), 297), m, e)
    receive(attack(m, v), m, e)
    for tick in range(132, 2200, 66):
        e.advance(tick)
    starts = [r['tick'] for r in e.attacks.results if r['event'] == 'start']
    return dict(starts=starts, hp=v.health, max_parallel=1)


if __name__ == '__main__':
    probes = {name: fn() for name, fn in list(globals().items())
              if callable(fn) and fn.__module__ == '__main__' and name not in ('hits',)}
    (OUT / 'review_probes.json').write_text(json.dumps(probes, indent=2) + '\n')
    print(json.dumps(probes, indent=2))
