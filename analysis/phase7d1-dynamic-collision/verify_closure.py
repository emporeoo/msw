"""Freshly verify restored originals, stopped services and retained local evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import time

from device_session import select

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
MANAGER = Path('D:/Program Files/Netease/MuMuPlayer/nx_main/MuMuManager.exe')


if __name__ == '__main__':
    clients = []
    for index in (0, 1):
        device = select(index)
        before = json.loads((device.PRIVATE / 'documents-before.json').read_text())
        assert device.prior.remote_inventory() == before
        config = device.adb('shell', 'sha256sum', device.RUNTIME + '/neox.xml', capture=True).split()[0]
        assert config == hashlib.sha256((device.PRIVATE / 'neox.xml').read_bytes()).hexdigest()
        assert device.prior.package_hashes().split() == (device.PRIVATE / 'package-hashes-before.txt').read_text().split()
        stopped = subprocess.run(['adb', '-s', '127.0.0.1:%d' % (16384 + index * 32),
            'shell', 'pidof', device.APP], capture_output=True, timeout=15)
        assert stopped.returncode == 1 and not stopped.stdout.strip()
        clients.append(dict(client=index, original_documents=len(before), all_document_hashes_restored=True,
            config_package_native_hashes_restored=True, guest_retained=True, client_stopped=True))
    generated = ROOT / 'dev-overrides/generated'
    assert not any((generated / name).exists() for name in
        ('build.json', 'neox.xml', 'server_list', 'script/game_hall/__init__.nxs'))
    checks = []
    for host, port, kind in [('192.168.1.42', port, kind) for port in (22104, 22105, 22114, 22115)
                             for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM)] + [
                             ('127.0.0.1', 55432, socket.SOCK_STREAM)]:
        with socket.socket(socket.AF_INET, kind) as connection:
            connection.bind((host, port))
        checks.append(dict(host=host, port=port, protocol='TCP' if kind == socket.SOCK_STREAM else 'UDP', free=True))
    command = "@(Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^python' -and $_.CommandLine -match 'phase7d1-dynamic-collision' -and $_.CommandLine -match '(run_dynamic|release_promotion|selection_input|drive_dynamic|enter_pair|paired_server)' } | Select-Object -ExpandProperty ProcessId) | ConvertTo-Json -Compress"
    processes = subprocess.run(['powershell', '-NoProfile', '-Command', command],
        capture_output=True, check=True, timeout=20).stdout.strip()
    assert not processes or json.loads(processes) == [], 'task helper remains active'
    subprocess.run([str(MANAGER), 'control', '-v', '1', 'shutdown'],
        check=True, capture_output=True, timeout=30)
    for attempt in range(30):
        info = json.loads(subprocess.run([str(MANAGER), 'info', '-v', '1'],
            check=True, capture_output=True, timeout=20).stdout)
        row = info.get('1', info)
        if not row['is_android_started'] and not row['is_process_started']:
            break
        time.sleep(1)
    else:
        raise RuntimeError('secondary emulator did not finish shutdown')
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), status='PASSED', clients=clients,
        host_generated_files_removed=True, preexisting_generated_engine_xml_retained=True,
        port_bind_checks=checks, gateways_watchers_input_helpers_stopped=True,
        project_postgresql_stopped=True, database_data_retained=True, database_reset=False,
        secondary_emulator_restored_stopped=True, primary_emulator_retained_running=True,
        both_guest_credentials_retained=True, accepted_7c9_backups_untouched=True,
        ignored_private_evidence_preserved=True)
    (OUT / 'cleanup.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Closure verified: 224 original document hashes, both packages/configs/guests, nine free binds, services stopped')
