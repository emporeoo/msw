"""Install only verified original package assets on a fresh independent Android VM."""
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ASSETS = OUT/'private/client-assets'
APP = 'com.netease.g104na.gb'
RUNTIME = '/sdcard/Android/data/'+APP+'/files/Netease/g104naxx2gb'


def adb(device, *args, timeout=300):
    return subprocess.run(['adb','-s',device,*map(str,args)], check=True,
                          capture_output=True, timeout=timeout).stdout


if __name__ == '__main__':
    source, target = '127.0.0.1:16384', '127.0.0.1:16416'
    assert adb(source,'shell','cat','/proc/sys/kernel/random/boot_id') != adb(target,'shell','cat','/proc/sys/kernel/random/boot_id')
    ASSETS.mkdir(exist_ok=True)
    paths = [line.split(maxsplit=1) for line in (OUT/'private/package-hashes-before.txt').read_text().splitlines()
             if line.strip()]
    copied = []
    for sha, remote in paths:
        if not remote.endswith(('.apk','.obb')):
            continue
        local = ASSETS/Path(remote).name
        if not local.exists():
            print('Reading verified original',local.name,flush=True)
            adb(source,'pull',remote,local)
        assert hashlib.sha256(local.read_bytes()).hexdigest() == sha
        if remote.endswith('.apk'):
            print('Installing original package on fresh VM',flush=True)
            adb(target,'install',local)
        else:
            parent = '/sdcard/Android/obb/'+APP
            adb(target,'shell','mkdir','-p',parent)
            print('Copying original OBB to fresh VM',flush=True)
            adb(target,'push',local,parent+'/'+local.name)
        copied.append(dict(name=local.name,sha256=sha))
    adb(target,'shell','mkdir','-p',RUNTIME+'/Documents')
    baseline = json.loads((OUT/'private/documents-before.json').read_text())
    for name in ('script.npk','res.npk'):
        local = OUT/'private/Documents'/name
        assert hashlib.sha256(local.read_bytes()).hexdigest() == baseline[name]
        adb(target,'push',local,RUNTIME+'/Documents/'+name)
        copied.append(dict(name=name,sha256=baseline[name]))
    print('Launching fresh original client with no copied guest or SDK state',flush=True)
    adb(target,'shell','monkey','-p',APP,'-c','android.intent.category.LAUNCHER','1')
    record = dict(installed_original_assets=copied, independent_kernel_verified=True,
        cloned_player_data=False, copied_guest_credential=False, copied_sdk_state=False)
    (OUT/'second_client_setup.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Independent original client assets installed',flush=True)
