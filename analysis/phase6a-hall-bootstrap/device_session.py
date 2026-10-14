"""Back up, stage and restore only the proven development overlay."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PRIVATE = OUT / 'private'
DEVICE = '127.0.0.1:16384'
RUNTIME = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb'
DOCS = RUNTIME + '/Documents'
APP = 'com.netease.g104na.gb'


def adb(*args, capture=False):
    result = subprocess.run(['adb', '-s', DEVICE, *map(str, args)], check=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)
    return result.stdout.decode(errors='replace') if capture else None


def inventory(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in path.rglob('*') if p.is_file()}


def package_hashes():
    apk = adb('shell', 'pm', 'path', APP, capture=True).strip().removeprefix('package:')
    native = apk.rsplit('/', 1)[0] + '/lib/arm64/libclient.so'
    obb = '/sdcard/Android/obb/' + APP + '/main.164.' + APP + '.obb'
    return adb('shell', 'sha256sum', apk, native, obb, capture=True)


def remote_inventory():
    files = adb('shell', 'find', DOCS, '-type', 'f', capture=True).splitlines()
    result = {}
    for start in range(0, len(files), 40):
        for line in adb('shell', 'sha256sum', *files[start:start + 40], capture=True).splitlines():
            sha, name = line.split(None, 1)
            result[name.removeprefix(DOCS + '/')] = sha
    return result


def main():
    mode = sys.argv[1]
    if mode == 'backup':
        assert not (PRIVATE / 'Documents').exists(), 'fresh backup required'
        adb('shell', 'am', 'force-stop', APP)
        files = adb('shell', 'find', DOCS, '-type', 'f', capture=True)
        assert '/dev-phase5a/' not in files and DOCS + '/server_list' not in files
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox.xml')
        adb('pull', DOCS, PRIVATE / 'Documents')
        (PRIVATE / 'package-hashes-before.txt').write_text(package_hashes())
        (PRIVATE / 'documents-before.json').write_text(json.dumps(inventory(PRIVATE / 'Documents'), indent=2))
        print('Fresh backup complete:', len(inventory(PRIVATE / 'Documents')), 'document files')
    elif mode == 'stage':
        assert (PRIVATE / 'Documents').exists()
        files = adb('shell', 'find', DOCS, '-type', 'f', capture=True)
        assert '/dev-phase5a/' not in files and DOCS + '/server_list' not in files
        build = json.loads((ROOT / 'dev-overrides/generated/build.json').read_text())
        assert build['mode'] == 'hall-observe'
        assert hashlib.sha256((PRIVATE / 'neox.xml').read_bytes()).hexdigest() == build['original_config_sha256']
        adb('shell', 'mkdir', '-p', DOCS + '/dev-phase5a/script/game_hall')
        for local, remote in [('script/game_hall/__init__.nxs', DOCS + '/dev-phase5a/script/game_hall/__init__.nxs'),
                              ('neox.xml', RUNTIME + '/neox.xml'), ('server_list', DOCS + '/server_list')]:
            adb('push', ROOT / 'dev-overrides/generated' / local, remote)
        print('Proven loader and promotion observers staged')
    elif mode == 'cleanup':
        suffix = datetime.now(timezone.utc).strftime('%H%M%S')
        after_path = PRIVATE / ('after-test-' + suffix)
        restored_path = PRIVATE / ('restored-' + suffix)
        adb('shell', 'am', 'force-stop', APP)
        adb('pull', RUNTIME + '/log.txt', PRIVATE / 'live-runtime-final.txt')
        after = remote_inventory()
        after_path.mkdir()
        (after_path / 'inventory.json').write_text(json.dumps(after, indent=2))
        adb('push', PRIVATE / 'neox.xml', RUNTIME + '/neox.xml')
        before = inventory(PRIVATE / 'Documents')
        allowed = {'server_list', 'localdata.before_login', 'localdata.1',
                   '4d53574c4f47494e30303031.mq', 'combat_not_patch',
                   'dev-phase5a/script/game_hall/__init__.nxs'}
        downloaded = {n for n in set(after) - set(before)
                      if n.startswith(('extend/hero_high/', 'extend/sound_high/', 'extend/scene_high/')) and n.endswith('.npk')}
        assert set(after) - set(before) <= allowed | downloaded, ('unexpected new device files', set(after) - set(before) - allowed - downloaded)
        for name in allowed | set(before):
            if name in after and before.get(name) != after[name]:
                local = after_path / name
                local.parent.mkdir(parents=True, exist_ok=True)
                adb('pull', DOCS + '/' + name, local)
        for name in before:
            if before[name] != after.get(name):
                adb('push', PRIVATE / 'Documents' / name, DOCS + '/' + name)
        for name in set(after) - set(before) - downloaded:
            adb('shell', 'rm', DOCS + '/' + name)
        adb('shell', 'rmdir', DOCS + '/dev-phase5a/script/game_hall', DOCS + '/dev-phase5a/script', DOCS + '/dev-phase5a')
        adb('shell', 'rm', '-f', '/sdcard/phase5d.png')
        adb('shell', 'rm', '-f', '/sdcard/login-completion.png')
        adb('shell', 'rm', '-f', '/sdcard/phase6a.png', '/sdcard/phase6a-ui.xml')
        restored = remote_inventory()
        restored_path.mkdir()
        (restored_path / 'inventory.json').write_text(json.dumps(restored, indent=2))
        adb('pull', RUNTIME + '/neox.xml', PRIVATE / 'neox-restored.xml')
        (PRIVATE / 'package-hashes-after.txt').write_text(package_hashes())
        assert {n: restored[n] for n in before} == before
        assert set(restored) - set(before) == downloaded
        assert all(restored[n] == after[n] for n in downloaded)
        assert (PRIVATE / 'neox.xml').read_bytes() == (PRIVATE / 'neox-restored.xml').read_bytes()
        assert (PRIVATE / 'package-hashes-before.txt').read_bytes() == (PRIVATE / 'package-hashes-after.txt').read_bytes()
        record = {'client_force_stopped': True, 'all_document_hashes_match': True,
            'documents_restored_count': len(before), 'runtime_neox_restored': True,
            'apk_obb_native_hashes_unchanged': True, 'npk_document_hashes_unchanged': True,
            'development_files_retained_on_device': [], 'emulator_left_running': True,
            'removed_device_files': sorted(set(after) - set(before) - downloaded),
            'normal_updater_assets_retained': {n: after[n] for n in sorted(downloaded)},
            'restored_device_files': ['neox.xml'] + [n for n in before if before[n] != after.get(n)],
            'intentionally_retained': ['normal runtime logs', 'ignored local backups and raw evidence']}
        (OUT / 'cleanup.json').write_text(json.dumps(record, indent=2) + '\n')
        print('Original config, all document bytes and package hashes verified restored')
    else:
        raise ValueError(mode)


if __name__ == '__main__':
    main()

