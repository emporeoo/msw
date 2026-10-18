"""New replay candidates with independent numeric assertions before serialization."""
import argparse
import hashlib
import json
import sys
from baseline import ROOT, PHASE

sys.path.insert(0, str(ROOT))
from server.combat_gateway.tests.test_phase7h2_hero_combat import (
    ORACLE, organic, send_attack, at, engine_fixture, drive)


def derive():
    scenarios = {}
    e, r, h, v, m = organic()
    send_attack(e, m, v)
    at(r, 38000)
    assert len(e.deaths) == 1 and not v.is_dead
    hits = [row for row in e.attacks.results if row['event'] == 'hit' and row.get('applied')]
    assert all(row['requested'] == ORACLE.damage(100, 79) for row in hits)
    assert e.deaths[0]['gold'] == 260 and e.deaths[0]['exp'] == 36
    scenarios['full_health_organic_death_reborn'] = capture(e, r)
    e, r, h, v, m = organic()
    secondary = e.heroes[17]
    secondary.x, secondary.z = 20, -8
    send_attack(e, m, v)
    at(r, 400)
    hits = next(row for row in e.attacks.results if row['event'] == 'hit')['victims']
    assert [row['requested'] for row in hits] == [ORACLE.damage(100, 79)] * 2
    scenarios['primary_and_secondary'] = capture(e, r)
    for mode in ('damage_assist', 'proximity_only'):
        e, r, _ = engine_fixture(ally_near=mode == 'proximity_only', extra_human={12})
        if mode == 'damage_assist':
            e.apply_hero_damage(e.context(12), e.heroes[16], 1)
        e.schedule_hero_damage('lethal', 500, e.context(11), e.heroes[16], 2140)
        drive(r, 12000)
        expected, _ = ORACLE.rewards({}, dict(guid=11), [dict(guid=12)])
        assert e.deaths[0]['rewards'] == expected
        assert e.heroes[12].assist_count == (mode == 'damage_assist')
        scenarios[mode] = capture(e, r)
    e, r, _ = engine_fixture()
    for index, due in enumerate((500, 12000, 24000)):
        e.schedule_hero_damage(str(index), due, e.context(11), e.heroes[16], 2140)
    drive(r, 38000)
    assert [row['gold'] for row in e.deaths] == [
        ORACLE.rewards(dict(deaths=index), dict(guid=11), first=index == 0)[0]['11']['gold']
        for index in range(3)]
    scenarios['repeated_death_bounty_cycles'] = capture(e, r)
    return dict(phase='7H-2', tier='host integration, no original-client evidence', scenarios=scenarios)


def capture(engine, runtime):
    return dict(frames=[dict(index=index, scope=scope, name=name, wire=frame.encode().hex())
                        for index, scope, name, frame in runtime.journal],
                deaths=engine.deaths,
                heroes={str(guid): dict(health=hero.health, gold=hero.gold, exp=hero.exp,
                    level=hero.level, kills=hero.kill_count, deaths=hero.death_count,
                    assists=hero.assist_count, dead=hero.is_dead) for guid, hero in engine.heroes.items()})


def encoded():
    return (json.dumps(derive(), sort_keys=True, indent=2) + '\n').encode()


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--out', type=str)
    cli.add_argument('--compare', type=str)
    args = cli.parse_args()
    raw = encoded()
    if args.compare:
        assert (ROOT / args.compare).read_bytes() == raw, '7H-2 replay changed'
    if args.out:
        path = (ROOT / args.out).resolve()
        assert path.is_relative_to(PHASE)
        with path.open('xb') as stream:
            stream.write(raw)
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(),
                         scenarios=len(json.loads(raw)['scenarios']))))
