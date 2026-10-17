"""Fresh backup, reversible overlay, and byte-identical restoration for one retained client."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PRIVATE = OUT / 'private/client0'
spec = importlib.util.spec_from_file_location('device_io', OUT.parent / 'phase7d2-removal-lifecycle/device_probe.py')
io = importlib.util.module_from_spec(spec)
spec.loader.exec_module(io)
adb, DOCS, RUNTIME, APP = io.adb, io.DOCS, io.RUNTIME, io.APP
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


if __name__ == '__main__':
    mode = sys.argv[1]
    PRIVATE.mkdir(parents=True, exist_ok=True)
    if mode == 'backup':
        assert not (PRIVATE / 'documents-before.json').exists(), 'fresh backup already exists'
        adb('shell', 'am', 'force-stop', APP)
        before = io.remote_inventory()
        assert 'project-guest-v1' in before
        assert 'server_list' not in before and not any(n.startswith('dev-phase5a/') for n in before)
        packages = io.package_hashes()
        assert packages[1] == NATIVE
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox.xml')
        for name, expected in before.items():
            if name.endswith('.npk'):
                continue
            target = PRIVATE / 'Documents' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            adb('pull', DOCS + '/' + name, target)
            assert hashlib.sha256(target.read_bytes()).hexdigest() == expected
        save(PRIVATE / 'documents-before.json', before)
        save(PRIVATE / 'package-hashes-before.json', packages)
        print('Fresh backup:', len(before), 'document hashes; ARM64 and retained guest present')
    elif mode == 'stage':
        before = json.loads((PRIVATE / 'documents-before.json').read_text())
        assert io.remote_inventory() == before
        assert io.package_hashes() == json.loads((PRIVATE / 'package-hashes-before.json').read_text())
        build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'combat-observe'
        assert hashlib.sha256((PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        adb('shell', 'mkdir', '-p', DOCS + '/dev-phase5a/script/game_hall')
        adb('push', PRIVATE / 'observer.nxs', DOCS + '/' + io.OVERLAY)
        adb('push', ROOT / 'dev-overrides/generated/neox.xml', RUNTIME + '/neox.xml')
        adb('push', ROOT / 'dev-overrides/generated/server_list', DOCS + '/server_list')
        print('Reversible direct-damage observer staged')
    elif mode == 'capture':
        adb('pull', RUNTIME + '/log.txt', PRIVATE / 'runtime.txt')
        with (PRIVATE / 'screen.png').open('wb') as stream:
            import subprocess
            subprocess.run(['adb', '-s', io.DEVICE, 'exec-out', 'screencap', '-p'],
                           check=True, stdout=stream, stderr=subprocess.PIPE, timeout=20)
        print('Private runtime and screenshot captured')
    elif mode == 'restage':
        before = json.loads((PRIVATE / 'documents-before.json').read_text())
        current = io.remote_inventory()
        assert current.get('project-guest-v1') == before['project-guest-v1']
        assert io.OVERLAY in current
        adb('shell', 'am', 'force-stop', APP)
        adb('push', PRIVATE / 'observer.nxs', DOCS + '/' + io.OVERLAY)
        print('Replaced only the backed-up development observer')
    elif mode == 'cleanup':
        adb('shell', 'am', 'force-stop', APP)
        before = json.loads((PRIVATE / 'documents-before.json').read_text())
        after = io.remote_inventory()
        assert after.get('project-guest-v1') == before['project-guest-v1']
        extra = sorted(set(after) - set(before))
        allowed = {'server_list', 'localdata.before_login', 'combat_not_patch', 'localdata.2', 'localdata.3',
                   '4d53574c4f47494e30303031.mq', '99b766a309271b72.dat', '58218a352b4b8c9c.dat', 'config', 'lang_config'}
        assert all(n in allowed or n.startswith(('dev-phase5a/', 'phase7f1-')) for n in extra), extra
        changed = sorted(n for n in before if before[n] != after.get(n))
        assert not any(n.endswith('.npk') for n in changed), 'original archive changed'
        for name in changed + extra:
            assert '..' not in Path(name).parts and not Path(name).is_absolute()
            target = PRIVATE / 'after' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in after:
                adb('pull', DOCS + '/' + name, target)
        for name in changed:
            target = PRIVATE / 'Documents' / name
            assert hashlib.sha256(target.read_bytes()).hexdigest() == before[name]
            adb('push', target, DOCS + '/' + name)
        for name in extra:
            adb('shell', 'rm', DOCS + '/' + name)
        adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall', DOCS + '/dev-phase5a/script', DOCS + '/dev-phase5a')
        adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
        assert io.remote_inventory() == before
        assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
        assert io.package_hashes() == json.loads((PRIVATE / 'package-hashes-before.json').read_text())
        generated = (ROOT / 'dev-overrides/generated').resolve()
        build_path = generated / 'build.json'
        build = json.loads(build_path.read_text())
        for item in build['files']:
            path = (ROOT / 'dev-overrides' / item['path']).resolve()
            assert path.is_relative_to(generated)
            path.unlink(missing_ok=True)
        build_path.unlink()
        save(OUT / 'device_integrity.json', dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
            document_count=len(before), document_hashes_identical=True, neox_identical=True,
            apk_obb_native_identical=True, native_sha256=NATIVE, npks_identical=True,
            guest_unchanged=True, client_stopped=True, generated_overlay_removed=True,
            removed_device_files=extra, restored_document_count=len(changed)))
        print('Restored', len(before), 'documents/config/packages byte-identically; retained guest unchanged')
    else:
        raise ValueError(mode)
