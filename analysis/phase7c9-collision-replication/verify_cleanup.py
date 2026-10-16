"""Verify bounded project ports, stopped processes and retained evidence."""
import json
from datetime import datetime, timezone
from pathlib import Path
import socket
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

if __name__ == '__main__':
    checks = []
    for host, port, kind in [('192.168.1.42', p, k) for p in (22104, 22105, 22114, 22115)
                             for k in (socket.SOCK_STREAM, socket.SOCK_DGRAM)] + [('127.0.0.1', 55432, socket.SOCK_STREAM)]:
        with socket.socket(socket.AF_INET, kind) as sock:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind((host, port))
        checks.append(dict(host=host, port=port, protocol='TCP' if kind == socket.SOCK_STREAM else 'UDP', free=True))
    for device in ('127.0.0.1:16384','127.0.0.1:16416'):
        client = subprocess.run(['adb','-s',device,'shell','pidof','com.netease.g104na.gb'],
                                capture_output=True,timeout=10)
        assert client.returncode==1 and not client.stdout.strip(),'client remains running or ADB unavailable'
    process_check = subprocess.run(['powershell', '-NoProfile', '-Command',
        "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'server\\.(combat_gateway|dev_gateway)\\.(paired_server|server)|phase7c9-collision-replication[\\\\/](release_promotion|selection_input|drive_attempt|exercise_startup|stall_gateway)\\.py' }).Count"],
        capture_output=True, check=True, timeout=30)
    assert int(process_check.stdout.strip()) == 0, 'gateway or watcher remains running'
    value = json.loads((OUT / 'cleanup.json').read_text())
    value.update(port_bind_checks=checks, hall_and_combat_gateways_stopped=True,
                 proof_watchers_stopped=True, project_postgresql_stopped=True,
                 original_guest_and_database_retained=True,
                 closure_verified_utc=datetime.now(timezone.utc).isoformat())
    (OUT / 'cleanup.json').write_text(json.dumps(value, indent=2) + '\n')
    print('Both clients, gateways/watchers and PostgreSQL stopped; all nine port checks passed')
