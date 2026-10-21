"""Natural stationary-roster base victory, OVER freeze, shutdown and teardown evidence."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase7j2_natural_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def run():
    combat, runtime = fixture.full_match()
    end = combat.match_end
    lane, cursor = 0, runtime.register_consumer('seal')
    counts, deaths, packets = Counter(), Counter(), Counter()
    tick = 0
    try:
        for tick in fixture.frames(1800000):
            runtime.advance_to(tick)
            counts.update(row['event'] for row in fixture.current_rows(combat.waves.trace, tick))
            deaths.update(row.get('killer_kind', 'unknown')
                          for row in fixture.current_rows(combat.deaths, tick))
            packets.update(row[2] for row in fixture.journal_rows(runtime)[cursor - runtime.journal_base:])
            lane, cursor = fixture.drain(runtime, lane, cursor)
            if end.is_gameover:
                break
        if not end.is_gameover:
            raise ValueError('natural match did not reach OVER within 30 minutes')
        frozen = dict(trace=list(combat.waves.trace), deaths=list(combat.deaths),
                      soldiers=fixture.positions(combat), pool=dict(combat.exp_soldier_pool))
        stop_at = runtime.loop.frame_index + 300
        for frame in range(runtime.loop.frame_index + 1, stop_at + 1):
            runtime.advance_to(frame * 1000 // 15)
            packets.update(row[2] for row in fixture.journal_rows(runtime)[cursor - runtime.journal_base:])
            lane, cursor = fixture.drain(runtime, lane, cursor)
        after = dict(trace=list(combat.waves.trace), deaths=list(combat.deaths),
                     soldiers=fixture.positions(combat), pool=dict(combat.exp_soldier_pool))
        record = dict(schema=1,
            evidence='INTEGRATION: reconstructed stationary-roster natural lifetime, not live client proof',
            staging='Original ten-hero roster, accepted real map, towers/objectives and continuous waves; '
                    'natural base current/max HP, no inputs, real MatchEnd/ResultContext.',
            over_tick=end.over_tick, reason=end.result['reason'], failed_faction=end.result['failed_faction'],
            counters=dict(counts), deaths=dict(deaths), packets=dict(packets),
            freeze_ms=20000, gameplay_frozen=frozen == after,
            runtime_tick_frozen=runtime.total_tick == end.over_tick,
            shutdown=end.shutdown, shutdown_count=end.shutdown_count,
            game_over_packets=packets['NotifyGameOver'],
            input_sha256={path.relative_to(fixture.ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted((fixture.ROOT / 'server/combat_gateway').glob('*.py'))
                          + [PHASE / 'fixture.py', PHASE / 'natural_lifetime.py']})
    finally:
        combat.close()
    record['teardown'] = dict(combat_closed=combat.closed, runtime_closed=runtime.closed,
        wave_units=len(combat.wave_units), events=len(combat.events), journal=len(runtime.journal),
        ai_states=len(combat.soldier_ai.states), movers=len(combat.ai_movement.movers))
    record['passed'] = (record['reason'] == 1 and record['gameplay_frozen']
        and record['runtime_tick_frozen'] and record['shutdown'] and record['shutdown_count'] == 1
        and record['game_over_packets'] == 1
        and record['teardown'] == dict(combat_closed=True, runtime_closed=True,
            wave_units=0, events=0, journal=0, ai_states=0, movers=0))
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    if not args.label.replace('-', '').replace('_', '').isalnum():
        raise SystemExit('invalid label')
    target = PHASE / ('natural-lifetime-%s.json' % args.label)
    if target.exists():
        raise SystemExit('record exists; choose a fresh label')
    record = run()
    target.write_text(json.dumps(record, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({key: record[key] for key in ('passed', 'over_tick', 'reason',
        'counters', 'deaths', 'gameplay_frozen', 'shutdown')}))
