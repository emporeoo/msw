"""Verify final source locks, inherited evidence, retained state and cleanup."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.persistence.dev_db import running


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pins(name):
    rows = json.loads((OUT / name).read_text())
    for path, value in rows.items():
        assert sha(ROOT / path) == (value['sha256'] if isinstance(value, dict) else value), path
    return len(rows)


if __name__ == '__main__':
    baseline = json.loads((OUT / 'prerequisites.json').read_text())
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    assert head == baseline['baseline_commit']
    assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).strip()
    counts = {name: pins(name) for name in ('source_hashes.json', 'data_hashes.json',
        'inherited_test_hashes.json', 'baseline_evidence_hashes.json', 'tool_hashes.json',
        'implementation_hashes.json')}
    original = OUT / 'private/HANDOFF.preexisting.md'
    assert sha(original) == baseline['preexisting_handoff_sha256']
    for name, expected in json.loads((OUT.parent / 'phase7e1-combat-entity-lifecycle/collision_source_hashes.json').read_text()).items():
        assert sha(ROOT / name) == expected, name
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and (tests['tests_run'], tests['successful_tests']) == (465, 464)
    assert len(tests['expected_failures']) == 1
    assert not any(tests[key] for key in ('failures', 'errors', 'skipped', 'unexpected_successes'))
    initial = json.loads((OUT / 'database_initial_state.json').read_text())
    assert not initial['initial_running'] and not running()
    database = json.loads((OUT / 'db_integrity.json').read_text())
    assert database['status'] == 'PASSED' and database['account_count'] == database['player_count'] == 2
    assert database['timestamp_utc'] > tests['timestamp_utc']
    device = json.loads((OUT / 'device_integrity.json').read_text())
    assert device['document_hashes_identical'] and device['neox_identical'] and device['npks_identical']
    assert device['apk_obb_native_identical'] and device['guest_unchanged']
    assert not (ROOT / 'dev-overrides/generated/build.json').exists()
    spec = importlib.util.spec_from_file_location('device_verify',
        OUT.parent / 'phase7d2-removal-lifecycle/device_probe.py')
    io = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(io)
    private = OUT / 'private/client0'
    assert io.remote_inventory() == json.loads((private / 'documents-before.json').read_text())
    assert io.package_hashes() == json.loads((private / 'package-hashes-before.json').read_text())
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == device['native_sha256']
    client = subprocess.run(['adb', '-s', io.DEVICE, 'shell', 'pidof', io.APP], capture_output=True)
    assert client.returncode == 1 and not client.stdout.strip()
    query = ("$ErrorActionPreference='Stop'; Get-CimInstance Win32_Process | Where-Object { "
             "$_.Name -eq 'python.exe' -and $_.CommandLine -match "
             "'analysis[\\/]phase7f2-organic-basic-attack[\\/](run_live|release_promotion)\\.py' "
             "} | Select-Object ProcessId,Name | ConvertTo-Json -Compress")
    active = subprocess.check_output(['powershell', '-NoProfile', '-Command', query]).strip()
    assert not active, 'phase helper command still running'
    processes = [path.name for path in (OUT / 'private').glob('*.pid')]
    ports = (22104, 22105, 22114, 22115, 55432)
    sockets = subprocess.check_output(['netstat', '-ano', '-p', 'tcp']).decode()
    assert not [line for line in sockets.splitlines() if 'LISTENING' in line
                and any(line.split()[1].endswith(':' + str(port)) for port in ports)]
    audit = json.loads((OUT / 'secret_audit.json').read_text())
    assert not audit['raw_secret_matches'] and audit['private_evidence_ignored']
    proof = json.loads((OUT / 'live_proof.json').read_text())
    assert proof['organic_original_ui_input'] and proof['later_client_235_retaining_rewards'] >= 2
    for row in json.loads((OUT / 'visual_qa.json').read_text())['images']:
        assert sha(OUT / 'private/attempt4' / row['image']) == row['sha256']
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), status='PASSED',
        baseline_commit=head, manifests_verified=counts, inherited_evidence_tests_tolerances_unchanged=True,
        preexisting_handoff_snapshot_preserved=True, device_documents_config_packages_identical=True,
        retained_guest_unchanged=True, device_client_stopped=True, generated_staging_removed=True,
        database_initial_state_restored=True, database_data_retained=True, database_reset=False,
        relevant_tcp_ports_free=list(ports), phase_processes_stopped=processes,
        phase_processes_checked_by_command=True,
        private_evidence_ignored=True, secret_audit_passed=True, native_probe_rerun=False,
        capture_fault_recorded=True, committed_or_pushed=False)
    (OUT / 'integrity.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value, indent=2))
