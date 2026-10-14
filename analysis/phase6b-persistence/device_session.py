"""Fresh hash inventory, reversible staging and exact client cleanup."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PRIVATE = OUT / 'private'
spec = importlib.util.spec_from_file_location('previous_device_tools',
    ROOT / 'analysis/phase6a-hall-bootstrap/device_session.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
adb, DOCS, RUNTIME, APP = prior.adb, prior.DOCS, prior.RUNTIME, prior.APP


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def main():
    mode = sys.argv[1]
    PRIVATE.mkdir(exist_ok=True)
    if mode == 'backup':
        assert not (PRIVATE / 'documents-before.json').exists(), 'fresh backup already exists'
        adb('shell', 'am', 'force-stop', APP)
        before = prior.remote_inventory()
        assert 'server_list' not in before and not any(n.startswith('dev-phase5a/') for n in before)
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox.xml')
        (PRIVATE / 'package-hashes-before.txt').write_text(prior.package_hashes())
        for name in before:
            if not name.endswith('.npk'):
                target = PRIVATE / 'Documents' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                adb('pull', DOCS + '/' + name, target)
                assert hashlib.sha256(target.read_bytes()).hexdigest() == before[name]
        (PRIVATE / 'documents-before.json').write_text(json.dumps(before, indent=2))
        print('Fresh backup:', len(before), 'document hashes; all mutable small files saved')
    elif mode == 'stage':
        assert (PRIVATE / 'documents-before.json').exists()
        now = prior.remote_inventory()
        assert 'server_list' not in now and not any(n.startswith('dev-phase5a/') for n in now)
        build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'persistent-hall'
        assert hashlib.sha256((PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        adb('shell', 'mkdir', '-p', DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in [('script/game_hall/__init__.nxs', DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                              ('neox.xml', RUNTIME + '/neox.xml'), ('server_list', DOCS + '/server_list')]:
            adb('push', ROOT / 'dev-overrides/generated' / local, remote)
        print('Persistent guest observer and existing hall override staged')
    elif mode == 'launch':
        adb('shell', 'monkey', '-p', APP, '-c', 'android.intent.category.LAUNCHER', '1')
    elif mode == 'capture':
        name = sys.argv[2]
        assert name in ('session1', 'session2')
        adb('pull', RUNTIME + '/log.txt', PRIVATE / (name + '-runtime.txt'))
        adb('shell', 'screencap', '-p', '/sdcard/phase6b.png')
        adb('pull', '/sdcard/phase6b.png', PRIVATE / (name + '-screen.png'))
    elif mode == 'cleanup':
        adb('shell', 'am', 'force-stop', APP)
        before = json.loads((PRIVATE / 'documents-before.json').read_text())
        after = prior.remote_inventory()
        allowed = {'server_list', 'localdata.before_login', 'localdata.2',
                   '4d53574c4f47494e30303031.mq', 'combat_not_patch',
                   'dev-phase5a/script/game_hall/__init__.nxs'}
        retained = {'project-guest-v1'}
        downloaded = {n for n in set(after) - set(before)
                      if n.startswith(('extend/hero_high/', 'extend/sound_high/', 'extend/scene_high/')) and n.endswith('.npk')}
        assert set(after) - set(before) <= allowed | retained | downloaded, ('unexpected new files', set(after) - set(before) - allowed - retained - downloaded)
        for name in before:
            if before[name] != after.get(name):
                assert not name.endswith('.npk'), ('original archive changed', name)
                target = PRIVATE / 'after' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if name in after:
                    adb('pull', DOCS + '/' + name, target)
                adb('push', PRIVATE / 'Documents' / name, DOCS + '/' + name)
        for name in set(after) - set(before) - retained - downloaded:
            if name != 'project-guest-v1':
                target = PRIVATE / 'after' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                adb('pull', DOCS + '/' + name, target)
                adb('shell', 'rm', DOCS + '/' + name)
        adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
        if any(n.startswith('dev-phase5a/') for n in after):
            adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall', DOCS + '/dev-phase5a/script', DOCS + '/dev-phase5a')
        adb('shell', 'rm', '-f', '/sdcard/phase6b.png', '/sdcard/phase6b-ui.xml')
        restored = prior.remote_inventory()
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
        packages = prior.package_hashes()
        (PRIVATE / 'package-hashes-after.txt').write_text(packages)
        assert all(restored.get(n) == digest for n, digest in before.items())
        assert set(restored) - set(before) == retained | downloaded
        assert all(restored[n] == after[n] for n in retained | downloaded)
        assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
        assert (PRIVATE / 'package-hashes-after.txt').read_bytes() == (PRIVATE / 'package-hashes-before.txt').read_bytes()
        save('cleanup.json', dict(client_force_stopped=True, runtime_neox_restored=True,
            original_document_count=len(before), original_document_hashes_unchanged=True,
            apk_obb_native_hashes_unchanged=True, original_npks_unchanged=True,
            development_overlay_and_server_list_removed=True,
            intentionally_retained_device_files=['project-guest-v1 (opaque project credential; not published)'],
            new_updater_assets_retained=len(downloaded), emulator_left_running=True,
            database_data_retained=True, database_reset=False))
        print('Original document/package/config hashes verified; only project guest credential retained')
    else:
        raise ValueError(mode)


if __name__ == '__main__':
    main()
