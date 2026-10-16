"""Recheck retained device originals and database rows without staging a live attempt."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))

from device_session import device


if __name__ == '__main__':
    before = json.loads((OUT / 'private/documents-before.json').read_text())
    current = device.prior.remote_inventory()
    assert current == before, 'device document hashes changed'
    config_hash = device.adb('shell', 'sha256sum', device.RUNTIME + '/neox.xml', capture=True).split()[0]
    assert config_hash == hashlib.sha256((OUT / 'private/neox.xml').read_bytes()).hexdigest()
    packages = device.prior.package_hashes()
    expected = (OUT / 'private/package-hashes-before.txt').read_text()
    assert [v for v in packages.splitlines() if v.strip()] == [v for v in expected.splitlines() if v.strip()]
    stopped = subprocess.run(['adb', '-s', '127.0.0.1:16384', 'shell', 'pidof', device.APP],
                             capture_output=True, timeout=10)
    assert stopped.returncode == 1 and not stopped.stdout.strip(), 'client is running or unavailable'
    generated = ROOT / 'dev-overrides/generated'
    assert not any((generated / name).exists() for name in
                   ('build.json', 'neox.xml', 'server_list', 'script/game_hall/__init__.nxs'))
    baseline = json.loads((OUT / 'before-db.json').read_text())
    after = json.loads((OUT / 'after-db.json').read_text())
    keys = ('accounts', 'players', 'migrations', 'account_count', 'player_count')
    assert all(baseline[k] == after[k] for k in keys), 'retained database changed'
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), live_rerun=False,
        original_documents_checked=len(before), original_document_hashes_unchanged=True,
        original_config_hash_unchanged=True, original_apk_obb_native_hashes_unchanged=True,
        original_guest_credential_unchanged=True, client_stopped=True, staged_overrides_absent=True,
        account_count=after['account_count'], player_count=after['player_count'],
        accounts_players_profiles_timestamps_migrations_unchanged=True, database_reset=False)
    (OUT / 'closure_integrity.json').write_text(json.dumps(value, indent=2) + '\n')
    print(json.dumps(value))
