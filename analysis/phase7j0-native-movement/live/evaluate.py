"""Independently summarize real client samples and original receiver completions."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1]


def records(log, marker):
    return [json.loads(line.split(marker, 1)[1]) for line in log.splitlines() if marker in line]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run', type=Path)
    cli.add_argument('label')
    args = cli.parse_args()
    run = args.run.resolve()
    assert run.is_relative_to(PHASE / 'private/live')
    target = PHASE / ('live-proof-' + args.label + '.json')
    assert not target.exists(), 'fresh result required'
    raw = (run / 'runtime-final.txt').read_bytes()
    log = raw.decode(errors='replace')
    epoch = log.rsplit('PHASE7J0_EPOCH ', 1)[1].splitlines()[0]
    fresh = log.rsplit('PHASE7J0_EPOCH ' + epoch, 1)[1]
    samples = records(fresh, 'PHASE7J0_SAMPLE ')
    samples = [s for s in samples if s['unit'] is not None]
    moving = [s for s in samples if s['unit']['moving']]
    unique = {(s['unit']['x'], s['unit']['z']) for s in moving}
    enters = records(fresh, 'PHASE7J0_RECV_ENTER ')
    done = records(fresh, 'PHASE7J0_RECV_DONE ')
    handle_enter = records(fresh, 'PHASE7J0_HANDLE_ENTER ')
    handle_done = records(fresh, 'PHASE7J0_HANDLE_DONE ')
    command = json.loads((run / 'command.json').read_text())
    fixture = json.loads((PHASE / 'movement_path.json').read_text())
    final = tuple(fixture['path'][-1])
    stopped = [s for s in samples if not s['unit']['moving']
               and math.dist((s['unit']['x'], s['unit']['z']), final) < 1]
    span = (moving[-1]['tick'] - moving[0]['tick']) / 1000 if moving else 0
    distance = math.dist((stopped[-1]['unit']['x'], stopped[-1]['unit']['z']), final) if stopped else None
    exception_lines = [line for line in fresh.splitlines()
                       if 'Traceback (most recent call last)' in line or 'PHASE7J0_OBSERVER_ERROR' in line]
    server = [json.loads(line) for line in (run / 'server-movement.jsonl').read_text().splitlines()]
    server_moving = [s for s in server if s['moving']]
    wire = [row for message in done if message[-1] == 6 for row in message[0]
            if row[0] == command['guid']]
    # The client uses catch-up interpolation, so its samples are not a native server oracle.
    result = dict(tier='ORIGINAL CLIENT (staged fixture)', epoch_sha256=hashlib.sha256(epoch.encode()).hexdigest(),
        runtime_sha256=hashlib.sha256(raw).hexdigest(), client_samples=len(samples),
        moving_samples=len(moving), distinct_moving_positions=len(unique),
        client_moving_sample_span_seconds=span, stopped_samples=len(stopped), final_distance=distance,
        moving_animation_counts=dict(Counter(s['unit']['animation'] for s in moving)),
        stopped_animation_counts=dict(Counter(s['unit']['animation'] for s in stopped)),
        receiver_enters=len(enters), receiver_completions=len(done), receiver_sequences_equal=enters == done,
        handle_enters=len(handle_enter), handle_completions=len(handle_done), handle_sequences_equal=handle_enter == handle_done,
        exception_count=len(exception_lines), opcode_counts=dict(Counter(m[-1] for m in done)),
        source_order=[m[-1] for m in done], delivered_fixture_records=wire,
        server_command_tick=command['tick'], server_moving_frames=len(server_moving),
        native_sight_parity_claimed=False, visible_video_review_required=True)
    result['measured_checks_pass'] = (span >= 3 and len(unique) >= 10 and len(stopped) >= 10
        and distance < 1 and enters == done and handle_enter == handle_done
        and not exception_lines and any('run' in str(s['unit']['animation']) for s in moving)
        and any('idle' in str(s['unit']['animation']) for s in stopped))
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
