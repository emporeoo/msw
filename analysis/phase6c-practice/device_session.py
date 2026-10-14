"""Reuse the proven reversible device workflow with a fresh Phase 6C backup."""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('phase6b_device', OUT.parent / 'phase6b-persistence/device_session.py')
device = importlib.util.module_from_spec(spec)
spec.loader.exec_module(device)
device.OUT = OUT
device.PRIVATE = OUT / 'private'


def cleanup():
    device.adb('shell', 'am', 'force-stop', device.APP)
    before = json.loads((device.PRIVATE / 'documents-before.json').read_text())
    after = device.prior.remote_inventory()
    allowed = {'server_list', 'localdata.before_login', 'localdata.2',
        '4d53574c4f47494e30303031.mq', 'combat_not_patch',
        'dev-phase5a/script/game_hall/__init__.nxs'}
    downloaded = {n for n in set(after) - set(before)
        if n.startswith(('extend/hero_high/', 'extend/sound_high/', 'extend/scene_high/')) and n.endswith('.npk')}
    assert set(after) - set(before) <= allowed | downloaded
    assert after['project-guest-v1'] == before['project-guest-v1'], 'guest credential changed'
    for name in before:
        if before[name] != after.get(name):
            assert not name.endswith('.npk')
            target = device.PRIVATE / 'after' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in after:
                device.adb('pull', device.DOCS + '/' + name, target)
            device.adb('push', device.PRIVATE / 'Documents' / name, device.DOCS + '/' + name)
    for name in set(after) - set(before) - downloaded:
        target = device.PRIVATE / 'after' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        device.adb('pull', device.DOCS + '/' + name, target)
        device.adb('shell', 'rm', device.DOCS + '/' + name)
    device.adb('push', device.PRIVATE / 'neox.xml', device.RUNTIME + '/neox.xml')
    if any(n.startswith('dev-phase5a/') for n in after):
        device.adb('shell', 'rmdir', device.DOCS + '/dev-phase5a/script/game_hall',
            device.DOCS + '/dev-phase5a/script', device.DOCS + '/dev-phase5a')
    device.adb('shell', 'rm', '-f', '/sdcard/phase6c.png')
    restored = device.prior.remote_inventory()
    device.adb('pull', device.RUNTIME + '/neox.xml', device.PRIVATE / 'neox-restored.xml')
    packages = device.prior.package_hashes()
    (device.PRIVATE / 'package-hashes-after.txt').write_text(packages)
    assert all(restored.get(n) == digest for n, digest in before.items())
    assert set(restored) - set(before) == downloaded
    assert (device.PRIVATE / 'neox.xml').read_bytes() == (device.PRIVATE / 'neox-restored.xml').read_bytes()
    # ADB CRLF becomes CRCRLF in Windows text files.
    expected_packages = (device.PRIVATE / 'package-hashes-before.txt').read_text()
    assert [n for n in packages.splitlines() if n.strip()] == [n for n in expected_packages.splitlines() if n.strip()]
    generated = (device.ROOT / 'dev-overrides/generated').resolve()
    assert generated.is_relative_to(device.ROOT.resolve())
    build = json.loads((generated / 'build.json').read_text())
    for item in build['files']:
        path = (device.ROOT / 'dev-overrides' / item['path']).resolve()
        assert path.is_relative_to(generated)
        path.unlink()
    (generated / 'build.json').unlink()
    device.save('cleanup.json', dict(client_stopped=True, runtime_neox_restored=True,
        original_document_count=len(before), original_document_hashes_unchanged=True,
        apk_obb_native_hashes_unchanged=True, original_npks_unchanged=True,
        temporary_device_files_removed=sorted(n for n in allowed if (device.PRIVATE / 'after' / n).is_file()),
        host_generated_files_removed=True, guest_credential_retained_unchanged=True,
        new_updater_assets_retained=len(downloaded), emulator_left_running=True,
        database_data_retained=True, database_reset=False))
    print('Restored all', len(before), 'document hashes and original package/config hashes')


if __name__ == '__main__':
    if sys.argv[1] == 'stage':
        build = json.loads((device.ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'practice-observe'
        now = device.prior.remote_inventory()
        assert 'server_list' not in now and not any(n.startswith('dev-phase5a/') for n in now)
        assert hashlib.sha256((device.PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        device.adb('shell', 'mkdir', '-p', device.DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in [('script/game_hall/__init__.nxs', device.DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                              ('neox.xml', device.RUNTIME + '/neox.xml'), ('server_list', device.DOCS + '/server_list')]:
            device.adb('push', device.ROOT / 'dev-overrides/generated' / local, remote)
        print('Read-only practice observer and proven persisted login staged')
    elif sys.argv[1] == 'capture':
        name = sys.argv[2]
        assert name.replace('-', '').isalnum()
        device.adb('pull', device.RUNTIME + '/log.txt', device.PRIVATE / (name + '-runtime.txt'))
        device.adb('shell', 'screencap', '-p', '/sdcard/phase6c.png')
        device.adb('pull', '/sdcard/phase6c.png', device.PRIVATE / (name + '-screen.png'))
    else:
        if sys.argv[1] == 'cleanup':
            cleanup()
        else:
            device.main()
