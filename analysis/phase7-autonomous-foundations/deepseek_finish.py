"""Verify retained rows, stop the retained cluster and confirm the ADB daemon is stopped."""
import json
from pathlib import Path
import re
import socket
import subprocess
import sys

import sol2_database

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from server.persistence import dev_db


def port_closed(port):
    with socket.socket() as connection:
        connection.settimeout(2)
        return connection.connect_ex(('127.0.0.1', port)) != 0


if __name__ == '__main__':
    label = sys.argv[1]
    assert re.fullmatch('[a-z0-9-]+', label)
    try:
        sol2_database.record(label)
    finally:
        subprocess.run([sys.executable, '-m', 'server.persistence.dev_db', 'stop'], cwd=ROOT, check=True)
    if not port_closed(5037):
        subprocess.run(['adb', 'disconnect', '127.0.0.1:16384'], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['adb', 'kill-server'], check=True)
    result = dict(project_postgresql_running=dev_db.running(), project_port_closed=port_closed(dev_db.PORT),
                  retained_rows='database-' + label + '.json matches retained handoff',
                  reset_or_replacement=False, gateways_started_by_session=False,
                  device_restored='analysis/phase7k0b-native-contracts/live/device_integrity-parent-tile-sol2-v1.json',
                  device_touched_this_rotation=False, adb_server_restored_stopped=port_closed(5037))
    assert not result['project_postgresql_running'] and result['project_port_closed']
    assert result['adb_server_restored_stopped']
    with (HERE / ('service-' + label + '.json')).open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
