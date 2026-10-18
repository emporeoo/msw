"""Phase 7H-1 golden replay.

Two independent jobs:

1. **Seal preservation.** Replays the fifteen sealed 7G-2B scenarios through the accepted
   7G-2B golden module and records their digest, so a 7H-1 regression in any historical
   scenario fails loudly. The sealed files themselves are never rewritten.
2. **New 7H-1 traces.** Drives three focused hero-death scenarios through the production
   engine and the production ``MatchRuntime`` and records every outbound notification as
   ``(name, plain-frame hex)`` plus a compact state snapshot.

The harness is phase-local and read-only with respect to production code.
"""
import argparse
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from server.combat_gateway.combat_damage import CombatDamage
from server.combat_gateway.match_runtime import MatchRuntime
from server.combat_gateway.runtime_guids import RuntimeGuids
from server.dev_gateway.protocol import decode
import msgpack

VICTIM = 16


class StubLifecycle:
    def advance(self, total_tick, heroes):
        pass

    def events_since(self, cursor):
        return cursor, []

    def close(self):
        pass


def engine():
    rows = []
    for index in range(10):
        guid = 11 + index
        faction = 1 if index < 5 else 2
        if guid == 11:
            x, z = 0., -10.
        elif guid == VICTIM:
            x, z = 520., 498.
        elif faction == 1:
            x, z = -500., -500.
        else:
            x, z = 520., 470.
        rows.append(dict(guid=guid, unit_id=1001, actor_guid=index + 1, faction=faction, x=x, z=z))
    combat = CombatDamage(rows, {11}, RuntimeGuids())
    runtime = MatchRuntime(combat, 0, lifecycle=StubLifecycle(), gold_rows=combat.gold_rows())
    combat.runtime = runtime
    return combat, runtime


def snapshot(combat):
    victim = combat.heroes[VICTIM]
    attacker = combat.heroes[11]
    return dict(
        tick=combat.tick, event_count=len(combat.events), deaths=len(combat.deaths),
        reborn=dict(combat.reborn), is_first_blood=combat.is_first_blood,
        faction_kill_info=dict(combat.faction_kill_info),
        faction_die_info=dict(combat.faction_die_info),
        attacker=dict(gold=attacker.gold, total_gold=attacker.total_gold, exp=attacker.exp,
                      total_exp=attacker.total_exp, level=attacker.level,
                      kill_count=attacker.kill_count, cur_kill_count=attacker.cur_kill_count,
                      kill_any_unit_cnt=attacker.kill_any_unit_cnt),
        victim=dict(health=victim.health, max_health=victim.max_health, mana=victim.mana,
                    is_dead=victim.is_dead, status=victim.status, level=victim.level,
                    x=victim.x, z=victim.z, death_count=victim.death_count,
                    cur_death_count=victim.cur_death_count, last_kill_count=victim.last_kill_count))


def record(combat, runtime, until, step=66):
    """Record every new match-journal row, in order, plus a per-step state snapshot."""
    frames, states = [], []
    cursor = 0
    for now in range(0, until + 1, step):
        runtime.advance_to(now)
        for frame_index, scope, name, frame in runtime.journal[cursor:]:
            values = msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'],
                                     raw=False, strict_map_key=False)
            frames.append([name, frame.encode().hex(), values.pop(), list(scope), frame_index])
        cursor = len(runtime.journal)
        states.append(dict(now=now, journal=len(runtime.journal), **snapshot(combat)))
    return dict(frames=frames, states=states, opcodes=[row[2] for row in frames])


def scenario_level_one_kill():
    combat, runtime = engine()
    combat.schedule_hero_damage('kill', 500, combat.context(11), combat.hero_victim(VICTIM), 2140)
    return record(combat, runtime, 12000)


def scenario_level_three_kill():
    combat, runtime = engine()
    victim = combat.hero_victim(VICTIM)
    victim.attributes.grow(3)
    victim.level = 3
    combat.economy._sync_derived(victim)
    attacker = combat.heroes[11]
    attacker.attributes.grow(2)
    attacker.level = 2
    combat.economy._sync_derived(attacker)
    combat.schedule_hero_damage('kill', 500, combat.context(11), victim, int(victim.health))
    return record(combat, runtime, 12000)


def scenario_kill_then_over():
    combat, runtime = engine()
    combat.schedule_hero_damage('kill', 500, combat.context(11), combat.hero_victim(VICTIM), 2140)
    for now in range(0, 2001, 66):
        runtime.advance_to(now)
    combat.game_over = True
    return record(combat, runtime, 20000)


SCENARIOS = (
    ('level_one_solo_hero_kill', scenario_level_one_kill),
    ('level_three_solo_hero_kill', scenario_level_three_kill),
    ('hero_kill_then_over_freeze', scenario_kill_then_over),
)


def sealed():
    spec = importlib.util.spec_from_file_location(
        'golden_rescoped', ROOT / 'analysis/phase7g2b-economy-leveling/golden_rescoped.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = module.encoded(module.derive())
    value = json.loads(data)
    return dict(sha256=hashlib.sha256(data).hexdigest(),
                scenarios=len(value['cases']),
                frames=sum(len(session['frames']) for case in value['cases'].values()
                           for session in case['sessions']),
                historical_seal_sha256=value['historical_seal_sha256'])


def derive():
    traces = {name: scenario() for name, scenario in SCENARIOS}
    return dict(phase='7H-1', status='phase-owned golden candidate', sealed_7g2b=sealed(),
                clock='injected integers; 15 Hz integer grid',
                frame_oracle='combat event journal (name, plain-frame hex, audience) in order',
                scenarios=traces)


def encoded(record):
    return (json.dumps(record, indent=1, sort_keys=True) + '\n').encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--compare', type=Path)
    args = cli.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(PHASE):
        raise SystemExit('the golden record must stay inside the phase directory')
    if out.exists():
        raise SystemExit('reruns require a fresh golden path')
    data = encoded(derive())
    if args.compare:
        if data != args.compare.read_bytes():
            raise SystemExit('7H-1 golden replay is not deterministic')
    out.write_bytes(data)
    value = json.loads(data)
    print(json.dumps(dict(scenarios=len(value['scenarios']),
                          frames={name: len(body['frames']) for name, body in value['scenarios'].items()},
                          sealed_7g2b=value['sealed_7g2b'],
                          sha256=hashlib.sha256(data).hexdigest(),
                          deterministic_with_compare=bool(args.compare)), indent=1))


if __name__ == '__main__':
    main()
