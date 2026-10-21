"""Versioned continuous-wave journal/position/state digest with deterministic replay."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('phase7j2_golden_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def state(combat, runtime):
    return dict(tick=runtime.total_tick,
        heroes=[[h.guid, h.level, h.exp, h.gold, h.total_gold, h.health, h.is_dead,
                 h.x, h.z, h.kill_count, h.death_count] for h in combat.heroes.values()],
        buildings=[[guid, row['unit_id'], row['is_dead'], combat.towers.buildings.hp.get(guid)]
                   for guid, row in combat.towers.buildings.units.items()],
        pool=dict(combat.exp_soldier_pool), reborn=dict(combat.reborn),
        pending_delete=list(combat.pending_delete))


def simulate(*, schedule='continuous', duration_ms=340000):
    combat, runtime = fixture.full_match(schedule=schedule)
    cursor = runtime.register_consumer('seal')
    lane = 0
    journal_digest, position_digest, state_digest = [hashlib.sha256() for _ in range(3)]
    counts, opcodes, deaths, unit_ids = Counter(), Counter(), Counter(), Counter()
    pushes, creations, checkpoints = [], [], {}
    journal_count = 0
    peak_alive = 0
    try:
        for tick in fixture.frames(duration_ms):
            runtime.advance_to(tick)
            if combat.game_over:
                raise ValueError('natural match ended before the requested golden duration')
            rows = fixture.journal_rows(runtime)
            # First-wave storage keeps prior rows, while continuous mode compacts every frame.
            rows = rows[cursor - runtime.journal_base:]
            for row in rows:
                journal_digest.update(encode(row))
                opcodes[row[2]] += 1
            journal_count += len(rows)
            position_digest.update(encode([tick, fixture.positions(combat)]))
            state_digest.update(encode(state(combat, runtime)))
            for row in fixture.current_rows(combat.waves.trace, tick):
                counts[row['event']] += 1
                if row['event'] == 'create':
                    creations.append(row)
                    unit_ids[str(row.get('unit_id', combat.wave_units[row['guid']].unit_id))] += 1
                elif row['event'] == 'due':
                    pushes.append(row)
            deaths.update(row.get('killer_kind', 'unknown')
                          for row in fixture.current_rows(combat.deaths, tick))
            peak_alive = max(peak_alive, sum(not unit.is_dead for unit in combat.wave_units.values()))
            lane, cursor = fixture.drain(runtime, lane, cursor)
            if tick in (37933, 60000, 120000, 300000, 340000):
                checkpoints[str(tick)] = dict(journal_records=journal_count,
                    journal_sha256=journal_digest.hexdigest(), positions_sha256=position_digest.hexdigest(),
                    state_sha256=state_digest.hexdigest(), counters=dict(counts), deaths=dict(deaths),
                    retained_soldiers=len(combat.wave_units), peak_alive_so_far=peak_alive)
        return dict(schema=1,
            evidence='INTEGRATION: deterministic source reconstruction on accepted real static grid; '
                     'client native RUN_ENV_SERVER is not dedicated-server parity',
            staging='Stationary original ten-hero roster, towers and objectives; source spawn positions '
                    'and times, natural base HP, real MatchEnd with ResultContext; no inputs.',
            schedule=schedule, duration_ms=runtime.total_tick, frames=runtime.frames_advanced,
            journal_records=journal_count, journal_sha256=journal_digest.hexdigest(),
            positions_sha256=position_digest.hexdigest(), state_sha256=state_digest.hexdigest(),
            opcodes=dict(opcodes), counters=dict(counts), death_kinds=dict(deaths),
            created_unit_ids=dict(unit_ids), peak_alive_soldiers=peak_alive,
            survivors=len(combat.wave_units), pool=dict(combat.exp_soldier_pool),
            pushes=pushes, creations=creations, checkpoints=checkpoints)
    finally:
        combat.close()


def compare_first_prefix():
    first = simulate(schedule='first', duration_ms=37933)
    continuous = simulate(duration_ms=37933)
    fields = ('journal_records', 'journal_sha256', 'positions_sha256', 'state_sha256',
              'opcodes', 'death_kinds', 'survivors', 'pool')
    differences = [key for key in fields if first[key] != continuous[key]]
    return dict(matched=not differences, through_ms=37933, fields=list(fields),
                differing_fields=differences,
                first={key: first[key] for key in fields},
                continuous={key: continuous[key] for key in fields})


def inputs():
    paths = sorted((ROOT / 'server/combat_gateway').glob('*.py'))
    paths += sorted((ROOT / 'server/combat_gateway').glob('*.json'))
    paths += [PHASE / 'fixture.py', PHASE / 'golden_continuous.py']
    return {path.relative_to(ROOT).as_posix(): sha(path.read_bytes()) for path in paths}


def paths(version):
    return (PHASE / ('golden_continuous_v%d.json' % version),
            PHASE / ('golden_continuous_v%d_replay.json' % version))


def latest_version():
    return max(int(path.stem.split('_v')[1]) for path in PHASE.glob('golden_continuous_v*.json')
               if not path.stem.endswith('_replay'))


def verify(version=None):
    version = latest_version() if version is None else version
    seal, replay = paths(version)
    record = json.loads(replay.read_text(encoding='utf-8'))
    if record['inputs'] != inputs():
        raise ValueError('continuous golden production inputs changed')
    expected = seal.read_bytes()
    first, second = encode(simulate()), encode(simulate())
    if first != expected or second != expected:
        raise ValueError('continuous journal/position/state seal mismatch')
    prefix = compare_first_prefix()
    if not prefix['matched']:
        raise ValueError('continuous first-wave prefix differs: ' + repr(prefix))
    return dict(matched=True, repetitions=2, sha256=sha(expected),
                prefix=prefix, bytes=len(expected))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', type=int, metavar='VERSION')
    parser.add_argument('--verify', type=int, default=None, metavar='VERSION')
    parser.add_argument('--prefix-only', action='store_true')
    args = parser.parse_args()
    if args.prefix_only:
        record = compare_first_prefix()
        print(json.dumps(record, sort_keys=True))
        raise SystemExit(0 if record['matched'] else 1)
    if args.write is not None:
        seal, replay = paths(args.write)
        if args.write < 1 or seal.exists() or replay.exists():
            raise SystemExit('fresh seal version required')
        pinned = inputs()
        first, second = encode(simulate()), encode(simulate())
        if first != second:
            raise SystemExit('two independent continuous simulations differ')
        prefix = compare_first_prefix()
        if not prefix['matched']:
            raise SystemExit('continuous first-wave prefix differs: ' + repr(prefix))
        if pinned != inputs():
            raise SystemExit('production inputs changed during seal generation')
        seal.write_bytes(first)
        record = dict(matched=True, repetitions=2, sha256=sha(first), bytes=len(first),
            inputs=pinned, prefix=prefix,
            summary={key: value for key, value in json.loads(first).items()
                     if key not in ('pushes', 'creations')})
        replay.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        print(json.dumps(record['summary'], sort_keys=True))
    else:
        print(json.dumps(verify(args.verify), sort_keys=True))
