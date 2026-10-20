"""Assemble final measured live gates and restored environment for review."""
import hashlib
import json
from pathlib import Path

import preflight

PHASE = Path(__file__).resolve().parent


def read(name):
    return json.loads((PHASE / name).read_text())


def main():
    target = PHASE / 'completion.json'
    if target.exists():
        raise ValueError('completion record already exists')
    live, tests = read('live-acceptance-final-1.json'), read('tests-final-1.json')
    integrity, service = read('integrity-final-1.json'), read('service-after.json')
    assert all(live['gates'][key]['passed'] for key in ('L1', 'L2', 'L3', 'L4', 'L5', 'L6'))
    assert live['capture_correspondence']['passed']
    assert tests['passed'] and tests['tests_run'] == 918 and tests['successful_tests'] == 917
    assert integrity['verdict'] == service['verdict'] == 'PASS'
    tested = read(tests['implementation_pins'])
    production = {name: digest for name, digest in tested['pins'].items() if name.startswith('server/')}
    assert all(preflight.sha(preflight.ROOT / name) == digest for name, digest in production.items())
    videos = {}
    for attempt in (5, 6, 7):
        run = PHASE / ('private/live/attempt-' + str(attempt))
        capture = json.loads((run / 'video-capture.json').read_text())
        assert capture['own_remote_video_removed_after_verified_pull']
        assert hashlib.sha256((run / 'visible-wave.mp4').read_bytes()).hexdigest() == capture['video_sha256']
        videos[str(attempt)] = capture
    record = dict(status='READY FOR OPUS REVIEW', full_wave_objective=24, spawned_in_final_run=24,
        sixteen_unit_fallback_used=False, dedicated_server_parity_claimed=False,
        final_live_record='live-acceptance-final-1.json', all_L1_to_L6_live=True,
        L5_integration_fallback_needed=False, L7=True,
        final_production_matches_full_suite=True, tested_production_sha256=production,
        tests=dict(run=918, successful=917, expected_failure='N1', other_failures_errors_skips=0),
        native=dict(new_cases=10, new_frames=2650, exact_new_cases=6,
            old_exact_cases=11, old_exact_own_records=34,
            residuals='NATIVE_FINDINGS.md and wave_movement_replay.json'),
        gate_evidence={key: live['gates'][key] for key in ('L1', 'L2', 'L3', 'L4', 'L5', 'L6')},
        integrity='integrity-final-1.json', services='service-after.json', videos=videos,
        visual_review=dict(reviewer='Implementing agent; independent Opus review pending',
            method='Viewed actual client screenshots and ffmpeg-extracted video contact sheets; model samples supply per-unit motion counts.',
            spawn='Attempt 6: own mid-lane soldiers emerge individually and walk past the original base/tower, followed by genuine rocker movement.',
            combat='Attempt 7: blue/red soldiers at mid, ranged shots, falling HP, death disappearance and visible +24; genuine normal attacks after source 45 seconds.',
            observations_private=['private/live/attempt-6/spawn-contact.png',
                'private/live/attempt-7/video-contact.png', 'private/live/attempt-7/combat-contact.png'],
            limitations='Performance notice covered upper-left until dismissed; combat remained visible. Not every video frame manually inspected.'),
        optional_live=dict(tower_attacking_soldiers=True, tower_guid=38,
            completed_tower_damage_batches=7, final_deaths_by_kind=dict(soldier=20, hero=2, tower=2),
            soldiers_attacking_human='Integration tier only; no positive live HP-loss observation.',
            mid_lane='Live receiver/model motion and engagement; home spawn video in additional run.'),
        tooling_correction='Initial attempt-7 L1 compared simulation clocks and failed. Independent epoch brackets bound actual log receipt against source emission within unchanged 67 ms limit. No clock adjusted; diagnostic preserved.',
        no_stage_commit_push=True, no_database_reset=True, native_and_gameplay_sessions_restored=9)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({key: record[key] for key in ('status', 'full_wave_objective', 'all_L1_to_L6_live',
        'L5_integration_fallback_needed', 'L7', 'final_production_matches_full_suite')}))


if __name__ == '__main__':
    main()
