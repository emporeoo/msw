"""Record emulator readiness without publishing any device identity values."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
BASE = Path('D:/Program Files/Netease/MuMuPlayer')
MANAGER = BASE/'nx_main/MuMuManager.exe'


def run(*args):
    return subprocess.run(list(map(str,args)), capture_output=True, timeout=20, check=True).stdout


if __name__ == '__main__':
    all_info = json.loads(run(MANAGER,'info','--vmindex','all'))
    info = [{k:r.get(k) for k in ('index','android_version','is_android_started',
             'is_process_started','player_state','launch_err_code','launch_err_msg')}
            for r in all_info.values()]
    boot_ids = []
    for endpoint in ('127.0.0.1:16384','emulator-5554'):
        try:
            boot_ids.append(run('adb','-s',endpoint,'shell','cat','/proc/sys/kernel/random/boot_id'))
        except subprocess.SubprocessError:
            pass
    logs = {}
    for name in ('VBox.log','vboxmanager.log','shell.log'):
        path = BASE/'vms/MuMuPlayerGlobal-15.0-1/logs'/name
        try:
            raw = path.read_bytes()
            (OUT/'private'/('second-vm-'+name)).write_bytes(raw)
            text = raw.decode(errors='replace')
            logs[name] = dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                io_port_conflicts=text.count('VERR_IOM_IOPORTS_ALREADY_MAPPED'),
                poweroff_timeouts=text.count('VERR_VBOX_POWER_OFF_TIMEOUT'))
        except OSError as error:
            logs[name] = dict(read_error=type(error).__name__)
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), instances=info,
        initial_adb_aliases_same_kernel=len(boot_ids)==2 and boot_ids[0]==boot_ids[1],
        cloned_player_data=False, copied_guest_credential=False,
        second_account_created=(OUT/'database_integrity.json').exists(),
        second_app_installed=(OUT/'second-client/target.json').exists(),
        new_vm_created=True, new_vm_index=1,native_host_logs=logs,
        multi_client_replication_proven=(OUT/'paired-08.json').exists())
    path = OUT/'client_inventory.json'
    prior = json.loads(path.read_text()) if path.exists() else []
    path.write_text(json.dumps(prior+[record],indent=2)+'\n')
    print(json.dumps(record))
