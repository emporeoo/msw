"""Deterministic real-map first-wave journal and authoritative-position seal."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def seal_paths(version):
    """Version 1 is the original candidate pair; successors never overwrite a predecessor."""
    if version == 1:
        return PHASE / 'golden_wave.json', PHASE / 'golden_wave_replay.json'
    return PHASE / ('golden_wave_v%d.json' % version), PHASE / ('golden_wave_v%d_replay.json' % version)


def latest_version():
    found = [int(m.group(1) or 1) for m in (re.fullmatch(r'golden_wave(?:_v(\d+))?\.json', p.name)
             for p in PHASE.glob('golden_wave*.json')) if m]
    return max(found)


SEAL, REPLAY = seal_paths(latest_version())
spec = importlib.util.spec_from_file_location('phase7j1_golden_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def simulate():
    combat, runtime = fixture.full_match()
    positions = []
    try:
        for frame in range(1, 1351):
            runtime.advance_to(frame * 1000 // 15)
            if combat.wave_units:
                positions.append([runtime.total_tick, [
                    [unit.guid, unit.unit_id, unit.faction, unit.x, unit.z, unit.health,
                     bool(combat.ai_movement.movers.get(unit.guid)
                          and combat.ai_movement.movers[unit.guid].moving)]
                    for unit in combat.wave_units.values()]])
        journal = [[index, list(scope), name, frame.encode().hex()]
                   for index, scope, name, frame in runtime.journal]
        summary = dict(duration_ms=runtime.total_tick, frames=runtime.frames_advanced,
                       spawned=sum(row['event'] == 'create' for row in combat.waves.trace),
                       deaths=len(combat.deaths), survivors=len(combat.wave_units),
                       journal_records=len(journal),
                       attack_events=dict(Counter(row['event'] for row in combat.soldier_combat.results)),
                       death_kinds=dict(Counter(row['killer_kind'] for row in combat.deaths)),
                       pool=dict(combat.exp_soldier_pool))
        if summary['spawned'] != 24 or summary['death_kinds'].get('soldier', 0) < 12:
            raise ValueError('full-wave engagement objective missing from seal candidate')
        return dict(schema=1, evidence='INTEGRATION: source reconstruction on real static grid; '
                    'native movement residuals, sight eligibility and bullet timing retain their labels',
                    staging='Unmoved original ten-hero roster; source spawn positions and times; no inputs.',
                    summary=summary, spawn_trace=combat.waves.trace,
                    journal=journal, positions=positions, deaths=combat.deaths,
                    attack_results=combat.soldier_combat.results)
    finally:
        combat.close()


def inputs():
    names = ('wave_data.json', 'wave_spawn.py', 'wave_sight.py', 'soldier_ai.py',
             'soldier_combat.py', 'wave_rewards.py', 'ai_movement.py', 'combat_damage.py',
             'basic_attack.py', 'tower_combat.py', 'match_runtime.py', 'match_economy.py')
    paths = [ROOT / 'server/combat_gateway' / name for name in names]
    paths += [PHASE / 'fixture.py', PHASE / 'source_hashes.json',
              ROOT / 'server/combat_gateway/mapper_data.json',
              ROOT / 'server/combat_gateway/collision.py']
    return {path.relative_to(ROOT).as_posix(): sha(path.read_bytes()) for path in paths}


def verify():
    record = json.loads(REPLAY.read_text(encoding='utf-8'))
    if record['inputs'] != inputs():
        raise ValueError('first-wave golden production inputs changed')
    expected = SEAL.read_bytes()
    first, second = encode(simulate()), encode(simulate())
    if first != expected or second != expected:
        raise ValueError('first-wave journal/position seal mismatch')
    return dict(matched=True, repetitions=2, sha256=sha(expected),
                summary=json.loads(expected)['summary'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', type=int, metavar='VERSION',
                        help='write a fresh successor seal version; existing seals are never replaced')
    args = parser.parse_args()
    if args.write is not None:
        seal, replay = seal_paths(args.write)
        if args.write != latest_version() + 1 or seal.exists() or replay.exists():
            raise SystemExit('fresh successor seal version required')
        first, second = encode(simulate()), encode(simulate())
        if first != second:
            raise SystemExit('two independent simulations differ')
        seal.write_bytes(first)
        record = dict(matched=True, repetitions=2, sha256=sha(first), bytes=len(first),
                      summary=json.loads(first)['summary'], inputs=inputs())
        replay.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        print(json.dumps(record['summary'], sort_keys=True))
    else:
        print(json.dumps(verify(), sort_keys=True))
