"""Check final locks, retained state and cleanup without modifying game state."""
import csv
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


def checked(command):
    return subprocess.check_output(command, cwd=ROOT)


def pins(path):
    values = json.loads(path.read_text())
    for name, value in values.items():
        expected = value['sha256'] if isinstance(value, dict) else value
        assert sha(ROOT / name) == expected, ('hash mismatch', name)
    return len(values)


def main():
    baseline = json.loads((OUT / 'prerequisites.json').read_text())
    assert checked(['git', 'rev-parse', 'HEAD']).decode().strip() == baseline['baseline_commit']
    assert sha(ROOT / 'HANDOFF.md') == baseline['handoff_preexisting_sha256']
    assert checked(['git', 'diff', '--no-ext-diff', 'HEAD', '--', 'HANDOFF.md']) == (
        OUT / 'preexisting_handoff.diff').read_bytes()
    assert not checked(['git', 'diff', '--name-only', 'HEAD', '--',
                        'analysis/phase7e1-combat-entity-lifecycle']).strip()
    manifests = {name: pins(OUT / name) for name in (
        'source_hashes.json', 'inherited_test_hashes.json', 'data_hashes.json',
        'tool_hashes.json', 'implementation_hashes.json')}
    manifests['collision_source_hashes.json'] = pins(
        OUT.parent / 'phase7e1-combat-entity-lifecycle/collision_source_hashes.json')
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 418 and tests['successful_tests'] == 417
    assert len(tests['expected_failures']) == 1 and not any(tests[k] for k in (
        'failures', 'errors', 'skipped', 'unexpected_successes'))
    initial = json.loads((OUT / 'database_initial_state.json').read_text())
    assert running() == initial['initial_running'] == False
    database = json.loads((OUT / 'db_integrity.json').read_text())
    assert database['status'] == 'PASSED' and database['account_count'] == database['player_count'] == 2
    assert database['timestamp_utc'] > tests['timestamp_utc']
    device = json.loads((OUT / 'device_integrity.json').read_text())
    assert device['document_hashes_identical'] and device['apk_obb_native_identical'] and device['guest_unchanged']
    spec = importlib.util.spec_from_file_location('retained_device_io',
        OUT.parent / 'phase7d2-removal-lifecycle/device_probe.py')
    io = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(io)
    private = OUT / 'private/client0'
    assert io.remote_inventory() == json.loads((private / 'documents-before.json').read_text())
    assert io.package_hashes() == json.loads((private / 'package-hashes-before.json').read_text())
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == device['native_sha256']
    client = subprocess.run(['adb', '-s', io.DEVICE, 'shell', 'pidof', io.APP], capture_output=True, timeout=15)
    assert client.returncode == 1 and not client.stdout.strip(), 'client still running or device unavailable'
    assert not (ROOT / 'dev-overrides/generated/build.json').exists()
    processes = []
    for path in (OUT / 'private').glob('*.pid'):
        pid = path.read_text().strip()
        output = checked(['tasklist', '/FI', 'PID eq ' + pid, '/NH', '/FO', 'CSV']).decode(errors='replace')
        assert not any(len(row) > 1 and row[1] == pid for row in csv.reader(output.splitlines())), path.name
        processes.append(path.name)
    ports = (22104, 22105, 22114, 22115, 55432)
    output = checked(['netstat', '-ano', '-p', 'tcp']).decode(errors='replace')
    listeners = [line for line in output.splitlines() if 'LISTENING' in line
                 and any(line.split()[1].endswith(':' + str(port)) for port in ports)]
    assert not listeners, 'a relevant project port is still listening'
    assert subprocess.run(['git', 'check-ignore', '-q', str(OUT / 'private/attempt3/runtime-final.txt')],
                          cwd=ROOT).returncode == 0
    audit = json.loads((OUT / 'secret_audit.json').read_text())
    assert not audit['raw_secret_matches'] and audit['private_evidence_ignored']
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), status='PASSED',
        manifests_verified=manifests, inherited_evidence_unchanged=True,
        preexisting_handoff_bytes_preserved=True, database_stopped_data_retained=True,
        database_reset=False, device_documents_config_packages_identical=True,
        retained_guest_unchanged=True, native_host_and_installed_hashes_match=True,
        proprietary_master_writes_performed=False, client_stopped=True,
        proof_processes_stopped=processes, relevant_tcp_ports_free=list(ports),
        generated_staging_removed=True, private_evidence_ignored=True, committed_or_pushed=False)
    (OUT / 'integrity.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
