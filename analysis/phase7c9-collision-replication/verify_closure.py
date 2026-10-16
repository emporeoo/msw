"""Verify both restored devices and the explicitly permitted new backend guest."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0,str(ROOT))
from device_session import device


def verify(folder,endpoint):
    device.prior.DEVICE = endpoint
    before = json.loads((folder/'private/documents-before.json').read_text())
    current = device.prior.remote_inventory()
    assert all(current.get(n)==h for n,h in before.items()),'original document changed'
    extra = set(current)-set(before)
    assert all(n.startswith(('extend/hero_high/','extend/sound_high/','extend/scene_high/'))
               and n.endswith('.npk') for n in extra)
    config = device.adb('shell','sha256sum',device.RUNTIME+'/neox.xml',capture=True).split()[0]
    assert config==hashlib.sha256((folder/'private/neox.xml').read_bytes()).hexdigest()
    packages = device.prior.package_hashes()
    expected = (folder/'private/package-hashes-before.txt').read_text()
    assert [n for n in packages.splitlines() if n.strip()]==[n for n in expected.splitlines() if n.strip()]
    stopped = subprocess.run(['adb','-s',endpoint,'shell','pidof',device.APP],capture_output=True,timeout=10)
    assert stopped.returncode==1 and not stopped.stdout.strip()
    return dict(original_documents_checked=len(before),all_original_hashes_unchanged=True,
        original_config_package_native_hashes_unchanged=True,guest_credential_retained_unchanged=True,
        updater_assets_retained=len(extra),development_overlay_absent=True,client_stopped=True)


if __name__ == '__main__':
    primary = verify(OUT,'127.0.0.1:16384')
    secondary = verify(OUT/'second-client','127.0.0.1:16416')
    generated = ROOT/'dev-overrides/generated'
    assert not any((generated/n).exists() for n in
        ('build.json','neox.xml','server_list','script/game_hall/__init__.nxs'))
    before = json.loads((OUT/'before-db.json').read_text())
    after = json.loads((OUT/'after-db.json').read_text())
    assert all([r for r in after[k] if r['id']!=3]==before[k] for k in ('accounts','players'))
    assert before['migrations']==after['migrations']
    assert after['account_count']==after['player_count']==2
    baselines = [json.loads((folder/'private/documents-before.json').read_text()) for folder in
                 (OUT,OUT/'second-client')]
    assert baselines[0]['project-guest-v1']!=baselines[1]['project-guest-v1']
    assert all(baselines[0][n]==baselines[1][n] for n in ('script.npk','res.npk'))
    value = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),primary=primary,secondary=secondary,
        original_backend_rows_unchanged=True,proper_second_account_player_created=True,
        original_and_new_guests_retained=True,independent_credentials_verified=True,
        installed_script_and_resource_archives_match=True,host_generated_files_removed=True,
        account_count=2,player_count=2,database_reset=False)
    (OUT/'closure_integrity.json').write_text(json.dumps(value,indent=2)+'\n')
    print(json.dumps(value))
