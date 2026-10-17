"""Independent-review probes for 7F-1 (review artifact; not part of the accepted suite).

Exercises production CombatDamage/RuntimeGuids/PairedMatch directly. Never executes
recovered client Python. Prints a JSON record of each probe outcome.
"""
from pathlib import Path
import json
import sys
import threading

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.combat_damage import CombatDamage, UnsupportedCombat
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.combat_gateway.tests.test_selection_accept import unpack


def engine(guids=None):
    e = CombatDamage([dict(guid=11 + i, unit_id=1001, actor_guid=i + 1,
        faction=1 if i < 5 else 2, x=-500. if i else 0., z=-500. if i else -10.)
        for i in range(10)], {11}, guids or RuntimeGuids())
    c = e.context(11)
    return e, c, e.create_target(c, 0., 0., .5)


def kinds(e):
    return [unpack(f)[-1] for _, f in e.frames_since(0)[1]]


out = {}

# P1 double payout: many lethal candidates across exact-zero, overkill and repeats, same frame.
e, c, v = engine()
for base in (1226, 5000, 1, 1226):
    e.apply_direct_damage(c, v, base)
e.advance(66); e.advance(132); e.advance(198)
out['p1_same_frame_lethal_storm'] = dict(kinds=kinds(e), gold=c.caster.gold, exp=c.caster.exp,
    deaths=len(e.deaths), final_health=v.health)

# P2 concurrent advance from two "peer" threads plus a scheduler thread.
e, c, v = engine()
for i in range(50):
    e.schedule_damage('k%d' % i, 66, c, v, 1226)
barrier = threading.Barrier(8)
def run(t):
    barrier.wait()
    for tick in range(66, 400, 33):
        e.advance(tick)
threads = [threading.Thread(target=run, args=(i,)) for i in range(8)]
[t.start() for t in threads]; [t.join() for t in threads]
out['p2_threaded_peers'] = dict(kinds=kinds(e), gold=c.caster.gold, deaths=len(e.deaths),
    already_dead=sum(r.get('reason') == 'already_dead' for r in e.results))

# P3 direct-API window: lethal applied outside the scheduler, then a second friendly hero
# moves within reward range before the drain. Shows the drain-time reward recheck behaviour.
e, c, v = engine()
e.apply_direct_damage(c, v, 1226)
try:
    e.advance(66, [dict(guid=12, x=10., z=0.)])
    p3 = dict(raised=None)
except UnsupportedCombat as error:
    p3 = dict(raised=str(error))
p3.update(health=v.health, is_dead=v.is_dead, death_queue=len(e.death_queue), deaths=len(e.deaths))
try:
    e.advance(132, [dict(guid=12, x=-500., z=-500.)])
    later = e.apply_direct_damage(c, v, 100)
    p3['later_hit'] = later
except UnsupportedCombat as error:
    p3['later_hit_raised'] = str(error)
p3.update(final_is_dead=v.is_dead, final_deaths=len(e.deaths), kinds=kinds(e))
out['p3_drain_recheck_window'] = p3

# P4 allocator: cures first then target (live order), concurrent allocation uniqueness.
g = RuntimeGuids()
cures = [g.allocate() for _ in range(6)]
e, c, v = engine(g)
ids = []
lock = threading.Lock()
def grab():
    for _ in range(1000):
        n = g.allocate()
        with lock: ids.append(n)
ts = [threading.Thread(target=grab) for _ in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
out['p4_allocator'] = dict(cures=cures, target=v.guid, concurrent_unique=len(set(ids)) == len(ids) == 8000,
    min_concurrent=min(ids))

# P5 negative/zero cursor and closed-state cursor reads.
e, c, v = engine()
e.close()
try:
    e.frames_since(1); p5 = 'no error'
except UnsupportedCombat as error:
    p5 = str(error)
out['p5_closed_cursor_read'] = dict(frames_since_1=p5, frames_since_0=e.frames_since(0), gold_rows=e.gold_rows())

# P6 exp/gold wire types on 258/248.
e, c, v = engine()
e.apply_direct_damage(c, v, 1226); e.advance(66)
rows = [unpack(f) for _, f in e.frames_since(0)[1]]
out['p6_wire_types'] = dict(exp258=[type(x).__name__ for x in rows[-2][1:3]],
    gold248=repr(rows[-1][3]), exp248=repr(rows[-1][4]))

print(json.dumps(out, indent=1, default=str))
