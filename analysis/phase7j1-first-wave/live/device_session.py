"""Phase 7J-1 reversible device session for one retained original client.

A phase-local copy of the accepted 7H-2 ``live/device_session.py``. The earlier phases'
scripts write records into their own accepted folders, so they are never run for 7J-1.
The hook symbol is renamed for this phase and the overlay check stays identical.
Raw device material stays under ``private/completion-client0`` (ignored).

Modes:
  backup    fresh Documents / neox.xml / package-hash backup (refuses if one exists)
  observer  build the established read-only ``combat-observe`` overlay (no new hook)
  stage     push observer, generated neox.xml and server_list (refuses on drift)
  launch    start the original client through its launcher intent
  cleanup   force-stop; restore every document byte and neox.xml; remove the overlay,
            extras and generated host files; verify packages and the retained guest;
            write ``live/device_integrity-<label>.json``
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import sys

LIVE = Path(__file__).resolve().parent
PHASE = LIVE.parent
ROOT = PHASE.parents[1]
SESSION = os.environ.get('PHASE7J1_SESSION', 'completion-client0')
assert re.fullmatch('completion-client[0-9]+', SESSION)
PRIVATE = PHASE / 'private' / SESSION
spec = importlib.util.spec_from_file_location(
    'device_io', ROOT / 'analysis/phase7d2-removal-lifecycle/device_probe.py')
io = importlib.util.module_from_spec(spec)
spec.loader.exec_module(io)
adb, DOCS, RUNTIME, APP = io.adb, io.DOCS, io.RUNTIME, io.APP
NATIVE_SHA256 = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def backup():
    assert not (PRIVATE / 'documents-before.json').exists(), 'fresh backup already exists'
    adb('shell', 'am', 'force-stop', APP)
    before = io.remote_inventory()
    assert 'project-guest-v1' in before
    assert 'server_list' not in before and not any(n.startswith('dev-phase5a/') for n in before)
    packages = io.package_hashes()
    assert packages[1] == NATIVE_SHA256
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


def observer():
    packages = json.loads((PRIVATE / 'package-hashes-before.json').read_text())
    assert packages[1] == NATIVE_SHA256
    sys.path.insert(0, str(ROOT / 'dev-overrides'))
    prepare_spec = importlib.util.spec_from_file_location('prepare', ROOT / 'dev-overrides/prepare.py')
    prepare = importlib.util.module_from_spec(prepare_spec)
    prepare_spec.loader.exec_module(prepare)
    # Fresh observer epoch per build, bound into the overlay and the guest-proof watcher.
    (PRIVATE / 'epoch.txt').write_text(secrets.token_hex(16))
    receiver = (LIVE / 'client_observer.py').read_bytes().replace(
        b'__EPOCH__', (PRIVATE / 'epoch.txt').read_bytes())
    original_build = prepare.build

    def build(source, filename):
        needle = b'_combat_observe(__builtin__.genv.gate_client)'
        assert source.count(needle) == 1
        return original_build(source.replace(needle, needle + b'\n            _phase7j1_observe()')
                              + b'\n' + receiver, filename)

    prepare.build = build
    sys.argv = ['prepare.py', 'combat-observe']
    prepare.main()
    nxs = (ROOT / 'dev-overrides/generated/script/game_hall/__init__.nxs').read_bytes()
    (PRIVATE / 'observer.nxs').write_bytes(nxs)
    build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
    hash_record = LIVE / ('observer_hashes-' + SESSION + '.json')
    assert not hash_record.exists(), 'fresh observer record required'
    save(hash_record, dict(mode=build['mode'],
        observer_sha256=hashlib.sha256(nxs).hexdigest(),
        original_config_sha256=build['original_config_sha256'], native_sha256=NATIVE_SHA256,
        receiver_observer_sha256=hashlib.sha256((LIVE / 'client_observer.py').read_bytes()).hexdigest()))
    print('observer built:', build['mode'], hashlib.sha256(nxs).hexdigest()[:16])


def stage():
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
    print('Reversible combat observer staged')


def launch():
    adb('shell', 'am', 'start', '-a', 'android.intent.action.MAIN', '-c',
        'android.intent.category.LAUNCHER', '-n', APP + '/.Launcher')
    (PRIVATE / 'launch.txt').write_text(datetime.now(timezone.utc).isoformat() + '\n')
    print('client launched')


def cleanup(label):
    adb('shell', 'am', 'force-stop', APP)
    before = json.loads((PRIVATE / 'documents-before.json').read_text())
    after = io.remote_inventory()
    assert after.get('project-guest-v1') == before['project-guest-v1']
    extra = sorted(set(after) - set(before))
    allowed = {'server_list', 'localdata.before_login', 'combat_not_patch', 'localdata.2', 'localdata.3',
               '4d53574c4f47494e30303031.mq', '99b766a309271b72.dat', '58218a352b4b8c9c.dat',
               'config', 'lang_config'}
    assert all(n in allowed or n.startswith(('dev-phase5a/', 'phase7g1-', 'phase7j1-')) for n in extra), extra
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
    if any(n.startswith('dev-phase5a/') for n in extra):
        adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall', DOCS + '/dev-phase5a/script',
            DOCS + '/dev-phase5a')
    adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
    adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
    assert io.remote_inventory() == before
    assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
    assert io.package_hashes() == json.loads((PRIVATE / 'package-hashes-before.json').read_text())
    generated = (ROOT / 'dev-overrides/generated').resolve()
    build_path = generated / 'build.json'
    if build_path.exists():
        build = json.loads(build_path.read_text())
        for item in build['files']:
            path = (ROOT / 'dev-overrides' / item['path']).resolve()
            assert path.is_relative_to(generated)
            path.unlink(missing_ok=True)
        build_path.unlink()
    target = LIVE / ('device_integrity-' + label + '.json')
    assert not target.exists(), 'fresh cleanup label required'
    save(target, dict(label=label, timestamp_utc=datetime.now(timezone.utc).isoformat(),
        document_count=len(before), document_hashes_identical=True, neox_identical=True,
        apk_obb_native_identical=True, native_sha256=NATIVE_SHA256, npks_identical=True,
        guest_unchanged=True, client_stopped=True, generated_overlay_removed=True,
        removed_device_files=extra, restored_document_count=len(changed)))
    print('Restored', len(before), 'documents/config/packages byte-identically; retained guest unchanged')


if __name__ == '__main__':
    PRIVATE.mkdir(parents=True, exist_ok=True)
    modes = dict(backup=backup, observer=observer, stage=stage, launch=launch, cleanup=cleanup)
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in modes:
        raise SystemExit('usage: device_session.py ' + '|'.join(modes) + ' [label]')
    if sys.argv[1] == 'cleanup':
        assert len(sys.argv) == 3 and re.fullmatch('[a-z0-9-]+', sys.argv[2]), 'cleanup needs a label'
        cleanup(sys.argv[2])
    else:
        modes[sys.argv[1]]()
