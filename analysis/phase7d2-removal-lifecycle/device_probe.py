"""Reversible single-device native probe run for Phase 7D-2 (primary retained client).

Modes:
  backup   fresh Documents/neox.xml/package-hash backup (refuses if one exists)
  stage    push observer + generated neox.xml + server_list (refuses if overlay present)
  launch   start the client via the launcher intent
  wait     poll runtime log for PHASE7D2_LIFECYCLE_OK/ERROR, then pull the result
  cleanup  force-stop, restore every document byte, neox.xml, remove overlay and
           generated host files, verify package hashes; preserves extras privately
Raw outputs stay under private/ (ignored).
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PRIVATE = OUT / 'private/client0'
DEVICE = '127.0.0.1:16384'
APP = 'com.netease.g104na.gb'
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb'
DOCS = RUNTIME + '/Documents'
OVERLAY = 'dev-phase5a/script/game_hall/__init__.nxs'
RESULT = 'phase7d2-lifecycle.json'
ERROR = 'phase7d2-lifecycle-error.txt'


def adb(*args, capture=False, timeout=120):
    result = subprocess.run(['adb', '-s', DEVICE, *map(str, args)], check=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout)
    return result.stdout.decode(errors='replace') if capture else None


def remote_inventory():
    files = adb('shell', 'find', DOCS, '-type', 'f', capture=True).splitlines()
    rows = {}
    for start in range(0, len(files), 40):
        for line in adb('shell', 'sha256sum', *files[start:start + 40], capture=True, timeout=600).splitlines():
            digest, name = line.split(None, 1)
            rows[name.strip().removeprefix(DOCS + '/')] = digest
    return rows


def package_hashes():
    apk = adb('shell', 'pm', 'path', APP, capture=True).strip().splitlines()[0].removeprefix('package:')
    native = apk.rsplit('/', 1)[0] + '/lib/arm64/libclient.so'
    obb = '/sdcard/Android/obb/' + APP + '/main.164.' + APP + '.obb'
    return [line.split()[0] for line in adb('shell', 'sha256sum', apk, native, obb, capture=True).splitlines() if line.strip()]


def save(name, value):
    (PRIVATE / name).write_text(json.dumps(value, indent=2) + '\n')


def main():
    mode = sys.argv[1]
    PRIVATE.mkdir(parents=True, exist_ok=True)
    if mode == 'backup':
        assert not (PRIVATE / 'Documents').exists(), 'fresh backup required'
        adb('shell', 'am', 'force-stop', APP)
        before = remote_inventory()
        assert 'server_list' not in before and not any(n.startswith('dev-phase5a/') for n in before), 'overlay present'
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox.xml')
        adb('pull', DOCS, PRIVATE / 'Documents', timeout=1800)
        local = {p.relative_to(PRIVATE / 'Documents').as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (PRIVATE / 'Documents').rglob('*') if p.is_file()}
        assert local == before, 'local backup differs from device inventory'
        packages = package_hashes()
        native = packages[1]
        assert native == '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f', native
        save('documents-before.json', before)
        save('package-hashes-before.json', packages)
        print('Fresh backup:', len(before), 'documents; installed ARM64 libclient.so hash verified')
    elif mode == 'stage':
        build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'combat-observe'
        assert (PRIVATE / 'documents-before.json').exists()
        assert hashlib.sha256((PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        now = remote_inventory()
        assert 'server_list' not in now and not any(n.startswith('dev-phase5a/') for n in now)
        adb('shell', 'am', 'force-stop', APP)
        adb('shell', 'mkdir', '-p', DOCS + '/dev-phase5a/script/game_hall')
        adb('push', PRIVATE / 'observer.nxs', DOCS + '/' + OVERLAY)
        adb('push', ROOT / 'dev-overrides/generated/neox.xml', RUNTIME + '/neox.xml')
        adb('push', ROOT / 'dev-overrides/generated/server_list', DOCS + '/server_list')
        print('Staged 7D-2 native probe observer')
    elif mode == 'launch':
        adb('shell', 'monkey', '-p', APP, '-c', 'android.intent.category.LAUNCHER', '1')
        (PRIVATE / 'launch.txt').write_text(datetime.now(timezone.utc).isoformat() + '\n')
        print('Launched')
    elif mode == 'wait':
        deadline = time.time() + float(sys.argv[2] if len(sys.argv) > 2 else 1500)
        while time.time() < deadline:
            log = adb('shell', 'cat', RUNTIME + '/log.txt', capture=True, timeout=60)
            marker = [l for l in log.splitlines() if 'PHASE7D2_LIFECYCLE_' in l]
            if marker:
                (PRIVATE / 'probe-runtime.txt').write_text(log)
                print(marker[-1])
                names = remote_inventory()
                for name in (RESULT, ERROR):
                    if name in names:
                        adb('pull', DOCS + '/' + name, PRIVATE / name)
                return
            time.sleep(15)
        raise SystemExit('probe marker not seen before deadline')
    elif mode == 'cleanup':
        adb('shell', 'am', 'force-stop', APP)
        before = json.loads((PRIVATE / 'documents-before.json').read_text())
        after = remote_inventory()
        assert after.get('project-guest-v1') == before.get('project-guest-v1'), 'guest credential changed'
        extra = sorted(set(after) - set(before))
        allowed_prefix = ('phase7d2-', 'dev-phase5a/')
        allowed = {'server_list', 'localdata.before_login', 'combat_not_patch', 'localdata.2', 'localdata.3',
                   '4d53574c4f47494e30303031.mq', '4d53574c4f47494e30303032.mq', '99b766a309271b72.dat',
                   '58218a352b4b8c9c.dat', 'config', 'lang_config'}
        unexpected = [n for n in extra if n not in allowed and not n.startswith(allowed_prefix)]
        assert not unexpected, ('unexpected new device files', unexpected)
        changed = sorted(n for n in before if after.get(n) != before[n])
        assert not any(n.endswith('.npk') for n in changed), ('original archive changed', changed)
        saved = PRIVATE / 'after'
        for name in extra + changed:
            target = saved / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in after:
                adb('pull', DOCS + '/' + name, target)
        for name in changed:
            adb('push', PRIVATE / 'Documents' / name, DOCS + '/' + name)
        for name in extra:
            adb('shell', 'rm', DOCS + '/' + name)
        if any(n.startswith('dev-phase5a/') for n in after):
            adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall', DOCS + '/dev-phase5a/script', DOCS + '/dev-phase5a')
        adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
        restored = remote_inventory()
        packages = package_hashes()
        assert restored == before, 'document restoration mismatch'
        assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
        assert packages == json.loads((PRIVATE / 'package-hashes-before.json').read_text())
        generated = (ROOT / 'dev-overrides/generated').resolve()
        build_path = generated / 'build.json'
        removed_host = []
        if build_path.exists():
            for item in json.loads(build_path.read_text())['files']:
                path = (ROOT / 'dev-overrides' / item['path']).resolve()
                assert path.is_relative_to(generated)
                if path.exists():
                    path.unlink()
                    removed_host.append(item['path'])
            build_path.unlink()
        record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), client_stopped=True,
            documents_restored=len(before), document_hashes_identical=True, runtime_neox_restored=True,
            package_hashes_identical=True, installed_arm64_libclient_sha256=packages[1],
            guest_credential_unchanged=True, removed_device_files=extra, restored_device_files=changed,
            removed_host_generated=removed_host, emulator_left_running=True)
        (OUT / 'probe_cleanup.json').write_text(json.dumps(record, indent=2) + '\n')
        print('Restored', len(before), 'documents; removed', len(extra), 'temporary files')
    else:
        raise ValueError(mode)


if __name__ == '__main__':
    main()
