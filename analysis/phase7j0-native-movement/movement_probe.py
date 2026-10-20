"""Phase 7J-0 reversible single-device run of the native movement probe.

Modelled on ``analysis/phase7d2-removal-lifecycle/device_probe.py``. Primary retained
MuMu device only (``127.0.0.1:16384``). Raw output stays under ``private/`` (ignored).

Modes:
  backup   fresh Documents/neox.xml/package backup + guest credential HASH only
  stage    push the generated observer, neox.xml and server_list (refuses on drift)
  launch   start the original client through its launcher intent
  wait     poll the runtime log for the probe marker, pull the result document
  cleanup  force-stop, restore every document byte and neox.xml, remove only this
           phase's files, verify packages/guest/NPKs, write probe_cleanup.json
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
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
RESULT = 'phase7j0-movement.json'
ERROR = 'phase7j0-movement-error.txt'
NATIVE_SHA256 = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
GUEST = 'project-guest-v1'


def adb(*args, capture=False, timeout=120):
    import subprocess
    result = subprocess.run(['adb', '-s', DEVICE, *map(str, args)], check=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE, timeout=timeout)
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
    return [line.split()[0] for line in
            adb('shell', 'sha256sum', apk, native, obb, capture=True).splitlines() if line.strip()]


def guest_hash():
    """The retained guest credential's hash only; the raw value is never recorded."""
    return hashlib.sha256(adb('shell', 'cat', DOCS + '/' + GUEST, capture=True).encode()).hexdigest()


def save(name, value):
    (PRIVATE / name).write_text(json.dumps(value, indent=2) + '\n')


def backup():
    assert not (PRIVATE / 'documents-before.json').exists(), 'fresh backup required'
    adb('shell', 'am', 'force-stop', APP)
    before = remote_inventory()
    assert GUEST in before, 'retained guest credential missing'
    assert 'server_list' not in before and not any(n.startswith('dev-phase5a/') for n in before), 'overlay present'
    adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox.xml')
    for name, expected in before.items():
        if name.endswith('.npk'):
            continue
        target = PRIVATE / 'Documents' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        adb('pull', DOCS + '/' + name, target)
        assert hashlib.sha256(target.read_bytes()).hexdigest() == expected, name
    packages = package_hashes()
    assert packages[1] == NATIVE_SHA256, packages[1]
    save('documents-before.json', before)
    save('package-hashes-before.json', packages)
    save('guest-before.json', dict(sha256=guest_hash(), raw_credential_recorded=False))
    print('Fresh backup:', len(before), 'documents; ARM64 hash verified; guest hash recorded')


def stage():
    build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
    assert build['mode'] == 'combat-observe'
    before = json.loads((PRIVATE / 'documents-before.json').read_text())
    assert remote_inventory() == before, 'device documents drifted since backup'
    assert hashlib.sha256((PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
    adb('shell', 'am', 'force-stop', APP)
    adb('shell', 'mkdir', '-p', DOCS + '/dev-phase5a/script/game_hall')
    adb('push', PRIVATE / 'observer.nxs', DOCS + '/' + OVERLAY)
    adb('push', ROOT / 'dev-overrides/generated/neox.xml', RUNTIME + '/neox.xml')
    adb('push', ROOT / 'dev-overrides/generated/server_list', DOCS + '/server_list')
    print('Staged the 7J-0 native movement probe observer')


def launch():
    adb('shell', 'am', 'start', '-a', 'android.intent.action.MAIN', '-c',
        'android.intent.category.LAUNCHER', '-n', APP + '/.Launcher')
    (PRIVATE / 'launch.txt').write_text(datetime.now(timezone.utc).isoformat() + '\n')
    print('Launched')


def wait(timeout=1800):
    deadline = time.time() + timeout
    while time.time() < deadline:
        log = adb('shell', 'cat', RUNTIME + '/log.txt', capture=True, timeout=120)
        marker = [line for line in log.splitlines() if 'PHASE7J0_MOVEMENT_' in line]
        if marker:
            (PRIVATE / 'probe-runtime.txt').write_text(log)
            print(marker[-1])
            names = remote_inventory()
            for name in (RESULT, ERROR):
                if name in names:
                    adb('pull', DOCS + '/' + name, PRIVATE / name)
            return marker[-1]
        time.sleep(15)
    raise SystemExit('probe marker not seen before deadline')


def cleanup():
    adb('shell', 'am', 'force-stop', APP)
    before = json.loads((PRIVATE / 'documents-before.json').read_text())
    after = remote_inventory()
    assert after.get(GUEST) == before.get(GUEST), 'guest credential changed'
    assert guest_hash() == json.loads((PRIVATE / 'guest-before.json').read_text())['sha256'], \
        'guest credential hash changed'
    extra = sorted(set(after) - set(before))
    allowed = {'server_list', 'localdata.before_login', 'combat_not_patch', 'localdata.2', 'localdata.3',
               '4d53574c4f47494e30303031.mq', '99b766a309271b72.dat', '58218a352b4b8c9c.dat',
               'config', 'lang_config'}
    unexpected = [n for n in extra if n not in allowed
                  and not n.startswith(('dev-phase5a/', 'phase7j0-'))]
    assert not unexpected, ('unexpected new device files', unexpected)
    changed = sorted(n for n in before if after.get(n) != before[n])
    assert not any(n.endswith('.npk') for n in changed), ('original archive changed', changed)
    for name in extra + changed:
        target = PRIVATE / 'after' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name in after:
            adb('pull', DOCS + '/' + name, target)
    for name in changed:
        assert hashlib.sha256((PRIVATE / 'Documents' / name).read_bytes()).hexdigest() == before[name]
        adb('push', PRIVATE / 'Documents' / name, DOCS + '/' + name)
    for name in extra:
        adb('shell', 'rm', DOCS + '/' + name)
    if any(n.startswith('dev-phase5a/') for n in extra):
        adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall',
            DOCS + '/dev-phase5a/script', DOCS + '/dev-phase5a')
    adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
    adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
    restored = remote_inventory()
    assert restored == before, 'document restoration mismatch'
    assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
    packages = package_hashes()
    assert packages == json.loads((PRIVATE / 'package-hashes-before.json').read_text())
    removed_host = []
    generated = (ROOT / 'dev-overrides/generated').resolve()
    build_path = generated / 'build.json'
    if build_path.exists():
        for item in json.loads(build_path.read_text())['files']:
            path = (ROOT / 'dev-overrides' / item['path']).resolve()
            assert path.is_relative_to(generated)
            if path.exists():
                path.unlink()
                removed_host.append(item['path'])
        build_path.unlink()
    record = dict(phase='7J-0', timestamp_utc=datetime.now(timezone.utc).isoformat(),
        client_stopped=True, documents_restored=len(before), document_hashes_identical=True,
        runtime_neox_restored=True, package_hashes_identical=True,
        installed_arm64_libclient_sha256=packages[1], guest_credential_unchanged=True,
        guest_credential_hash_recorded_only=True, npks_unchanged=True,
        removed_device_files=extra, restored_device_files=changed,
        removed_host_generated=removed_host, emulator_left_running=True)
    (OUT / 'probe_cleanup.json').write_text(json.dumps(record, indent=2) + '\n')
    print('Restored', len(before), 'documents; removed', len(extra), 'temporary files')


def main():
    PRIVATE.mkdir(parents=True, exist_ok=True)
    modes = dict(backup=backup, stage=stage, launch=launch, wait=wait, cleanup=cleanup)
    if len(sys.argv) < 2 or sys.argv[1] not in modes:
        raise SystemExit('usage: movement_probe.py ' + '|'.join(modes) + ' [timeout]')
    if sys.argv[1] == 'wait':
        wait(float(sys.argv[2]) if len(sys.argv) > 2 else 1800)
    else:
        modes[sys.argv[1]]()


if __name__ == '__main__':
    main()
