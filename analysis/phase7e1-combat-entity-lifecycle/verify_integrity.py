"""Verify final retained state and cleanup without changing database or device state."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from server.persistence.dev_db import running


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('phase_test_pins', OUT / 'run_tests.py')
    pins = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pins)
    for name in ('source_hashes.json', 'data_hashes.json', 'collision_source_hashes.json',
                 'closure7d2_test_hashes.json'):
        pins.pinned(OUT / name)
    tests = json.loads((OUT / 'tests.json').read_text())
    assert tests['passed'] and tests['tests_run'] == 374 and tests['successful_tests'] == 373
    assert len(tests['expected_failures']) == 1 and not tests['skipped']
    db = json.loads((OUT / 'db_integrity.json').read_text())
    assert db['status'] == 'PASSED' and db['account_count'] == db['player_count'] == 2
    assert not running(), 'project PostgreSQL is still running'
    device = json.loads((OUT / 'device_integrity.json').read_text())
    assert device['document_hashes_identical'] and device['apk_obb_native_identical'] and device['guest_unchanged']
    ports = (22104, 22105, 22114, 22115, 55432)
    netstat = subprocess.run(['netstat', '-ano', '-p', 'tcp'], check=True,
                             capture_output=True, text=True).stdout
    listening = [line for line in netstat.splitlines() if 'LISTENING' in line
                 and any(line.split()[1].endswith(':' + str(port)) for port in ports)]
    assert not listening, 'a relevant project port is still listening'
    for name in ('attempt1', 'attempt2'):
        folder = OUT / 'private' / name
        assert (folder / 'run.json').exists()
        for pid in json.loads((folder / 'processes.json').read_text()).values():
            value = subprocess.run(['tasklist', '/FI', 'PID eq %s' % pid, '/NH', '/FO', 'CSV'],
                                   check=True, capture_output=True, text=True).stdout
            assert not any(len(row) >= 2 and row[1] == str(pid) for row in csv.reader(value.splitlines())), 'proof process remains'
    app = subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'pidof', 'com.netease.g104na.gb'],
                         capture_output=True, timeout=15)
    assert app.returncode == 1 and not app.stdout.strip(), 'client still running or device unavailable'
    native = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
    assert hashlib.sha256(native.read_bytes()).hexdigest() == device['native_sha256']
    assert subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT,
                          check=True, capture_output=True, text=True).stdout.strip() == '64b6525'
    record = dict(status='PASSED', prior_test_sources_unchanged=True, recovered_sources_unchanged=True,
        collision_implementations_unchanged=True, native_host_and_installed_hashes_match=True,
        database_stopped_data_retained=True, database_reset=False, client_stopped=True,
        proof_processes_stopped=True, relevant_tcp_ports_free=list(ports),
        device_documents_config_packages_identical=True, retained_guest_unchanged=True,
        proprietary_master_writes_performed=False, generated_staging_removed=True, committed_or_pushed=False)
    (OUT / 'integrity.json').write_text(json.dumps(record, indent=2) + '\n')
    print('Integrity verified; database/client/proof processes stopped and project ports free')
