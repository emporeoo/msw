"""Verify protected history, original raw oracle and restored completion evidence."""
import hashlib
import json
from pathlib import Path
import subprocess

from preflight import verify

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    target = PHASE / 'completion-preservation-final-1.json'
    assert not target.exists()
    entry = verify()
    completion = json.loads((PHASE / 'completion-entry.json').read_text())
    for name, expected in completion['files'].items():
        assert sha(ROOT / name) == expected, name
    sight = json.loads((PHASE / 'sight-entry-2026-10-20.json').read_text())
    current_docs = {}
    for name, expected in sight['files'].items():
        if name in ('HANDOFF.md', 'ROADMAP.md'):
            current_docs[name] = dict(previous_sha256=expected, current_sha256=sha(ROOT / name),
                authorization='OWNER_DECISIONS_ADDENDUM_v2.md; canonical current-state update')
            continue
        assert sha(ROOT / name) == expected, name
    oracle = json.loads((PHASE / 'native_movement_oracle.json').read_text())
    probe = oracle['probe']
    for relative, expected in (
        ('private/movement_probe.py', probe['probe_sha256']),
        ('private/client0/observer.nxs', probe['observer_sha256']),
        ('private/client0/probe-runtime.txt', probe['runtime_log_sha256'])):
        assert sha(PHASE / relative) == expected, relative
    original = json.loads((PHASE / 'implementation_pins_v4.json').read_text())
    for name, expected in original['pins'].items():
        assert sha(ROOT / name) == expected, name
    live = json.loads((PHASE / 'live-acceptance-completion-1.json').read_text())
    assert live['verdict'] == 'PASS'
    for name, expected in live['production_sha256'].items():
        assert sha(ROOT / name) == expected, name
    tests = json.loads((PHASE / 'tests-completion-final-2.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 826 and tests['successful_tests'] == 825
    assert not tests['excluded_tests'] and not tests['failures'] and not tests['errors']
    service = json.loads((PHASE / 'environment-service-completion-1.json').read_text())
    rows = json.loads((PHASE / 'environment-completion-after-1.json').read_text())
    assert rows['retained_rows_identical'] and service['database_stopped']
    device = [json.loads((PHASE / ('live/device_integrity-completion-attempt-%d.json' % i)).read_text())
              for i in range(1, 6)]
    assert all(r['document_count'] == 113 and r['guest_unchanged'] and r['document_hashes_identical']
               and r['neox_identical'] and r['apk_obb_native_identical'] and r['npks_identical']
               and r['client_stopped'] and r['generated_overlay_removed'] for r in device)
    index = subprocess.run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT,
        check=True, capture_output=True).stdout.decode().strip()
    assert not index
    record = dict(status='READY FOR OPUS REVIEW', head=entry['head'], index_empty=True,
        protected_history_paths=len(entry['protected']), original_production_paths=len(entry['production']),
        authorized_existing_production_successors=sorted(live['production_sha256'].keys() - {'server/combat_gateway/ai_movement.py'}),
        prior_public_phase_files_identical=len(completion['files']),
        sight_entry_files_including_original_raw_capture_identical=len(sight['files']) - len(current_docs),
        authorized_current_state_doc_updates=current_docs,
        original_v4_pins_identical=len(original['pins']), original_native_probe_observer_log_hashes_identical=True,
        original_native_capture_sha256=sha(PHASE / 'private/client0/phase7j0-movement.json'),
        tested_live_production_bytes_unchanged=True, regression_tests_run=826,
        regression_successful=825, sole_expected_failure='N1', new_test_exclusions=0,
        all_five_device_sessions_restored=True, documents_per_session=113,
        retained_guest_unchanged=True, retained_database_rows_identical=True,
        database_stopped=True, database_reset=False, git_stage_commit_push_performed=False,
        full_native_sight_parity_claimed=False)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
