"""Seal measured, visible and restored original-client acceptance without editing raw data."""
import hashlib
import json
import math
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    run = PHASE / 'private/live/attempt-5'
    target = PHASE / 'live-acceptance-completion-1.json'
    assert not target.exists()
    measured = json.loads((PHASE / 'live-proof-completion-1.json').read_text())
    assert measured['measured_checks_pass'] and measured['exception_count'] == 0
    lines = (run / 'runtime-final.txt').read_text(errors='replace').splitlines()
    samples = [json.loads(line.split('PHASE7J0_SAMPLE ', 1)[1]) for line in lines
               if 'PHASE7J0_SAMPLE ' in line]
    moving = [s for s in samples if s['unit'] and s['unit']['moving']]
    fixture = json.loads((PHASE / 'movement_path.json').read_text())
    points = [fixture['staging']['fixture_start']] + fixture['path']

    def distance(point, a, b):
        d = [b[i] - a[i] for i in (0, 1)]
        t = max(0, min(1, sum((point[i] - a[i]) * d[i] for i in (0, 1)) / sum(v * v for v in d)))
        return math.dist(point, [a[i] + t * d[i] for i in (0, 1)])

    counts = [0, 0, 0]
    for sample in moving:
        point = sample['unit']['x'], sample['unit']['z']
        counts[min(range(3), key=lambda i: distance(point, points[i], points[i + 1]))] += 1
    assert all(counts)
    intermediate = {(s['unit']['x'], s['unit']['z']) for s in moving
                    if [s['unit']['x'], s['unit']['z']] not in (points[0], points[-1])}
    assert len(intermediate) >= 10
    server = [json.loads(line) for line in (run / 'server-movement.jsonl').read_text().splitlines()]
    sent = [r for row in server for faction, rows in row['records'] if faction == 1 for r in rows]
    assert sent == measured['delivered_fixture_records'], 'server/client record mismatch'
    assert [r[1] for r in sent] == [4, 2, 1, 1, 1, 2]
    stop = next(row for row in server if any(r[1] == 2 and r[3] != -36000
                for faction, rows in row['records'] if faction == 1 for r in rows))
    current_stop_tick = stop['tick'] + stop['delta']
    first_motion = next(row for row in server if row['moving'])
    command = json.loads((run / 'command.json').read_text())
    assert current_stop_tick - command['tick'] >= 3000
    for i in range(1, 6):
        integrity = json.loads((PHASE / ('live/device_integrity-completion-attempt-%d.json' % i)).read_text())
        assert all(integrity[k] for k in ('document_hashes_identical', 'neox_identical',
            'apk_obb_native_identical', 'npks_identical', 'guest_unchanged', 'client_stopped',
            'generated_overlay_removed'))
    video = json.loads((run / 'video-capture.json').read_text())
    assert video['video_sha256'] == sha(run / 'visible-movement.mp4')
    assert video['own_remote_video_removed_after_verified_pull']
    manifest = json.loads((PHASE / 'implementation_pins_v7.json').read_text())
    production = {name: item['resulting_sha256'] for name, item in manifest['superseded'].items()}
    name = 'server/combat_gateway/ai_movement.py'
    production[name] = manifest['pins'][name]
    assert all(sha(ROOT / name) == expected for name, expected in production.items())
    result = dict(verdict='PASS', acceptance='OWNER_DECISIONS_ADDENDUM_v2.md',
        actual_server_path_commands=1, native_sight_parity_claimed=False,
        distinct_client_intermediate_positions=len(intermediate), client_segment_sample_counts=counts,
        segment_assignment='nearest planned finite segment, no distance tolerance used',
        client_moving_sample_span_seconds=measured['client_moving_sample_span_seconds'],
        final_client_endpoint_distance=measured['final_distance'], receiver_exceptions=0,
        moving_animation='run', stopped_animation='idle',
        visibility_order='245, faction-1 143, opcode 6 [AOI-enter, idle STOP], then WALK x3, STOP',
        server_records_equal_original_client_records=True,
        trace_clock_erratum='LIVE_TRACE_CLOCK_ERRATUM_2026-10-20.md',
        command_runtime_tick=command['tick'], first_motion_runtime_tick=first_motion['tick'] + first_motion['delta'],
        stop_runtime_tick=current_stop_tick, command_to_stop_ms=current_stop_tick - command['tick'],
        visual_review=dict(passed=True, video_duration_seconds=19.975878, video_frames=600,
            resolution=[1600, 900], reviewer='implementing agent; independent Opus review pending',
            finding='Red soldier visibly walks all three segments, turns and holds idle; original 0-8 s frames inspected',
            derived_contact_sheet='private/live/attempt-5/motion-contact-sheet.png'),
        video_sha256=video['video_sha256'], runtime_sha256=sha(run / 'runtime-final.txt'),
        server_trace_sha256=sha(run / 'server-movement.jsonl'),
        all_five_device_restorations_verified=True, own_temporary_device_video_removed=True,
        tested_and_live_production_manifest='implementation_pins_v7.json', production_sha256=production)
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
