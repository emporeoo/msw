"""Record the 7G-1 review R1 repair and R2-R5 closure pass without rewriting earlier records.

Verifies the pre-closure copies against the previous seal, updates the implementation,
tool and changed-file locks, and writes integrity-r1-closure.json. Run before
secret_audit.py and seal_manifest.py.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BEFORE = OUT / 'checkpoints/r1-closure-before'
R1_PRODUCTION = ['server/combat_gateway/gateway.py', 'server/combat_gateway/paired_match.py']
R1_TEST = 'server/combat_gateway/tests/test_phase7g1_paired_hall_loss.py'
PORTS = (22104, 22105, 22114, 22115, 55432)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, check=True, text=True).stdout


if __name__ == '__main__':
    sealed = read(BEFORE / 'final_manifest.json')
    copies = {'REPORT.md': 'REPORT.md', 'unresolved.md': 'unresolved.md',
              'notification_order.md': 'notification_order.md', 'REVIEW_PACKAGE.md': 'REVIEW_PACKAGE.md',
              'live_proof.json': 'live_proof.json', 'visual_qa.json': 'visual_qa.json',
              'implementation_hashes.json': 'implementation_hashes.json', 'tool_hashes.json': 'tool_hashes.json',
              'changed_files.json': 'changed_files.json', 'integrity.json': 'integrity.json',
              'secret_audit.json': 'secret_audit.json',
              'db_integrity-continuation.json': 'db_integrity-continuation.json'}
    for copy, name in copies.items():
        assert digest(BEFORE / copy) == sealed['analysis/phase7g1-match-end/' + name], copy
    for copy, name in (('top-HANDOFF.md', 'HANDOFF.md'), ('top-ROADMAP.md', 'ROADMAP.md'),
                       ('top-ARCHITECTURE.md', 'ARCHITECTURE.md'), ('top-README.md', 'README.md'),
                       ('combat-README.md', 'server/combat_gateway/README.md'),
                       ('dev-README.md', 'server/dev_gateway/README.md')):
        assert digest(BEFORE / copy) == sealed[name], copy
    # The failing review baseline is preserved byte-for-byte.
    review_probe = read(OUT / 'review_probe_paired_hall_loss.json')
    assert review_probe['game_over_report'].startswith('raised KeyError')
    closure_probe = read(OUT / 'closure_probe_paired_hall_loss.json')
    assert closure_probe['game_over_report'] == closure_probe['shutdown_step'] == 'no exception'
    assert closure_probe['shared_combat_released'] and closure_probe['survivor_hall_state_after'] == 'FINISHED'
    assert closure_probe['shutdown_count'] == 1 and closure_probe['departed_removed']
    previous = read(BEFORE / 'implementation_hashes.json')
    implementation = {name: digest(ROOT / name) for name in list(previous) + [R1_TEST]}
    changed = sorted(n for n in previous if implementation[n] != previous[n])
    assert changed == sorted(R1_PRODUCTION), changed
    write('implementation_hashes.json', implementation)
    tools = read(BEFORE / 'tool_hashes.json')
    changed_tools = sorted(n for n in tools if digest(ROOT / n) != tools[n])
    assert changed_tools == ['analysis/phase7g1-match-end/close_continuation.py'], changed_tools
    for name in ('close_r1_repair.py', 'closure_probe_paired_hall_loss.py', 'review_probe_paired_hall_loss.py'):
        tools['analysis/phase7g1-match-end/' + name] = None
    write('tool_hashes.json', {name: digest(ROOT / name) for name in sorted(tools)})
    tests = read(OUT / 'tests-r1-closure.json')
    assert tests['passed'] and tests['tests_run'] == 499 and tests['successful_tests'] == 498
    assert tests['suite_counts'] == dict(dev_gateway=106, persistence=19, combat_gateway=374)
    assert not (tests['failures'] or tests['errors'] or tests['skipped'] or tests['unexpected_successes'])
    assert len(tests['expected_failures']) == 1 and 'test_phase7d1_review' in tests['expected_failures'][0]
    for name in ('tests.json', 'tests-closure.json', 'tests-continuation.json'):
        assert digest(OUT / name) == sealed['analysis/phase7g1-match-end/' + name], name
    staged = git('diff', '--cached', '--name-only').split()
    assert not staged
    status = git('status', '--porcelain', '--untracked-files=all').splitlines()
    files = read(BEFORE / 'changed_files.json')
    files['production_changes_during_r1_closure'] = R1_PRODUCTION
    files['tests_added_during_r1_closure'] = [R1_TEST]
    files['production'] = files['production'] + [R1_TEST]
    files['tools_changed_during_r1_closure'] = changed_tools
    files['tracked_diff'] = sorted(line[3:] for line in status if line[:2] == ' M')
    files['new_files'] = sorted(line[3:] for line in status if line.startswith('??'))
    files['staged'] = False
    write('changed_files.json', files)
    listeners = [line for line in subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout.splitlines()
                 if 'LISTEN' in line and any(line.split()[1].endswith(':%d' % port) for port in PORTS)]
    environment = read(OUT / 'environment-continuation.json')
    write('integrity-r1-closure.json', dict(
        timestamp_utc=datetime.now(timezone.utc).isoformat(), status='R1_REPAIRED_R2_R5_APPLIED',
        review_verdict='SOUND WITH REQUIRED FIXES', required_fixes_applied=['R1', 'R2', 'R3', 'R4', 'R5'],
        bounded_complete=True, ready_to_close=True,
        head=git('rev-parse', 'HEAD').strip(), branch=git('branch', '--show-current').strip(),
        staged_files=staged, committed=False, pushed=False,
        r1_production_files=R1_PRODUCTION, r1_previous_hashes={n: previous[n] for n in R1_PRODUCTION},
        r1_regression_tests=R1_TEST, r1_regressions_fail_on_previous_bytes=True,
        one_client_branches_changed=False, review_probe_preserved='review_probe_paired_hall_loss.json',
        closure_probe='closure_probe_paired_hall_loss.json',
        regenerated_by_tooling=['live_proof.json', 'visual_qa.json', 'db_integrity-continuation.json'],
        db_integrity_record_bytes_unchanged=digest(OUT / 'db_integrity-continuation.json') ==
            sealed['analysis/phase7g1-match-end/db_integrity-continuation.json'],
        pre_closure_copies='checkpoints/r1-closure-before', current_full_suite='tests-r1-closure.json',
        full_tests_run=499, full_passed=498, expected_failures=1,
        postgres_initially_stopped=True, postgres_returned_to_stopped=True, postgres_reset=False,
        db_accounts_players_observed=[2, 2], new_live_run=False, native_probe_run=False,
        device_touched=False, device_integrity='device_integrity-continuation-2.json (unchanged; no device run)',
        ports_checked=list(PORTS), port_listeners=len(listeners),
        earlier_environment_record=environment and 'environment-continuation.json',
        production_capture_boundary_180s_carried=True, phase_7g2_started=False))
    assert not listeners, listeners
    print('R1 closure recorded; run secret_audit.py then seal_manifest.py')
