"""Read-only integrity verification; writes only a fresh phase-local evidence record."""
import argparse
import json
import re
import subprocess

import preflight

PHASE, ROOT = preflight.PHASE, preflight.ROOT
NATIVE_SHA256 = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def free_gateway_ports():
    output = subprocess.check_output(['netstat', '-ano', '-p', 'tcp'], text=True)
    listeners = set()
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0] == 'TCP' and fields[3] == 'LISTENING':
            listeners.add(int(fields[1].rsplit(':', 1)[1]))
    return {str(port): port not in listeners for port in (22104, 22105)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    args = parser.parse_args()
    if not re.fullmatch('[a-z0-9-]+', args.label):
        raise ValueError('safe fresh integrity label required')
    target = PHASE / ('integrity-' + args.label + '.json')
    if target.exists():
        raise ValueError('fresh integrity label required')
    entry = preflight.verify()
    before, after = read(PHASE / 'database-before.json'), preflight.database()
    if before != after:
        raise ValueError('retained database rows or migrations changed')
    device = sorted((PHASE / 'live').glob('device_integrity-attempt*.json'))
    records = [read(path) for path in device]
    fields = ('document_hashes_identical', 'neox_identical', 'apk_obb_native_identical',
              'npks_identical', 'guest_unchanged', 'client_stopped', 'generated_overlay_removed')
    if not records or not all(row.get('document_count') == 113
            and row.get('native_sha256') == NATIVE_SHA256 and all(row.get(key) is True for key in fields)
            for row in records):
        raise ValueError('device restoration record missing or failed')
    inventories = sorted((PHASE / 'private').glob('completion-client*/documents-before.json'))
    inventories += sorted((PHASE / 'private').glob('native-client*/documents-before.json'))
    values = [read(path) for path in inventories]
    if (not values or len(values) < len(records) or len(values[0]) != 113
            or not all(value == values[0] for value in values)):
        raise ValueError('fresh device inventories missing, reused or different')
    original_path = preflight.J1 / 'private/completion-client0/documents-before.json'
    original = read(original_path)
    original_guest = original.get('project-guest-v1')
    if not original_guest or any(value.get('project-guest-v1') != original_guest for value in values):
        raise ValueError('retained original guest fingerprint differs')
    for path, value in zip(inventories, values):
        guest = path.parent / 'Documents/project-guest-v1'
        if not guest.exists() or preflight.sha(guest) != value['project-guest-v1']:
            raise ValueError('guest backup bytes differ from inventoried original')
        packages = read(path.parent / 'package-hashes-before.json')
        if packages[1] != NATIVE_SHA256:
            raise ValueError('fresh backup native hash differs')
        restored = path.parent / 'neox-restored.xml'
        if not restored.exists() or restored.read_bytes() != (path.parent / 'neox.xml').read_bytes():
            raise ValueError('fresh neox restoration bytes missing or different')
    ports = free_gateway_ports()
    if not all(ports.values()):
        raise ValueError('gateway port still listening')
    v2 = preflight.J1 / 'golden_wave_v2.json'
    successors = sorted(path for path in preflight.J1.glob('golden_wave_v*.json')
                        if not path.stem.endswith('_replay') and int(path.stem.rsplit('v', 1)[1]) >= 3)
    if not successors or any(path.read_bytes() != v2.read_bytes() for path in successors):
        raise ValueError('historical first-wave successor changed bytes')
    wave = preflight.load('j2_integrity_first_wave_golden', preflight.J1 / 'golden_wave.py').verify()
    continuous = preflight.load('j2_integrity_continuous_golden', PHASE / 'golden_continuous.py').verify()
    if not wave.get('matched') or not continuous.get('matched'):
        raise ValueError('golden verification failed')
    index = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT, text=True).strip()
    if index:
        raise ValueError('index changed')
    row = dict(phase='7J-2', label=args.label, verdict='PASS', head=entry['head'], index_empty=True,
        protected_paths_verified=len(entry['protected']), historical_paths_verified=len(entry['historical']),
        preserved_7j0_files=len(preflight.old_entry['j0_files']),
        source_manifests_verified=['7J-2/source_hashes.json', '7J-1/source_hashes.json',
            '7J-1/soldier_source_hashes.json', '7J-1/projectile_source_hashes.json', '7J-1/packet_source_hashes.json'],
        device_sessions_restored=len(records), documents_per_session=113,
        device_records=[path.relative_to(PHASE).as_posix() for path in device],
        fresh_backup_inventories_identical=len(values), retained_guest_unchanged=True,
        retained_guest_compared_with_accepted_7j1_backup=True,
        retained_database_rows_identical=True, retained_database_migrations_identical=True,
        database_before=before, database_after=after, database_reset=False,
        database_entry_running=entry['starting_database_running'],
        database_running_during_fingerprint=preflight.database_running(),
        database_service_mutated_by_audit=False,
        service_note='Live row fingerprint needs running DB; parent restores entry service state separately.',
        gateway_ports_free=ports,
        first_wave_successors_byte_identical_to_v2=[path.name for path in successors],
        first_wave_golden=wave, continuous_golden=continuous,
        production_sha256={name: preflight.sha(ROOT / name) for name in preflight.supersessions()},
        stage_commit_push_performed=False)
    target.write_text(json.dumps(row, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: row[key] for key in ('verdict', 'device_sessions_restored',
        'retained_guest_unchanged', 'retained_database_rows_identical', 'index_empty', 'gateway_ports_free')}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
