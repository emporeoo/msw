"""Fresh continuation backups and the established reversible guest/combat overlay."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PHASE = OUT.parent
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('backup', 'build', 'stage', 'launch', 'cleanup'))
    cli.add_argument('session')
    args = cli.parse_args()
    assert re.fullmatch('[a-z0-9-]+', args.session)
    folder = PHASE / 'private/continuation' / ('device-' + args.session)
    io = load('continuation_device_io', ROOT / 'analysis/phase7d2-removal-lifecycle/device_probe.py')
    if args.mode == 'backup':
        assert not folder.exists(), 'fresh backup required'
        folder.mkdir(parents=True)
        io.adb('shell', 'am', 'force-stop', io.APP)
        before = io.remote_inventory()
        accepted = json.loads((PHASE / 'private/client0/documents-before.json').read_text())
        assert before.get('project-guest-v1') == accepted['project-guest-v1'], 'retained guest mismatch'
        assert 'server_list' not in before and not any(name.startswith('dev-phase5a/') for name in before)
        packages = io.package_hashes()
        assert packages[1] == NATIVE
        io.adb('pull', io.RUNTIME + '/neox.xml', folder / 'neox.xml')
        for name, expected in before.items():
            if name.endswith('.npk'):
                continue
            target = folder / 'Documents' / name
            assert target.resolve().is_relative_to(folder.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            io.adb('pull', io.DOCS + '/' + name, target)
            assert sha(target) == expected
        (folder / 'documents-before.json').write_text(json.dumps(before, indent=2)+'\n')
        (folder / 'packages-before.json').write_text(json.dumps(packages, indent=2)+'\n')
        (folder / 'epoch.txt').write_text(secrets.token_hex(16))
        print('Fresh backup verified; documents:', len(before), '; guest retained; packages/native verified')
        return
    before = json.loads((folder / 'documents-before.json').read_text())
    packages = json.loads((folder / 'packages-before.json').read_text())
    if args.mode == 'build':
        sys.path.insert(0, str(ROOT / 'dev-overrides'))
        prepare = load('continuation_prepare', ROOT / 'dev-overrides/prepare.py')
        original_build = prepare.build
        observer = (OUT / 'client_observer.py').read_bytes().replace(
            b'__EPOCH__', (folder / 'epoch.txt').read_bytes())

        def build(source, filename):
            needle = b'_combat_observe(__builtin__.genv.gate_client)'
            assert source.count(needle) == 1
            return original_build(source.replace(needle, needle + b'\n            _phase7g2b_observe()')
                                  + b'\n' + observer, filename)

        prepare.build = build
        sys.argv = ['prepare.py', 'combat-observe']
        prepare.main()
        generated = ROOT / 'dev-overrides/generated'
        nxs = generated / 'script/game_hall/__init__.nxs'
        (folder / 'observer.nxs').write_bytes(nxs.read_bytes())
        (folder / 'build.json').write_bytes((generated / 'build.json').read_bytes())
        assert sha(folder / 'neox.xml') == json.loads((folder / 'build.json').read_text())['original_config_sha256']
        return
    if args.mode == 'stage':
        assert io.remote_inventory() == before and io.package_hashes() == packages
        generated = ROOT / 'dev-overrides/generated'
        build = json.loads((folder / 'build.json').read_text())
        for row in build['files']:
            path = ROOT / 'dev-overrides' / row['path']
            assert path.resolve().is_relative_to(generated.resolve()) and sha(path) == row['sha256']
        io.adb('shell', 'mkdir', '-p', io.DOCS + '/dev-phase5a/script/game_hall')
        io.adb('push', folder / 'observer.nxs', io.DOCS + '/' + io.OVERLAY)
        io.adb('push', generated / 'neox.xml', io.RUNTIME + '/neox.xml')
        io.adb('push', generated / 'server_list', io.DOCS + '/server_list')
        print('Reversible guarded guest/combat observer staged')
        return
    if args.mode == 'launch':
        io.adb('shell', 'am', 'start', '-a', 'android.intent.action.MAIN', '-c',
               'android.intent.category.LAUNCHER', '-n', io.APP + '/.Launcher')
        print('Original launcher invoked; owner handles original login/match UI')
        return
    io.adb('shell', 'am', 'force-stop', io.APP)
    after = io.remote_inventory()
    assert after.get('project-guest-v1') == before['project-guest-v1']
    extra = sorted(set(after) - set(before))
    allowed = {'server_list', 'localdata.before_login', 'combat_not_patch', 'localdata.2', 'localdata.3',
               '4d53574c4f47494e30303031.mq', '99b766a309271b72.dat', '58218a352b4b8c9c.dat',
               'config', 'lang_config'}
    assert all(name in allowed or name.startswith('dev-phase5a/') for name in extra), 'unexpected generated document; inspect privately'
    changed = sorted(name for name in before if before[name] != after.get(name))
    assert not any(name.endswith('.npk') for name in changed), 'archive changed'
    for name in changed + extra:
        assert '..' not in Path(name).parts and not Path(name).is_absolute()
        target = folder / 'after' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name in after:
            io.adb('pull', io.DOCS + '/' + name, target)
    for name in changed:
        assert sha(folder / 'Documents' / name) == before[name]
        io.adb('push', folder / 'Documents' / name, io.DOCS + '/' + name)
    for name in extra:
        io.adb('shell', 'rm', io.DOCS + '/' + name)
    io.adb('shell', 'rmdir', io.DOCS + '/dev-phase5a/script/game_hall',
           io.DOCS + '/dev-phase5a/script', io.DOCS + '/dev-phase5a')
    io.adb('push', folder / 'neox.xml', io.RUNTIME + '/neox.xml')
    io.adb('pull', io.RUNTIME + '/neox.xml', folder / 'neox-restored.xml')
    assert io.remote_inventory() == before
    assert (folder / 'neox.xml').read_bytes() == (folder / 'neox-restored.xml').read_bytes()
    assert io.package_hashes() == packages
    generated = (ROOT / 'dev-overrides/generated').resolve()
    for row in json.loads((folder / 'build.json').read_text())['files']:
        path = (ROOT / 'dev-overrides' / row['path']).resolve()
        assert path.is_relative_to(generated)
        path.unlink(missing_ok=True)
    (generated / 'build.json').unlink(missing_ok=True)
    integrity = OUT / ('device-integrity-' + args.session + '.json')
    assert not integrity.exists()
    integrity.write_text(json.dumps(dict(document_count=len(before), documents_identical=True,
        config_identical=True, packages_native_npk_identical=True, native_sha256=NATIVE,
        guest_unchanged=True, client_stopped=True, generated_overlay_removed=True,
        changed_document_count=len(changed), removed_overlay_document_count=len(extra)), indent=2)+'\n')
    print('Restore verified byte-identical; guest/data retained')


if __name__ == '__main__':
    main()
