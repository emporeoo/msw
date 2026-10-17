"""Verify unchanged baselines and lock the incomplete 7G-1 package."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def lock(paths):
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def pins(name):
    rows = json.loads((OUT / name).read_text())
    for key, row in rows.items():
        expected = row['sha256'] if isinstance(row, dict) else row
        assert digest(ROOT / key) == expected, key
    return len(rows)


if __name__ == '__main__':
    counts = {name: pins(name) for name in ('source_hashes.json', 'inherited_test_hashes.json',
        'baseline_evidence_hashes.json', 'planning_hashes.json')}
    assert git('rev-parse', 'HEAD') == '9ee3b3430dca3b349f6b2b2e48a699117e3c89b4'
    assert not git('diff', '--cached', '--name-only')
    tests = json.loads((OUT / 'tests-closure.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 495 and len(tests['expected_failures']) == 1
    before = json.loads((OUT / 'before-db.json').read_text())
    after = json.loads((OUT / 'after-closure-db.json').read_text())
    stable = lambda row: {k: v for k, v in row.items() if k not in ('timestamp_utc', 'database_start_time')}
    assert stable(before) == stable(after)
    device = json.loads((OUT / 'device_integrity.json').read_text())
    assert device['native_sha256'] == NATIVE and device['document_hashes_identical']
    assert device['guest_unchanged'] and device['generated_overlay_removed']
    captured = OUT / 'private/attempt-1/events.jsonl'
    events = [json.loads(line) for line in captured.read_text().splitlines()]
    assert not any(e['event'] == 'combat_frame' for e in events)
    write('live_proof.json', dict(status='NOT_RUN_BEFORE_LOCAL_LOGIN', bounded_complete=False,
        blocker='Original client Privacy Policy and Terms of Use require owner action',
        legal_terms_accepted_by_agent=False, combat_frames=0, original_control_used=None,
        authentic_surrender_rpc=None, results_ui_rendered=None, hall_return=None,
        requeue_second_live_match=None, gateway_restart_during_match_loop=None,
        source_results_query_correction='Normal results consume NotifyGameOver directly; hall query is separate recovery/detail',
        stop_conditions_A_to_G_encountered=[], native_probe_run=False,
        setup_attempt='private/attempt-1', client_and_overlays_restored=True))
    image = OUT / 'private/hall-1.png'
    write('visual_qa.json', dict(status='SETUP_GATE_ONLY', results_ui_verified=False,
        screenshot='private/hall-1.png', sha256=digest(image),
        observed='Original Privacy Policy and Terms of Use prompt before local login',
        agent_clicked_accept=False, screenshot_is_private=True))
    write('db_integrity_final.json', dict(status='PASSED', compared=['before-db.json', 'after-closure-db.json'],
        account_count=after['account_count'], player_count=after['player_count'],
        profiles_timestamps_migrations_unchanged=True, sql_settlement_added=False, reset=False))
    data = json.loads((ROOT / 'analysis/phase7f2-organic-basic-attack/data_hashes.json').read_text())
    data.update(lock([ROOT / 'server/combat_gateway/match_end_data.json', OUT / 'derived_data.json',
        ROOT / 'recovered-client/original_manifest.json']))
    write('data_hashes.json', data)
    production = [ROOT / name for name in (
        'server/combat_gateway/match_end.py', 'server/combat_gateway/match_end_data.json',
        'server/combat_gateway/combat_damage.py', 'server/combat_gateway/gameplay_start.py',
        'server/combat_gateway/gateway.py', 'server/combat_gateway/paired_match.py',
        'server/dev_gateway/match_results.py', 'server/dev_gateway/match_experiment.py',
        'server/combat_gateway/tests/test_phase7g1_match_end.py',
        'server/combat_gateway/tests/test_phase7g1_paired_end.py',
        'server/dev_gateway/tests/test_match_end.py')]
    write('implementation_hashes.json', lock(production))
    write('tool_hashes.json', lock(sorted(OUT.glob('*.py'))))
    write('integrity.json', dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), status='PASSED_OFFLINE_AND_RESTORED',
        bounded_complete=False, head=git('rev-parse', 'HEAD'), branch=git('branch', '--show-current'),
        origin_main=git('rev-parse', 'origin/main'), staged_files=[], committed=False, pushed=False,
        verified_manifests=counts, master_planning_preserved=True, accepted_7f2_preserved=True,
        recovered_python_executed=False, recovered_masters_written=False,
        host_package_hash_comparison_performed=False, device_package_hashes_verified=True,
        db_state_unchanged=True, guest_unchanged=True,
        current_full_suite='tests-closure.json', prior_accepted_phase_tests_not_rerun=True,
        live_gameplay_and_native_probes_not_run=True))
    write('changed_files.json', dict(production=[p.relative_to(ROOT).as_posix() for p in production],
        tracked_diff=git('diff', '--name-only').splitlines(),
        new_files=git('ls-files', '--others', '--exclude-standard', 'analysis/phase7g1-match-end', 'server').splitlines(),
        preexisting_master_planning_unchanged=True, staged=False))
    checkpoints = OUT / 'checkpoints'
    checkpoints.mkdir(exist_ok=True)
    (checkpoints / '01-incomplete-handoff.md').write_text(
        '# 7G-1 incomplete handoff\n\n495 tests: 494 pass, one inherited N1 expected failure.\n'
        'No combat live proof. Original-client terms require owner action.\n'
        'Client restored, DB unchanged and stopped, no stage/commit/push.\n'
        'Resume live proof before independent review can accept 7G-1.\n')
    for name in ('secret_audit.json', 'final_manifest.json'):
        if not (OUT / name).exists():
            write(name, {})
    print(json.dumps(dict(manifests_verified=counts, latest_tests=tests['tests_run'], live_complete=False)))
